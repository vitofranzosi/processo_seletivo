"""Uma pessoa, do começo ao fim (230): onde ela está, e por quê.

O critério de pronto do roadmap são três perguntas: por que uma pessoa eliminada, uma fora da faixa
e uma cotista que entra pela ampla estão onde estão. Os cenários percorrem os comandos.
"""

import re

import pytest
from django.db import connection, transaction
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.classificacao.application.corte import calcular_corte
from processo_seletivo.classificacao.application.emissao_do_corte import (
    assinatura_da_proposta as assinatura_do_corte,
)
from processo_seletivo.classificacao.application.emissao_do_corte import emitir_corte
from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.convocacao.models import Convocacao
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.publicacoes.models_retificacao import VersaoConsolidada
from processo_seletivo.resultados.models import ResultadoEtapa
from tests.fixtures.convocacao import (
    apurar,
    convocar,
    habilitar_na_etapa_governada,
    montar_cenario_da_convocacao,
)
from tests.fixtures.corte import ENTREVISTA, MARCO
from tests.fixtures.divulgacao import emitir
from tests.fixtures.documentos_da_convocacao import desfechar
from tests.fixtures.edital import PROFILE_ID
from tests.fixtures.recortes import (
    MODALIDADE_PCD,
    MODALIDADE_PPI,
    emitir_recorte,
    montar_cenario_7_1_2,
)
from tests.fixtures.recursos import deferir_corrigindo
from tests.interface.conftest import identificar
from tests.interface.test_porque_da_ordem import intermediaria, texto, trio  # noqa: F401

pytestmark = [
    pytest.mark.django_db(transaction=True),
    pytest.mark.integration,
    pytest.mark.usefixtures("seletor_ligado"),
]


@pytest.fixture
def presidencia(client):
    identificar(client, "maria", ["gestor"])
    return client


def abrir(client, edital, inscricao):
    return client.get(reverse("interface:percurso", args=[edital.id, inscricao.id]))


def resumo(client, edital, inscricao):
    return abrir(client, edital, inscricao).context["percurso"]["resumo"]


def passo(client, edital, inscricao, nome):
    """O texto de um passo do percurso, como a página o mostra."""
    corpo = abrir(client, edital, inscricao).content.decode()
    itens = re.findall(r'<li class="passo.*?</li>', corpo, re.S)
    return next(texto(item) for item in itens if nome in texto(item)[: len(nome) + 2])


@pytest.fixture
def com_cotas(gestor, api_client, manager_headers, process_payload):
    """Duas vagas na ampla, uma em PcD e uma em PPI; três listas classificadas, cortadas e apuradas.

    A 602 (PcD) é a segunda da ampla; a 603 (PPI) fica em terceiro; a 604, da ampla, em quarto.
    """
    edital, _, inscricoes = montar_cenario_7_1_2(
        gestor, api_client, manager_headers, process_payload, geral=2, pcd=1, ppi=1
    )
    listas = (None, MODALIDADE_PCD, MODALIDADE_PPI)
    for lista in listas:
        if lista:
            emitir_recorte(edital, gestor, lista_id=lista, chave=f"ordem-230-{lista}")
        recorte = {"perfil_id": PROFILE_ID, "marco_id": MARCO, "lista_id": lista}
        emitir_corte(
            actor=gestor,
            processo_id=edital.processo_id,
            edital_id=edital.id,
            idempotency_key=f"corte-230-{lista}",
            correlation_id="teste",
            confirmacao_do_calculo=assinatura_do_corte(calcular_corte(edital=edital, **recorte)),
            **recorte,
        )
    habilitar_na_etapa_governada(edital, inscricoes[:3])
    return (
        edital,
        inscricoes,
        lambda: [
            apurar(edital, gestor, chave=f"apurar-230-{lista}", lista_id=lista) for lista in listas
        ],
    )


# --- os três casos do roadmap (SC-6800) -----------------------------------------------------------


def test_a_pessoa_eliminada(presidencia, intermediaria, gestor):  # noqa: F811
    edital, eliminada = intermediaria["edital"], intermediaria["inscricoes"][2]
    emitir(intermediaria, gestor, chave="emitir-230")

    assert resumo(presidencia, edital, eliminada) == "Eliminação na Etapa Análise documental."
    analise = passo(presidencia, edital, eliminada, "Análise documental")
    assert "Eliminação Nota 50, mínima 60." in analise and "Motivo:" in analise
    assert "Não chegou" in passo(presidencia, edital, eliminada, "Prova didática")
    # A lista já classificada diz por que ela não está; a que falta, que não terá posição.
    assert "Eliminação na Etapa Análise documental." in passo(
        presidencia, edital, eliminada, "Classificação final"
    )
    assert "Não terá posição nesta lista." in passo(
        presidencia, edital, eliminada, "Classificação da análise documental"
    )


def test_a_pessoa_fora_da_faixa(presidencia, com_cotas):
    edital, inscricoes, apurar_tudo = com_cotas
    apurar_tudo()

    assert resumo(presidencia, edital, inscricoes[3]) == (
        "Fora da faixa que leva à Etapa Entrevista."
    )
    ordem = passo(presidencia, edital, inscricoes[3], "Classificação por títulos")
    assert "4º, com 80. Fora da faixa, que vai até o 2º lugar." in ordem


def test_a_cotista_que_entra_pela_ampla(presidencia, com_cotas):
    """FR-13204: nas duas faixas, ela ocupa pela ampla e não conta na reserva."""
    edital, inscricoes, apurar_tudo = com_cotas

    antes = resumo(presidencia, edital, inscricoes[1])
    assert antes == (
        "Na faixa em Classificação por títulos, pelas listas Ampla concorrência e Pessoas com "
        "deficiência (PCD). As vagas ainda não foram apuradas."
    )
    apurar_tudo()

    assert resumo(presidencia, edital, inscricoes[1]) == (
        "Ocupa vaga pela lista Ampla concorrência."
    )
    ordem = passo(presidencia, edital, inscricoes[1], "Classificação por títulos")
    assert "Está na faixa das duas listas, e ocupa no máximo uma vaga." in ordem
    assert "Já ocupa vaga pela ampla, e por isso não conta nas vagas desta lista." in ordem


def test_a_cotista_que_so_segue_pela_reserva(presidencia, com_cotas):
    edital, inscricoes, apurar_tudo = com_cotas
    apurar_tudo()

    ordem = passo(presidencia, edital, inscricoes[2], "Classificação por títulos")
    assert "Fora da faixa da ampla, segue pela lista Pretos, pardos e indígenas (PPI)." in ordem
    assert resumo(presidencia, edital, inscricoes[2]) == (
        "Ocupa vaga pela lista Pretos, pardos e indígenas (PPI)."
    )


# --- as outras situações --------------------------------------------------------------------------


def test_quem_espera_le_o_que_falta(presidencia, intermediaria):  # noqa: F811
    edital = intermediaria["edital"]

    assert resumo(presidencia, edital, intermediaria["inscricoes"][0]) == (
        "A classificação “Classificação final” ainda não saiu."
    )


def test_a_explicacao_e_a_da_classificacao_sem_a_tabela_dos_outros(presidencia, trio, gestor):  # noqa: F811
    """FR-13205: o motivo é o da lista, e a data de nascimento de ninguém aparece."""
    emitir(trio, gestor, chave="emitir-230")

    resposta = abrir(presidencia, trio["edital"], trio["inscricoes"][3])

    lido = texto(resposta)
    assert "Mesma nota de Candidata 2283, que tem data de nascimento mais antiga" in lido
    assert "1984" not in lido and "1979" not in lido
    assert "critério a critério" not in lido


def test_a_classificacao_desatualizada_e_dita(presidencia, trio, gestor):  # noqa: F811
    emitir(trio, gestor, chave="emitir-230")
    versao = VersaoConsolidada.objects.filter(edital=trio["edital"]).latest("materialized_at")
    superado = ResultadoEtapa.vigentes.get(inscricao=trio["inscricoes"][4])
    deferir_corrigindo(superado, versao=versao, pontuacao="95.0000", consequencia="HABILITADA")

    lido = texto(abrir(presidencia, trio["edital"], trio["inscricoes"][4]))

    assert "Resultado fixado em recurso. A nota era 70." in lido
    assert "Esta classificação está desatualizada" in lido


def test_a_convocacao_fecha_o_percurso(
    presidencia, gestor, api_client, manager_headers, process_payload
):
    edital, _, inscricoes = montar_cenario_da_convocacao(
        gestor, api_client, manager_headers, process_payload
    )
    convocar(edital, gestor, inscricoes[0])

    assert resumo(presidencia, edital, inscricoes[0]) == (
        "Convocação em aberto pela lista Ampla concorrência."
    )
    hoje = f"{timezone.localtime():%d/%m/%Y}"
    assert "Em aberto Pela lista Ampla concorrência. Para vaga inicial." in passo(
        presidencia, edital, inscricoes[0], f"Convocação de {hoje}"
    )


def test_a_inscricao_cancelada(presidencia, trio):  # noqa: F811
    with transaction.atomic(), connection.cursor() as cursor:
        cursor.execute("SET LOCAL session_replication_role = replica")
        cursor.execute(
            f"UPDATE {Inscricao._meta.db_table} SET status = 'CANCELADA' WHERE id = %s",
            [trio["inscricoes"][0].id],
        )

    assert resumo(presidencia, trio["edital"], trio["inscricoes"][0]) == (
        "Inscrição cancelada por quem se inscreveu."
    )


# --- como se chega (FR-13206, FR-13207) -----------------------------------------------------------


def test_o_nome_na_lista_e_no_ato_leva_ao_percurso(presidencia, intermediaria, gestor):  # noqa: F811
    edital = intermediaria["edital"]
    ato = emitir(intermediaria, gestor, chave="emitir-230")
    enderecos = [
        reverse("interface:percurso", args=[edital.id, item.id])
        for item in intermediaria["inscricoes"]
    ]

    lista = presidencia.get(
        reverse("interface:ordenacao", args=[edital.id, intermediaria["marco"]])
    ).content.decode()
    do_ato = presidencia.get(
        reverse("interface:ato-de-ordenacao", args=[edital.id, ato.marco_id, ato.id])
    ).content.decode()

    # As duas com posição, e a que não chegou à classificação.
    for pagina in (lista, do_ato):
        assert all(f'href="{endereco}"' in pagina for endereco in enderecos)


def test_o_corte_diz_por_qual_lista_segue_quem_ficou_fora(presidencia, com_cotas):
    """O achado A4: "Fora da faixa" se lia como o fim para quem seguia pela outra lista."""
    edital, _, _ = com_cotas
    corpo = presidencia.get(reverse("interface:corte", args=[edital.id, MARCO])).content.decode()
    linhas = {
        re.search(r"Candidata \d+", linha).group(0): texto(linha)
        for linha in re.findall(r"<tr>.*?</tr>", corpo, re.S)
        if "Candidata" in linha
    }

    assert (
        "Fora da faixa; segue pela lista Pretos, pardos e indígenas (PPI)"
        in (linhas["Candidata 603"])
    )
    assert "segue pela lista" not in linhas["Candidata 604"]


# --- quem abre (FR-13201, FR-13202) ---------------------------------------------------------------


def test_a_porta_e_a_da_classificacao(client, trio):  # noqa: F811
    inscricao = trio["inscricoes"][0]
    identificar(client, "iris", ["auditor"])
    assert abrir(client, trio["edital"], inscricao).status_code == 200

    identificar(client, "bruno", ["avaliador"])
    assert abrir(client, trio["edital"], inscricao).status_code in (403, 404)


def test_o_rascunho_e_a_inscricao_de_outro_edital_nao_existem(presidencia, trio):  # noqa: F811
    inscricao = trio["inscricoes"][0]
    with transaction.atomic(), connection.cursor() as cursor:
        cursor.execute("SET LOCAL session_replication_role = replica")
        cursor.execute(
            f"UPDATE {Inscricao._meta.db_table} SET status = 'RASCUNHO' WHERE id = %s",
            [inscricao.id],
        )

    assert abrir(presidencia, trio["edital"], inscricao).status_code == 404


def test_a_pagina_nao_mostra_cpf_nem_grava(presidencia, trio, gestor):  # noqa: F811
    inscricao = trio["inscricoes"][1]
    emitir(trio, gestor, chave="emitir-230")

    with CaptureQueriesContext(connection) as consultas:
        resposta = abrir(presidencia, trio["edital"], inscricao)

    corpo = resposta.content.decode()
    assert inscricao.cpf_normalizado not in corpo and (inscricao.cpf or "-") not in corpo
    assert not [
        q["sql"] for q in consultas if re.match(r"(INSERT|UPDATE|DELETE)", q["sql"].strip())
    ]


# --- a revisão de 27/12: o que veio depois --------------------------------------------------------


def _resultado(inscricao, etapa, consequencia, motivo="Decisão da banca."):
    """Um resultado consolidado agora, depois do que o cenário já praticou."""
    versao = VersaoConsolidada.objects.filter(edital=inscricao.edital).latest("materialized_at")
    return ResultadoEtapa.objects.create(
        inscricao=inscricao,
        edital=inscricao.edital,
        versao=versao,
        etapa_id=etapa,
        origem=ResultadoEtapa.Origem.OCORRENCIA,
        consequencia=consequencia,
        motivo=motivo,
        consolidado_em=timezone.now(),
        consolidado_por="teste",
    )


def _primeira_etapa(edital):
    return edital.versoes_consolidadas.latest("materialized_at").content["stages"][0]["id"]


def test_a_eliminacao_depois_do_aceite_e_o_que_vale(
    presidencia, gestor, api_client, manager_headers, process_payload
):
    """164, FR-7014, emendada: o resultado posterior tira a vaga de quem já tinha aceitado."""
    edital, _, inscricoes = montar_cenario_da_convocacao(
        gestor, api_client, manager_headers, process_payload
    )
    chamada = Convocacao.objects.get(id=convocar(edital, gestor, inscricoes[0])["id"])
    desfechar(edital, gestor, chamada, nomes.ACEITE, "aceite-230")
    assert "aceite em" in resumo(presidencia, edital, inscricoes[0])

    _resultado(inscricoes[0], _primeira_etapa(edital), ResultadoEtapa.Consequencia.ELIMINADA)

    assert resumo(presidencia, edital, inscricoes[0]).startswith("Eliminação na Etapa")


def test_a_reclassificacao_nao_encerra_o_percurso(
    presidencia, gestor, api_client, manager_headers, process_payload
):
    """Quem foi para o fim da fila continua nela, e a página diz as duas coisas."""
    edital, _, inscricoes = montar_cenario_da_convocacao(
        gestor, api_client, manager_headers, process_payload
    )
    chamada = Convocacao.objects.get(id=convocar(edital, gestor, inscricoes[0])["id"])
    desfechar(edital, gestor, chamada, nomes.RECLASSIFICACAO, "reclassifica-230")

    lido = abrir(presidencia, edital, inscricoes[0]).context["percurso"]

    assert "reclassificação em" in lido["resumo"]
    assert "Espera na fila, pela lista Ampla concorrência." in lido["resumo"]
    assert lido["passos"][-1]["situacao"] == "informa"


def test_quem_saiu_da_reserva_nao_segue_mais_por_ela(presidencia, com_cotas):
    """164, FR-7013: a 605 estava só na faixa de PPI, e a banca a tirou da reserva."""
    edital, inscricoes, _ = com_cotas
    assert "segue pela lista Pretos" in passo(
        presidencia, edital, inscricoes[4], "Classificação por títulos"
    )

    _resultado(
        inscricoes[4], _primeira_etapa(edital), ResultadoEtapa.Consequencia.RETIRADA_DA_RESERVA
    )

    ordem = passo(presidencia, edital, inscricoes[4], "Classificação por títulos")
    assert "Não segue" in ordem and "segue pela lista" not in ordem
    assert "Deixou de concorrer por esta lista na Etapa" in ordem
    # A 602 estava nas duas: continua pela ampla.
    _resultado(
        inscricoes[1], _primeira_etapa(edital), ResultadoEtapa.Consequencia.RETIRADA_DA_RESERVA
    )
    assert "Segue pela ampla concorrência." in passo(
        presidencia, edital, inscricoes[1], "Classificação por títulos"
    )


def test_o_corte_nao_diz_que_segue_quem_foi_eliminado(presidencia, com_cotas):
    edital, inscricoes, _ = com_cotas
    _resultado(inscricoes[4], ENTREVISTA, ResultadoEtapa.Consequencia.ELIMINADA)

    corpo = presidencia.get(reverse("interface:corte", args=[edital.id, MARCO])).content.decode()

    linha = next(t for t in re.findall(r"<tr>.*?</tr>", corpo, re.S) if "Candidata 605" in t)
    assert "segue pela lista" not in texto(linha)


def test_a_faixa_em_vigor_vale_ate_ser_refeita(presidencia, com_cotas, gestor):
    """A lista foi classificada de novo, e a faixa que está em vigor leu a ordem anterior."""
    edital, inscricoes, _ = com_cotas
    versao = VersaoConsolidada.objects.filter(edital=edital).latest("materialized_at")
    superado = ResultadoEtapa.vigentes.get(inscricao=inscricoes[3], pontuacao="80.0000")
    deferir_corrigindo(superado, versao=versao, pontuacao="82.0000", consequencia="HABILITADA")
    emitir_recorte(edital, gestor, chave="ordem-230-de-novo", motivo="Recurso deferido.")

    ordem = passo(presidencia, edital, inscricoes[0], "Classificação por títulos")

    assert "Dentro da faixa, que vai até o 2º lugar." in ordem
    assert "Esta faixa vale até ser refeita: ela leu a classificação anterior." in ordem
    assert "ainda não foi definido" not in ordem
