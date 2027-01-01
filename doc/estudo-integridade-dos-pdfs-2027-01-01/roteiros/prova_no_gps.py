"""O que o GPS de hoje faz com cada arquivo, do anexar ao enviar, e o que faria com a conferência.

Roda dentro da suíte, contra PostgreSQL: copie para `backend/tests/integration/inscricoes/` com o
nome `test_prova_dos_pdfs.py` numa cópia descartável. `AMOSTRA` aponta a pasta do `amostra.py`.
"""

import os
from pathlib import Path

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from processo_seletivo.inscricoes.application.rascunho import (
    abrir_inscricao,
    anexar_documento,
    gravar_dados,
)
from processo_seletivo.inscricoes.application.submissao import enviar_inscricao
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.shared.api.problems import DomainError
from tests.fixtures.candidato import MARIA, MODALIDADE_AC, PERFIL_TECNICO, TELEFONE
from tests.fixtures.selecao import DOCUMENTO_DE_TODOS

pytestmark = [pytest.mark.integration, pytest.mark.django_db(transaction=True)]
AMOSTRA = Path(os.environ.get("AMOSTRA", "."))
CASOS = {
    "dano/17-bytes": "enviada",
    "dano/sem-paginas": "enviada",
    "dano/cortado-50--celular-certidao-com-sombra-B": "enviada",
    "dano/cortado-50--chrome": "enviada",
    "dano/senha-de-abertura-R6--gps": "enviada",
    "legitimo/celular-certidao-com-sombra-B": "enviada",
    "legitimo/base--assinado": "enviada",
    "legitimo/duas-assinaturas--gps": "enviada",
    "estranho/lixo-antes-20B--gps": "file_not_pdf",
}


@pytest.mark.parametrize("nome", CASOS)
def test_hoje(selecao, nome):
    original = (AMOSTRA / f"{nome}.pdf").read_bytes()
    inscricao = abrir_inscricao(identidade=MARIA, edital_id=selecao.id, profile_id=PERFIL_TECNICO)
    inscricao = gravar_dados(
        identidade=MARIA,
        inscricao=inscricao,
        dados={"modality_id": MODALIDADE_AC, "telefone": TELEFONE},
    )
    try:
        documento = anexar_documento(
            identidade=MARIA,
            inscricao=inscricao,
            requirement_id=DOCUMENTO_DE_TODOS,
            arquivo=SimpleUploadedFile("rg.pdf", original, "application/pdf"),
        )
    except DomainError as recusa:
        assert recusa.code == CASOS[nome]
        return
    with documento.arquivo.open("rb") as guardado:
        assert guardado.read() == original, "o original tem de ficar byte a byte"
    inscricao.refresh_from_db()
    enviada = enviar_inscricao(
        identidade=MARIA,
        inscricao=inscricao,
        declaracoes={"veracidade": True, "ciencia": True},
        idempotency_key=f"envio-{inscricao.id}",
    )
    assert enviada.status == Inscricao.Status.SUBMETIDA
    assert CASOS[nome] == "enviada"
