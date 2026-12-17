"""A leitura do Cronograma com o desfecho, sem banco (achado de 16/12/2026).

A integração (`tests/integration/portal/test_cronograma_no_desfecho.py`) prova as telas; aqui ficam
os casos que a página só alcança com estado que o sistema já não deixa nascer: o desfecho do
**Processo**, que não interrompe nada, e o Edital que encerrou depois de cumprir o cronograma.
"""

from datetime import UTC, datetime, timedelta

from processo_seletivo.portal import leitura
from processo_seletivo.processos.application.selectors import (
    CANCELADO,
    EDITAL,
    ENCERRADO,
    PROCESSO,
    Desfecho,
)

AGORA = datetime(2026, 12, 16, 15, 0, tzinfo=UTC)


def evento(ordem, inicio, fim=None, **extra):
    return {
        "id": f"evento-{ordem}",
        "description": f"Evento {ordem}",
        "startAt": (AGORA + inicio).isoformat(),
        **({"endAt": (AGORA + fim).isoformat()} if fim is not None else {}),
        "order": ordem,
        **extra,
    }


CONTEUDO = {
    "schedule": [
        evento(0, timedelta(days=-20), timedelta(days=-19)),
        evento(1, timedelta(days=-2), timedelta(days=10), isRegistrationPeriod=True),
        evento(2, timedelta(days=20)),
    ]
}


def situacoes(conteudo, desfecho):
    return [
        item["situacao"]
        for item in leitura.cronograma(conteudo, AGORA, desfecho=desfecho, suspensao=None)
    ]


def test_sem_desfecho_as_tres_fases_continuam():
    assert situacoes(CONTEUDO, None) == ["concluido", "em_curso", "futuro"]


def test_desfecho_do_edital_interrompe_o_em_curso_e_o_por_vir():
    for operacao in (CANCELADO, ENCERRADO):
        desfecho = Desfecho(alcance=EDITAL, operacao=operacao, em=AGORA)
        assert situacoes(CONTEUDO, desfecho) == ["concluido", "interrompido", "interrompido"]


def test_desfecho_do_processo_nao_interrompe_o_cronograma():
    """O do Processo não fecha o recebimento (`Desfecho.do_edital`), e não para o Cronograma."""
    desfecho = Desfecho(alcance=PROCESSO, operacao=ENCERRADO, em=AGORA)
    assert situacoes(CONTEUDO, desfecho) == ["concluido", "em_curso", "futuro"]


def test_evento_cancelado_continua_dito_cancelado():
    conteudo = {"schedule": [evento(0, timedelta(days=5), status="CANCELADO")]}
    desfecho = Desfecho(alcance=EDITAL, operacao=CANCELADO, em=AGORA)
    assert situacoes(conteudo, None) == situacoes(conteudo, desfecho)


def test_a_frase_so_existe_quando_alguma_linha_foi_interrompida():
    desfecho = Desfecho(alcance=EDITAL, operacao=ENCERRADO, em=AGORA)
    cumprido = {"schedule": [evento(0, timedelta(days=-20), timedelta(days=-19))]}

    interrompido = leitura.cronograma(CONTEUDO, AGORA, desfecho=desfecho, suspensao=None)
    inteiro = leitura.cronograma(cumprido, AGORA, desfecho=desfecho, suspensao=None)

    assert leitura.desfecho_do_cronograma(interrompido, desfecho) is desfecho
    assert leitura.desfecho_do_cronograma(inteiro, desfecho) is None
    assert (
        leitura.desfecho_do_cronograma(leitura.cronograma(CONTEUDO, AGORA, suspensao=None), None)
        is None
    )
