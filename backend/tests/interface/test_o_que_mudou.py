"""O cálculo mudou no meio da conferência: quem, com que efeito e por quê (229).

O trio da `228`, com faixa de três pessoas: a 2287 é avaliada enquanto a presidência confere, entra
em segundo, e a 2283 sai da faixa.
"""

import re

import pytest
from django.db import connection, transaction
from django.urls import reverse

from processo_seletivo.classificacao.models import AtoDeOrdenacao
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.publicacoes.models_retificacao import VersaoConsolidada
from processo_seletivo.resultados.models import ResultadoEtapa
from processo_seletivo.shared.api.problems import DomainError
from tests.fixtures.corte import MARCO, montar_cenario_do_corte
from tests.fixtures.corte import emitir as emitir_o_corte
from tests.fixtures.divulgacao import avaliar, emitir, montar_marco
from tests.fixtures.publicacao import retify
from tests.fixtures.recursos import deferir_corrigindo
from tests.integration.classificacao.test_previa_equivale_ao_oficial import (
    EXPERIENCIA,
    FATOS,
    persistir_cenario,
)
from tests.interface.conftest import identificar
from tests.interface.test_porque_da_ordem import (  # noqa: F401
    CRITERIOS,
    TRIO,
    _campo,
    abrir,
    intermediaria,
    texto,
)

pytestmark = [
    pytest.mark.django_db(transaction=True),
    pytest.mark.integration,
    pytest.mark.usefixtures("seletor_ligado"),
]


@pytest.fixture
def presidencia(client):
    identificar(client, "maria", ["gestor"])
    return client


@pytest.fixture
def trio(gestor, api_client, manager_headers, process_payload):
    cenario = montar_marco(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        seed=228,
        codigo="0229",
        criterios=CRITERIOS,
        fatos=FATOS,
        regra_de_corte={
            "targetKind": "FIXED",
            "targetCount": 3,
            "surplusCount": 0,
            "tieOutcome": "STRICT",
            "governedStage": "NONE",
            "continuation": "NONE",
        },
    )
    cenario["inscricoes"] = persistir_cenario(cenario, gestor, TRIO, primeiro=2281)
    return cenario


def avaliar_a_que_falta(cenario, gestor):
    avaliar(
        cenario,
        gestor,
        [(cenario["inscricoes"][6], "85.0000")],
        etapa=cenario["etapa"],
        sufixo="229-tarde",
    )


def _campos(corpo):
    return {
        "lista": "",
        **{
            nome: _campo(corpo, nome)
            for nome in ("chave_idempotencia", "confirmacao_do_calculo", "retrato")
        },
    }


def _emitir_url(cenario):
    return reverse("interface:emitir-ordenacao", args=[cenario["edital"].id, cenario["marco"]])


def test_a_conferencia_diz_quem_mudou_o_efeito_e_a_causa(presidencia, trio, gestor):
    campos = _campos(abrir(presidencia, trio["edital"], trio["marco"]).content.decode())
    avaliar_a_que_falta(trio, gestor)

    lido = texto(presidencia.post(_emitir_url(trio), campos))

    assert "O cálculo mudou desde que você abriu a ordem" in lido
    bloco = lido.split("O cálculo mudou")[1].split("O que está declarado abaixo")[0]
    assert re.search(
        r"Candidata 2287 \S+ Sem posição 2º, com 85; entra na faixa Resultado da Etapa", bloco
    )
    assert re.search(
        r"Candidata 2283 \S+ 3º, com 80 4º, com 80; sai da faixa Candidata 2287 passou à frente",
        bloco,
    )
    assert "Outras 4 pessoas mudaram só de posição, e nenhuma trocou de lado na faixa." in bloco
    assert not AtoDeOrdenacao.objects.exists()


def test_a_recusa_volta_a_conferencia_com_o_que_mudou(presidencia, trio, gestor):
    """FR-13104: nada é gravado, e a mesma tela já permite confirmar o cálculo de agora."""
    url = _emitir_url(trio)
    pagina = abrir(presidencia, trio["edital"], trio["marco"]).content.decode()
    conferencia = presidencia.post(url, _campos(pagina)).content.decode()
    avaliar_a_que_falta(trio, gestor)

    recusa = presidencia.post(url, {**_campos(conferencia), "confirmar": "1"})

    assert recusa.status_code == 200 and not AtoDeOrdenacao.objects.exists()
    lido = texto(recusa)
    assert "Nada foi gravado: o cálculo mudou depois da sua conferência" in lido
    assert 'role="alert" tabindex="-1" autofocus' in recusa.content.decode(), "o foco vai à recusa"
    assert "entra na faixa" in lido and "sai da faixa" in lido

    presidencia.post(url, {**_campos(recusa.content.decode()), "confirmar": "1"})
    assert AtoDeOrdenacao.objects.get().posicoes.get(posicao=2).inscricao == trio["inscricoes"][6]


def test_quem_nao_leu_mudanca_nenhuma_nao_ve_o_bloco(presidencia, trio):
    pagina = abrir(presidencia, trio["edital"], trio["marco"]).content.decode()

    assert "O cálculo mudou" not in texto(presidencia.post(_emitir_url(trio), _campos(pagina)))


@pytest.mark.parametrize("estrago", ["ausente", "adulterado"])
def test_sem_retrato_legivel_a_tela_diz_so_que_mudou(presidencia, trio, gestor, estrago):
    """FR-13102: o retrato só mostra. Mexido, não vira diferença falsa e não libera gravação."""
    campos = _campos(abrir(presidencia, trio["edital"], trio["marco"]).content.decode())
    campos["retrato"] = "" if estrago == "ausente" else campos["retrato"][:-3] + "abc"
    avaliar_a_que_falta(trio, gestor)

    resposta = presidencia.post(_emitir_url(trio), campos)

    assert "O cálculo mudou desde que você abriu a ordem" in texto(resposta)
    assert resposta.context["mudanca"] is None
    presidencia.post(_emitir_url(trio), {**campos, "confirmar": "1"})
    assert not AtoDeOrdenacao.objects.exists()


def test_o_recurso_e_a_inscricao_cancelada_sao_ditos_como_causa(presidencia, trio, gestor):
    campos = _campos(abrir(presidencia, trio["edital"], trio["marco"]).content.decode())
    versao = VersaoConsolidada.objects.filter(edital=trio["edital"]).latest("materialized_at")
    superado = ResultadoEtapa.vigentes.get(inscricao=trio["inscricoes"][4])
    deferir_corrigindo(superado, versao=versao, pontuacao="95.0000", consequencia="HABILITADA")
    with transaction.atomic(), connection.cursor() as cursor:
        # O cancelamento tem comando e testes próprios (190); aqui importa só o que ele deixa.
        cursor.execute("SET LOCAL session_replication_role = replica")
        cursor.execute(
            f"UPDATE {Inscricao._meta.db_table} SET status = 'CANCELADA' WHERE id = %s",
            [trio["inscricoes"][0].id],
        )

    lido = texto(presidencia.post(_emitir_url(trio), campos))

    assert re.search(
        r"Candidata 2285 \S+ 5º, com 70 1º, com 95; entra na faixa Recurso decidido na Etapa", lido
    )
    assert re.search(
        r"Candidata 2281 \S+ 1º, com 90 Não está mais; sai da faixa Inscrição cancelada", lido
    )


def test_o_gesto_de_todas_as_listas_diz_o_que_mudou_na_recusada(presidencia, trio, gestor):
    url = reverse("interface:gesto-do-marco", args=[trio["edital"].id, trio["marco"], "ordenar"])
    conferencia = presidencia.post(url, {}).content.decode()
    ocultos = r'name="((?:recorte|assinatura_|retrato_|chave)[^"]*)" value="([^"]*)"'
    campos = dict(re.findall(ocultos, conferencia))
    avaliar_a_que_falta(trio, gestor)

    lido = texto(presidencia.post(url, {**campos, "confirmar": "1"}, follow=True))

    assert "1 recusado" in lido
    assert "Candidata 2287 entra na faixa; Candidata 2283 sai da faixa." in lido
    assert not AtoDeOrdenacao.objects.exists()


def test_a_ordem_desatualizada_diz_quem_troca_de_lado_na_faixa_definida(
    presidencia, gestor, api_client, manager_headers, process_payload
):
    """FR-13106: o alvo é dois; a terceira recorre e passa a segunda."""
    edital, _, inscricoes = montar_cenario_do_corte(
        gestor, api_client, manager_headers, process_payload
    )
    emitir_o_corte(edital, gestor)
    versao = VersaoConsolidada.objects.filter(edital=edital).latest("materialized_at")
    superado = ResultadoEtapa.vigentes.get(inscricao=inscricoes[2])
    deferir_corrigindo(superado, versao=versao, pontuacao="85.0000", consequencia="HABILITADA")

    lido = texto(abrir(presidencia, edital, MARCO))

    assert "O ato vigente está obsoleto" in lido
    assert re.search(r"3º, com 70 2º, com 85; entra na faixa Recurso decidido na Etapa", lido)
    assert re.search(r"2º, com 80 3º, com 80; sai da faixa .+? passou à frente", lido)
    assert "Ver posição a posição" in lido


def test_a_ordem_em_dia_nao_tem_o_bloco(presidencia, trio, gestor):
    emitir(trio, gestor, chave="emitir-229")

    resposta = abrir(presidencia, trio["edital"], trio["marco"])

    assert resposta.context["mudanca_no_ato"] is None


def test_a_auditoria_nao_leva_retrato(client, trio):
    """Quem não classifica não confere nada depois: o retrato seria peso sem uso."""
    identificar(client, "iris", ["auditor"])

    assert abrir(client, trio["edital"], trio["marco"]).context["retrato"] == ""


# --- a revisão de 27/12: a causa certa, e o desfecho que não se perde ----------------------------


def test_o_recurso_e_a_causa_mesmo_com_o_edital_retificado(presidencia, trio, gestor, api_client):
    """A Retificação do rótulo de um fato não muda a nota de ninguém; o recurso, sim."""
    emitir(trio, gestor, chave="emitir-229")
    retify(
        api_client,
        trio["edital"],
        [
            {
                "targetPath": (
                    f"/profiles/id={trio['perfil']}/declaredFacts/id={EXPERIENCIA}/label"
                ),
                "operation": "REPLACE",
                "newValue": "Tempo de casa",
            }
        ],
        suffix="fato-229",
    )
    versao = VersaoConsolidada.objects.filter(edital=trio["edital"]).latest("materialized_at")
    superado = ResultadoEtapa.vigentes.get(inscricao=trio["inscricoes"][4])
    deferir_corrigindo(superado, versao=versao, pontuacao="95.0000", consequencia="HABILITADA")

    [pessoa] = [
        item
        for item in abrir(presidencia, trio["edital"], trio["marco"]).context["mudanca_no_ato"][
            "pessoas"
        ]
        if item["id"] == str(trio["inscricoes"][4].id)
    ]

    assert pessoa["causa"].startswith("Recurso decidido na Etapa")


def test_quem_volta_por_recurso_numa_etapa_anterior_tem_a_causa_dita(
    presidencia,
    intermediaria,  # noqa: F811
):
    """A classificação final lê a segunda Etapa, e o recurso foi na primeira."""
    edital = intermediaria["edital"]
    campos = _campos(abrir(presidencia, edital, intermediaria["marco"]).content.decode())
    versao = VersaoConsolidada.objects.filter(edital=edital).latest("materialized_at")
    superado = ResultadoEtapa.vigentes.get(inscricao=intermediaria["inscricoes"][2])
    deferir_corrigindo(superado, versao=versao, pontuacao="66.0000", consequencia="HABILITADA")

    lido = texto(presidencia.post(_emitir_url(intermediaria), campos))

    assert re.search(
        r"Candidata 2313 \S+ Não estava Sem posição Recurso decidido na Etapa Análise", lido
    )


def test_a_falha_ao_explicar_nao_perde_o_desfecho_do_gesto(presidencia, trio, gestor, monkeypatch):
    from processo_seletivo.interface import views

    url = reverse("interface:gesto-do-marco", args=[trio["edital"].id, trio["marco"], "ordenar"])
    conferencia = presidencia.post(url, {}).content.decode()
    ocultos = r'name="((?:recorte|assinatura_|retrato_|chave)[^"]*)" value="([^"]*)"'
    campos = dict(re.findall(ocultos, conferencia))
    avaliar_a_que_falta(trio, gestor)

    def recusa(**_):
        raise DomainError("cpf_pendente", "Há CPF coincidente a decidir.", 409)

    monkeypatch.setattr(views, "calcular_ordem", recusa)
    resposta = presidencia.post(url, {**campos, "confirmar": "1"}, follow=True)

    assert resposta.status_code == 200
    assert "1 recusado" in texto(resposta)
    assert "A ordem mudou desde a sua leitura" in texto(resposta)
