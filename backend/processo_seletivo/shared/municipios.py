"""Os municípios do Brasil, por estado (205, FR-10913, D-004).

**Fonte**: IBGE, API de localidades (servicodados.ibge.gov.br, `/api/v1/localidades/municipios`),
lida em 22/12/2026: 27 estados e 5.571 municípios. A lista viaja com o sistema porque a inscrição
não pode depender de serviço externo no último dia do prazo (FR-10915). Município muda raramente —
o último nasceu em 2025 —, e atualizar o arquivo é manutenção: a inscrição enviada guarda o nome e o
código do dia do envio, e não relê esta lista.

**O arquivo é estático de propósito**: o mesmo que o servidor confere é o que o navegador baixa para
sugerir. Duas cópias divergiriam no dia em que uma fosse atualizada.
"""

import json
import re
import unicodedata
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

ARQUIVO = Path(__file__).resolve().parent / "static" / "shared" / "municipios.json"


@dataclass(frozen=True)
class Municipio:
    codigo_ibge: str
    nome: str
    uf: str

    @property
    def rotulo(self):
        return f"{self.nome}/{self.uf}"


def normalizado(nome) -> str:
    """O nome para comparar: só letras e números, sem acento, caixa, espaço nem sinal.

    Quem digita "Machadinho D Oeste" ou "Guajara Mirim" escreveu o nome do município, e recusá-lo
    por um apóstrofo ou um hífen seria cobrar ortografia de quem se inscreve. A suíte confere que,
    com isso, nenhum estado passa a ter dois nomes iguais. `municipio.js` normaliza do mesmo jeito.
    """
    sem_acento = (
        unicodedata.normalize("NFKD", str(nome or "")).encode("ascii", "ignore").decode("ascii")
    )
    return re.sub(r"[^a-z0-9]", "", sem_acento.lower())


@lru_cache(maxsize=1)
def _lista():
    estados = json.loads(ARQUIVO.read_text(encoding="utf-8"))["estados"]
    nomes = tuple((estado["uf"], estado["nome"]) for estado in estados)
    indice = {
        estado["uf"]: {
            normalizado(nome): Municipio(codigo, nome, estado["uf"])
            for codigo, nome in estado["municipios"]
        }
        for estado in estados
    }
    return nomes, indice


def estados():
    """Os 27 pares `(sigla, nome por extenso)`, em ordem alfabética do nome."""
    return _lista()[0]


def nome_do_estado(uf) -> str:
    return dict(estados()).get(uf, "")


def encontrar(uf, nome) -> Municipio | None:
    """O município daquele estado com aquele nome, ou `None`.

    Sem palpite: nome parecido não é nome igual, e gravar o município errado no lugar de recusar
    seria pior do que pedir a correção.
    """
    return _lista()[1].get(str(uf or "").strip().upper(), {}).get(normalizado(nome))
