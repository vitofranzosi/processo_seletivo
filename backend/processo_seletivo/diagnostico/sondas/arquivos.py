"""Gravação de arquivos, e espaço e inodes dos volumes (222, FR-12421, FR-12422)."""

import hashlib
import os
import shutil
import tempfile
import uuid
from pathlib import Path

from django.conf import settings

from processo_seletivo.diagnostico.domain import nomes, tolerancias
from processo_seletivo.diagnostico.sondas.base import Leitura

# Separada de todo documento de candidato: nenhuma das origens grava aqui, e a conferência dos
# documentos do servidor não olha para cá (FR-12401).
AREA_ISOLADA = ".diagnostico"
TAMANHO_DO_TESTE = 64 * 1024
GIB = tolerancias.GIB


def gravacao(contexto) -> Leitura:
    raiz = settings.ARQUIVOS_CANDIDATOS_RAIZ
    if not raiz:
        return Leitura(nomes.NAO_CONFIGURADO, "A raiz dos documentos não está declarada.")
    pasta = Path(raiz) / AREA_ISOLADA
    alvo = pasta / f"{uuid.uuid4()}.teste"
    conteudo = os.urandom(TAMANHO_DO_TESTE)
    try:
        pasta.mkdir(exist_ok=True)
        try:
            with open(alvo, "wb") as arquivo:
                arquivo.write(conteudo)
                arquivo.flush()
                os.fsync(arquivo.fileno())
            confere = (
                hashlib.sha256(alvo.read_bytes()).digest() == hashlib.sha256(conteudo).digest()
            )
        finally:
            alvo.unlink(missing_ok=True)
    except OSError as erro:
        return Leitura(
            nomes.FALHA,
            f"Não foi possível gravar na raiz dos documentos ({type(erro).__name__}).",
        )
    if not confere:
        return Leitura(nomes.FALHA, "O arquivo de teste foi relido diferente do que foi gravado.")
    return Leitura(
        nomes.OPERACIONAL,
        "Um arquivo de teste foi gravado, relido sem diferença e apagado, numa área separada dos "
        "documentos.",
    )


def _medir(caminho):
    uso = shutil.disk_usage(caminho)
    sistema = os.statvfs(caminho)
    percentual = 100 * (uso.total - uso.free) / uso.total if uso.total else 0
    if sistema.f_files:
        percentual_de_inodes = 100 * (sistema.f_files - sistema.f_favail) / sistema.f_files
        inodes_livres = sistema.f_favail
    else:
        percentual_de_inodes = inodes_livres = None
    situacao = tolerancias.do_volume(
        percentual=percentual,
        livre=uso.free,
        percentual_de_inodes=percentual_de_inodes,
        inodes_livres=inodes_livres,
    )
    frase = f"{percentual:.0f}% ocupado, {uso.free / GIB:.0f} GiB livres de {uso.total / GIB:.0f}"
    if percentual_de_inodes is not None:
        frase += f", inodes {percentual_de_inodes:.0f}% ocupados"
    return situacao, frase


def volumes(contexto) -> Leitura:
    caminhos = []
    if settings.ARQUIVOS_CANDIDATOS_RAIZ:
        caminhos.append(("Documentos", settings.ARQUIVOS_CANDIDATOS_RAIZ))
    caminhos.append(("Área temporária", tempfile.gettempdir()))
    caminhos += [(caminho, caminho) for caminho in settings.DIAGNOSTICO_VOLUMES]

    situacoes, frases, ilegiveis = [], [], []
    for rotulo, caminho in caminhos:
        try:
            situacao, frase = _medir(caminho)
        except OSError:
            ilegiveis.append(caminho)
            continue
        situacoes.append(situacao)
        frases.append(f"{rotulo}: {frase}.")
    limites = (
        f" Atenção a partir de {tolerancias.VOLUME_PERCENTUAL_ATENCAO}% ou com menos de "
        f"{tolerancias.VOLUME_LIVRE_ATENCAO // GIB} GiB livres; falha a partir de "
        f"{tolerancias.VOLUME_PERCENTUAL_FALHA}% ou com menos de "
        f"{tolerancias.VOLUME_LIVRE_FALHA // GIB} GiB."
    )
    texto = " ".join(frases) + limites
    if nomes.FALHA in situacoes:
        return Leitura(nomes.FALHA, texto)
    if ilegiveis:
        # O caminho declarado que a aplicação não lê não é "cheio" nem "bom": é não verificado.
        return Leitura(
            nomes.NAO_VERIFICADO,
            f"A aplicação não consegue ler o volume declarado: {', '.join(ilegiveis)}. " + texto,
        )
    if nomes.ATENCAO in situacoes:
        return Leitura(nomes.ATENCAO, texto)
    return Leitura(nomes.OPERACIONAL, texto)
