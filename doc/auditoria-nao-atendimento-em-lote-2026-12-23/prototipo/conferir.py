"""Mede, percorre e captura o protótipo. Uso: uv run python conferir.py (com o Playwright do grupo `navegador`)."""
import pathlib
from playwright.sync_api import sync_playwright
D = pathlib.Path(__file__).parent.parent
URL = f"file://{D}/prototipo.html#"
MEDIR = """()=>{const y=e=>e?Math.round(e.getBoundingClientRect().top+scrollY):null,b=document.querySelector('#registrar'),m=document.querySelector('.moldura');
return {pagina:document.documentElement.scrollHeight-document.querySelector('.proto').offsetHeight,tabela:m&&m.offsetHeight,linhas:m&&m.querySelectorAll('tbody tr').length,palavras:m&&m.innerText.split(/\\s+/).length,
botaoNaJanela:b&&b.getBoundingClientRect().bottom<=innerHeight,painel:document.querySelector('.painel')?.scrollHeight,rolaLado:m&&m.scrollWidth>m.clientWidth+1,transborda:document.documentElement.scrollWidth>innerWidth}}"""
with sync_playwright() as p:
    n = p.chromium.launch()
    g = n.new_page(viewport={"width": 1440, "height": 900})
    erros = []
    medir_sem_barra = True  # a barra escura é do protótipo, e não da tela
    g.on("pageerror", lambda e: erros.append(str(e)))
    g.on("console", lambda m: erros.append(m.text) if m.type == "error" else None)

    def abrir(h, w=1440, a=900):
        g.set_viewport_size({"width": w, "height": a}); g.goto("about:blank"); g.goto(URL + h); medir_sem_barra and g.evaluate("document.querySelector('.proto').style.display='none'")

    for w, a in ((1440, 900), (1280, 800), (768, 1024), (375, 812)):
        for h in ("tela=lote", "tela=lote&n=50", "tela=lote&n=100", "tela=lote&ex=mista", "tela=lote&alt=A", "tela=lote&alt=A&n=100", "tela=quadro",
                  "tela=quadro&ex=mista", "tela=quadro&ex=11", "tela=quadro&ex=11&alt=A", "tela=quadro&alt=C", "tela=quadro&g=lote", "tela=comparar"):
            abrir(h, w, a); print(w, h, g.evaluate(MEDIR))
    abrir("tela=lote&n=100"); g.mouse.wheel(0, 2500); g.wait_for_timeout(200)
    print("100, rolado: botão na janela?", g.evaluate("document.querySelector('#registrar').getBoundingClientRect().bottom<=innerHeight"),
          "cabeçalho fixo?", g.evaluate("Math.round(document.querySelector('.lote thead th').getBoundingClientRect().top)"))
    # O percurso
    abrir(""); g.click("thead .ligacao >> nth=0"); print("filtro:", g.inner_text("[role=status]"))
    g.click("#limpar"); g.select_option("#req", "COMECADO"); print("requerimento:", g.inner_text("[role=status]"))
    g.click("#limpar"); g.select_option("#ent", "parte"); print("parte:", g.inner_text("[role=status]"))
    g.click("#limpar"); g.click(".passos button:has-text('Decidir o caso')"); print("passo:", g.inner_text("[role=status]"))
    g.click("tbody .acao >> nth=0"); print("pessoa:", g.inner_text("h1")); g.click("text=Voltar à lista"); print("volta:", g.inner_text("[role=status]"))
    g.click(".grupos button:has-text('Sem nenhum envio')"); g.click("text=Conferir o não atendimento das 15"); g.click(".painel summary")
    g.fill("#comp", "Dúvidas: selecao@exemplo.test."); g.click("#atualizar"); print("texto:", g.inner_text("blockquote")[-60:])
    g.click("#registrar"); print("depois:", g.inner_text(".sucesso"), "|", g.inner_text(".grupos").replace("\n", " "))
    print("erros:", erros)
    for nome, h, w, a in (("B-lote", "tela=lote", 1440, 900), ("A-lote", "tela=lote&alt=A", 1440, 900), ("B-quadro", "tela=quadro&pag=3", 1440, 900), ("C-quadro", "tela=quadro&alt=C&pag=3", 1440, 900),
                          ("A-quadro-11", "tela=quadro&ex=11&alt=A&pag=3", 1440, 900), ("B-quadro-11", "tela=quadro&ex=11&pag=3", 1440, 900), ("B-lote-100", "tela=lote&n=100", 1440, 900),
                          ("B-quadro-mista", "tela=quadro&ex=mista&pag=3", 1440, 900), ("B-lote-mista", "tela=lote&ex=mista", 1440, 900), ("B-lote-375", "tela=lote", 375, 812), ("B-quadro-375", "tela=quadro&pag=3", 375, 812)):
        abrir(h, w, a); g.evaluate("document.querySelector('.proto').remove()")
        if nome == "B-quadro-375": g.evaluate("document.querySelector('.moldura').scrollIntoView()")
        if nome.startswith(("A-quadro", "B-quadro", "C-quadro")) and w > 400: g.evaluate("window.scrollTo(0, 230)")
        if nome == "B-lote-100": g.mouse.wheel(0, 2000); g.wait_for_timeout(200)
        g.screenshot(path=D / "capturas" / f"{nome}.png")
    n.close()
