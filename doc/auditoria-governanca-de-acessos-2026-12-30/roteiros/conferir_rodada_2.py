"""Percorre os protótipos da 2ª rodada num navegador, conta os cliques e grava as capturas.

`uv run python conferir_rodada_2.py`, de `backend/` (precisa do grupo `navegador`).
"""

import json
import pathlib

from playwright.sync_api import sync_playwright

AQUI = pathlib.Path(__file__).parent.parent
S = AQUI / "capturas"
erros = []

with sync_playwright() as p:
    b = p.chromium.launch()
    c = b.new_context(viewport={"width": 1280, "height": 900}, locale="pt-BR")
    g = c.new_page()
    g.on("console", lambda m: erros.append(m.text) if m.type == "error" else None)
    g.on("pageerror", lambda e: erros.append(str(e)))
    foto = lambda n: g.screenshot(path=str(S / f"{n}.png"), full_page=True)
    m = {"cliques": 0, "campos": 0}

    def clicar(loc):
        m["cliques"] += 1
        loc.click()

    # --- A equipe: uma pessoa nova, com comissão, duas responsabilidades e uma Etapa, de uma vez.
    g.goto((AQUI / "prototipo-equipe-rodada-2.html").as_uri())
    foto("r2-e1-comissao-por-portaria")
    clicar(g.get_by_role("link", name="Adicionar pessoas"))
    clicar(g.get_by_label("Bruno Farias"))
    clicar(g.get_by_role("button", name="Incluir na tabela"))
    clicar(g.get_by_role("link", name="Participação de Bruno Farias, bruno.farias@exemplo.test"))
    painel = g.locator("#painel")
    clicar(painel.get_by_label("Elabora", exact=True))
    clicar(painel.get_by_label("Julga recursos", exact=True))
    clicar(painel.get_by_label("Análise documental", exact=True))
    foto("r2-e2-uma-pessoa-tudo-de-uma-vez")
    clicar(painel.get_by_role("link", name="Pronto"))
    foto("r2-e3-mudancas-por-salvar")
    clicar(g.get_by_role("button", name="Conferir atribuições"))
    foto("r2-e4-conferir")
    clicar(g.get_by_role("button", name="Gravar as 4 mudanças"))
    assert "4 mudanças gravadas juntas" in g.locator("main").inner_text()
    print("UMA PESSOA, QUATRO ATRIBUICOES:", json.dumps(m))

    # --- Pela responsabilidade: duas pessoas para publicar, de uma vez.
    m.update(cliques=0)
    clicar(g.get_by_role("link", name="Escolher várias pessoas para: publica"))
    painel = g.locator("#painel")
    clicar(painel.get_by_label("Ana Costa"))
    clicar(painel.get_by_label("Lia Moura"))
    foto("r2-e5-por-responsabilidade")
    clicar(painel.get_by_role("link", name="Pronto"))
    clicar(g.get_by_role("button", name="Conferir atribuições"))
    clicar(g.get_by_role("button", name="Gravar as 2 mudanças"))
    assert "equipe pronta" in g.locator("main").inner_text()
    print("UMA RESPONSABILIDADE, DUAS PESSOAS:", json.dumps(m))
    foto("r2-e6-equipe-pronta")

    # --- Quem preside não escolhe quem a controla.
    g.get_by_text("Quem preside").click()
    assert g.get_by_label("Ana Costa responde por: homologa").is_disabled()
    assert g.get_by_label("Ana Costa responde por: elabora").is_enabled()
    assert g.get_by_label("João da Silva responde por: elabora").is_disabled()  # ninguém designa a si
    foto("r2-e7-quem-preside")

    # --- Equipe permanente: quem vem da unidade não precisa ser incluído.
    g.get_by_text("Gestora, fora da comissão").click()
    g.get_by_text("Equipe permanente").click()
    foto("r2-e8-equipe-permanente")
    g.get_by_role("button", name="Mostrar 8 pessoas que já podem").click()
    g.get_by_label("Pedro Lima responde por: homologa").check()
    foto("r2-e9-definir-quem-responde")
    g.get_by_role("link", name="Responsabilidades", exact=True).click()
    foto("r2-e10-vista-responsabilidades")
    g.set_viewport_size({"width": 375, "height": 800})
    g.get_by_role("link", name="Pessoas", exact=True).click()
    foto("r2-e11-celular")
    larguras = [g.evaluate("document.documentElement.scrollWidth")]
    g.set_viewport_size({"width": 1280, "height": 900})

    # --- Da portaria ao primeiro Edital.
    m.update(cliques=0)
    g.goto((AQUI / "prototipo-constituicao.html").as_uri())
    foto("r2-c1-processo-e-ato")
    clicar(g.get_by_role("button", name="Continuar: a equipe"))
    clicar(g.get_by_role("button", name="Ler a lista"))
    g.get_by_label("Participação de João da Silva na comissão").select_option("presidente")
    m["cliques"] += 1
    for rotulo in ("João da Silva: elabora", "Pedro Lima: homologa", "Carlos Braga: julga recursos"):
        clicar(g.get_by_label(rotulo))
    g.get_by_label("Participação de Pedro Lima na comissão").select_option("")
    g.get_by_label("Participação de Carlos Braga na comissão").select_option("")
    m["cliques"] += 2
    foto("r2-c2-equipe")
    clicar(g.get_by_role("button", name="Conferir"))
    foto("r2-c3-conferir")
    clicar(g.get_by_role("button", name="Criar o Processo e gravar a equipe"))
    foto("r2-c4-pronto")
    assert "designada a você neste Processo" in g.locator("main").inner_text()
    print("DA PORTARIA AO EDITAL EM ELABORACAO:", json.dumps(m))
    g.set_viewport_size({"width": 375, "height": 800})
    larguras.append(g.evaluate("document.documentElement.scrollWidth"))
    g.set_viewport_size({"width": 1280, "height": 900})

    # --- A concessão, lida por responsabilidade.
    g.goto((AQUI / "prototipo-concessao.html").as_uri())
    g.get_by_role("link", name="Por responsabilidade").click()
    foto("r2-a1-por-responsabilidade")
    b.close()

print("LARGURAS A 375:", larguras)
print("ERROS:", erros)
