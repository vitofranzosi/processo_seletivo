"""Todo tutorial da release se pratica no seu cenário, como em produção (203, FR-10711, FR-10712).

Um caso por tutorial, cada um com o seu cenário montado (dois no mesmo banco colidem). Com o
catálogo da release vazio, o caso único diz isso e passa (FR-10718) — e não vira um teste pulado,
que contaria na repartição dos pulados do `CLAUDE.md` sem ser deliberado.
"""

import pytest

from processo_seletivo.guia import catalogo
from tests.guia import conferencia, producao
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.integration, pytest.mark.django_db]

RELEASE = catalogo.ler(catalogo.ARQUIVO.read_text(encoding="utf-8"))


@pytest.mark.parametrize("tutorial", RELEASE or [None], ids=lambda t: t.id if t else "vazio")
def test_o_tutorial_da_release_confere_no_seu_cenario(
    tutorial, client, cenario, settings, monkeypatch
):
    if tutorial is None:
        assert catalogo.tutoriais() == ()
        return
    edital = cenario(tutorial.cenario)
    producao.como_em_producao(settings, monkeypatch)
    assert conferencia.nas_telas(client, tutorial, edital, identificar) == []
