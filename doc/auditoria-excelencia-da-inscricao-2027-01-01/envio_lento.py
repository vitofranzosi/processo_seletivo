"""Toca em Enviar numa conexão com 2,5 s de ida e volta, e olha a tela no meio."""
import pytest
from tests.navegador.test_zz_cenarios import anotar, ate_a_revisao, conectada, edital, fatos, tela  # noqa: F401
pytestmark = pytest.mark.django_db(transaction=True)
def test_enviar_lento(conectada, anotar):  # noqa: F811
    p = conectada()
    ate_a_revisao(p); fatos(p)
    p.locator("#veracidade").check(); p.locator("#ciencia").check()
    cdp = p.context.new_cdp_session(p); cdp.send("Network.enable")
    cdp.send("Network.emulateNetworkConditions", {"offline": False, "latency": 2500, "downloadThroughput": -1, "uploadThroughput": -1})
    p.evaluate("""() => { const t = () => document.querySelector('main').innerText; const a = t(); const i = performance.now();
      localStorage.clear(); setInterval(() => localStorage.setItem('v', JSON.stringify({ms: Math.round(performance.now() - i), igual: t() === a,
      ocupado: Boolean(document.querySelector('[aria-busy=true], button:disabled'))})), 100); }""")
    pedidos = []; p.on("request", lambda r: pedidos.append(1) if r.method == "POST" else None)
    b = p.get_by_role("button", name="Enviar inscrição"); b.scroll_into_view_if_needed(); c = b.bounding_box()
    p.mouse.click(c["x"] + 30, c["y"] + 15); p.mouse.click(c["x"] + 30, c["y"] + 15)
    p.wait_for_url("**/comprovante", timeout=30000)
    anotar("a última coisa que a revisão mostrou, enquanto esperava", p.evaluate("localStorage.getItem('v')"))
    anotar("pedidos com dois toques", len(pedidos))
