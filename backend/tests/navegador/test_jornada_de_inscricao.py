"""A seção "Jornada de inscrição" num navegador de verdade (266, UX-5500 a UX-5502).

O que só o navegador mede: a barra com a largura certa sob a política de conteúdo, e a página sem
rolagem lateral a 375 px. `NAVEGADOR_CAPTURAS=<pasta>` grava as telas.
"""

from datetime import timedelta
from unittest import mock

import pytest

expect = pytest.importorskip("playwright.sync_api", reason="sem o grupo opcional navegador").expect

from django.urls import reverse  # noqa: E402

from processo_seletivo.inscricoes.models import Inscricao  # noqa: E402
from processo_seletivo.jornada_de_inscricao.models import (  # noqa: E402
    Comeco,
    JornadaDeInscricao,
)
from tests.fixtures.relatorio import REFERENCIA, REFERENCIA_ABERTA, montar_cenario  # noqa: E402
from tests.fixtures.tela_do_navegador import CELULAR, DESKTOP, Tela  # noqa: E402

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def tela(navegador, live_server, settings, request):
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    atual = Tela(navegador, live_server, request.node.name)
    yield atual
    atual.fechar()
    assert atual.violacoes == [], "violação da política de conteúdo no console"


def _medir(edital, agora):
    """O clique de cada inscrição, e vinte e quatro jornadas que pararam antes dela."""
    inscricoes = list(Inscricao.objects.filter(edital=edital).order_by("created_at"))
    comecos = [Comeco.PRIMEIRO_ACESSO] * 3 + [Comeco.INCOMPLETO, Comeco.COMPLETO]
    JornadaDeInscricao.objects.bulk_create(
        JornadaDeInscricao(
            edital=edital,
            perfil_id=i.profile_id,
            pessoa=i.identity_subject,
            comeco=comecos[n % 5],
            ja_identificada=n % 10 == 4,
            clicou_em=i.created_at - timedelta(minutes=(2, 3, 4, 5, 7, 9, 12, 18, 45)[n % 9]),
            movimento_em=i.created_at,
        )
        for n, i in enumerate(inscricoes)
    )
    passos = ("clicou_em", "email_em", "codigo_em", "cadastro_em")
    for quantas, ate, comeco in ((7, 0, ""), (5, 1, ""), (8, 2, comecos[0]), (4, 3, comecos[0])):
        JornadaDeInscricao.objects.bulk_create(
            JornadaDeInscricao(
                edital=edital,
                perfil_id=inscricoes[n % 2].profile_id,
                comeco=comeco,
                movimento_em=agora,
                **dict.fromkeys(passos[: ate + 1], agora),
            )
            for n in range(quantas)
        )


@pytest.mark.parametrize(
    "nome,cenario,agora",
    [
        ("pendente", {}, REFERENCIA),
        ("aberto", {"final": "aberto"}, REFERENCIA_ABERTA),
        # Menos de cinco inscrições ativas (271): a seção traz o motivo antes dos números.
        ("poucas", {"final": "aberto", "maximo": 4}, REFERENCIA_ABERTA),
    ],
)
def test_a_secao_cabe_e_as_barras_dizem_a_coluna(tela, nome, cenario, agora):
    cenario = montar_cenario(**cenario)
    _medir(cenario.edital, agora)
    endereco = tela.servidor.url + reverse(
        "interface:relatorio-do-edital", args=[cenario.edital.id]
    )
    for largura, viewport in (("1280", DESKTOP), ("375", CELULAR)):
        pagina = tela.gestao("gustavo.gestor", ["gestor"], viewport=viewport)
        with mock.patch("django.utils.timezone.now", return_value=agora):
            pagina.goto(endereco)
        secao = pagina.locator(".jornada-de-inscricao")
        expect(secao.get_by_role("heading", name="Jornada de inscrição")).to_be_visible()
        assert pagina.evaluate(
            "document.documentElement.scrollWidth <= document.documentElement.clientWidth"
        )
        barras = secao.locator("rect")
        if largura == "1280":
            total, enviaram = (barras.nth(n).bounding_box()["width"] for n in (0, 5))
            numeros = secao.locator("tbody").first.locator("td.numero:nth-of-type(1)")
            assert enviaram / total == pytest.approx(
                int(numeros.nth(5).inner_text()) / int(numeros.nth(0).inner_text()), abs=0.01
            )
            for detalhe in secao.locator("details").all():
                detalhe.locator("summary").click()
        else:
            expect(barras.first).to_be_hidden()
            tabela = secao.locator(".tabela-rolavel").first
            # O mínimo que a tabela ocupa, e não se ela coube: a fonte do sistema muda de uma
            # máquina para outra, e o que passa justo aqui não cabe ali.
            minima, area = tabela.evaluate(
                """t => {
                  const tabela = t.querySelector('table');
                  tabela.style.width = 'min-content';
                  const minima = tabela.offsetWidth;
                  tabela.style.width = '';
                  return [minima, t.clientWidth];
                }"""
            )
            assert minima <= 0.85 * area, f"coluna cortada: {minima} de {area}"
        secao.scroll_into_view_if_needed()
        tela.capturar(pagina, f"{nome}-{largura}")
        if tela._capturas:
            from pathlib import Path

            secao.screenshot(path=str(Path(tela._capturas) / f"{nome}-{largura}.png"))
