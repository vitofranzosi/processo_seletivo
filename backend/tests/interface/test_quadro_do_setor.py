"""O quadro do setor da formalização, pela página (218, partes B, C e G).

Os grupos e a relação, o aviso de quem deixou de ser apto, a exportação só do que é novo, a busca
fora do endereço, o histórico por Perfil e a volta depois do pacote.
"""

import re

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.formalizacao.application import definir
from processo_seletivo.formalizacao.domain import nomes
from processo_seletivo.formalizacao.models import ExportacaoDeFormalizacao, RevogacaoDaDesignacao
from processo_seletivo.processos.models import Edital
from tests.fixtures.documentos_da_convocacao import CERTIDAO, HISTORICO, IDENTIDADE, RESIDENCIA
from tests.fixtures.edital import PROFILE_ID
from tests.fixtures.formalizacao import (
    apta_noutro_perfil,
    definir_documentos,
    designar_direto,
    gerar_pacote,
    montar_cenario_da_formalizacao,
    servido,
    tirar_a_aptidao,
)
from tests.integration.formalizacao.apoio import baixar, comprovante_da, exportar_pessoa
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.integration, pytest.mark.django_db]

OUTRO_PERFIL = "00000000-0000-0000-0000-00000000abcd"


@pytest.fixture
def cenario(gestor, api_client, manager_headers, process_payload, raiz_de_arquivos, seletor_ligado):
    montado = montar_cenario_da_formalizacao(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        aptas=3,
        nomes=["Alice Souza", "Bernardo Lima", "Cecília Prado"],
        prefixo="quadro-218",
    )
    definir_documentos(montado.edital, gestor)
    designar_direto(montado.edital, "rui")
    return montado


@pytest.fixture
def rui(client, cenario):
    identificar(client, "rui", ["formalizacao"])
    return client


def endereco(cenario, **consulta):
    from urllib.parse import urlencode

    url = reverse("interface:formalizacao-edital", args=[cenario.edital.id])
    return f"{url}?{urlencode(consulta)}" if consulta else url


def ler(client, cenario, **consulta):
    resposta = client.get(endereco(cenario, **consulta))
    assert resposta.status_code == 200, resposta.content[:2000]
    return resposta


def texto(resposta_ou_html):
    html = (
        resposta_ou_html
        if isinstance(resposta_ou_html, str)
        else resposta_ou_html.content.decode().split("<main", 1)[1]
    )
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))


def antes_do_historico(resposta):
    """O texto da página sem o histórico, que cita quem saiu em cada pacote."""
    return texto(resposta.content.decode().split("<main", 1)[1].split("<details", 1)[0])


def contagens(resposta):
    return {g["codigo"]: g["quantas"] for g in resposta.context["quadro"].grupos}


def na_relacao(resposta):
    quadro = resposta.context["quadro"]
    return [linha.pessoa.nome for perfil in quadro.perfis for linha in perfil.linhas]


def verificar(client, cenario, **dados):
    return client.post(reverse("interface:formalizacao-verificar", args=[cenario.edital.id]), dados)


# --- US2: só o que é novo -------------------------------------------------------------------------


def test_a_pagina_abre_no_que_falta_exportar_e_desmarcada(rui, cenario):
    """US2, cenários 1 e 2; FR-12210, FR-12215 a FR-12217."""
    alice, bernardo, _ = cenario.inscricoes_aptas
    gerar_pacote(cenario.edital, alice, bernardo)
    resposta = ler(rui, cenario)

    assert contagens(resposta) == {"a_exportar": 1, "ja_exportadas": 2, "deixaram": 0}
    assert na_relacao(resposta) == ["Cecília Prado"]
    corpo = resposta.content.decode()
    assert "checked" not in corpo
    assert corpo.index('value="grupo"') < corpo.index("relacao-do-setor")
    assert "Verificar e exportar a 1 pessoa a exportar" in texto(resposta)
    assert na_relacao(ler(rui, cenario, grupo="ja_exportadas")) == ["Alice Souza", "Bernardo Lima"]

    conferida = verificar(rui, cenario, alcance="grupo", grupo="a_exportar")
    assert "Pacote completo: 1 de 1 pessoa incluída" in texto(conferida)
    assert "Baixar pacote (1 pessoa)" in texto(conferida)
    assert "Cecília Prado" in texto(conferida) and "Alice Souza" not in texto(conferida)


def test_o_grupo_que_e_a_populacao_inteira_se_registra_como_todos(rui, cenario):
    """FR-12217, D-006: nenhum alcance novo, e o histórico continua dizendo o que dizia."""
    todas = verificar(rui, cenario, alcance="grupo", grupo="a_exportar")
    servido(baixar(rui, cenario.edital, comprovante_da(todas)))
    de_novo = verificar(rui, cenario, alcance="grupo", grupo="ja_exportadas")
    servido(baixar(rui, cenario.edital, comprovante_da(de_novo)))
    _, bernardo, _ = cenario.inscricoes_aptas
    uma = verificar(rui, cenario, alcance="selecao", pessoa=[str(bernardo.id)])
    servido(baixar(rui, cenario.edital, comprovante_da(uma)))
    assert [e.alcance for e in ExportacaoDeFormalizacao.objects.order_by("exportado_em")] == [
        nomes.RECORTE,
        nomes.RECORTE,
        nomes.SELECAO,
    ]


def test_o_documento_novo_devolve_a_pessoa_com_a_razao(rui, cenario, gestor):
    """US2, cenário 4; FR-12205."""
    gerar_pacote(cenario.edital, *cenario.inscricoes_aptas)
    assert contagens(ler(rui, cenario))["a_exportar"] == 0
    definir_documentos(
        cenario.edital, gestor, requisitos=[IDENTIDADE, CERTIDAO, HISTORICO, RESIDENCIA]
    )
    resposta = ler(rui, cenario)
    hoje = timezone.localdate().strftime("%d/%m/%Y")
    assert contagens(resposta)["a_exportar"] == 3
    assert (f"Falta exportar: Comprovante de residência (entrou na definição em {hoje})") in texto(
        resposta
    )
    assert "3 com documento novo desde o último pacote" in texto(resposta)


@pytest.mark.parametrize("dados", [{"alcance": "selecao"}, {"alcance": ""}])
def test_ninguem_marcado_volta_ao_lugar_com_o_aviso(rui, cenario, dados):
    """US2, cenário 5; FR-12218."""
    gerar_pacote(cenario.edital, cenario.inscricoes_aptas[0])
    resposta = verificar(rui, cenario, grupo="ja_exportadas", **dados)
    assert resposta.status_code == 422
    assert "Ninguém foi marcado." in texto(resposta)
    assert na_relacao(resposta) == ["Alice Souza"]
    assert resposta.context["quadro"].grupo == "ja_exportadas"


def test_o_grupo_que_esvaziou_no_intervalo_diz_isso(rui, cenario):
    gerar_pacote(cenario.edital, *cenario.inscricoes_aptas)
    resposta = verificar(rui, cenario, alcance="grupo", grupo="a_exportar")
    assert resposta.status_code == 422
    assert "Não há mais ninguém a exportar neste grupo." in texto(resposta)


# --- US1: quem deixou de ser apto -----------------------------------------------------------------


def test_quem_deixou_de_ser_apto_e_nomeado_com_o_pacote(rui, cenario, gestor):
    """US1, cenário 1; FR-12204, FR-12208: sem o que a comissão escreveu."""
    alice, convocacao = cenario.aptas[0]
    gerar_pacote(cenario.edital, alice)
    tirar_a_aptidao(cenario.edital, gestor, convocacao)
    resposta = ler(rui, cenario)
    lido = texto(resposta)
    hoje = timezone.localdate().strftime("%d/%m/%Y")

    assert "1 pessoa deixou de ser apta depois de exportada" in lido
    assert f"Alice Souza {alice.protocolo} — desistência expressa, em {hoje}." in lido
    assert f"Os documentos saíram no pacote de {hoje}" in lido and "gerado por rui" in lido
    assert "Carta entregue" not in lido
    assert "Alice Souza" not in na_relacao(resposta)
    # Em qualquer grupo, e uma vez só no próprio.
    assert "Alice Souza" in antes_do_historico(ler(rui, cenario, grupo="ja_exportadas"))
    no_grupo = antes_do_historico(ler(rui, cenario, grupo="deixaram"))
    assert no_grupo.count("Alice Souza") == 1


def test_acima_de_tres_o_aviso_conta_e_leva_a_relacao(rui, cenario, gestor):
    """FR-12208."""
    from tests.fixtures.formalizacao import convocar_direto, inscrever, tornar_apta

    inscricao = inscrever(cenario.edital, 90, nome="Davi Reis")
    convocacao = convocar_direto(cenario.edital, inscricao)
    tornar_apta(cenario.edital, gestor, inscricao, convocacao, numero=90)
    todas = [*cenario.aptas, (inscricao, convocacao)]
    gerar_pacote(cenario.edital, *(i for i, _ in todas))
    for n, (_, chamada) in enumerate(todas):
        tirar_a_aptidao(cenario.edital, gestor, chamada, chave=f"sai-{n}")

    aviso = antes_do_historico(ler(rui, cenario, grupo="ja_exportadas"))
    assert "4 pessoas deixaram de ser aptas depois de exportadas" in aviso
    assert "Davi Reis" not in aviso
    # Sem ninguém apto, a página abre na relação delas.
    assert "Davi Reis" in antes_do_historico(ler(rui, cenario))


def test_nada_do_outro_perfil_chega_a_quem_nao_o_atende(client, cenario, gestor):
    """US1, cenário 3; US4, cenários 3 e 4; FR-12206, FR-12220; SC-5921."""
    do_outro, convocacao = apta_noutro_perfil(
        cenario, gestor, 70, perfil_id=OUTRO_PERFIL, nome="Zuleica Outra"
    )
    gerar_pacote(cenario.edital, do_outro)
    tirar_a_aptidao(cenario.edital, gestor, convocacao)
    designar_direto(cenario.edital, "bia", perfis=[PROFILE_ID])
    identificar(client, "bia", ["formalizacao"])
    lido = texto(ler(client, cenario))

    assert "Zuleica" not in lido and do_outro.protocolo not in lido
    assert "deixou de ser apta" not in lido
    assert "Nenhum pacote foi gerado neste Edital" not in lido
    assert (
        "Nenhum pacote tem pessoas dos seus Perfis. Há pacotes deste Edital com pessoas de outros"
    ) in lido
    assert ler(client, cenario, grupo="deixaram").context["quadro"].saidas == []

    # O pacote misto aparece pela metade que é dela, sem o total.
    identificar(client, "rui", ["formalizacao"])
    outra, _ = apta_noutro_perfil(cenario, gestor, 71, perfil_id=OUTRO_PERFIL, nome="Yara Outra")
    misto = verificar(
        client, cenario, alcance="selecao", pessoa=[str(outra.id), str(cenario.aptas[0][0].id)]
    )
    servido(baixar(client, cenario.edital, comprovante_da(misto)))
    identificar(client, "bia", ["formalizacao"])
    historico = texto(ler(client, cenario).content.decode().split("historico-de-exportacoes")[1])
    assert "Alice Souza" in historico and "Yara" not in historico
    assert "Pacote com pessoas de outros Perfis também." in historico
    assert "2 de 2" not in historico


# --- A busca e o Perfil ---------------------------------------------------------------------------


def test_a_busca_acha_em_qualquer_grupo_e_nao_vai_ao_endereco(rui, cenario):
    """FR-12214, D-004; FR-12216: com busca, só as marcadas."""
    gerar_pacote(cenario.edital, cenario.inscricoes_aptas[0])
    resposta = rui.post(endereco(cenario), {"q": "alice", "grupo": "a_exportar"})
    assert resposta.status_code == 200
    assert na_relacao(resposta) == ["Alice Souza"]
    lido = texto(resposta)
    assert "Está em: Já exportadas" in lido
    corpo = resposta.content.decode()
    assert 'value="grupo"' not in corpo and 'value="selecao"' in corpo
    assert not [e for e in re.findall(r'(?:href|action)="([^"]+)"', corpo) if "alice" in e.lower()]

    vazia = rui.post(endereco(cenario), {"q": "xpto"})
    assert "Ninguém com esse nome ou protocolo." in texto(vazia)
    # O CPF não é procurado: não acha ninguém.
    assert not na_relacao(rui.post(endereco(cenario), {"q": "111.444.777-35"}))


def test_so_o_perfil_vai_ao_endereco(client, cenario, gestor):
    """O Perfil é opaco, e a página se recarrega nele; o de fora do alcance não existe."""
    apta_noutro_perfil(cenario, gestor, 72, perfil_id=OUTRO_PERFIL)
    identificar(client, "rui", ["formalizacao"])
    resposta = client.post(
        endereco(cenario), {"q": " ", "perfil": str(PROFILE_ID), "grupo": "ja_exportadas"}
    )
    assert resposta.status_code == 302
    assert resposta["Location"].endswith(f"?grupo=ja_exportadas&perfil={PROFILE_ID}#relacao")
    assert client.get(endereco(cenario, perfil=OUTRO_PERFIL)).status_code == 404
    assert client.post(endereco(cenario), {"q": "a", "perfil": OUTRO_PERFIL}).status_code == 404
    assert verificar(client, cenario, alcance="grupo", perfil=OUTRO_PERFIL).status_code == 404


# --- C: depois do pacote --------------------------------------------------------------------------


def test_o_download_sinaliza_a_vez_e_a_volta_confirma(rui, cenario):
    """US2, cenário 3; FR-12225, FR-12226, FR-12228."""
    conferida = verificar(rui, cenario, alcance="grupo", grupo="a_exportar")
    lido = conferida.content.decode()
    assert "data-volta-do-pacote" in lido and "volta-do-pacote.js" in lido
    assert "Voltar à lista" in lido
    resposta = rui.post(
        reverse("interface:formalizacao-baixar", args=[cenario.edital.id]),
        {"comprovante": comprovante_da(conferida), "vez": "abc123;x=1"},
    )
    exportacao = ExportacaoDeFormalizacao.objects.get()
    cookie = resposta.cookies["gps_pacote"]
    assert cookie.value == f"abc123x1.{exportacao.id}"
    assert (cookie["max-age"], cookie["path"]) == (60, reverse("interface:formalizacao"))
    servido(resposta)

    volta = ler(rui, cenario, pacote=str(exportacao.id))
    assert contagens(volta) == {"a_exportar": 0, "ja_exportadas": 3, "deixaram": 0}
    assert "Pacote gerado e disponibilizado para download em" in texto(volta)
    assert "com 3 pessoas" in texto(volta)


def test_a_confirmacao_e_so_de_quem_gerou(client, cenario):
    """FR-12226: o endereço não autoriza nada."""
    (exportacao,) = gerar_pacote(cenario.edital, cenario.inscricoes_aptas[0], por="rui")
    designar_direto(cenario.edital, "bia")
    identificar(client, "bia", ["formalizacao"])
    for pacote in (exportacao.id, cenario.edital.id, "xpto"):
        assert "Pacote gerado e disponibilizado" not in texto(
            ler(client, cenario, pacote=str(pacote))
        )


def test_sem_a_vez_nao_ha_cookie(rui, cenario):
    resposta = exportar_pessoa(rui, cenario.edital, cenario.inscricoes_aptas[0])
    assert "gps_pacote" not in resposta.cookies
    servido(resposta)


# --- G: o contexto --------------------------------------------------------------------------------


def test_a_pagina_diz_quando_onde_e_com_quem(rui, cenario):
    """US6, cenário 1; FR-12250, FR-12251."""
    resposta = ler(rui, cenario)
    lido = texto(resposta)
    hoje = timezone.localdate().strftime("%d/%m/%Y")
    assert f"Convocada em {hoje}" in lido and "Chamada 1" not in lido
    assert "fale com a presidência da comissão:" in lido
    assert reverse("portal:selecao", args=[cenario.edital.id]) in resposta.content.decode()


def test_o_setor_nao_e_mandado_falar_com_a_presidencia_suspensa(rui, cenario):
    """227, FR-12900: quem está com o acesso suspenso não responde pela análise de ninguém."""
    get_user_model().objects.create(username="maria", is_active=False)
    assert "fale com a presidência da comissão" not in texto(ler(rui, cenario))


def test_a_localidade_do_perfil_acompanha_o_nome(rui, cenario, monkeypatch):
    """FR-12213, FR-12251: o campus é o que o Edital escreveu."""
    from types import SimpleNamespace

    perfil = {"id": str(PROFILE_ID), "name": "Tutor", "locality": " Campus Serra "}
    lido = definir.perfis_do_edital(
        SimpleNamespace(**{definir._CONTEUDOS: [{"profiles": [perfil]}]})
    )
    assert [(p.nome, p.localidade) for p in lido] == [("Tutor", "Campus Serra")]

    from processo_seletivo.formalizacao.application import conjunto

    monkeypatch.setattr(conjunto, "perfis_do_edital", lambda *_: lido)
    assert "Tutor · Campus Serra — 3 pessoas" in texto(ler(rui, cenario))


def test_quem_so_foi_chamado_de_novo_nao_tem_o_vinculo_a_rever(rui, cenario, gestor):
    """FR-12208: a pessoa pode manter a vaga, e desfazer o vínculo agora seria um erro."""
    from processo_seletivo.convocacao.models import Convocacao

    gerar_pacote(cenario.edital, *cenario.inscricoes_aptas[:2])
    _, primeira = cenario.aptas[0]
    campos = {
        campo.attname: getattr(primeira, campo.attname)
        for campo in Convocacao._meta.concrete_fields
        if campo.name not in ("id", "chamada", "criado_em")
    }
    Convocacao.objects.create(**campos, chamada=2, criado_em=timezone.now())
    for pagina in (ler(rui, cenario), ler(rui, cenario, grupo="deixaram")):
        lido = texto(pagina)
        assert "nova convocação, ainda sem resultado" in lido
        assert "não desfaça o vínculo antes do resultado" in lido
        assert "reveja-o" not in lido

    # Com uma desistência junto, cada pessoa tem a sua orientação.
    tirar_a_aptidao(cenario.edital, gestor, cenario.aptas[1][1])
    lido = texto(ler(rui, cenario))
    assert lido.count("não desfaça o vínculo") == 1
    assert "Se o vínculo já foi formalizado, reveja-o" in lido


def test_o_encerrado_e_dito_e_a_exportacao_continua(rui, cenario):
    """US6, cenário 4; FR-12252."""
    assert "Este Edital foi encerrado" not in texto(ler(rui, cenario))
    Edital.objects.filter(pk=cenario.edital.pk).update(status=Edital.Status.ENCERRADO)
    resposta = ler(rui, cenario)
    assert "Este Edital foi encerrado. A consulta e a exportação" in texto(resposta)
    assert 'value="grupo"' in resposta.content.decode()


def test_o_requerimento_so_e_dito_onde_o_edital_o_pede(rui, cenario, monkeypatch):
    """US6, cenários 2 e 3; FR-12254, FR-12257: sem ele, a palavra matrícula não aparece."""
    definicao = reverse("interface:formalizacao-definicao", args=[cenario.edital.id])
    assert "matrícula" not in texto(ler(rui, cenario)).lower()

    monkeypatch.setattr(definir, "requerimento_por_fora", lambda edital, definicao: True)
    assert "sai só pela planilha de matrícula" in texto(ler(rui, cenario))
    # Na definição, onde o Edital não o pede, ele não é opção (221, FR-12310).
    identificar(rui, "maria", [])
    assert "Requerimento" not in texto(rui.get(definicao))


def test_a_exigencia_do_requerimento_sai_da_versao_mais_recente():
    from types import SimpleNamespace

    pede = {"matriculationRequest": {"moment": "AT_CALL"}}
    from processo_seletivo.requerimentos.domain import nomes as rq

    pede["matriculationRequest"]["moment"] = sorted(rq.MOMENTOS)[0]
    for conteudos, esperado in (([], False), ([pede], True), ([pede, {}], False)):
        edital = SimpleNamespace(**{definir._CONTEUDOS: conteudos})
        assert definir.requerimento_por_fora(edital, None) is esperado


def test_quem_teve_a_designacao_revogada_le_quando_e_a_quem_pedir(client, cenario):
    """US6, cenário 5; FR-12255: nada de "ainda não foi designado"."""
    lista = reverse("interface:formalizacao")
    identificar(client, "nova", ["formalizacao"])
    nunca = texto(client.get(lista))
    assert "Você não tem designação vigente em nenhum Edital." in nunca
    assert "revogada" not in nunca
    assert "presidência da comissão do Processo ou quem administra os acessos" in nunca

    designacao = designar_direto(cenario.edital, "caio")
    RevogacaoDaDesignacao.objects.create(
        designacao=designacao,
        motivo="Mudou de setor",
        revogado_por="gil",
        unidade_de_atuacao="cefor",
        revogado_em=timezone.now(),
    )
    identificar(client, "caio", ["formalizacao"])
    hoje = timezone.localdate().strftime("%d/%m/%Y")
    assert f"A última foi revogada em {hoje}." in texto(client.get(lista))


def test_sem_definicao_as_aptas_aparecem_e_nao_ha_botao(
    client, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos, seletor_ligado
):
    """FR-12203; FR-3678 da `117`."""
    montado = montar_cenario_da_formalizacao(
        gestor, api_client, manager_headers, process_payload, aptas=2, prefixo="quadro-218-sem"
    )
    designar_direto(montado.edital, "rui")
    identificar(client, "rui", ["formalizacao"])
    resposta = ler(client, montado)
    assert contagens(resposta) == {
        "a_exportar": 0,
        "ja_exportadas": 0,
        "sem_documento": 2,
        "deixaram": 0,
    }
    assert len(na_relacao(resposta)) == 2
    assert "Verificar e exportar" not in texto(resposta)
    assert 'type="checkbox"' not in resposta.content.decode()
