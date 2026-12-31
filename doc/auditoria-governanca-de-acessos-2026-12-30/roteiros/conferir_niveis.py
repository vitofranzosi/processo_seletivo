"""Percorre o protótipo dos dois níveis e grava as capturas. `uv run python`, de `backend/`."""
import pathlib
from playwright.sync_api import sync_playwright
A = pathlib.Path(__file__).parent.parent
with sync_playwright() as p:
    b = p.chromium.launch(); g = b.new_page(viewport={"width": 1280, "height": 800}); err = []
    g.on("console", lambda m: err.append(m.text) if m.type == "error" else None); g.on("pageerror", lambda e: err.append(str(e)))
    g.goto((A / "prototipo-dois-niveis.html").as_uri()); f = lambda n: g.screenshot(path=str(A / "capturas" / f"n-{n}.png"), full_page=True)
    f("1-unidade"); g.get_by_role("link", name="PS-2027-001", exact=True).click(); f("2-processo")
    g.get_by_role("link", name="Conceder só neste Processo").click(); g.locator("#termo").fill("lia"); g.get_by_role("button", name="Buscar").click(); g.get_by_role("link", name="Escolher").click()
    g.get_by_label("Elaborador").check(); g.get_by_label("Julgador de recursos").check(); f("3-papeis-no-processo")
    g.get_by_role("button", name="Conferir alterações").click(); g.locator("#motivo").fill("Portaria nº 64/2027"); f("4-conferir"); g.get_by_role("button", name="Confirmar as 2 alterações").click()
    assert "Elaborador, Julgador de recursos" in g.locator("main").inner_text()
    g.get_by_role("link", name="PS-2027-002", exact=True).click(); assert "Lia Moura" not in g.locator("table").inner_text()
    g.get_by_role("link", name="PS-2027-001", exact=True).click(); g.get_by_role("link", name="Lia Moura", exact=True).click(); f("5-pessoa")
    g.get_by_role("link", name="Processos Seletivos", exact=True).click(); f("6-equipe-do-processo")
    g.get_by_text("Gestora", exact=True).click(); assert "peça à administração de acessos" in g.locator("main").inner_text()
    assert g.get_by_role("link", name="Alterar os papéis de Ana Costa").count() == 0
    g.set_viewport_size({"width": 375, "height": 800}); print("largura", g.evaluate("document.documentElement.scrollWidth"), "erros", err); b.close()
