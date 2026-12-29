"""Afordância do <summary>, teclado, contraste e página de erro."""
from foto import *
nid=sql("select id from identidade_candidateidentity where nome like 'Nádia%'")[0][0]
with sync_playwright() as pw:
    nav=pw.chromium.launch(); c,_=contexto(nav,["gestor"],"gustavo.nogueira",1440); pg=c.new_page(); pg.goto(f"{BASE}{APOIO}pessoas/{nid}")
    print(pg.evaluate("""()=>[...document.querySelectorAll('.mensagens-enviadas summary, .resposta-sugerida summary')].slice(0,1).concat(document.querySelector('.resposta-sugerida summary')).map(s=>{const g=getComputedStyle(s);return [s.innerText.slice(0,40),g.display,g.listStyleType,getComputedStyle(s,'::before').content,getComputedStyle(s,'::after').content,g.cursor]})"""))
    pg.locator(".mensagens-enviadas summary").nth(1).click(); pg.locator(".mensagens-enviadas").screenshot(path=str(S/"cap"/"11-mensagem-aberta-1440.png"))
    pg.locator(".resposta-sugerida summary").first.click(); pg.locator("#titulo-inscricoes").locator("xpath=..").screenshot(path=str(S/"cap"/"12-resposta-1440.png"))
    pg.goto(f"{BASE}{APOIO}pessoas/{nid}?edital=lixo&todos=1"); print("edital=lixo",pg.title(), pg.locator(".passo").count())
    print("outros <details> do GPS com grid?")
    # página de erro real
    sql("revoke select on processos_edital from processo_seletivo_runtime")
    try:
        for L in (375,1440):
            p=nav.new_page(viewport={"width":L,"height":700}); r=p.goto(BASE+"/selecoes/"); print(r.status,p.evaluate("document.documentElement.scrollWidth>innerWidth")); p.screenshot(path=str(S/"cap"/f"13-erro-{L}.png"))
    finally: sql("grant select on processos_edital to processo_seletivo_runtime")
    nav.close()
