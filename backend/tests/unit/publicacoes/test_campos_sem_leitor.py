"""A Retificação não publica valor nos dois campos do Perfil que ninguém lê (227, FR-12925)."""

import pytest

from processo_seletivo.publicacoes.application.retificacoes import (
    _recusar_valor_em_campo_sem_leitor as recusar,
)
from processo_seletivo.shared.api.problems import DomainError

ANTIGO = {"id": "p1", "code": "P01", "callInformation": {"forma": "Pela ordem."}}


@pytest.mark.parametrize("campo", ["classificationInformation", "callInformation"])
def test_o_perfil_acrescentado_nao_traz_valor(campo):
    novo = {"id": "p2", "code": "P02", campo: {"criterio": "x"}}
    with pytest.raises(DomainError) as recusa:
        recusar({"profiles": [ANTIGO]}, {"profiles": [ANTIGO, novo]})
    assert recusa.value.code == "added_entity_invalid"
    assert "P02" in recusa.value.detail


def test_o_perfil_que_ja_existia_passa_com_o_que_publicou_e_o_novo_passa_vazio():
    novo = {"id": "p2", "code": "P02", "classificationInformation": {}, "callInformation": {}}
    recusar({"profiles": [ANTIGO]}, {"profiles": [ANTIGO, novo]})
