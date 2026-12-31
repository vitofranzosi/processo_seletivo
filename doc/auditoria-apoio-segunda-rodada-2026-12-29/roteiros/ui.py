import json
from playwright.sync_api import sync_playwright
from hom import *
def nid(q,pap="apoio"):
    n=gestao([pap],"silvia.moraes"); return [x for x in links(procurar(n,q)) if "pessoas/" in x][0]
if __name__=="__main__":
    alvo={"c11-01":"Alice Treinamento C11","c09-05":"Estela Treinamento C09","nadia":"nadia.nova@exemplo.test","valentina":"valentina.escala@exemplo.test","c26-03":"Cecília Treinamento C26","c12-02":"Bernardo Treinamento C12","c16-03":"Cecília Treinamento C16","c18-02":"Bernardo Treinamento C18","c24-03":"Cecília Treinamento C24"}
    with sync_playwright() as p:
        b=p.chromium.launch(); n=gestao(["apoio"],"silvia.moraes"); x=b.new_context(viewport={"width":1366,"height":768},locale="pt-BR"); x.add_cookies([{"name":k.name,"value":k.value,"url":BASE} for k in n.jar]); g=x.new_page()
        for k,q in alvo.items():
            u=nid(q); g.goto(BASE+u); g.screenshot(path=f"{S}/cap/atual-{k}.png"); g.screenshot(path=f"{S}/cap/atual-{k}-inteira.png",full_page=True)
            m=g.evaluate("()=>({altura:document.documentElement.scrollHeight,h2:[...document.querySelectorAll('main h2')].map(h=>[h.textContent.trim(),Math.round(h.getBoundingClientRect().top+scrollY)]),itens:document.querySelectorAll('main li').length})")
            print(k,u[-36:],json.dumps(m,ensure_ascii=False))
        g.goto(BASE+APOIO); g.screenshot(path=f"{S}/cap/atual-procura.png")
        b.close()
