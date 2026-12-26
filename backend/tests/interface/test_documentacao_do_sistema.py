"""A Visão do Sistema servida pela gestão (105).

O manual é mantido por PRs de documentação, que não passam por aqui (`#341` é um). Por isso os dois
guardiões do fim leem o `index.html` do disco, e não um recorte fixo: um arquivo novo que o manual
passe a pedir, ou um `<script>` embutido que volte, reprovam a suíte antes de virar tela sem estilo
e sem erro no servidor — a CSP só se queixa no console do navegador.
"""

from functools import cache
from html.parser import HTMLParser
from urllib.parse import urlsplit

import pytest
from django.urls import reverse

from processo_seletivo.interface import documentacao
from processo_seletivo.shared.politica_de_conteudo import CABECALHO, POLITICA
from tests.interface.conftest import identificar

INICIO = reverse("interface:documentacao")

# O manual cita o código pelo endereço do repositório, e não por `../../`, que só abre do disco.
REPOSITORIO = "https://github.com/vitofranzosi/processo_seletivo/"
RAIZ_DO_REPOSITORIO = documentacao.PASTA.parent.parent


def arquivo(caminho):
    return reverse("interface:documentacao-arquivo", args=[caminho])


class _Marcacao(HTMLParser):
    """As referências locais do manual e o que nele a política de conteúdo recusaria."""

    def __init__(self):
        super().__init__()
        self.referencias = []
        self.links = []
        self.embutidos = []
        self._em_script_sem_src = False

    def handle_starttag(self, tag, attrs):
        atributos = dict(attrs)
        if tag == "style":
            self.embutidos.append("<style>")
        if tag == "script" and "src" not in atributos:
            self.embutidos.append("<script> sem src")
        for nome, valor in attrs:
            if nome == "style":
                self.embutidos.append(f'<{tag} style="{valor}">')
            elif nome.startswith("on"):
                self.embutidos.append(f"<{tag} {nome}>")
            elif nome in ("src", "href") and valor:
                if valor.startswith(("data:", "javascript:")):
                    self.embutidos.append(f'<{tag} {nome}="{valor[:40]}…">')
                elif tag in ("link", "script", "img") and not urlsplit(valor).scheme:
                    self.referencias.append(valor)
                elif tag == "a":
                    self.links.append(valor)


@cache
def _marcacao():
    leitor = _Marcacao()
    leitor.feed((documentacao.PASTA / "index.html").read_text())
    return leitor


# ---- a porta ---------------------------------------------------------------------------------


@pytest.mark.django_db
def test_sem_identidade_leva_a_identificacao_e_volta_ao_manual(client, seletor_ligado):
    """`FR-2902`: a mesma porta das outras telas, com o manual como destino de volta."""
    resposta = client.get(INICIO)

    assert resposta.status_code == 302
    assert resposta["Location"].startswith(reverse("interface:identificar"))
    assert "proximo=%2Fgestao%2Fdocumentacao%2F" in resposta["Location"]


@pytest.mark.django_db
@pytest.mark.integration
@pytest.mark.parametrize("papeis", [[], ["elaborador"], ["gestor"]], ids=["so-vinculo", "e", "g"])
def test_toda_identidade_le_o_manual_sob_a_politica(client, seletor_ligado, papeis):
    """`FR-2902`, `FR-2904`, `D-001`: quem só tem vínculo também lê, e o HTML vai sob a CSP."""
    identificar(client, "pessoa.qualquer", papeis)

    resposta = client.get(INICIO)

    assert resposta.status_code == 200
    assert resposta["Content-Type"] == "text/html; charset=utf-8"
    assert resposta[CABECALHO] == POLITICA
    assert b"<title>Vis\xc3\xa3o do Sistema" in resposta.content


@pytest.mark.django_db
@pytest.mark.parametrize(
    "caminho",
    [
        "CHANGELOG-2026-10.md",
        "assets/nao-existe.css",
        "../../backend/config/settings/base.py",
        "assets/../index.html",
    ],
)
def test_arquivo_fora_da_lista_e_inexistente(client, seletor_ligado, caminho):
    """`FR-2903`, `SC-993`, `D-002`: a pasta não é servida, e caminho que sai dela também não."""
    identificar(client, "gustavo.gestor", ["gestor"])

    assert client.get(arquivo(caminho)).status_code == 404


@pytest.mark.django_db
def test_sem_a_pasta_o_manual_nao_existe_e_nao_e_erro(
    client, seletor_ligado, monkeypatch, tmp_path
):
    """225, `FR-12702`: a implantação que não levou `docs/visao-sistema`."""
    monkeypatch.setattr(documentacao, "PASTA", tmp_path / "ausente")
    identificar(client, "gustavo.gestor", ["gestor"])

    assert client.get(INICIO).status_code == 404


@pytest.mark.django_db
def test_o_manual_nao_aceita_outro_metodo(client, seletor_ligado):
    identificar(client, "gustavo.gestor", ["gestor"])

    assert client.post(INICIO).status_code == 405


# ---- os guardiões do manual ------------------------------------------------------------------


@pytest.mark.django_db
def test_todo_arquivo_que_o_manual_pede_esta_na_lista_e_abre(client, seletor_ligado):
    """`FR-2903`, `SC-991`: um `assets/` novo no manual sem entrada na lista seria um 404 calado."""
    identificar(client, "gustavo.gestor", ["gestor"])
    referencias = _marcacao().referencias

    assert referencias, "o leitor não achou referência nenhuma — o manual mudou de forma?"
    for referencia in referencias:
        assert referencia in documentacao.ARQUIVOS, referencia
        resposta = client.get(arquivo(referencia))
        assert resposta.status_code == 200, referencia
        assert resposta["Content-Type"] == documentacao.ARQUIVOS[referencia]


def test_nada_no_manual_e_embutido():
    """`FR-2904`, `SC-992`: `style-src` e `script-src` só da própria origem, e `img-src` também."""
    assert _marcacao().embutidos == []


def test_o_voltar_do_manual_leva_ao_inicio_da_gestao():
    """`FR-2905`, `D-004`: relativo, para valer sob qualquer prefixo em que a gestão estiver."""
    pagina = (documentacao.PASTA / "index.html").read_text()

    assert '<a class="voltar-a-gestao" href="../">' in pagina
    assert reverse("interface:lista") == INICIO.removesuffix("documentacao/")


def test_nenhum_link_do_manual_sai_da_pasta_servida():
    """`FR-2903`, `D-002`: o relativo que sai da pasta abre do disco e responde 404 na gestão.

    Os 59 `../../backend/…` do manual valiam com a página aberta do repositório e caíam fora de
    `/gestao/documentacao/` (13/11). O código vai pelo endereço absoluto do repositório; relativo,
    só a âncora, o voltar à gestão e o que a lista serve.
    """
    fora = [
        link
        for link in _marcacao().links
        if not urlsplit(link).scheme
        and not link.startswith("#")
        and link != "../"
        and link not in documentacao.ARQUIVOS
    ]

    assert fora == []


def test_todo_link_do_manual_para_o_repositorio_aponta_para_o_que_existe():
    """Os links seguem a `main`: um arquivo movido sem acertar o manual vira 404 no GitHub.

    Conferir aqui é conferir o que a `main` terá quando o PR entrar, porque a árvore da suíte é a do
    PR. `blob` pede arquivo e `tree` pede pasta, como o GitHub.
    """
    links = [link for link in _marcacao().links if link.startswith(REPOSITORIO)]

    assert links, "o manual deixou de citar o repositório — o prefixo mudou?"
    errados = []
    for link in links:
        tipo, ramo, caminho = (
            urlsplit(link).path.removeprefix(urlsplit(REPOSITORIO).path).split("/", 2)
        )
        alvo = RAIZ_DO_REPOSITORIO / caminho
        existe = alvo.is_file() if tipo == "blob" else tipo == "tree" and alvo.is_dir()
        if ramo != "main" or not existe:
            errados.append(link)

    assert errados == []
