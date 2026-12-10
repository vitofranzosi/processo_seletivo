import pytest

from processo_seletivo.coincidencias.models import (
    ConclusaoDaIdentidade,
    ConsultaCadastral,
    DecisaoDeCpfCoincidente,
    EfeitoDaInscricao,
    EliminacaoDeEvidencia,
    EvidenciaConsideradaNaDecisao,
    EvidenciaDeIdentificacao,
    ManifestacaoDoCaso,
    SolicitacaoDeEvidencia,
)
from processo_seletivo.seguranca.papeis import TABELAS_APPEND_ONLY

MODELOS = (
    SolicitacaoDeEvidencia,
    EvidenciaDeIdentificacao,
    ConsultaCadastral,
    ManifestacaoDoCaso,
    DecisaoDeCpfCoincidente,
    ConclusaoDaIdentidade,
    EfeitoDaInscricao,
    EvidenciaConsideradaNaDecisao,
    EliminacaoDeEvidencia,
)


@pytest.mark.parametrize("modelo", MODELOS)
def test_o_modelo_recusa_alteracao_e_exclusao(modelo):
    instancia = modelo()
    instancia._state.adding = False

    with pytest.raises(TypeError, match="append-only"):
        instancia.save()
    with pytest.raises(TypeError, match="append-only"):
        modelo().delete()


@pytest.mark.parametrize("modelo", MODELOS)
def test_a_tabela_esta_no_catalogo_append_only(modelo):
    assert modelo._meta.db_table in TABELAS_APPEND_ONLY
