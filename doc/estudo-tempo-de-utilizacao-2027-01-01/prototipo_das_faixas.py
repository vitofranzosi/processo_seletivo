"""O protótipo das faixas dentro do relatório de verdade, com **dados fictícios** (não é teste).

Abre o Relatório do Edital no navegador, troca o bloco dos tempos pelo desenho proposto e fotografa.
Nada muda no produto. Copie para `backend/tests/navegador/` e rode com `NAVEGADOR_CAPTURAS=<pasta>`.
"""

import math
import os
import random
from pathlib import Path
from unittest import mock

import pytest

pytest.importorskip("playwright.sync_api")

from django.urls import reverse  # noqa: E402

from tests.fixtures.relatorio import REFERENCIA, montar_cenario  # noqa: E402
from tests.fixtures.tela_do_navegador import CELULAR, DESKTOP, Tela  # noqa: E402
from tests.navegador.test_jornada_de_inscricao import _medir  # noqa: E402

pytestmark = pytest.mark.django_db(transaction=True)
FAIXAS = [
    ("Até 2 minutos", 120),
    ("Até 3 minutos", 180),
    ("Até 5 minutos", 300),
    ("Até 10 minutos", 600),
    ("Até 15 minutos", 900),
    ("Até 30 minutos", 1800),
    ("Até 1 hora", 3600),
    ("Até 24 horas", 86400),
]


def pessoa(r, nova):
    """A mesma suposição de `simulacao_das_faixas.py`."""
    tempo = (111 if nova else 51) * r.lognormvariate(math.log(2.5), 0.45)
    tempo += r.uniform(10, 60) if nova else 0
    sorte = r.random()
    if sorte < 0.12:
        tempo += r.uniform(3, 40) * 60
    elif sorte < 0.20:
        tempo += r.uniform(1, 10) * 3600
    elif sorte < 0.25:
        tempo += r.uniform(20, 90) * 3600
    return tempo


def desenho():
    r = random.Random(7)
    novas, antigas = [pessoa(r, True) for _ in range(120)], [pessoa(r, False) for _ in range(80)]
    todas = novas + antigas

    def quantos(grupo, limite):
        return sum(t <= limite for t in grupo)

    def parte(grupo, limite):
        return f"{100 * quantos(grupo, limite) / len(grupo):.0f}%"

    linhas = "".join(
        f'<tr><th scope="row">{nome}</th><td class="numero">{quantos(todas, s)}</td>'
        f'<td class="barra-da-jornada"><svg viewBox="0 0 100 14" preserveAspectRatio="none" '
        f'aria-hidden="true"><rect width="{100 * quantos(todas, s) / len(todas):.1f}" height="14"/>'
        f'</svg></td><td class="numero">{parte(todas, s)}</td>'
        f'<td class="numero do-total">{parte(novas, s)}</td>'
        f'<td class="numero do-total">{parte(antigas, s)}</td></tr>'
        for nome, s in FAIXAS
    )
    metade = math.ceil(sorted(todas)[len(todas) // 2] / 60)
    alem = len(todas) - quantos(todas, 86400)
    return f"""
<p class="nota"><strong>Protótipo, com dados fictícios.</strong></p>
<h3>Quanto tempo leva para se inscrever</h3>
<p><strong>{parte(todas, 300)} das jornadas concluídas chegaram ao envio em até 5 minutos, e
{parte(todas, 900)}, em até 15.</strong> Metade levou até {metade} minutos.</p>
<div class="tabela-rolavel"><table class="tabela">
<thead><tr><th scope="col">Do clique ao envio</th><th scope="col" class="numero">Jornadas</th>
<th scope="col" class="barra-da-jornada"></th><th scope="col" class="numero">Das concluídas</th>
<th scope="col" class="numero do-total">Primeiro acesso</th>
<th scope="col" class="numero do-total">Já tinha cadastro</th></tr></thead>
<tbody>{linhas}</tbody></table></div>
<p class="nota">Cada linha inclui as anteriores. Outras {alem} levaram mais de 24 horas.
O tempo é o do relógio, com todas as pausas. Não inclui a leitura do Edital antes do clique.</p>
"""


@pytest.fixture
def tela(navegador, live_server, settings, request):
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    atual = Tela(navegador, live_server, request.node.name)
    yield atual
    atual.fechar()


def test_prototipo(tela):
    edital = montar_cenario().edital
    _medir(edital, REFERENCIA)
    for largura, viewport in (("1280", DESKTOP), ("375", CELULAR)):
        pagina = tela.gestao("gustavo.gestor", ["gestor"], viewport=viewport)
        with mock.patch("django.utils.timezone.now", return_value=REFERENCIA):
            pagina.goto(
                tela.servidor.url + reverse("interface:relatorio-do-edital", args=[edital.id])
            )
        pagina.evaluate(
            """html => {
              const secao = document.querySelector('.jornada-de-inscricao');
              const bloco = document.createElement('div');
              bloco.id = 'prototipo';
              bloco.className = 'jornada-de-inscricao';
              bloco.innerHTML = html;
              secao.replaceChildren(bloco);
            }""",
            desenho(),
        )
        assert pagina.evaluate(
            "document.documentElement.scrollWidth <= document.documentElement.clientWidth"
        )
        pagina.evaluate(
            "document.querySelectorAll('header').forEach(h => h.style.position='static')"
        )
        destino = Path(os.environ["NAVEGADOR_CAPTURAS"]) / f"prototipo-faixas-{largura}.png"
        pagina.locator("#prototipo").screenshot(path=str(destino))
