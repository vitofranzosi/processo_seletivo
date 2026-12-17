"""A régua do período com a suspensão das inscrições (194, FR-9621, FR-9672, FR-9674).

A régua é pura, e a suspensão chega a ela já lida: a suspensão **aberta** do Edital, ou `None`.
Estes casos fixam a tabela do `data-model.md` (§ *Situação do período*) — em especial os dois que
saem sozinhos da composição, sem regra própria: o término estendido por Retificação devolve
`SUSPENSO`, e não `ABERTO`; e a retomada antes do início devolve `FUTURO`.
"""

from datetime import datetime, timedelta

import pytest

from processo_seletivo.inscricoes.domain.periodo import (
    ABERTO,
    ENCERRADO,
    FUTURO,
    NAO_DESIGNADO,
    SUSPENSO,
    admite_cancelamento,
    periodo_de_inscricoes,
    recebe_inscricoes,
)
from processo_seletivo.inscricoes.domain.suspensao import Suspensao
from processo_seletivo.shared.tempo import ZONA

AGORA = datetime(2027, 1, 8, 12, tzinfo=ZONA)


def _conteudo(*, inicio_dias=-5, fim_dias=12, status="PLANEJADO", designado=True):
    return {
        "schedule": [
            {
                "id": "00000000-0000-0000-0000-000000000194",
                "type": "INSCRICAO",
                "description": "Período de inscrições",
                "startAt": (AGORA + timedelta(days=inicio_dias)).isoformat(),
                "endAt": (AGORA + timedelta(days=fim_dias)).isoformat(),
                "status": status,
                "isRegistrationPeriod": designado,
            }
        ]
    }


def _suspensa(dias=-1):
    return Suspensao(desde=AGORA + timedelta(days=dias), numero=1)


def test_sem_suspensao_a_regua_e_a_de_antes():
    assert periodo_de_inscricoes(_conteudo(), AGORA, suspensao=None).estado == ABERTO
    assert periodo_de_inscricoes(_conteudo(inicio_dias=2), AGORA, suspensao=None).estado == FUTURO
    assert periodo_de_inscricoes(_conteudo(fim_dias=-1), AGORA, suspensao=None).estado == ENCERRADO
    assert (
        periodo_de_inscricoes(_conteudo(designado=False), AGORA, suspensao=None).estado
        == NAO_DESIGNADO
    )


def test_a_suspensao_aberta_com_o_periodo_aberto_suspende():
    periodo = periodo_de_inscricoes(_conteudo(), AGORA, suspensao=_suspensa())

    assert periodo.estado == SUSPENSO
    assert not periodo.aberto
    assert periodo.suspensa_desde == AGORA - timedelta(days=1)
    assert not periodo.antes_da_abertura


def test_suspenso_nao_recebe_inscricao():
    assert recebe_inscricoes(status="PUBLICADO", conteudo=_conteudo(), agora=AGORA, suspensao=None)
    assert not recebe_inscricoes(
        status="PUBLICADO", conteudo=_conteudo(), agora=AGORA, suspensao=_suspensa()
    )


def test_a_suspensao_antes_do_inicio_suspende_antes_da_abertura():
    periodo = periodo_de_inscricoes(_conteudo(inicio_dias=3), AGORA, suspensao=_suspensa())

    assert periodo.estado == SUSPENSO
    assert periodo.antes_da_abertura


def test_passado_o_inicio_a_suspensao_feita_antes_continua_antes_da_abertura():
    """Passado o início com a suspensão aberta, nada abriu: a frase é a de antes da abertura."""
    periodo = periodo_de_inscricoes(
        _conteudo(inicio_dias=-1), AGORA, suspensao=Suspensao(AGORA - timedelta(days=3), 1)
    )

    assert periodo.estado == SUSPENSO
    assert periodo.antes_da_abertura


def test_retomada_antes_do_inicio_devolve_futuro():
    """A retomada fecha a suspensão: quem chama passa `None`, e a régua volta às datas."""
    assert periodo_de_inscricoes(_conteudo(inicio_dias=3), AGORA, suspensao=None).estado == FUTURO


def test_o_termino_passado_com_a_suspensao_aberta_encerra_com_a_marca():
    periodo = periodo_de_inscricoes(_conteudo(fim_dias=-1), AGORA, suspensao=_suspensa(-3))

    assert periodo.estado == ENCERRADO
    assert periodo.suspensa_desde == AGORA - timedelta(days=3)


def test_o_termino_estendido_por_retificacao_volta_a_suspenso_e_nao_a_aberto():
    """FR-9621: a Retificação muda a data publicada; o recebimento só volta pela retomada."""
    encerrado = periodo_de_inscricoes(_conteudo(fim_dias=-1), AGORA, suspensao=_suspensa(-3))
    retificado = periodo_de_inscricoes(_conteudo(fim_dias=10), AGORA, suspensao=_suspensa(-3))

    assert encerrado.estado == ENCERRADO
    assert retificado.estado == SUSPENSO


def test_a_suspensao_e_ignorada_no_periodo_cancelado_e_no_nao_designado():
    cancelado = periodo_de_inscricoes(_conteudo(status="CANCELADO"), AGORA, suspensao=_suspensa())
    sem_periodo = periodo_de_inscricoes(_conteudo(designado=False), AGORA, suspensao=_suspensa())

    assert cancelado.estado == ENCERRADO and cancelado.cancelado
    assert cancelado.suspensa_desde is None
    assert sem_periodo.estado == NAO_DESIGNADO


def test_antes_do_instante_do_ato_a_suspensao_nao_vale():
    """FR-9601: quem pergunta pelo período num instante anterior ao ato lê o período de então."""
    periodo = periodo_de_inscricoes(_conteudo(), AGORA, suspensao=_suspensa(dias=1))

    assert periodo.estado == ABERTO


@pytest.mark.parametrize(
    ("status", "conteudo", "suspensao", "admite"),
    [
        ("PUBLICADO", _conteudo(), None, True),
        ("PUBLICADO", _conteudo(), _suspensa(), True),
        ("PUBLICADO", _conteudo(fim_dias=-1), _suspensa(-3), False),
        ("PUBLICADO", _conteudo(fim_dias=-1), None, False),
        ("PUBLICADO", _conteudo(inicio_dias=3), None, False),
        ("CANCELADO", _conteudo(), _suspensa(), False),
    ],
)
def test_admite_cancelamento_inclui_a_suspensao(status, conteudo, suspensao, admite):
    """`Q-SUS-6` da 194, FR-9634: a titular cancela também com as inscrições suspensas."""
    periodo = periodo_de_inscricoes(conteudo, AGORA, suspensao=suspensao)

    assert admite_cancelamento(status=status, periodo=periodo) is admite
