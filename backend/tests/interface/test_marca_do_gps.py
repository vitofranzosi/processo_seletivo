"""A marca do GPS nas molduras dos dois canais (`doc/marca-do-gps.md`, 24/12/2026).

Prende o que uma edição de modelo perderia sem ninguém ver: a logo e o ícone da aba em cada moldura,
a versão certa para o fundo e o nome do produto para quem ouve a tela, já que a imagem não o diz.
"""

import re

import pytest
from django.contrib.staticfiles import finders
from django.urls import reverse

from processo_seletivo.interface.documentacao import PASTA
from tests.interface.conftest import identificar

CLARA = "/static/shared/marca/gps.svg"
ESCURA = "/static/shared/marca/gps-escuro.svg"
SIMBOLO = "/static/shared/marca/gps-simbolo.svg"


def _imagens(corpo):
    return re.findall(r'<img [^>]*src="(/static/shared/marca/[^"?]+)\?v=[0-9a-f]{12}"', corpo)


def _pagina(client, settings, moldura):
    if moldura == "gestao":
        identificar(client, "gestora", ["gestor"])
        return client.get(reverse("interface:lista"))
    if moldura == "404":
        settings.DEBUG = False
        return client.get("/nao-existe-marca/")
    return client.get(reverse(moldura))


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("moldura", "imagens"),
    [
        ("gestao", [CLARA, SIMBOLO]),
        ("interface:identificar", [ESCURA, SIMBOLO]),
        ("portal:vitrine", [CLARA]),
        ("404", [CLARA]),
    ],
)
def test_cada_moldura_leva_a_logo_do_seu_fundo_e_o_icone_da_aba(
    client, settings, seletor_ligado, moldura, imagens
):
    corpo = _pagina(client, settings, moldura).content.decode()

    assert _imagens(corpo) == imagens
    icones = re.findall(r'<link rel="(?:icon|apple-touch-icon)" href="([^"?]+)', corpo)
    assert icones == [
        "/static/shared/marca/favicon.ico",
        SIMBOLO,
        "/static/shared/marca/apple-touch-icon.png",
    ]


@pytest.mark.django_db
def test_o_nome_do_produto_continua_dito_a_quem_ouve_a_barra(client, settings, seletor_ligado):
    """`FR-1700`: na barra o nome por extenso não cabe; o link continua a dizê-lo, e uma vez só."""
    corpo = _pagina(client, settings, "gestao").content.decode()
    link = re.search(r'<a class="marca".*?</a>', corpo, re.S)[0]

    assert re.findall(r'alt="([^"]*)"', link) == ["", ""]
    assert "GPS · Gestão de Processos Seletivos</span> Cefor/Ifes" in link


@pytest.mark.parametrize(
    ("no_sistema", "no_manual"),
    [
        ("gps.svg", "gps.svg"),
        ("gps-escuro.svg", "gps-escuro.svg"),
        ("gps-simbolo.svg", "icone.svg"),
    ],
)
def test_o_manual_leva_a_mesma_marca(no_sistema, no_manual):
    """O manual abre sozinho, sem os estáticos da aplicação, e por isso tem cópias."""
    with open(finders.find(f"shared/marca/{no_sistema}"), "rb") as original:
        assert (PASTA / "assets" / no_manual).read_bytes() == original.read()
