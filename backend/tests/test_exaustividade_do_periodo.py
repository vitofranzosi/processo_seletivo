"""Todo mapa de estado do período responde ao estado `suspenso` (194, FR-9622, T-005).

A régua do período ganhou um quinto valor, e os lugares que mapeiam o estado por dicionário ou por
`if` caem, com um valor desconhecido, no ramo de outro estado: "não iniciada", "não designado",
"sem impedimento". Este guardião percorre os mapas que o plano nomeou e exige resposta definida.
"""

from datetime import datetime, timedelta

import pytest

from processo_seletivo.editais.domain import calendario
from processo_seletivo.editais.domain.fase_do_evento import FASE_DO_PERIODO
from processo_seletivo.inscricoes.domain.periodo import SUSPENSO, periodo_de_inscricoes
from processo_seletivo.inscricoes.domain.suspensao import Suspensao
from processo_seletivo.portal import leitura
from processo_seletivo.shared.tempo import ZONA

AGORA = datetime(2027, 1, 8, 12, tzinfo=ZONA)


def _suspenso():
    conteudo = {
        "schedule": [
            {
                "id": "e",
                "type": "INSCRICAO",
                "startAt": (AGORA - timedelta(days=2)).isoformat(),
                "endAt": (AGORA + timedelta(days=5)).isoformat(),
                "isRegistrationPeriod": True,
            }
        ]
    }
    return periodo_de_inscricoes(
        conteudo, AGORA, suspensao=Suspensao(AGORA - timedelta(hours=1), 1)
    )


def test_a_fase_do_evento_conhece_o_suspenso():
    assert FASE_DO_PERIODO[SUSPENSO] == calendario.EM_ANDAMENTO


def test_a_marca_e_o_grupo_da_vitrine_conhecem_o_suspenso():
    periodo = _suspenso()

    assert leitura.situacao_publica(periodo, None) == (SUSPENSO, "Suspensa")
    assert leitura.marca_da_selecao(periodo, None) == (SUSPENSO, "Suspensa")
    assert leitura.estado_na_vitrine(periodo, None) == leitura.EM_ANDAMENTO


def test_o_centro_poe_o_suspenso_em_curso():
    from processo_seletivo.interface import centro
    from processo_seletivo.interface import conceitos as c

    fase = centro._fase_inscricoes({"estado": SUSPENSO})

    assert fase.andamento == c.EM_CURSO


@pytest.mark.django_db
def test_o_encerramento_conhece_o_suspenso():
    from processo_seletivo.processos.application import pendencias_do_edital as p

    conteudo = {
        "schedule": [
            {
                "id": "e",
                "type": "INSCRICAO",
                "startAt": (AGORA - timedelta(days=2)).isoformat(),
                "endAt": (AGORA + timedelta(days=5)).isoformat(),
                "isRegistrationPeriod": True,
            }
        ]
    }
    situacoes = p._do_periodo(
        conteudo,
        AGORA,
        suspensao=Suspensao(AGORA - timedelta(hours=1), 1),
        com_advertencias=True,
    )

    assert [s.tipo for s in situacoes] == [p.PERIODO_SUSPENSO]


def test_a_linha_das_inscricoes_do_andamento_conhece_o_suspenso():
    """O ramo que um estado novo pegaria por omissão era "não designado"."""
    from processo_seletivo.interface.andamento import linha_das_inscricoes

    linha = linha_das_inscricoes(
        {"estado": SUSPENSO, "suspensa_desde": AGORA, "fim": AGORA, "enviadas": 3}
    )

    assert linha.startswith("Inscrições suspensas desde 08/01/2027")
    assert "não designado" not in linha
