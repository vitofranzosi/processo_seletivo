"""O Requerimento de Matrícula pedido pelo GPS e também como documento exigido (029, FR-395a)."""

import json

import pytest

from processo_seletivo.editais.domain.documentos import requerimentos_em_documento
from processo_seletivo.editais.domain.validation import (
    ATO_DE_PUBLICACAO,
    ATO_DE_RETIFICACAO,
    REQUERIMENTO_PEDIDO_DUAS_VEZES,
    Severity,
    validate_for_publication,
)
from processo_seletivo.editais.referencia import catalogo
from tests.fixtures.responsavel import documento_da_assinatura

ANEXO = {"id": "d2", "name": "Requerimento de Matrícula – Anexo II", "moment": "AT_ENROLLMENT"}
IDENTIDADE = {"id": "d1", "name": "Documento de identificação", "moment": "AT_ENROLLMENT"}


def _avisos(documentos, *, momento="AT_CALL", ato=ATO_DE_PUBLICACAO):
    pedido = {"moment": momento, "declarationText": "Declaro."} if momento else None
    snapshot = {"documentRequirements": documentos, "matriculationRequest": pedido}
    return [
        achado
        for achado in validate_for_publication(snapshot, ato=ato)
        if achado.code == REQUERIMENTO_PEDIDO_DUAS_VEZES
    ]


@pytest.mark.parametrize("momento", ["AT_CALL", "AT_ENROLLMENT"])
def test_os_dois_no_mesmo_edital_avisam_e_nao_impedem(momento):
    (aviso,) = _avisos([IDENTIDADE, ANEXO], momento=momento)

    assert aviso.severity == Severity.WARNING
    assert aviso.path == "/documentRequirements/1/name"
    assert "«Requerimento de Matrícula – Anexo II»" in aviso.message
    assert "duas vezes" in aviso.message and "retire-o em Documentos exigidos" in aviso.message


@pytest.mark.parametrize(
    "nome",
    [
        "REQUERIMENTO DE MATRÍCULA",
        "Anexo II: requerimento  de matricula",
        "Requerimento de Matrícula",
    ],
)
def test_caixa_acento_e_espaco_nao_escondem_o_documento(nome):
    assert _avisos([{**ANEXO, "name": nome}])


def test_um_so_dos_dois_nao_avisa():
    assert _avisos([IDENTIDADE, ANEXO], momento=None) == []
    assert _avisos([IDENTIDADE]) == []


@pytest.mark.parametrize("nome", ["Ficha de Inscrição (Requerimento de Inscrição)", "", None])
def test_outro_documento_nao_avisa(nome):
    assert _avisos([{**ANEXO, "name": nome}]) == []


def test_o_assinado_pelo_responsavel_nao_e_repeticao():
    """Ele sai do próprio formulário (242), e tem o mesmo nome no começo."""
    assert _avisos([IDENTIDADE, documento_da_assinatura()]) == []


def test_a_retificacao_nao_avisa():
    """A tela da Retificação não retira documento: o aviso mandaria fazer o que ela não oferece."""
    assert _avisos([ANEXO], ato=ATO_DE_RETIFICACAO) == []


def test_todo_modelo_que_o_traz_como_documento_diz_isso():
    com_o_documento = set()
    for modelo in catalogo.MODELOS:
        if modelo.atual is None:
            continue
        caminho = catalogo.files(catalogo.__package__) / "modelos" / modelo.chave
        conteudo = json.loads((caminho / f"v{modelo.atual}.json").read_text("utf-8"))["conteudo"]
        diz = any("Requerimento nativo do GPS" in limitacao for limitacao in modelo.limitacoes)
        traz = bool(requerimentos_em_documento(conteudo["documentRequirements"]))
        assert diz == traz, modelo.chave
        if traz:
            com_o_documento.add(modelo.chave)
    assert len(com_o_documento) == 3
