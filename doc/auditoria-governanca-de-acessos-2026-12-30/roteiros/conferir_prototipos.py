"""Percorre os dois protótipos num navegador, conta os cliques e grava as capturas.

`uv run python conferir_prototipos.py`, de `backend/` (precisa do grupo `navegador`).
"""

import json
import pathlib

from playwright.sync_api import sync_playwright

AQUI = pathlib.Path(__file__).parent.parent
S = AQUI / "capturas"
erros = []

with sync_playwright() as p:
    b = p.chromium.launch()
    c = b.new_context(viewport={"width": 1280, "height": 800}, locale="pt-BR")
    g = c.new_page()
    g.on("console", lambda m: erros.append(m.text) if m.type == "error" else None)
    g.on("pageerror", lambda e: erros.append(str(e)))
    m = {"cliques": 0, "campos": 0}

    def clicar(loc):
        m["cliques"] += 1
        loc.click()

    def digitar(loc, texto):
        m["campos"] += 1
        loc.fill(texto)

    foto = lambda n: g.screenshot(path=str(S / f"{n}.png"), full_page=True)

    # --- Protótipo 1, Frente A: três papéis a João, numa operação.
    g.goto((AQUI / "prototipo-concessao.html").as_uri())
    foto("proto-a1-lista")
    clicar(g.get_by_role("link", name="Conceder ou alterar acesso"))
    digitar(g.locator("#termo"), "João")
    clicar(g.get_by_role("button", name="Buscar"))
    foto("proto-a2-busca-com-homonimo")
    clicar(g.get_by_role("button", name="Escolher João da Silva, joao.silva@exemplo.test"))
    for papel in ("Elaborador", "Homologador", "Julgador de recursos"):
        clicar(g.get_by_label(papel, exact=True))
    foto("proto-a3-responsabilidades")
    clicar(g.get_by_role("button", name="Conferir alterações"))
    digitar(g.locator("#motivo"), "Portaria nº 123/2026")
    foto("proto-a4-conferir")
    clicar(g.get_by_role("button", name="Confirmar as 3 alterações"))
    foto("proto-a5-gravado")
    assert "3 alterações gravadas juntas" in g.locator("main").inner_text()
    print("TRES PAPEIS, PROTOTIPO:", json.dumps(m))

    # Retirar um e conceder outro, na mesma conferência; com a corrida simulada.
    g.get_by_role("link", name="Alterar as responsabilidades de João da Silva").click()
    g.get_by_label("Julgador de recursos", exact=True).click()
    g.get_by_label("Publicador", exact=True).click()
    foto("proto-a6-incluir-e-retirar")
    g.locator("#pt-corrida").check()
    g.get_by_role("button", name="Conferir alterações").click()
    g.locator("#motivo").fill("Memorando nº 9/2026")
    g.get_by_role("button", name="Confirmar as 2 alterações").click()
    foto("proto-a7-nada-gravado")
    assert "Nada foi gravado" in g.locator("main").inner_text()

    # --- Frente B: a mesma tela, com "onde vale"; e a visão consolidada.
    g.get_by_text("Frente B: unidade ou Processo").click()
    foto("proto-b1-lista")
    g.get_by_role("link", name="Carlos Braga", exact=True).click()
    foto("proto-b2-pessoa-consolidada")
    g.get_by_role("link", name="Alterar as responsabilidades", exact=True).click()
    foto("proto-b3-sem-alcance-escolhido")
    g.get_by_label("Só num Processo").check()
    g.locator("#proc").select_option(label="PS-2027-003 — Professores formadores UAB")
    g.get_by_label("Julgador de recursos", exact=True).click()
    foto("proto-b4-so-num-processo")
    g.get_by_role("button", name="Conferir alterações").click()
    foto("proto-b5-conferir-no-processo")

    # --- Protótipo 2: a página da equipe, nos três cenários.
    g.goto((AQUI / "prototipo-equipe.html").as_uri())
    foto("proto-e1-equipe-permanente")
    g.get_by_role("link", name="Designar: Homologação").or_(g.get_by_text("Quem designa é a administração").first).first.wait_for()
    g.get_by_text("Como a administração de acessos").click()
    g.get_by_role("link", name="Designar: Homologação").click()
    g.locator("#quem").select_option(label="Pedro Lima")
    g.locator("#ato").fill("Portaria nº 140/2026")
    foto("proto-e2-definir-quem-responde")
    g.get_by_role("button", name="Designar", exact=True).click()
    foto("proto-e3-responsavel-definido")
    g.get_by_text("Comissão por portaria").click()
    foto("proto-e4-comissao-por-portaria")
    g.get_by_role("button", name="Retirar João da Silva de Elaboração do Edital").click()
    foto("proto-e5-retirar")
    g.get_by_role("link", name="Cancelar").click()
    g.get_by_role("button", name="Por que Carlos Braga tem acesso").click()
    foto("proto-e6-por-que")
    g.get_by_text("Híbrido").click()
    foto("proto-e7-hibrido")
    g.set_viewport_size({"width": 375, "height": 800})
    foto("proto-e8-celular")
    largura = g.evaluate("document.documentElement.scrollWidth")
    g.goto((AQUI / "prototipo-concessao.html").as_uri())
    g.get_by_role("link", name="Alterar as responsabilidades de Maria Souza").click()
    foto("proto-a8-celular")
    print("LARGURA A 375:", largura, g.evaluate("document.documentElement.scrollWidth"))
    b.close()

print("ERROS:", erros)
