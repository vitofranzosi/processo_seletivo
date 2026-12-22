"""O degrau 30: a pergunta sobre o município do candidato, na raiz (205, FR-10905, SC-4705).

**Conversão sem invenção**: o acervo se lê `false`, porque a pergunta não existia. O endereço que um
Requerimento antigo coletou não vira estatística por isso.
"""

import copy

import pytest

from processo_seletivo.editais.domain.mutabilidade import CONTRATO, RAIZ, Natureza
from processo_seletivo.publicacoes.domain.changes import CampoNaoRetificavel, apply_change
from processo_seletivo.publicacoes.domain.elevacao import elevar
from processo_seletivo.shared.canonical import SCHEMA_VERSION, canonical_sha256

pytestmark = pytest.mark.contract

CHAVE = "requestsResidenceMunicipality"


def _conteudo(versao, **raiz):
    return {
        "schemaVersion": versao,
        "number": "1",
        "title": "Edital",
        "profiles": [],
        "schedule": [],
        "stages": [],
        "sections": [],
        "attachments": [],
        "documentRequirements": [],
        **raiz,
    }


def test_o_acervo_se_le_como_nao():
    assert SCHEMA_VERSION >= 30
    for versao in (12, 28, 29):
        assert elevar(_conteudo(versao))[CHAVE] is False


def test_o_requerimento_antigo_na_inscricao_continua_sem_a_segunda_finalidade():
    antigo = _conteudo(29, matriculationRequest={"moment": "AT_ENROLLMENT", "declarationText": "x"})

    assert elevar(antigo)[CHAVE] is False


def test_a_elevacao_nao_toca_no_conteudo_gravado_nem_no_resumo():
    original = _conteudo(29)
    antes, resumo = copy.deepcopy(original), canonical_sha256(original)

    elevar(original)

    assert original == antes
    assert CHAVE not in original
    assert canonical_sha256(original) == resumo


@pytest.mark.parametrize("valor", [True, False])
def test_a_escolha_publicada_atravessa_a_elevacao(valor):
    assert elevar(_conteudo(SCHEMA_VERSION, **{CHAVE: valor}))[CHAVE] is valor


def test_a_escolha_nao_e_retificavel_e_a_razao_fala_de_quem_ja_respondeu():
    decisao = CONTRATO[(RAIZ, CHAVE)]

    assert decisao.natureza is Natureza.NAO_RETIFICAVEL
    assert "inscri" in decisao.razao


@pytest.mark.parametrize(
    ("vigente", "mudanca"),
    [
        (False, {"operation": "REPLACE", "newValue": True}),
        (True, {"operation": "REPLACE", "newValue": False}),
        (True, {"operation": "REMOVE"}),
        (None, {"operation": "ADD", "newValue": True}),
    ],
    ids=["liga", "desliga", "remove", "acrescenta"],
)
def test_nenhum_ato_de_retificacao_muda_a_escolha(vigente, mudanca):
    """FR-10907: nem pela API, que aceita o que a tela não oferece."""
    conteudo = _conteudo(SCHEMA_VERSION)
    if vigente is not None:
        conteudo[CHAVE] = vigente
    antes = copy.deepcopy(conteudo)

    with pytest.raises(CampoNaoRetificavel):
        apply_change(conteudo, {"targetPath": f"/{CHAVE}", **mudanca})

    assert conteudo == antes


def test_a_tela_de_retificacao_diz_em_portugues_o_que_nao_muda():
    from processo_seletivo.interface.retificacao import CAMPOS_RAIZ, ROTULO_DO_EXCLUIDO

    assert ROTULO_DO_EXCLUIDO[(RAIZ, CHAVE)] == "Município e estado do candidato"
    assert CHAVE not in [caminho for caminho, _, _ in CAMPOS_RAIZ]
