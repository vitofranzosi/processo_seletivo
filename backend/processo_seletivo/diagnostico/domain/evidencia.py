"""A evidência que a infraestrutura entrega, lida e nunca gravada (222, FR-12440 a FR-12444, D-008).

O contrato está em `specs/222-diagnostico-do-ambiente/contracts/evidencias-da-infraestrutura.md`:
um arquivo `chave=valor` por evidência, num diretório que a aplicação só lê.

**A recusa por escrita vem antes da leitura do conteúdo.** A aplicação não tem como provar quem
gravou o arquivo; o que ela consegue recusar é o caso em que **ela mesma** poderia ter gravado. Um
arquivo num lugar em que a aplicação escreve não é evidência da infraestrutura: é texto que
qualquer defeito nosso produziria. É a mesma recusa que o provedor LDAP aplica ao arquivo de senha
gravável.

**Nenhum privilégio novo** (FR-12443): este módulo abre um arquivo de até 4 KiB. Não chama processo,
não abre conexão e não lê fora do diretório declarado.
"""

import os
import stat
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from processo_seletivo.diagnostico.domain import tolerancias

TAMANHO_MAXIMO = 4096
NOMES = (
    tolerancias.EVIDENCIA_BACKUP,
    tolerancias.EVIDENCIA_RESTAURACAO,
    tolerancias.EVIDENCIA_CERTIFICADO,
    tolerancias.EVIDENCIA_VERIFICACAO_EXTERNA,
)

NAO_DECLARADO = "local das evidências não declarado"
INACESSIVEL = "local das evidências inacessível"
AUSENTE = "nenhuma evidência no local declarado"
FORA_DO_FORMATO = "evidência fora do formato"
DATA_FUTURA = "evidência com data futura"
GRAVAVEL = "evidência em local que a aplicação pode gravar"


class Recusa(Exception):
    """A evidência não vale. O motivo é um dos textos do contrato, e vai à tela como está."""

    def __init__(self, motivo):
        super().__init__(motivo)
        self.motivo = motivo


@dataclass(frozen=True)
class Evidencia:
    nome: str
    obtida_em: datetime
    responsavel: str
    resumo: str = ""
    valida_ate: datetime | None = None
    # `registrada_por` é lido e **não** é campo daqui: é o login de quem operou o servidor, e
    # nenhuma saída desta feature identifica integrante da equipe (FR-12404).


def _instante(texto):
    try:
        instante = datetime.fromisoformat(texto)
    except ValueError as erro:
        raise Recusa(FORA_DO_FORMATO) from erro
    if instante.tzinfo is None:
        raise Recusa(FORA_DO_FORMATO)
    return instante


def _campos(conteudo):
    campos = {}
    for linha in conteudo.splitlines():
        linha = linha.strip()
        if not linha or linha.startswith("#"):
            continue
        chave, separador, valor = linha.partition("=")
        if not separador or not chave.strip():
            raise Recusa(FORA_DO_FORMATO)
        campos[chave.strip()] = valor.strip()
    return campos


def ler(diretorio, nome, *, agora) -> Evidencia:
    """Devolve a evidência aceita, ou levanta `Recusa` com o motivo do contrato (§4)."""
    if nome not in NOMES:
        raise ValueError(f"evidência desconhecida: {nome}")
    if not diretorio:
        raise Recusa(NAO_DECLARADO)
    pasta = Path(diretorio)
    if not pasta.is_dir() or not os.access(pasta, os.R_OK | os.X_OK):
        raise Recusa(INACESSIVEL)
    if os.access(pasta, os.W_OK):
        raise Recusa(GRAVAVEL)

    arquivo = pasta / nome
    try:
        estado = os.lstat(arquivo)
    except FileNotFoundError as erro:
        raise Recusa(AUSENTE) from erro
    except OSError as erro:
        raise Recusa(INACESSIVEL) from erro
    # Atalho e arquivo especial: o atalho poderia apontar para fora do diretório declarado.
    if not stat.S_ISREG(estado.st_mode):
        raise Recusa(FORA_DO_FORMATO)
    if os.access(arquivo, os.W_OK):
        raise Recusa(GRAVAVEL)
    if estado.st_size > TAMANHO_MAXIMO:
        raise Recusa(FORA_DO_FORMATO)

    try:
        conteudo = arquivo.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as erro:
        raise Recusa(FORA_DO_FORMATO) from erro
    campos = _campos(conteudo)
    if not campos.get("obtida_em") or not campos.get("responsavel"):
        raise Recusa(FORA_DO_FORMATO)
    obtida_em = _instante(campos["obtida_em"])
    if obtida_em > agora + tolerancias.FOLGA_DO_RELOGIO:
        raise Recusa(DATA_FUTURA)

    valida_ate = None
    if nome == tolerancias.EVIDENCIA_CERTIFICADO:
        if not campos.get("valida_ate"):
            raise Recusa(FORA_DO_FORMATO)
        valida_ate = _instante(campos["valida_ate"])
    return Evidencia(
        nome=nome,
        obtida_em=obtida_em,
        responsavel=campos["responsavel"][:120],
        resumo=campos.get("resumo", "")[:200],
        valida_ate=valida_ate,
    )
