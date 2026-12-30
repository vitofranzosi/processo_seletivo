"""Cifrar e decifrar a chave do serviço de IA (252, FR-15611 a FR-15614, D-002, D-003).

**A chave de cifra é um arquivo da instalação**, criado sozinho na subida, fora do banco, do
repositório e do backup do banco. Uma cópia do banco, sozinha, não dá a chave de API. **O que isto
não resolve:** quem controla o servidor lê os dois.

**Lido a cada uso**, e não guardado no processo: trocar o arquivo não pede reinício.

**Uma linha por chave de cifra.** A primeira cifra, todas decifram: para trocá-la, põe-se a nova na
primeira linha e recadastra-se a chave de API; depois a antiga sai. Perdido o arquivo, nada mais do
GPS falha: a página pede a chave de API de novo.

**A origem vai dentro do que se cifra.** Uma linha do banco editada para apontar a chave a outro
endereço não decifra para ele.
"""

import json
import os
import tempfile
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken, MultiFernet
from django.conf import settings
from django.views.decorators.debug import sensitive_variables

from processo_seletivo.ia.domain.segredo import Segredo


class SemChaveDeCifra(Exception):
    """O arquivo não existe, não se lê ou não tem uma chave válida."""


class ChaveIlegivel(Exception):
    """O que está gravado não decifra com as chaves de agora, ou é de outra origem."""


def _arquivo() -> Path:
    return Path(settings.IA_CHAVE_DE_CIFRA_ARQUIVO)


def _cifras() -> MultiFernet:
    if not settings.IA_CHAVE_DE_CIFRA_ARQUIVO:
        raise SemChaveDeCifra("nenhum arquivo configurado")
    try:
        linhas = _arquivo().read_text(encoding="ascii").split()
        return MultiFernet([Fernet(linha) for linha in linhas])
    except (OSError, ValueError):
        # A mensagem original traria o caminho, ou parte do conteúdo.
        raise SemChaveDeCifra("o arquivo não se lê ou não tem uma chave válida") from None


def disponivel() -> bool:
    try:
        _cifras()
    except SemChaveDeCifra:
        return False
    return True


# Aqui a chave de API está em claro: nenhuma variável destas duas funções vai ao relatório de erro.
@sensitive_variables()
def cifrar(valor: str, *, origem: str) -> str:
    cifras = _cifras()
    conteudo = json.dumps({"origem": origem, "valor": valor}).encode("utf-8")
    return cifras.encrypt(conteudo).decode("ascii")


@sensitive_variables()
def decifrar(cifrada: str, *, origem: str) -> str:
    cifras = _cifras()
    try:
        conteudo = json.loads(cifras.decrypt(cifrada.encode("ascii")))
        guardada, valor = conteudo["origem"], conteudo["valor"]
    except (InvalidToken, ValueError, KeyError, TypeError):
        raise ChaveIlegivel("a chave gravada não decifra") from None
    if guardada != origem:
        raise ChaveIlegivel("a chave gravada é de outro endereço")
    return Segredo(valor)


def criar_arquivo() -> bool:
    """Cria o arquivo se não existir, só para o dono. Nunca sobrescreve. Diz se criou.

    Escrito à parte e só então nomeado: com o disco cheio, um arquivo vazio no nome definitivo
    passaria por "já existe" em toda subida seguinte, e ninguém cadastraria a chave.
    """
    arquivo = _arquivo()
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    if arquivo.exists():
        return False
    descritor, provisorio = tempfile.mkstemp(dir=arquivo.parent, prefix=f".{arquivo.name}.")
    try:
        with os.fdopen(descritor, "wb") as aberto:
            aberto.write(Fernet.generate_key() + b"\n")
            os.fchmod(aberto.fileno(), 0o400)
        # `link`, e não `rename`: se outro processo criou o arquivo agora, o dele fica.
        os.link(provisorio, arquivo)
    except FileExistsError:
        return False
    finally:
        os.unlink(provisorio)
    return True
