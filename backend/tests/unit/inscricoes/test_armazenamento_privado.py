"""O arquivo do candidato chega ao disco antes do banco, e nasce fechado (225, FR-12704)."""

import os
import stat

import pytest
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import TemporaryUploadedFile

from processo_seletivo.inscricoes.storage import ArmazenamentoPrivado

NOME = "inscricoes/uma-inscricao/documento.pdf"


@pytest.fixture
def sem_mascara():
    """Sem `umask`, para a permissão conferida ser a do armazenamento, e não a do processo."""
    anterior = os.umask(0)
    yield
    os.umask(anterior)


def _da_memoria():
    return ContentFile(b"%PDF-1.4 conteudo")


def _do_disco():
    # Acima de 2,5 MB o Django recebe o envio num temporário, e o move em vez de copiar.
    arquivo = TemporaryUploadedFile("documento.pdf", "application/pdf", 17, None)
    arquivo.write(b"%PDF-1.4 conteudo")
    arquivo.seek(0)
    return arquivo


@pytest.mark.parametrize("conteudo", [_da_memoria, _do_disco])
def test_o_arquivo_nasce_sem_leitura_para_outros_usuarios(raiz_de_arquivos, sem_mascara, conteudo):
    armazenamento = ArmazenamentoPrivado()

    caminho = armazenamento.path(armazenamento.save(NOME, conteudo()))

    assert stat.S_IMODE(os.stat(caminho).st_mode) == 0o640
    assert stat.S_IMODE(os.stat(os.path.dirname(caminho)).st_mode) == 0o750
    assert stat.S_IMODE(os.stat(raiz_de_arquivos / "inscricoes").st_mode) == 0o750


@pytest.mark.parametrize("conteudo", [_da_memoria, _do_disco])
def test_salvar_so_volta_com_o_arquivo_e_as_pastas_no_disco(
    raiz_de_arquivos, monkeypatch, conteudo
):
    gravados = []
    original = os.fsync

    def fsync(descritor):
        gravados.append(os.fstat(descritor).st_ino)
        original(descritor)

    monkeypatch.setattr(os, "fsync", fsync)
    armazenamento = ArmazenamentoPrivado()

    caminho = armazenamento.path(armazenamento.save(NOME, conteudo()))

    esperados = [
        caminho,
        os.path.dirname(caminho),
        raiz_de_arquivos / "inscricoes",
        raiz_de_arquivos,
    ]
    assert gravados == [os.stat(item).st_ino for item in esperados]
