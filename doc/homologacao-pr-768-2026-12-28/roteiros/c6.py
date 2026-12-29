from hom import *
from playwright.sync_api import sync_playwright
from foto import contexto
a=gestao(["apoio"],"silvia.moraes"); E="@treinamento.exemplo.test"
alvos={"40-correcao-convocada-que-ja-entregou":"cefor-c12r1p01"+E,"41-correcao-documento-devolvido":"cefor-c26r1p02"+E,"42-correcao-endereco-barrado":"trava1","43-correcao-outra-conta":"tadeu.outro@exemplo.test","44-correcao-caixa-cheia":"dirce.campos@exemplo.test"}
rot={k:links(procurar(a,q))[0] for k,q in alvos.items()}
with sync_playwright() as pw:
    n=pw.chromium.launch()
    for larg in (1280,375,1920):
        x,_=contexto(n,["apoio"],"silvia.moraes",larg,1000); g=x.new_page(); er=[]; g.on("console",lambda m:er.append(m.text) if m.type=="error" else None)
        for k,u in rot.items():
            g.goto(BASE+u)
            s=g.locator(".resposta-sugerida summary")
            if s.count(): s.first.click()
            sobra=g.evaluate("document.documentElement.scrollWidth-innerWidth"); print(larg,k,"rolagem:",sobra,"erros:",er)
            if larg!=1920: g.screenshot(path=str(S/"cap2"/f"{k}-{larg}.jpg"),type="jpeg",quality=80,full_page=False)
        if larg==1280:
            m=g.locator(".mensagens-enviadas"); m.scroll_into_view_if_needed(); m.screenshot(path=str(S/"cap2"/"45-correcao-mensagens-1280.jpg"),type="jpeg",quality=85)
    n.close()
