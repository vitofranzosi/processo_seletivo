"""O guardião de estado do comunicado (192, FR-9431, FR-9433, SC-3202, T-004).

Cada combinação de estado do Edital e do Processo, com o código da recusa. O Processo encerrado é
da exceção da G-1 (FR-9432), e os casos dele estão no fim, junto da prova de que a exceção não
alcança nenhum outro ato.
"""

from types import SimpleNamespace

import pytest

from processo_seletivo.comunicados.domain import estado, nomes
from processo_seletivo.processos.models import Edital, ProcessoSeletivo
from processo_seletivo.shared.api.problems import DomainError

E = Edital.Status
P = ProcessoSeletivo.Status


def _par(edital, processo):
    return SimpleNamespace(status=processo), SimpleNamespace(status=edital)


@pytest.mark.parametrize("edital", [E.PUBLICADO, E.ENCERRADO])
def test_edital_publicado_ou_encerrado_com_processo_ativo_aceita(edital):
    processo, ed = _par(edital, P.ATIVO)

    admissao = estado.aceita_comunicado(processo, ed)

    assert admissao.processo_encerrado is False
    assert estado.recusa(processo, ed) is None


@pytest.mark.parametrize(
    ("edital", "processo"),
    [
        (E.CANCELADO, P.ATIVO),
        (E.CANCELADO, P.CANCELADO),
        (E.PUBLICADO, P.CANCELADO),
        (E.ENCERRADO, P.CANCELADO),
        (E.CANCELADO, P.ENCERRADO),
    ],
)
def test_edital_ou_processo_cancelado_recusa(edital, processo):
    proc, ed = _par(edital, processo)

    with pytest.raises(DomainError) as erro:
        estado.aceita_comunicado(proc, ed)

    assert erro.value.code == nomes.EM_EDITAL_CANCELADO
    assert estado.so_descarte(proc, ed) is True


@pytest.mark.parametrize("edital", [E.EM_ELABORACAO, E.EM_REVISAO, E.HOMOLOGADO])
def test_edital_ainda_nao_publicado_recusa(edital):
    proc, ed = _par(edital, P.ATIVO)

    with pytest.raises(DomainError) as erro:
        estado.aceita_comunicado(proc, ed)

    assert erro.value.code == nomes.INDISPONIVEL
    assert estado.so_descarte(proc, ed) is False


# --- A exceção da G-1 (aprovada em 16/12/2026, FR-9432) --------------------------------------


def test_processo_encerrado_com_edital_encerrado_aceita_e_marca_o_ato():
    proc, ed = _par(E.ENCERRADO, P.ENCERRADO)

    admissao = estado.aceita_comunicado(proc, ed)

    assert admissao.processo_encerrado is True


def test_processo_encerrado_com_edital_cancelado_continua_recusado():
    """O cancelado de Processo encerrado fica sob a FR-9433, e não sob a G-1."""
    proc, ed = _par(E.CANCELADO, P.ENCERRADO)

    assert estado.recusa(proc, ed) == nomes.EM_EDITAL_CANCELADO


def test_a_regra_geral_do_processo_encerrado_nao_mudou():
    """`ensure_processo_accepts_changes` continua recusando: a exceção é só do comunicado."""
    from processo_seletivo.processos.domain.finalizacao import ensure_processo_accepts_changes

    for status in (P.ENCERRADO, P.CANCELADO):
        with pytest.raises(DomainError):
            ensure_processo_accepts_changes(SimpleNamespace(status=status))
