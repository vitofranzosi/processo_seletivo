from datetime import UTC, datetime, timedelta
from uuid import UUID

from processo_seletivo.coincidencias.domain.efeitos import (
    InscricaoParaEfeito,
    calcular_efeitos,
)
from processo_seletivo.coincidencias.models import EfeitoDaInscricao

BASE = datetime(2026, 11, 23, tzinfo=UTC)
COMPATIVEL = "COMPATIVEL"
INCOMPATIVEL = "INCOMPATIVEL"


def inscricao(numero, identidade, perfil, minutos):
    return InscricaoParaEfeito(
        id=UUID(int=numero),
        identity_subject=identidade,
        profile_id=UUID(int=perfil),
        submitted_at=BASE + timedelta(minutes=minutos),
        protocolo=f"P-{numero:03d}",
    )


def test_a_mais_recente_do_mesmo_perfil_fica_efetiva():
    antiga = inscricao(1, "a", 10, 1)
    nova = inscricao(2, "b", 10, 2)

    efeitos = {
        e.inscricao_id: e
        for e in calcular_efeitos(
            [antiga, nova], {"a": 1, "b": 1}, {"a": COMPATIVEL, "b": COMPATIVEL}
        )
    }

    assert efeitos[nova.id].efeito == EfeitoDaInscricao.Efeito.EFETIVA
    assert efeitos[antiga.id].efeito == EfeitoDaInscricao.Efeito.SUBSTITUIDA_POR_ENVIO_POSTERIOR
    assert efeitos[antiga.id].substituida_por_id == nova.id


def test_sem_teto_preserva_uma_inscricao_por_perfil():
    p1 = inscricao(1, "a", 10, 1)
    p2 = inscricao(2, "b", 20, 2)

    efeitos = calcular_efeitos(
        [p1, p2], {"a": 1, "b": 1}, {"a": COMPATIVEL, "b": COMPATIVEL}, limite=None
    )

    assert {e.inscricao_id for e in efeitos if e.efetiva} == {p1.id, p2.id}


def test_o_teto_fica_com_as_vencedoras_de_perfil_mais_recentes():
    p1 = inscricao(1, "a", 10, 1)
    p2 = inscricao(2, "b", 20, 2)
    p3 = inscricao(3, "c", 30, 3)

    efeitos = calcular_efeitos(
        [p1, p2, p3],
        {"a": 1, "b": 1, "c": 1},
        {"a": COMPATIVEL, "b": COMPATIVEL, "c": COMPATIVEL},
        limite=2,
    )

    assert {e.inscricao_id for e in efeitos if e.efetiva} == {p2.id, p3.id}


def test_grupo_incompativel_fica_sem_efeito():
    primeira = inscricao(1, "a", 10, 1)
    segunda = inscricao(2, "b", 10, 2)

    efeitos = calcular_efeitos(
        [primeira, segunda],
        {"a": 1, "b": 2},
        {"a": COMPATIVEL, "b": INCOMPATIVEL},
        limite=1,
    )

    por_id = {efeito.inscricao_id: efeito for efeito in efeitos}
    assert por_id[primeira.id].efetiva
    assert por_id[segunda.id].efeito == (
        EfeitoDaInscricao.Efeito.SEM_EFEITO_IDENTIFICACAO_INCOMPATIVEL
    )
    assert por_id[segunda.id].razao == EfeitoDaInscricao.Razao.IDENTIFICACAO_INCOMPATIVEL


def test_o_protocolo_desempata_instantes_iguais():
    primeira = inscricao(1, "a", 10, 1)
    segunda = InscricaoParaEfeito(
        id=UUID(int=2),
        identity_subject="b",
        profile_id=primeira.profile_id,
        submitted_at=primeira.submitted_at,
        protocolo="P-999",
    )

    efeitos = {
        e.inscricao_id: e
        for e in calcular_efeitos(
            [primeira, segunda],
            {"a": 1, "b": 1},
            {"a": COMPATIVEL, "b": COMPATIVEL},
        )
    }

    assert efeitos[segunda.id].efetiva
