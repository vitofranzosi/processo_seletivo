"""O inventário de arquivos e registros da raiz privada (225, FR-12703)."""

import os
import time
from io import StringIO
from pathlib import Path

import pytest
from django.apps import apps
from django.core.management import call_command
from django.db.models import FileField

from processo_seletivo.inscricoes.models import DocumentoSubmetido
from processo_seletivo.inscricoes.storage import ArmazenamentoPrivado
from processo_seletivo.processos.management.commands import inventariar_arquivos
from tests.fixtures.comissao import DOCUMENTO_A, inscrever
from tests.fixtures.edital import identificador
from tests.fixtures.verificacao import enviar_video, montar_com_video

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


def _inventario():
    saida = StringIO()
    call_command("inventariar_arquivos", stdout=saida)
    return saida.getvalue().splitlines()


def _antigo(caminho):
    """Mais velho do que a folga do envio em curso."""
    antes = time.time() - 2 * inventariar_arquivos.FOLGA_DO_ENVIO_EM_CURSO
    os.utime(caminho, (antes, antes))


def test_lista_os_dois_lados_e_nao_apaga(raiz_de_arquivos, edital_com_documentos):
    primeira, segunda = inscrever(
        edital_com_documentos, 2, documentos=[identificador(DOCUMENTO_A, 0)]
    )
    integro = DocumentoSubmetido.objects.get(inscricao=primeira)
    perdido = DocumentoSubmetido.objects.get(inscricao=segunda)
    _antigo(integro.arquivo.path)
    Path(perdido.arquivo.path).unlink()
    orfao = raiz_de_arquivos / "inscricoes" / "orfao.pdf"
    orfao.write_bytes(b"%PDF-1.4")
    _antigo(orfao)
    em_curso = raiz_de_arquivos / "inscricoes" / "em-curso.pdf"
    em_curso.write_bytes(b"%PDF-1.4")
    do_diagnostico = raiz_de_arquivos / ".diagnostico" / "x.teste"
    do_diagnostico.parent.mkdir()
    do_diagnostico.write_bytes(b"x")
    _antigo(do_diagnostico)

    linhas = _inventario()

    assert linhas == [
        f"SEM ARQUIVO inscricoes.DocumentoSubmetido: {perdido.arquivo.name}",
        "SEM REGISTRO inscricoes/orfao.pdf",
        "Registros: 2, 1 sem arquivo. Arquivos sem registro: 1. Nada foi apagado.",
    ]
    assert orfao.exists()
    assert DocumentoSubmetido.objects.filter(pk=perdido.pk).exists()


def test_o_video_da_verificacao_entra_no_inventario(
    raiz_de_arquivos, gestor, api_client, manager_headers
):
    cenario = montar_com_video(gestor, api_client, manager_headers, seed=6601)
    video = enviar_video(cenario["inscricoes"][0], cenario["hetero"])
    caminho = raiz_de_arquivos / video.arquivo
    _antigo(caminho)
    assert not [linha for linha in _inventario() if video.arquivo in linha]

    caminho.unlink()

    assert f"SEM ARQUIVO verificacao.VideoDaVerificacao: {video.arquivo}" in _inventario()


def test_todo_campo_de_arquivo_do_sistema_esta_na_raiz_privada():
    """Um campo de arquivo com outro armazenamento escaparia do inventário em silêncio."""
    campos = [
        campo
        for modelo in apps.get_models()
        for campo in modelo._meta.local_fields
        if isinstance(campo, FileField)
    ]

    assert len(campos) >= 4
    assert all(isinstance(campo.storage, ArmazenamentoPrivado) for campo in campos)
