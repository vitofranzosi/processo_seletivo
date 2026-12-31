"""O Processo não encerra devendo cumprimento a quem recorreu (256).

O cenário é o que produzia o defeito, sempre pelos comandos: o Edital encerra com o resultado por
divulgar, ele é divulgado depois, a pessoa eliminada recorre, e a decisão chega com o Edital
encerrado. Com o Processo ativo, toda decisão se cumpre; encerrado, nenhuma — e por isso o
encerramento espera.
"""

from decimal import Decimal

import pytest

from processo_seletivo.portal.identidade import IdentidadeDoCandidato
from processo_seletivo.processos.application.finalizacao import (
    cancel_edital,
    close_edital,
    close_process,
)
from processo_seletivo.processos.models import ProcessoSeletivo
from processo_seletivo.recursos.application.admitir import admitir
from processo_seletivo.recursos.application.interpor import interpor
from processo_seletivo.recursos.application.julgar import julgar
from processo_seletivo.recursos.models import DecisaoRecurso
from processo_seletivo.resultados.models import ResultadoEtapa
from processo_seletivo.seguranca.domain import Actor
from processo_seletivo.shared.api.problems import DomainError
from tests.fixtures.divulgacao import (
    emitir,
    envelhecer_a_publicacao,
    montar_marco,
    pontuar,
    publicar_o_ato,
    recuar_o_recurso,
)
from tests.fixtures.edital import cabe_recurso
from tests.fixtures.inscricoes_publicadas import evento_de_recurso, publicar
from tests.fixtures.mesa import concluir_como, distribuir_para
from tests.fixtures.recursos_us4 import assinatura_de, julgador
from tests.integration.divulgacao.test_jornada_das_inscricoes import analisado  # noqa: F401
from tests.integration.resultados.test_reavaliacao import _segundo_avaliador, consolidar_a_inscricao

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

GESTORA = Actor(
    "gabi", "cefor", frozenset({"edital:encerrar", "edital:cancelar", "processo:encerrar"})
)
ESPECIE = DecisaoRecurso.Especie


def _do_edital(comando, edital, chave):
    edital.refresh_from_db()
    comando(
        actor=GESTORA,
        edital_id=edital.id,
        expected_revision=edital.revision,
        reason="Conclusão",
        idempotency_key=f"{chave}-{edital.id}",
        correlation_id="255",
    )
    edital.refresh_from_db()


def encerrar_o_processo(edital):
    processo = ProcessoSeletivo.objects.get(pk=edital.processo_id)
    close_process(
        actor=GESTORA,
        processo_id=processo.id,
        expected_revision=processo.revision,
        reason="Conclusão",
        idempotency_key=f"encerrar-processo-{processo.id}",
        correlation_id="255",
    )
    processo.refresh_from_db()
    assert processo.status == ProcessoSeletivo.Status.ENCERRADO


def recusa_do_processo(edital, trecho):
    with pytest.raises(DomainError) as recusa:
        encerrar_o_processo(edital)
    assert (recusa.value.code, recusa.value.status) == ("pendencias_impeditivas", 409)
    assert f"Edital {edital.number}/{edital.year}: " in recusa.value.detail
    assert trecho in recusa.value.detail, recusa.value.detail
    assert ProcessoSeletivo.objects.get(pk=edital.processo_id).status == "ATIVO"


@pytest.fixture
def classificado(gestor, api_client, manager_headers, process_payload):
    """Edital **encerrado**, com a ordem emitida e não divulgada, e o marco que admite recurso."""
    return _classificado(gestor, api_client, manager_headers, process_payload, cabe_recurso())


def _classificado(gestor, api_client, manager_headers, process_payload, janela):
    cenario = montar_marco(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        seed=55,
        codigo="1255",
        regra_da_etapa={"minimumScore": "60.0000", "eliminatory": True},
        janela_recursal=janela,
    )
    cenario["inscricoes"] = pontuar(
        cenario,
        gestor,
        ["55.0000", "90.0000"],
        primeiro=551,
        sufixo="55",
        etapa=cenario["etapa"],
    )
    cenario["avaliadora"] = _segundo_avaliador(cenario)
    cenario["ato"] = emitir(cenario, gestor, chave="emitir-255")
    _do_edital(close_edital, cenario["edital"], "encerrar-255")
    return cenario


@pytest.fixture
def recorrido(classificado):
    """O recurso admitido e sem decisão, com o prazo já vencido."""
    cenario = classificado
    publicacao = publicar_o_ato(cenario, chave="publicar-255", ato=cenario["ato"])
    inscricao = cenario["inscricoes"][0]
    superado = ResultadoEtapa.vigentes.get(inscricao=inscricao, etapa_id=cenario["etapa"])
    recurso = interpor(
        identidade=IdentidadeDoCandidato(
            inscricao.identity_subject, inscricao.nome, inscricao.cpf_normalizado, "c@ex.br"
        ),
        inscricao=inscricao,
        resultado=superado,
        fundamentacao="A prova entregue não foi considerada.",
        assinatura_do_objeto=str(superado.pk),
        idempotency_key="interpor-255",
    )
    envelhecer_a_publicacao(publicacao, dias=10)
    recuar_o_recurso(recurso, dias=10)
    admitir(
        actor=julgador(),
        recurso_id=recurso.id,
        admitido=True,
        motivo="Tempestivo.",
        assinatura_do_estado=assinatura_de(recurso),
        idempotency_key="admitir-255",
    )
    return {
        "cenario": cenario,
        "edital": cenario["edital"],
        "recurso": recurso,
        "superado": superado,
        "inscricao": inscricao,
    }


def decidir(caso, especie, **extra):
    if especie in (ESPECIE.CORRECAO_FIXADA, ESPECIE.REAVALIACAO_DETERMINADA):
        extra |= {
            "etapa_id": caso["cenario"]["etapa"],
            "assinatura_do_resultado": str(caso["superado"].id),
        }
    decisao, _ = julgar(
        actor=julgador(),
        recurso_id=caso["recurso"].id,
        especie=especie,
        motivacao="Decisão do caso.",
        idempotency_key="julgar-255",
        **extra,
    )
    return decisao


def republicar_ate_o_fim_do_prazo(caso, gestor, **extra):
    """Refaz a ordem, divulga, e espera o prazo novo: cada degrau ainda segura o Processo."""
    cenario, edital = caso["cenario"], caso["edital"]
    cenario["ato"] = emitir(cenario, gestor, chave="reemitir-255", **extra)
    recusa_do_processo(edital, "ainda não publicada em" if not extra else "ainda não cumprida em")
    publicacao = publicar_o_ato(cenario, chave="republicar-255", ato=cenario["ato"])
    recusa_do_processo(edital, "O prazo de recurso contra")
    envelhecer_a_publicacao(publicacao, dias=10)


# --- O que impede, até ser cumprido ---------------------------------------------------------------


def test_o_resultado_por_divulgar_que_abre_recurso_impede(classificado):
    recusa_do_processo(classificado["edital"], "a divulgação abre prazo de recurso")


def test_o_recurso_sem_decisao_impede_e_o_indeferido_libera(recorrido):
    recusa_do_processo(recorrido["edital"], "1 recurso aguarda decisão")
    decidir(recorrido, ESPECIE.INDEFERIDO)
    encerrar_o_processo(recorrido["edital"])


def test_a_correcao_direta_impede_ate_a_classificacao_corrigida_ser_publicada(recorrido, gestor):
    """O intervalo que a régua não via: o recurso está julgado, e o publicado continua errado."""
    decidir(recorrido, ESPECIE.CORRECAO_FIXADA, pontuacao=Decimal("95.0000"))
    recusa_do_processo(recorrido["edital"], "Correção determinada em recurso ainda não publicada")

    republicar_ate_o_fim_do_prazo(recorrido, gestor)
    encerrar_o_processo(recorrido["edital"])


def test_a_reavaliacao_impede_ate_ser_cumprida_e_publicada(recorrido, gestor):
    cenario, edital = recorrido["cenario"], recorrido["edital"]
    decidir(recorrido, ESPECIE.REAVALIACAO_DETERMINADA)
    recusa_do_processo(edital, "Reavaliação determinada em recurso ainda não concluída")

    avaliadora = cenario["avaliadora"]
    distribuir_para(cenario, gestor, [avaliadora], [recorrido["inscricao"]], chave="lote-255")
    concluir_como(cenario, avaliadora, recorrido["inscricao"], pontuacao="88.0000")
    assert consolidar_a_inscricao(recorrido, chave="consolidar-255")["feitas"] == 1
    recusa_do_processo(edital, "Correção determinada em recurso ainda não publicada")

    republicar_ate_o_fim_do_prazo(recorrido, gestor)
    encerrar_o_processo(edital)


def test_a_providencia_impede_ate_a_ordem_que_a_cita_ser_publicada(recorrido, gestor):
    decisao = decidir(recorrido, ESPECIE.PROVIDENCIA_A_JUSANTE)
    recusa_do_processo(recorrido["edital"], "Providência determinada em recurso ainda não cumprida")

    republicar_ate_o_fim_do_prazo(recorrido, gestor, decisoes=(decisao.id,))
    encerrar_o_processo(recorrido["edital"])


def test_a_analise_das_inscricoes_com_prazo_aberto_impede_encerrar_o_edital(analisado):  # noqa: F811
    publicar(
        analisado, "PRELIMINAR", prazo=evento_de_recurso(analisado["seed"]), chave="preliminar"
    )
    with pytest.raises(DomainError) as recusa:
        _do_edital(close_edital, analisado["edital"], "encerrar-inscricoes")
    assert recusa.value.code == "pendencias_impeditivas"
    assert "O prazo de recurso contra “Análise documental”" in recusa.value.detail


# --- O que não pode impedir -----------------------------------------------------------------------


def test_o_processo_concluido_encerra(classificado):
    publicacao = publicar_o_ato(classificado, chave="publicar-255", ato=classificado["ato"])
    envelhecer_a_publicacao(publicacao, dias=10)
    publicar_o_ato(
        classificado, chave="definitiva-255", ato=classificado["ato"], natureza="DEFINITIVA"
    )
    encerrar_o_processo(classificado["edital"])


def test_sem_recurso_previsto_o_resultado_por_divulgar_nao_impede(
    gestor, api_client, manager_headers, process_payload
):
    """E, sem prazo a abrir, a divulgação continua aceita depois do fim, como antes."""
    cenario = _classificado(gestor, api_client, manager_headers, process_payload, {"admits": False})
    encerrar_o_processo(cenario["edital"])
    assert publicar_o_ato(cenario, chave="publicar-255", ato=cenario["ato"]).pk


def test_a_analise_sem_prazo_aberto_nao_impede_o_edital(analisado):  # noqa: F811
    publicar(analisado, "PRELIMINAR", prazo="SEM_RECURSO", chave="preliminar")
    _do_edital(close_edital, analisado["edital"], "encerrar-inscricoes")
    assert analisado["edital"].status == "ENCERRADO"


# --- O cancelamento -------------------------------------------------------------------------------


@pytest.fixture
def cancelado(gestor, api_client, manager_headers, process_payload):
    """O Edital cancelado com um recurso admitido e sem decisão, e outra ordem por divulgar."""
    from tests.fixtures.recursos_us4 import cenario_julgavel

    peca = cenario_julgavel(
        gestor, api_client, manager_headers, process_payload, seed=256, codigo="1256"
    )
    _do_edital(cancel_edital, peca["cenario"]["edital"], "cancelar-255")
    return peca


def test_o_cancelado_nao_prende_o_processo_e_o_recurso_continua_como_estava(cancelado):
    edital, recurso = cancelado["cenario"]["edital"], cancelado["recurso"]
    encerrar_o_processo(edital)
    assert not DecisaoRecurso.objects.filter(recurso=recurso).exists()
    julgar(
        actor=julgador(),
        recurso_id=recurso.id,
        especie=ESPECIE.INDEFERIDO,
        motivacao="Sem razão.",
        idempotency_key="julgar-depois-255",
    )


def test_depois_do_fim_nao_se_divulga_o_que_abriria_prazo(
    gestor, api_client, manager_headers, process_payload
):
    """Pelo caminho que ainda existe: o Edital cancelado com a ordem por divulgar."""
    cenario = montar_marco(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        seed=57,
        codigo="1257",
        janela_recursal=cabe_recurso(),
    )
    cenario["inscricoes"] = pontuar(
        cenario, gestor, ["70.0000"], primeiro=571, sufixo="57", etapa=cenario["etapa"]
    )
    cenario["ato"] = emitir(cenario, gestor, chave="emitir-257")
    _do_edital(cancel_edital, cenario["edital"], "cancelar-257")
    encerrar_o_processo(cenario["edital"])

    with pytest.raises(DomainError) as recusa:
        publicar_o_ato(cenario, chave="publicar-257", ato=cenario["ato"])
    assert recusa.value.code == "invalid_state"
