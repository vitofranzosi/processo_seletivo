"""A integração com o ifes-ads é **ponta**, e isto é prova de import — não de texto (210, D-013).

**O app `integracao_ifes_ads` lê os atos gravados e ninguém o lê de volta.** É a garantia de que a
integração não entra no caminho de nenhum ato do GPS (`FR-11400`): se algum dia um app de domínio
importar a integração, é sinal de que alguém passou a chamá-la de dentro de um ato — e uma falha do
ifes-ads voltaria a poder desfazer uma inscrição. O envio sai só pelo processo agendado.

**E só o cliente fala com a rede.** O resto da integração descobre, monta e registra; se outro
módulo passar a importar a rede, o envio ganhou uma segunda porta, sem a assinatura e sem a
classificação do contrato.
"""

import ast
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1] / "processo_seletivo"
APP = "integracao_ifes_ads"

APPS = sorted(
    caminho.name
    for caminho in RAIZ.iterdir()
    if caminho.is_dir() and (caminho / "__init__.py").exists() and caminho.name != APP
)

DA_REDE = ("requests", "httpx", "urllib", "http.client", "socket", "aiohttp")


def modulos(app):
    return [
        caminho
        for caminho in (RAIZ / app).rglob("*.py")
        if "migrations" not in caminho.parts and "__pycache__" not in caminho.parts
    ]


def importados(caminho):
    """Os módulos que este arquivo importa — inclusive os importados dentro de função."""
    arvore = ast.parse(caminho.read_text(encoding="utf-8"))
    nomes = set()
    for no in ast.walk(arvore):
        if isinstance(no, ast.Import):
            nomes.update(alias.name for alias in no.names)
        elif isinstance(no, ast.ImportFrom) and no.module:
            nomes.add(no.module)
    return nomes


@pytest.mark.parametrize("app", APPS)
def test_nenhum_app_importa_a_integracao(app):
    culpados = {
        str(caminho.relative_to(RAIZ)): sorted(nome for nome in importados(caminho) if APP in nome)
        for caminho in modulos(app)
    }
    culpados = {arquivo: nomes for arquivo, nomes in culpados.items() if nomes}
    assert culpados == {}, (
        f"{app} passou a importar `{APP}`: a integração deixou de ser ponta e pode entrar no "
        f"caminho de um ato do GPS (FR-11400) — {culpados}"
    )


def test_so_o_cliente_fala_com_a_rede():
    portas = sorted(
        str(caminho.relative_to(RAIZ / APP)).replace("\\", "/")
        for caminho in modulos(APP)
        if any(
            nome == alvo or nome.startswith(f"{alvo}.")
            for nome in importados(caminho)
            for alvo in DA_REDE
        )
    )
    assert portas == ["infrastructure/cliente.py"], portas
