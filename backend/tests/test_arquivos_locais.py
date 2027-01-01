"""O repositório é público, e `*.LOCAL.*` é o nome do que não pode ir para ele.

O `.gitignore` já os recusa; este caso pega o que entrar por `git add -f`, ou antes da regra. Em
01/01/2027, um `git add` da pasta inteira levou um deles ao GitHub.
"""

import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[2]


@pytest.mark.skipif(
    shutil.which("git") is None or not (RAIZ / ".git").exists(), reason="sem o repositório git"
)
def test_nenhum_arquivo_local_esta_versionado():
    lista = subprocess.run(
        ["git", "-C", str(RAIZ), "ls-files", "-z"], capture_output=True, text=True, check=True
    ).stdout.split("\0")
    assert len(lista) > 100, "a lista do git veio vazia, e a conferência não conferiu nada"
    assert [nome for nome in lista if ".LOCAL." in Path(nome).name] == []


def test_o_gitignore_os_recusa():
    assert "*.LOCAL.*" in (RAIZ / ".gitignore").read_text().splitlines()
