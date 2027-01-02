"""Quem avança, nos estados em que a página poderia dizer algo falso (273, PR 2).

Os casos vieram da revisão independente: a definição em dia que calava a classificação para trás, a
correção que lia "você não precisa fazer nada aqui", a conta que mudava sem dizer quem, e o registro
de uma chamada que dizia que não avança quem já avançava.
"""

import re

import pytest
from django.urls import reverse

from processo_seletivo.classificacao.application.corte import geracao_vigente
from processo_seletivo.classificacao.application.emissao_do_corte import continuar_corte
from processo_seletivo.classificacao.models import AtoDeOrdenacao, Corte
from processo_seletivo.comissoes.models import MembroComissao
from processo_seletivo.resultados.application.consolidacao import consolidar
from tests.fixtures.corte import MARCO, emitir, montar_cenario_do_corte, regra
from tests.fixtures.edital import PROFILE_ID
from tests.fixtures.mesa import concluir_como, distribuir_para
from tests.integration.resultados.test_espera_pela_verificacao import MARCO as MARCO_DAS_LISTAS
from tests.integration.resultados.test_espera_pela_verificacao import (  # noqa: F401 — fixture
    PPI,
    _de_nota,
    montar,
)
from tests.interface.conftest import identificar
from tests.interface.test_conferencia_do_corte import _confirmar, _formulario, _tela, _texto, _url

pytestmark = [
    pytest.mark.integration,
    pytest.mark.django_db(transaction=True),
    pytest.mark.usefixtures("seletor_ligado"),
]


@pytest.fixture
def cenario(gestor, api_client, manager_headers, process_payload):
    def montar_com(**opcoes):
        return montar_cenario_do_corte(
            gestor, api_client, manager_headers, process_payload, **opcoes
        )

    return montar_com


def _chamar(edital, gestor, quantas, chave, *, marco=MARCO):
    continuar_corte(
        actor=gestor,
        processo_id=edital.processo_id,
        edital_id=edital.id,
        perfil_id=PROFILE_ID,
        marco_id=marco,
        lista_id=None,
        idempotency_key=f"chamar-273-{chave}",
        correlation_id="teste-273",
        quantidade=quantas,
        motivo="Desistências.",
    )


def _avaliar_quem_faltava(edital, gestor, etapa, inscricao):
    """A quarta pessoa do cenário, que passa a ser a primeira da lista."""
    contexto = {
        "edital": edital,
        "processo": edital.processo,
        "membros": {
            "joao": MembroComissao.objects.get(processo=edital.processo, identity_subject="joao")
        },
        "etapa": etapa["id"],
    }
    distribuir_para(contexto, gestor, ["joao"], [inscricao], chave="tardia-273-lote")
    concluir_como(contexto, "joao", inscricao, pontuacao="99.0000")
    consolidar(
        actor=gestor,
        processo_id=edital.processo_id,
        edital_id=edital.id,
        etapa_id=etapa["id"],
        inscricao_ids=[inscricao.id],
        idempotency_key="tardia-273-consolidar",
        correlation_id="teste-273",
    )


def _classificar_de_novo(client, edital):
    pagina = client.get(reverse("interface:ordenacao", args=[edital.id, MARCO])).content.decode()
    campos = {
        nome: re.search(rf'name="{nome}" value="([^"]*)"', pagina).group(1)
        for nome in ("chave_idempotencia", "confirmacao_do_calculo", "retrato")
    }
    resposta = client.post(
        reverse("interface:emitir-ordenacao", args=[edital.id, MARCO]),
        {**campos, "lista": "", "confirmar": "1", "motivo": "Resultado tardio."},
    )
    assert resposta.status_code == 302


def test_a_definicao_em_dia_diz_que_a_classificacao_ficou_para_tras(client, cenario, gestor):
    """Sem isto, sumiam "Refazer" e "Chamar mais pessoas" sem uma palavra de por quê."""
    edital, etapa, inscricoes = cenario(cut=regra(continuation="ALLOWED"))
    emitir(edital, gestor)
    _avaliar_quem_faltava(edital, gestor, etapa, inscricoes[3])
    identificar(client, "maria", ["gestor"])

    lido = _texto(_tela(client, edital, MARCO))

    assert "A classificação ficou para trás" in lido
    assert "A classificação desta lista precisa ser refeita antes." in lido
    assert "Ir para a classificação desta lista" in lido
    assert "Definido em" in lido and "Chamar mais pessoas da lista" not in lido


@pytest.mark.parametrize("papel", ["gestor", "auditor"])
def test_por_refazer_a_pagina_diz_como_fica_e_quem_troca(client, cenario, gestor, papel):
    edital, etapa, inscricoes = cenario()
    emitir(edital, gestor)
    _avaliar_quem_faltava(edital, gestor, etapa, inscricoes[3])
    identificar(client, "maria", ["gestor"])
    _classificar_de_novo(client, edital)
    identificar(client, "ana", [papel])

    lido = _texto(_tela(client, edital, MARCO))

    assert "Precisa ser definido de novo." in lido
    assert "vale a definição de antes: Avançam 2 pessoas" in lido
    assert "Como fica ao refazer" in lido
    assert re.search(r"Passa a avançar: Candidata 604 INS-\d+-0604", lido)
    assert re.search(r"Deixa de avançar: Candidata 602 INS-\d+-0602", lido)
    assert ("Peça a alguém" in lido) is (papel == "auditor"), "quem só consulta sabe a quem pedir"


def test_a_conta_que_mudou_diz_quem_entrou_e_quem_saiu(client, cenario, gestor):
    """SC-10701: o total é o mesmo, e a frase também; só os nomes dizem o que mudou."""
    edital, etapa, inscricoes = cenario()
    identificar(client, "maria", ["gestor"])
    pagina = _tela(client, edital, MARCO)
    _avaliar_quem_faltava(edital, gestor, etapa, inscricoes[3])
    _classificar_de_novo(client, edital)

    resposta = _confirmar(client, _url(edital, MARCO), pagina)

    assert resposta.status_code == 422 and not Corte.objects.exists()
    lido = _texto(resposta.content.decode())
    assert "Nada foi gravado: a conta mudou depois que você abriu a página" in lido
    assert "A lista foi classificada de novo." in lido
    assert "Passa a avançar: Candidata 604" in lido
    assert "Deixa de avançar: Candidata 602" in lido
    de_novo = _confirmar(client, _url(edital, MARCO), resposta.content.decode())
    assert de_novo.status_code == 302 and Corte.objects.count() == 1


@pytest.mark.parametrize(
    ("no_meio", "aviso"),
    [
        ("chamada", "Outra pessoa chamou mais gente desta lista."),
        ("definicao", "Outra pessoa refez a definição desta lista."),
    ],
)
def test_quem_refazia_le_o_que_nasceu_no_meio_e_ainda_pode_refazer(
    client, cenario, gestor, no_meio, aviso
):
    edital, _, _ = cenario(cut=regra(continuation="ALLOWED"))
    emitir(edital, gestor)
    identificar(client, "maria", ["gestor"])
    pagina = _tela(client, edital, MARCO)
    if no_meio == "chamada":
        _chamar(edital, gestor, 1, "no-meio")
    else:
        geracao = geracao_vigente(
            edital=edital, perfil_id=PROFILE_ID, marco_id=MARCO, lista_id=None
        )
        emitir(edital, gestor, chave="alheia-273", motivo="Outra.", geracao=geracao)
    antes = Corte.objects.count()

    resposta = _confirmar(client, _url(edital, MARCO), pagina, motivo="Cumpre a decisão.")

    assert resposta.status_code == 409 and Corte.objects.count() == antes
    corpo = resposta.content.decode()
    lido = _texto(corpo)
    assert "não precisa fazer nada" not in lido
    assert "Nada foi gravado: a definição mudou depois que você abriu a página" in lido
    assert aviso in lido
    assert "as mesmas pessoas" not in lido
    assert '<details class="sucessao" open>' in corpo and ">Cumpre a decisão.</textarea>" in corpo
    if no_meio == "chamada":
        assert "Deixa de avançar: Candidata 603" in lido, "refazer apaga a chamada"


def test_a_primeira_definicao_alheia_nao_se_diz_refeita(client, cenario, gestor):
    """Não havia definição quando a pessoa abriu; e, por refazer, a troca se diz uma vez só."""
    edital, etapa, inscricoes = cenario()
    identificar(client, "maria", ["gestor"])
    pagina = _tela(client, edital, MARCO)
    emitir(edital, gestor)
    _avaliar_quem_faltava(edital, gestor, etapa, inscricoes[3])
    _classificar_de_novo(client, edital)

    lido = _texto(_confirmar(client, _url(edital, MARCO), pagina).content.decode())

    assert "Nada foi gravado: outra pessoa definiu depois que você abriu a página" in lido
    assert "refez a definição" not in lido
    assert lido.count("Passa a avançar: Candidata 604") == 1


def test_o_registro_de_uma_chamada_nao_nega_quem_ja_avancava(client, cenario, gestor):
    edital, _, _ = cenario(
        cut=regra(continuation="ALLOWED"), pontuacoes=("90.0000", "80.0000", "70.0000", "60.0000")
    )
    emitir(edital, gestor)
    _chamar(edital, gestor, 1, "registro")
    chamada = Corte.objects.exclude(faixa_anterior=None).get()
    identificar(client, "maria", ["gestor"])

    endereco = reverse("interface:corte-historico", args=[edital.id, chamada.id])
    lido = _texto(client.get(endereco).content.decode())

    assert "Entrou nesta chamada?" in lido
    assert lido.count("Já tinha entrado") == 2
    assert "Vem depois do 3º lugar, o último que entrou." in lido
    assert "faixa" not in lido.lower()


def test_depois_de_chamar_mais_o_limite_e_as_contas_sao_os_de_agora(client, cenario, gestor):
    """O empate da primeira definição deixa de ser "no último lugar" quando o último lugar anda."""
    notas = ("95.0000", "90.0000", "90.0000", "80.0000", "75.0000", "70.0000", "65.0000")
    corte = regra(continuation="ALLOWED", tieOutcome="ADMITS_SURPLUS")
    edital, _, _ = cenario(cut=corte, pontuacoes=notas)
    emitir(edital, gestor)
    identificar(client, "maria", ["gestor"])
    assert "empatada no último lugar" in _texto(_tela(client, edital, MARCO))

    _chamar(edital, gestor, 1, "a")
    _chamar(edital, gestor, 2, "b")
    lido = _texto(_tela(client, edital, MARCO))

    assert "empatada no último lugar" not in lido
    assert (
        "Avançam 6 pessoas, até o 6º lugar: 3 na definição (2 pelo número fixo do Edital e 1 a "
        "mais pelo empate no 2º lugar) e 3 chamadas depois." in lido
    )


def test_a_conferencia_de_chamar_mais_tem_uma_celula_por_coluna(client, cenario, gestor):
    edital, _, _ = cenario(
        cut=regra(continuation="ALLOWED", targetCount=1),
        pontuacoes=("95.0000", "90.0000", "85.0000"),
    )
    emitir(edital, gestor)
    identificar(client, "maria", ["gestor"])
    campos = {**_formulario(_tela(client, edital, MARCO), "continuar"), "quantidade": "1"}
    url = reverse("interface:continuar-corte", args=[edital.id, MARCO])
    pagina = client.post(url, {**campos, "motivo": "Desistência."}).content.decode()

    tabela = pagina[pagina.index("<table") : pagina.index("</table>")]
    linhas = re.findall(r"<tr[^>]*>(.*?)</tr>", tabela, re.S)
    assert len(linhas) == 2
    assert linhas[0].count("<th") == linhas[1].count("<td") == 4


def test_quem_entrou_por_uma_chamada_nao_segue_por_outra_lista(client, montar):  # noqa: F811
    certame = montar([_de_nota("P", 1), _de_nota("G", 2)], alimenta="G", alvo=2)
    certame.ordenar(None, PPI)
    certame.cortar(None, PPI)
    identificar(client, "maria", ["gestor"])
    linha = re.compile(r"<tr[^>]*>(?:(?!</tr>).)*segue pela lista(?:(?!</tr>).)*</tr>", re.S)
    antes = len(linha.findall(_tela(client, certame.edital, MARCO_DAS_LISTAS)))
    assert antes, "o cenário precisa de alguém que siga pela reservada"

    _chamar(certame.edital, certame.gestor, 1, "ampla", marco=MARCO_DAS_LISTAS)

    for achada in linha.findall(_tela(client, certame.edital, MARCO_DAS_LISTAS)):
        assert "Sim" not in achada, achada


def test_com_zero_vagas_ninguem_segue_e_a_pagina_diz_isso(client, montar):  # noqa: F811
    def do_quadro(perfil):
        perfil["classificationMilestones"][0]["cutRule"].update(
            targetKind="FROM_VACANCY_TABLE", targetCount=None, surplusCount=0
        )

    certame = montar(
        [_de_nota("P", 1), _de_nota("G", 2)], alimenta="G", muda=do_quadro, vagas_da_ppi=0
    )
    certame.ordenar(None, PPI)
    identificar(client, "maria", ["gestor"])

    endereco = (
        f"{reverse('interface:corte', args=[certame.edital.id, MARCO_DAS_LISTAS])}?lista={PPI}"
    )
    lido = _texto(client.get(endereco).content.decode())

    assert "Ninguém avança: o Edital não prevê vaga nem suplente nesta lista." in lido
    assert "Ninguém segue para a Etapa G por esta lista." in lido
    assert "Essas pessoas" not in lido


def test_o_lote_repete_a_recomendacao_de_esperar(client, cenario, monkeypatch):
    """FR-17727: os avisos da página de uma lista valem também antes do botão de todas."""
    from processo_seletivo.interface import views

    monkeypatch.setattr(
        views, "_espera_do_corte", lambda *a: {"razao": "Aguarde o fim do prazo de recurso"}
    )
    monkeypatch.setattr(views, "_reingressos_no_corte", lambda *a: 1)
    edital, _, _ = cenario()
    identificar(client, "maria", ["gestor"])

    url = reverse("interface:gesto-do-marco", args=[edital.id, MARCO, "cortar"])
    lido = _texto(client.post(url, {}).content.decode())

    assert "Recomendação: aguarde. Aguarde o fim do prazo de recurso." in lido
    # O botão principal é o de voltar, e definir continua possível (290, FR-19608).
    assert "Voltar sem definir Definir mesmo assim em 1 lista" in lido
    assert "1 inscrição reabilitada por recurso está sem resultado" in lido
    assert lido.index("Recomendação: aguarde") < lido.index("Serão definidas (1)")


def test_a_espera_do_lote_e_de_cada_lista(client, montar, monkeypatch):  # noqa: F811
    from processo_seletivo.interface import views

    certame = montar([_de_nota("P", 1), _de_nota("G", 2)], alimenta="G", alvo=2)
    certame.ordenar(None, PPI)
    identificar(client, "maria", ["gestor"])
    monkeypatch.setattr(
        views,
        "_espera_do_corte",
        lambda edital, marco, lista: {"razao": "Há recurso a decidir"} if lista else None,
    )

    url = reverse("interface:gesto-do-marco", args=[certame.edital.id, MARCO_DAS_LISTAS, "cortar"])
    lido = _texto(client.post(url, {}).content.decode())

    assert "Serão definidas (2)" in lido
    assert re.search(r"Recomendação: aguarde em Pretos, pardos e indígenas[^.]*\. Há recurso", lido)


def test_sem_etapa_seguinte_a_recusa_nao_promete_avanco(client, cenario):
    edital, _, _ = cenario(cut=regra(governedStage="NONE"), emitir_a_ordem=False)
    identificar(client, "maria", ["gestor"])

    lido = _texto(_tela(client, edital, MARCO))

    assert "Esta lista ainda não foi classificada." in lido and "vança" not in lido


def test_definida_a_pagina_continua_dizendo_como_se_chegou_ao_numero(client, cenario, gestor):
    """FR-17734: do que o registro guardou; sem os dados nele, só o número."""
    corte = regra(tieOutcome="ADMITS_SURPLUS")
    edital, _, _ = cenario(cut=corte, pontuacoes=("95.0000", "90.0000", "90.0000", "80.0000"))
    emitir(edital, gestor)
    identificar(client, "maria", ["gestor"])

    assert (
        "Avançam 3 pessoas, até o 2º lugar: 2 pelo número fixo do Edital e 1 a mais pelo empate "
        "no 2º lugar." in _texto(_tela(client, edital, MARCO))
    )

    from processo_seletivo.interface import quem_avanca

    definida = Corte.objects.get()
    definida.universo = {
        chave: valor for chave, valor in definida.universo.items() if chave != "target"
    }
    assert quem_avanca.frase_de_hoje([definida]) == "Avançam 3 pessoas, até o 2º lugar."


def test_a_lista_que_acaba_antes_diz_que_acabou_quando_se_definiu(client, cenario, gestor):
    """Com a lista classificada de novo, "todas as pessoas" sem data seria falso."""
    edital, etapa, inscricoes = cenario(cut=regra(targetCount=8, surplusCount=2))
    emitir(edital, gestor)
    identificar(client, "maria", ["gestor"])
    frase = (
        "Avançam 3 pessoas, até o 3º lugar: todas as pessoas com posição quando se definiu. O "
        "Edital permitia até 10: 8 pelo número fixo do Edital e 2 suplentes."
    )
    assert frase in _texto(_tela(client, edital, MARCO))

    _avaliar_quem_faltava(edital, gestor, etapa, inscricoes[3])
    _classificar_de_novo(client, edital)

    lido = _texto(_tela(client, edital, MARCO))
    assert frase in lido and "Avançam todas as 4 pessoas com posição." in lido


def test_o_motivo_de_quem_nao_tem_nota_se_le_sem_jargao_nos_registros(client, cenario, gestor):
    """FR-17733: o registro da definição, o da classificação refeita e o percurso da pessoa."""
    edital, etapa, inscricoes = cenario()
    emitir(edital, gestor)
    identificar(client, "maria", ["gestor"])
    registro = reverse("interface:corte-historico", args=[edital.id, Corte.objects.get().id])
    percurso = reverse("interface:percurso", args=[edital.id, inscricoes[3].id])
    lidos = [_texto(client.get(url).content.decode()) for url in (registro, percurso)]
    _avaliar_quem_faltava(edital, gestor, etapa, inscricoes[3])
    _classificar_de_novo(client, edital)
    ato = AtoDeOrdenacao.objects.get(edital=edital, sucessores=None)
    endereco = reverse("interface:ato-de-ordenacao", args=[edital.id, MARCO, ato.id])
    lidos.append(_texto(client.get(endereco).content.decode()))

    for lido in lidos:
        assert "Sem nota em:" in lido and "Etapas enumeradas" not in lido
