"""Mede, na interface real, a concessão de três papéis à mesma pessoa (auditoria de 30/12/2026)."""

import json
import re
import time

from playwright.sync_api import sync_playwright

B = "http://localhost:8297"
S = "/tmp/auditoria/capturas"

medida = {"cliques": 0, "selecoes": 0, "campos_digitados": 0, "caracteres": 0, "paginas": 0, "envios": 0}

with sync_playwright() as p:
    b = p.chromium.launch()
    c = b.new_context(viewport={"width": 1280, "height": 800}, locale="pt-BR", timezone_id="America/Sao_Paulo")
    c.set_default_timeout(8000)
    g = c.new_page()
    contando = {"on": False}

    def carga(frame):
        if contando["on"] and frame == g.main_frame:
            medida["paginas"] += 1

    def req(r):
        if contando["on"] and r.method == "POST" and r.is_navigation_request():
            medida["envios"] += 1

    g.on("framenavigated", carga)
    g.on("request", req)

    def clicar(loc):
        medida["cliques"] += 1
        loc.click()
        g.wait_for_load_state()

    def digitar(loc, texto):
        medida["campos_digitados"] += 1
        medida["caracteres"] += len(texto)
        loc.fill(texto)

    # entrada (não contada)
    g.goto(B + "/gestao/identificar")
    g.get_by_role("button", name=re.compile("conta institucional")).or_(
        g.get_by_role("link", name=re.compile("conta institucional"))
    ).first.click()
    g.get_by_role("link", name=re.compile("Dora Almeida")).click()
    g.wait_for_load_state()
    g.goto(B + "/gestao/acessos")
    g.screenshot(path=f"{S}/atual-01-acessos-da-unidade.png", full_page=True)
    print("LISTA:", g.locator("main").inner_text()[:900])

    contando["on"] = True
    inicio = time.time()
    for n, papel in enumerate(["Elaborador", "Homologador", "Julgador de recursos"], 1):
        clicar(g.get_by_role("link", name=re.compile("Conceder acesso")).first)
        digitar(g.locator("#termo"), "João")
        clicar(g.get_by_role("button", name="Buscar"))
        if n == 1:
            g.screenshot(path=f"{S}/atual-02-buscar-e-escolher-papel.png", full_page=True)
            sel = g.locator("select[name=papel]").first
            print("SELECT multiple?", sel.get_attribute("multiple"), "opções:", sel.locator("option").all_inner_texts())
        medida["selecoes"] += 1
        g.locator("select[name=papel]").first.select_option(label=papel)
        clicar(g.get_by_role("button", name=re.compile("Conferir")).first)
        if n == 1:
            g.screenshot(path=f"{S}/atual-03-conferir.png", full_page=True)
        digitar(g.locator("#motivo"), "Portaria nº 123/2026")
        clicar(g.get_by_role("button", name="Confirmar a concessão"))
        if n == 1:
            g.screenshot(path=f"{S}/atual-04-concedido.png", full_page=True)
    contando["on"] = False
    medida["segundos_do_roteiro"] = round(time.time() - inicio, 1)
    g.screenshot(path=f"{S}/atual-05-tres-papeis.png", full_page=True)
    print("DEPOIS:", g.locator("main").inner_text()[:1500])

    # a página da pessoa
    link = g.get_by_role("link", name=re.compile("João da Silva")).first
    if link.count():
        link.click()
        g.wait_for_load_state()
        g.screenshot(path=f"{S}/atual-06-pessoa-na-unidade.png", full_page=True)
        print("PESSOA:", g.url, g.locator("main").inner_text()[:1500])

    # repetir um papel já concedido: a recusa
    g.goto(B + "/gestao/acessos/conceder")
    g.locator("#termo").fill("João")
    g.get_by_role("button", name="Buscar").click()
    g.locator("select[name=papel]").first.select_option(label="Elaborador")
    g.get_by_role("button", name=re.compile("Conferir")).first.click()
    g.wait_for_load_state()
    g.screenshot(path=f"{S}/atual-07-papel-repetido.png", full_page=True)
    print("REPETIDO:", g.locator("main").inner_text()[:500])
    b.close()

print(json.dumps(medida, ensure_ascii=False))
