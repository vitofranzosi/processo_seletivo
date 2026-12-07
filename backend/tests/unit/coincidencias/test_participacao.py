from datetime import UTC, datetime
from types import SimpleNamespace
from uuid import UUID

import pytest

from processo_seletivo.coincidencias.application.participacao import (
    AfericaoDaParticipacao,
    assinatura_do_universo,
    confirmar_com_assinatura,
    exigir_estavel,
)
from processo_seletivo.shared.api.problems import DomainError


def _inscricao(identificador, sujeito="cand:a"):
    return SimpleNamespace(
        id=UUID(identificador),
        identity_subject=sujeito,
        profile_id=UUID("00000000-0000-4000-8000-000000018010"),
        submitted_at=datetime(2026, 11, 20, 12, tzinfo=UTC),
        protocolo="PS-180",
        cpf_normalizado="12345678901",
    )


def _afericao(*, pendentes=(), assinatura="assinatura-atual"):
    return AfericaoDaParticipacao(
        inscricoes_do_recorte=(),
        inscricoes_efetivas=(),
        inscricoes_substituidas=(),
        inscricoes_sem_efeito=(),
        decisoes_aplicadas=(),
        casos_pendentes=tuple(pendentes),
        assinatura=assinatura,
    )


def test_assinatura_do_universo_e_deterministica_e_nao_contem_cpf():
    a = _inscricao("00000000-0000-4000-8000-000000018001")
    b = _inscricao("00000000-0000-4000-8000-000000018002", "cand:b")

    primeira = assinatura_do_universo([a, b])
    segunda = assinatura_do_universo([b, a])

    assert primeira == segunda
    assert "12345678901" not in primeira
    assert len(primeira) == 64


def test_gate_sem_pendencia_nao_recusa():
    exigir_estavel(_afericao(), operacao="publicar")


def test_gate_pendente_recusa_sem_expor_identificador_do_caso():
    caso = UUID("00000000-0000-4000-8000-000000018099")

    with pytest.raises(DomainError) as recusa:
        exigir_estavel(_afericao(pendentes=(caso,)), operacao="sortear")

    assert recusa.value.code == "coincidencia_de_cpf_pendente"
    assert str(caso) not in recusa.value.detail


def test_assinatura_antiga_e_recusada_em_tempo_de_confirmacao():
    with pytest.raises(DomainError) as recusa:
        confirmar_com_assinatura("antiga", _afericao())

    assert recusa.value.code == "participacao_obsoleta"


def test_assinatura_atual_e_aceita():
    confirmar_com_assinatura("assinatura-atual", _afericao())
