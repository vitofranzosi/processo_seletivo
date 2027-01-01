"""Conferir antes de definir quem ocupa cada vaga (277, segunda entrega).

O que se confirma é o que se leu, **pessoa por pessoa**. A conferência cobria a classificação, quem
avança e quantas vagas passam à ampla, e não quem ocupa: com uma pessoa saindo e outra entrando, a
quantidade continuava igual e a definição saía diferente da que se leu.
"""

import re
from uuid import uuid4

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.convocacao.application.selectors import contexto_do_recorte
from processo_seletivo.convocacao.domain import nomes as da_convocacao
from processo_seletivo.interface import conducao_do_marco, vagas_a_definir
from processo_seletivo.ocupacao.application.efeitos import registrar_efeito
from processo_seletivo.ocupacao.domain import nomes as dominio
from processo_seletivo.ocupacao.models import ApuracaoDeOcupacao
from processo_seletivo.resultados.models import ResultadoEtapa
from tests.fixtures import ocupacao_da_tela
from tests.fixtures.edital import PROFILE_ID
from tests.fixtures.ocupacao_da_tela import campos_da_conferencia as campos_de
from tests.integration.resultados.test_espera_pela_verificacao import (  # noqa: F401 — fixture
    ETAPAS,
    MARCO,
    PCD,
    PPI,
    _de_nota,
    montar,
)
from tests.interface.conftest import identificar
from tests.interface.test_percurso import _resultado
from tests.interface.test_vagas_explicadas import COTISTAS_NA_FRENTE
from tests.interface.test_vagas_nos_estados import (  # noqa: F401 — fixture
    _o_quadro_passa_a,
    chamar,
    classificado,
    definir,
    desfecho,
)

pytestmark = [
    pytest.mark.integration,
    pytest.mark.django_db(transaction=True),
    pytest.mark.usefixtures("seletor_ligado"),
]


def eliminar(certame, inscricao):
    """A eliminação noutra Etapa: tira a pessoa da conta sem tocar na ordem nem em quem avança."""
    _resultado(inscricao, uuid4(), ResultadoEtapa.Consequencia.ELIMINADA, "Ausência na entrevista")


@pytest.fixture
def um_por_outro(classificado):  # noqa: F811
    """Duas vagas na ampla, uma pessoa habilitada e a outra ainda sem resultado: 1 de 2."""
    certame = classificado(vagas_da_ampla=2)
    certame.avaliar("G", dict.fromkeys([certame.ampla[0], *certame.ppi[:2]], "90"))

    def trocar():
        eliminar(certame, certame.ampla[0])
        certame.avaliar("G", {certame.ampla[1]: "90"})

    return certame, trocar


# --- O que se confirma é o que se leu -------------------------------------------------------------


def test_em_lote_uma_pessoa_por_outra_com_a_mesma_quantidade_nao_se_grava(client, um_por_outro):
    """O caso do usuário (01/01/2027): continuam sendo as mesmas vagas ocupadas, por outra gente."""
    certame, trocar = um_por_outro
    identificar(client, "carlos", ["gestor"])
    gesto = reverse("interface:gesto-do-marco", args=[certame.edital.id, MARCO, "apurar"])
    campos = campos_de(client.post(gesto, {}).content.decode())
    trocar()

    desfecho = client.post(gesto, campos, follow=True).content.decode()

    gravadas = {a.lista_id for a in ApuracaoDeOcupacao.objects.filter(edital=certame.edital)}
    assert None not in gravadas, "a ampla mudou de pessoas, e a conferência não as mostrou"
    assert {str(lista) for lista in gravadas} == {PPI}, "a lista que não mudou é definida"
    assert certame.ampla[1].nome in desfecho and certame.ampla[0].nome in desfecho


def individual(client, certame, lista=None, papel="gestor"):
    identificar(client, {"gestor": "carlos", "auditor": "ana"}[papel], [papel])
    endereco = reverse("interface:emitir-apuracao", args=[certame.edital.id, MARCO])
    return client.get(endereco + (f"?lista={lista}" if lista else ""))


def enviar(client, certame, campos, **mais):
    endereco = reverse("interface:emitir-apuracao", args=[certame.edital.id, MARCO])
    return client.post(endereco, {**campos, **mais})


def texto(resposta):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", resposta.content.decode())).replace(
        " .", "."
    )


def test_na_lista_uma_pessoa_por_outra_volta_a_conferencia_com_os_nomes(client, um_por_outro):
    certame, trocar = um_por_outro
    lida = individual(client, certame)
    assert "1 das 2 vagas terá ocupante e 1 ficará a ocupar." in texto(lida)
    trocar()

    volta = enviar(client, certame, campos_de(lida.content.decode()))

    assert volta.status_code == 200 and not ApuracaoDeOcupacao.objects.exists()
    dito = texto(volta)
    sai, entra = certame.ampla
    assert "Nada foi gravado: a conta mudou depois que você abriu a página" in dito
    assert f"Passa a ocupar: {entra.nome}" in dito and f"Deixa de ocupar: {sai.nome}" in dito
    # E o que a página mostra agora é o de agora: confirmar de novo grava.
    assert enviar(client, certame, campos_de(volta.content.decode())).status_code == 302
    assert ApuracaoDeOcupacao.objects.get().ocupadas == 1


def test_desiste_uma_e_aceita_outra_entre_a_leitura_e_a_confirmacao(client, classificado):  # noqa: F811
    """O caso com a definição já feita: a saída e a entrada são efeitos da convocação."""
    certame = classificado()
    certame.avaliar("G", dict.fromkeys([*certame.ampla, *certame.ppi[:2]], "90"))
    definir(certame, None)
    lida = individual(client, certame)
    for inscricao, especie in zip(
        certame.ampla, (dominio.EFEITO_EXCLUSAO, dominio.EFEITO_INCLUSAO), strict=True
    ):
        registrar_efeito(
            edital=certame.edital,
            perfil_id=PROFILE_ID,
            marco_id=MARCO,
            lista_id=None,
            inscricao_id=inscricao.id,
            especie=especie,
            fundamento="Desfecho registrado no teste",
            ato_de_origem_id=uuid4(),
            rotulo_da_origem="desfecho de convocação",
            registrado_por="teste",
            registrado_em=timezone.now(),
        )

    volta = enviar(client, certame, campos_de(lida.content.decode()), motivo="Conferência")

    assert ApuracaoDeOcupacao.objects.count() == 1, "só a de antes"
    assert f"Passa a ocupar: {certame.ampla[1].nome}" in texto(volta)
    assert ">Conferência</textarea>" in volta.content.decode(), "o motivo escrito não se perde"


@pytest.mark.parametrize("mudanca", ["suplente", "causa", "quadro"])
def test_o_resto_do_que_se_leu_tambem_conta(client, classificado, api_client, mudanca):  # noqa: F811
    """As mesmas pessoas ocupam, e a página mostrou outra fila, outra causa ou outra quantidade."""
    certame = classificado(vagas_da_ampla=1, alvo=3)
    primeira, segunda = certame.ampla
    certame.avaliar("G", dict.fromkeys([primeira, segunda], "90"))
    lida = individual(client, certame)
    if mudanca == "suplente":
        eliminar(certame, segunda)
    elif mudanca == "causa":
        certame.avaliar("G", {certame.ppi[0]: "40"})
    else:
        _o_quadro_passa_a(api_client, certame.edital, 2, 1)

    volta = enviar(client, certame, campos_de(lida.content.decode()))

    assert volta.status_code == 200 and not ApuracaoDeOcupacao.objects.exists()


def test_o_duplo_clique_define_uma_vez(client, um_por_outro):
    certame, _ = um_por_outro
    campos = campos_de(individual(client, certame).content.decode())

    for _ in range(2):
        assert enviar(client, certame, campos).status_code == 302

    assert ApuracaoDeOcupacao.objects.count() == 1


def test_sem_a_assinatura_da_pagina_nada_se_grava(client, um_por_outro):
    """O endereço gravava direto: o envio de antes, sem conferência, agora a mostra."""
    certame, _ = um_por_outro
    identificar(client, "carlos", ["gestor"])

    for dados in ({"lista": ""}, {"lista": "", "confirmar": "1"}):
        resposta = enviar(client, certame, dados)
        assert resposta.status_code == 200 and "Quem ocupa" in texto(resposta)
    assert not ApuracaoDeOcupacao.objects.exists()


# --- O que a conferência mostra -------------------------------------------------------------------


def test_o_gravado_e_o_que_se_leu_pessoa_por_pessoa(client, classificado):  # noqa: F811
    certame = classificado(vagas_da_ampla=2, notas=COTISTAS_NA_FRENTE, alvo=4)
    certame.avaliar(
        "G",
        {certame.ppi[2]: "90", certame.ppi[1]: "40", certame.ppi[0]: "90", certame.ampla[1]: "90"},
    )
    for lista in (None, PPI):
        lida = individual(client, certame, lista)
        (dita,) = lida.context["conteudo"]["listas"]
        enviar(client, certame, campos_de(lida.content.decode()))

        recorte = {"edital": certame.edital, "perfil_id": PROFILE_ID, "marco_id": MARCO}
        contexto = contexto_do_recorte(**recorte, lista_id=lista)
        gravada = ApuracaoDeOcupacao.objects.get(lista_id=lista)
        assert {p["inscricao_id"] for p in dita["ocupam"]} == set(contexto["ocupando"])
        assert (dita["ocupadas"], dita["vagas"]) == (gravada.ocupadas, gravada.efetivas)
        na_fila = [str(i) for i in contexto["fila"] if str(i) not in contexto["ocupando"]]
        assert [p["inscricao_id"] for p in dita["suplentes"]] == na_fila


def test_quem_fica_de_fora_aparece_com_a_causa(client, classificado):  # noqa: F811
    certame = classificado(vagas_da_ampla=2, alvo=3)
    certame.avaliar("G", {certame.ampla[0]: "40"})

    dito = texto(individual(client, certame))

    assert "Nenhuma das 2 vagas terá ocupante e 2 ficarão a ocupar." in dito
    assert "2 pessoas teriam a vaga e não a ocupam" in dito
    assert "Não foi habilitada em G" in dito and "Sem resultado em G" in dito
    assert "Recomendação: aguarde." in dito
    assert "Definir não convoca ninguém nem confirma matrícula: isso vem depois." in dito


def test_a_vaga_que_passa_a_ampla_se_diz_antes_com_a_quantidade_e_a_origem(
    client,
    classificado,  # noqa: F811
):
    certame = classificado(reversao=dominio.REVERSAO_POR_SALDO, vagas_da_ppi=3, alvo=3)
    certame.avaliar("G", dict.fromkeys([certame.ampla[0], certame.ppi[0]], "90"))
    certame.avaliar("G", dict.fromkeys(certame.ppi[1:], "40"))

    dito = texto(individual(client, certame, PPI))

    assert "2 vagas passarão à ampla concorrência, e isso não se desfaz" in dito
    assert "2 de Pretos, pardos e indígenas (PPI)" in dito
    assert "1 das 3 vagas terá ocupante e 2 passam à ampla concorrência." in dito


# --- Uma lista muda a conta da seguinte -----------------------------------------------------------


def test_a_lista_que_cede_vaga_muda_a_seguinte_e_ela_volta_para_conferir(client, montar):  # noqa: F811
    """A PCD cede a vaga dela; com mais uma, a ampla alcança a primeira cotista da PPI, e quem ocupa
    pela PPI passa a ser a segunda. A ordem de gravação não muda: a PPI volta, e diz quem."""
    certame = montar(
        [_de_nota("P", 1), _de_nota("G", 2)],
        alimenta="G",
        reversao=dominio.REVERSAO_POR_SALDO,
        notas=("95", "70", "90", "85", "80"),
        pcd=(1,),
        alvo=2,
    )
    for lista in (None, PCD, PPI):
        certame.ordenar(lista)
        certame.cortar(lista)
    primeira, segunda = certame.ppi[:2]
    certame.avaliar("G", dict.fromkeys([certame.ampla[0], primeira, segunda], "90"))
    certame.avaliar("G", {certame.ampla[1]: "40"})
    identificar(client, "carlos", ["gestor"])
    gesto = reverse("interface:gesto-do-marco", args=[certame.edital.id, MARCO, "apurar"])
    pagina = client.post(gesto, {})
    rotulos = [lista["campo"] for lista in pagina.context["conteudo"]["listas"]]
    assert rotulos.index(PCD) < rotulos.index(PPI), "a premissa: a PCD se grava antes"
    assert "uma pode mudar a conta da seguinte" in texto(pagina)

    desfecho = texto(client.post(gesto, campos_de(pagina.content.decode()), follow=True))

    gravadas = {
        str(a.lista_id or "") for a in ApuracaoDeOcupacao.objects.filter(edital=certame.edital)
    }
    assert gravadas == {"", PCD}
    assert f"Passa a ocupar: {segunda.nome}" in desfecho
    assert f"Deixa de ocupar: {primeira.nome}" in desfecho


# --- Papéis ---------------------------------------------------------------------------------------


def test_quem_so_consulta_nao_abre_a_conferencia(client, um_por_outro):
    certame, _ = um_por_outro

    assert individual(client, certame, papel="auditor").status_code == 403


def test_onde_o_comando_recusa_a_pagina_volta_a_ocupacao_com_a_razao(client, classificado):  # noqa: F811
    certame = classificado(reversao=dominio.REVERSAO_POR_SALDO)
    certame.avaliar("G", dict.fromkeys(certame.ampla, "90"))

    resposta = individual(client, certame, PPI)

    assert resposta.status_code == 302
    assert "Não foi possível definir quem ocupa cada vaga" in texto(
        client.get(resposta["Location"])
    )


# --- Os achados da revisão independente -----------------------------------------------------------


def grupos(resposta):
    (lista,) = resposta.context["conteudo"]["listas"]
    return {grupo: [p["nome"] for p in lista[grupo]] for grupo in vagas_a_definir.GRUPOS}


def test_o_que_muda_enquanto_a_pagina_abre_nao_se_assina(
    client,
    classificado,  # noqa: F811
    monkeypatch,
):
    """A assinatura relia o banco depois de a página estar montada: o que mudasse entre as duas
    leituras saía assinado sem ter sido mostrado."""
    certame = classificado(vagas_da_ampla=2)
    certame.avaliar("G", {certame.ampla[0]: "90"})
    original = vagas_a_definir.das_listas

    def muda_no_meio(edital, itens):
        montada = original(edital, itens)
        certame.avaliar("G", {certame.ampla[1]: "40"})
        return montada

    with monkeypatch.context() as no_meio:
        no_meio.setattr(vagas_a_definir, "das_listas", muda_no_meio)
        lida = individual(client, certame)
    assert "Sem resultado em G" in texto(lida)

    volta = enviar(client, certame, campos_de(lida.content.decode()))

    assert volta.status_code == 200 and not ApuracaoDeOcupacao.objects.exists()
    assert "Não foi habilitada em G" in texto(volta)
    assert "mudou a fila, ou a razão de alguém de fora" in texto(volta)


def test_o_suplente_ja_chamado_nao_esta_na_fila_da_conferencia(client, classificado):  # noqa: F811
    certame = classificado()
    primeira, segunda = certame.ampla
    certame.avaliar("G", {primeira: "40", segunda: "90", **dict.fromkeys(certame.ppi[:2], "90")})
    definir(certame, None, PPI)
    lida = individual(client, certame)
    assert grupos(lida)["suplentes"] == [segunda.nome]
    chamar(certame, segunda, None, "277-conferir", especie=da_convocacao.SUPLENCIA)

    agora = individual(client, certame)

    assert grupos(agora)["suplentes"] == [] and grupos(agora)["chamados"] == [segunda.nome]
    # A chamada não muda quem ocupa, e muda a fila que se leu.
    volta = enviar(client, certame, campos_de(lida.content.decode()), motivo="Conferência")
    assert volta.status_code == 200


def test_o_reclassificado_volta_ao_fim_da_fila_da_conferencia(client, classificado):  # noqa: F811
    certame = classificado(alvo=5)
    certame.avaliar("G", dict.fromkeys([*certame.ampla, *certame.ppi], "90"))
    definir(certame, None)
    titular = certame.ampla[0]
    chamada = chamar(certame, titular, None, "277-reclassifica")
    desfecho(certame, chamada, da_convocacao.RECLASSIFICACAO, "277-reclassificada")

    lida = individual(client, certame)

    assert grupos(lida)["suplentes"][-1] == titular.nome
    assert "Foi para o fim da fila" in texto(lida)


def test_quem_ja_aceitou_noutra_lista_nao_e_suplente_desta(client, classificado):  # noqa: F811
    certame = classificado(alvo=5)
    certame.avaliar("G", dict.fromkeys([*certame.ampla, *certame.ppi], "90"))
    definir(certame, None, PPI)
    cotista = certame.ppi[0]
    desfecho(
        certame, chamar(certame, cotista, PPI, "277-ppi"), da_convocacao.ACEITE, "277-ppi-aceita"
    )

    ditos = grupos(individual(client, certame))

    assert cotista.nome not in ditos["suplentes"] and ditos["presos"] == [cotista.nome]


def test_sem_dizer_quem_avanca_nao_se_culpa_ninguem(client, classificado):  # noqa: F811
    certame = classificado(cortar=False)

    lida = individual(client, certame)

    assert "Ainda não se definiu quem avança" in texto(lida)
    assert grupos(lida)["fora"] == [] and "teria a vaga e não a ocupa" not in texto(lida)


def test_no_marco_sem_regra_a_falta_e_do_edital(
    client, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos
):
    from tests.fixtures.corte import MARCO as MARCO_DO_CORTE

    edital, _, _ = ocupacao_da_tela.sem_regra_de_corte(
        gestor, api_client, manager_headers, process_payload
    )
    identificar(client, "carlos", ["gestor"])

    dito = texto(client.get(reverse("interface:emitir-apuracao", args=[edital.id, MARCO_DO_CORTE])))

    assert "O Edital não diz até quem pode ser chamado" in dito
    assert "Ainda não se definiu quem avança" not in dito


def test_a_cotista_eliminada_contada_na_ampla_leva_a_causa(client, classificado):  # noqa: F811
    """A regra a mantém na conta da ampla, e dizer que ela conta por lá afirmava uma vaga."""
    certame = classificado(notas=COTISTAS_NA_FRENTE)
    certame.avaliar("G", {certame.ppi[2]: "40", certame.ppi[1]: "90"})

    lida = individual(client, certame, PPI)

    (lista,) = lida.context["conteudo"]["listas"]
    assert [(p["nome"], p["causa"]) for p in lista["pela_ampla"]] == [
        (certame.ppi[2].nome, "Não foi habilitada em G")
    ]
    dito = texto(lida)
    assert "1 pessoa é contada na ampla concorrência, e por isso não entra nesta lista" in dito


def test_so_o_titular_sem_resultado_pede_para_aguardar(client, classificado):  # noqa: F811
    certame = classificado(alvo=5)
    certame.avaliar("G", {certame.ampla[0]: "90"})

    dito = texto(individual(client, certame))

    assert "A vaga terá ocupante." in dito and "Recomendação: aguarde." not in dito
    assert "4 outras pessoas ainda não têm resultado em G: isso não muda quem ocupa" in dito


def test_a_lista_definida_no_meio_se_diz_e_pede_o_motivo(client, um_por_outro):
    certame, _ = um_por_outro
    lida = individual(client, certame)
    definir(certame, None)

    volta = enviar(client, certame, campos_de(lida.content.decode()))

    dito = texto(volta)
    assert "Esta lista foi definida depois que você abriu a página, em " in dito
    assert "As mesmas pessoas ocupariam as vagas." in dito and "mudou a fila" not in dito
    assert 'name="motivo"' in volta.content.decode()
    assert ApuracaoDeOcupacao.objects.count() == 1


def test_a_retificacao_no_meio_se_diz(client, um_por_outro, api_client):
    certame, _ = um_por_outro
    lida = individual(client, certame)
    _o_quadro_passa_a(api_client, certame.edital, 2, 2)

    dito = texto(enviar(client, certame, campos_de(lida.content.decode())))

    assert "O Edital foi retificado. As mesmas pessoas ocupariam as vagas." in dito


def test_a_quantidade_que_muda_no_meio_se_diz(client, classificado):  # noqa: F811
    """A PPI se define no meio e cede a vaga dela: na ampla as pessoas são as mesmas, e as vagas,
    não. A página dizia que tinha mudado a fila."""
    certame = classificado(reversao=dominio.REVERSAO_POR_SALDO)
    certame.avaliar(
        "G", {**dict.fromkeys(certame.ampla, "90"), **dict.fromkeys(certame.ppi[:2], "40")}
    )
    eliminar(certame, certame.ampla[1])
    lida = individual(client, certame)
    definir(certame, PPI)

    dito = texto(enviar(client, certame, campos_de(lida.content.decode())))

    assert "A lista tinha 1 vaga e agora tem 2. As mesmas pessoas ocupariam as vagas." in dito
    assert "mudou a fila" not in dito


def test_com_o_processo_encerrado_a_conferencia_volta_com_a_razao(client, um_por_outro):
    certame, _ = um_por_outro
    type(certame.processo).objects.filter(pk=certame.processo.pk).update(status="ENCERRADO")

    resposta = individual(client, certame)

    assert resposta.status_code == 302
    assert "está em estado final" in texto(client.get(resposta["Location"]))


def test_quem_ocupa_sem_lugar_na_classificacao_e_nomeado(client, classificado):  # noqa: F811
    """A conta inclui quem entrou por ato posterior, e a página não grava com quem não nomeia."""
    certame = classificado(vagas_da_ppi=2)
    certame.avaliar("G", dict.fromkeys(certame.ppi[:1], "90"))
    registrar_efeito(
        edital=certame.edital,
        perfil_id=PROFILE_ID,
        marco_id=MARCO,
        lista_id=PPI,
        inscricao_id=certame.ampla[1].id,
        especie=dominio.EFEITO_INCLUSAO,
        fundamento="Desfecho registrado no teste",
        ato_de_origem_id=uuid4(),
        rotulo_da_origem="desfecho de convocação",
        registrado_por="teste",
        registrado_em=timezone.now(),
    )

    lida = individual(client, certame, PPI)

    (lista,) = lida.context["conteudo"]["listas"]
    assert lista["ocupadas"] == len(lista["ocupam"]) == 2
    assert certame.ampla[1].nome in texto(lida) and "Sem lugar" in texto(lida)


# --- Os refinamentos pedidos na avaliação do PR ---------------------------------------------------


def botoes(resposta):
    """`{texto: classe}` dos botões e links de ação da página."""
    corpo = resposta.content.decode().split("<main", 1)[1]
    achados = re.findall(
        r'<(?:button type="submit"|a) class="(botao|acao)"[^>]*>(.*?)</', corpo, re.S
    )
    return {re.sub(r"\s+", " ", dito).strip(): classe for classe, dito in achados}


@pytest.mark.parametrize("lote", [False, True])
def test_com_resultado_pendente_o_botao_principal_leva_a_avaliacao(client, classificado, lote):  # noqa: F811
    """A tela recomendava aguardar, e o verde era o de definir. Os dois continuam, e o principal é
    o que se recomenda."""
    certame = classificado()
    identificar(client, "carlos", ["gestor"])
    gesto = reverse("interface:gesto-do-marco", args=[certame.edital.id, MARCO, "apurar"])

    lida = client.post(gesto, {}) if lote else individual(client, certame)

    definir_ = "Definir mesmo assim em 2 listas" if lote else "Definir mesmo assim"
    desenho = botoes(lida)
    assert desenho["Abrir a Etapa G"] == "botao" and desenho[definir_] == "acao"
    assert [dito for dito, classe in desenho.items() if classe == "botao"] == ["Abrir a Etapa G"]
    etapa = reverse("interface:distribuicao", args=[certame.edital.id, ETAPAS["G"]])
    assert f'href="{etapa}"' in lida.content.decode()
    assert client.get(etapa).status_code == 200
    # A permissão e a regra não mudam: quem quer definir, define.
    if lote:
        client.post(gesto, campos_de(lida.content.decode()))
    else:
        enviar(client, certame, campos_de(lida.content.decode()))
    assert ApuracaoDeOcupacao.objects.count() == (2 if lote else 1)


def test_sem_pendencia_o_botao_principal_e_definir(client, um_por_outro):
    certame, _ = um_por_outro

    assert botoes(individual(client, certame, PPI))["Definir quem ocupa cada vaga"] == "botao"


def test_a_operacao_feita_em_parte_diz_o_que_falta_e_leva_ate_la(client, um_por_outro):
    """Dizia "1 feito, 1 recusado", e o link era o da tela inteira."""
    certame, trocar = um_por_outro
    identificar(client, "carlos", ["gestor"])
    gesto = reverse("interface:gesto-do-marco", args=[certame.edital.id, MARCO, "apurar"])
    campos = campos_de(client.post(gesto, {}).content.decode())
    trocar()

    depois = client.post(gesto, campos, follow=True)

    dito = texto(depois)
    assert "1 de 2 listas foi definida." in dito
    assert "Ampla concorrência ficou pendente. A conta mudou depois da conferência" in dito
    assert "Já feitas: Pretos, pardos e indígenas (PPI)." in dito
    assert "recusado" not in dito and "feitos" not in dito
    conferencia = reverse("interface:emitir-apuracao", args=[certame.edital.id, MARCO])
    assert f'<a class="botao" href="{conferencia}">Conferir a lista pendente</a>' in (
        depois.content.decode()
    )
    assert client.get(conferencia).status_code == 200


def test_a_lista_que_outra_pessoa_definiu_no_meio_nao_pede_nova_conferencia(client, um_por_outro):
    certame, _ = um_por_outro
    identificar(client, "carlos", ["gestor"])
    gesto = reverse("interface:gesto-do-marco", args=[certame.edital.id, MARCO, "apurar"])
    campos = campos_de(client.post(gesto, {}).content.decode())
    definir(certame, None)

    dito = texto(client.post(gesto, campos, follow=True))

    assert "1 de 2 listas foi definida." in dito
    assert "Ampla concorrência ficou pendente. Esta lista foi definida depois que você" in dito
    assert "Conferir a lista pendente" not in dito and "precisa ser conferida" not in dito


@pytest.mark.parametrize(
    "operacao,feitas,total,frase",
    [
        ("apurar", 3, 4, "3 de 4 listas foram definidas."),
        ("apurar", 1, 4, "1 de 4 listas foi definida."),
        ("apurar", 4, 4, "As 4 listas foram definidas."),
        ("apurar", 0, 4, "Nenhuma das 4 listas foi definida."),
        ("ordenar", 1, 1, "A lista foi classificada."),
        ("cortar", 0, 1, "A lista não foi definida."),
        ("publicar", 2, 3, "2 de 3 listas tiveram o resultado publicado."),
    ],
)
def test_a_frase_do_desfecho(operacao, feitas, total, frase):
    assert conducao_do_marco.frase_do_desfecho(operacao, feitas, total) == frase
