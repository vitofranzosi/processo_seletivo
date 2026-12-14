"""O pacote da skill oficial, gerado dos recursos que o GPS usa (183, D-012; FR-8552, FR-8553).

**Gerado, e não mantido à parte.** O zip sai da pasta `recursos/` no momento do download: o esquema
que vai nele é o arquivo que `leitura.py` usa para validar, e a embalagem de referência
(`embalagens/skill/SKILL.md`) é o cabeçalho da plataforma seguido do núcleo — uma instrução só para
todos os fornecedores, e não uma cópia que envelhece em separado.

**Determinístico.** Datas fixas e ordem fixa: o mesmo conteúdo dá o mesmo zip, byte a byte, e o
teste que confere o pacote não depende do relógio.

**Lista literal do que se baixa** (como a Documentação da gestão, D-002 da `105`): o que não está em
`baixaveis()` não é servido.
"""

import io
import zipfile
from functools import lru_cache

from processo_seletivo.editais.importacao import RECURSOS

VERSAO = "1.0.0"
NOME_DO_PACOTE = "skill-gps-edital.zip"
PASTA_NO_PACOTE = "skill-gps-edital"
CABECALHO_DA_EMBALAGEM = RECURSOS / "embalagens" / "skill" / "SKILL.cabecalho.md"
DATA_FIXA = (2026, 12, 10, 0, 0, 0)


def arquivos_dos_recursos():
    """Os arquivos que vão no pacote, na ordem: o que está em `recursos/`, sem o cabeçalho."""
    return sorted(
        caminho
        for caminho in RECURSOS.rglob("*")
        if caminho.is_file()
        and caminho != CABECALHO_DA_EMBALAGEM
        and not caminho.name.startswith(".")
    )


def skill_md() -> str:
    cabecalho = CABECALHO_DA_EMBALAGEM.read_text(encoding="utf-8").rstrip() + "\n\n"
    return cabecalho + (RECURSOS / "NUCLEO.md").read_text(encoding="utf-8")


def _escrever(zip_, nome, dados: bytes):
    info = zipfile.ZipInfo(f"{PASTA_NO_PACOTE}/{nome}", date_time=DATA_FIXA)
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = 0o644 << 16
    zip_.writestr(info, dados)


@lru_cache(maxsize=1)
def zip_da_skill() -> bytes:
    memoria = io.BytesIO()
    with zipfile.ZipFile(memoria, "w") as zip_:
        for caminho in arquivos_dos_recursos():
            _escrever(zip_, caminho.relative_to(RECURSOS).as_posix(), caminho.read_bytes())
        _escrever(zip_, "embalagens/skill/SKILL.md", skill_md().encode("utf-8"))
    return memoria.getvalue()


def baixaveis() -> dict:
    """Nome do download → (bytes, tipo)."""
    return {
        NOME_DO_PACOTE: (zip_da_skill(), "application/zip"),
        "esquema-gps-edital-1.json": (
            (RECURSOS / "esquema.json").read_bytes(),
            "application/schema+json",
        ),
        "exemplo-gps-edital-1.json": (
            (RECURSOS / "exemplos" / "validos" / "curso-com-polos.json").read_bytes(),
            "application/json",
        ),
    }
