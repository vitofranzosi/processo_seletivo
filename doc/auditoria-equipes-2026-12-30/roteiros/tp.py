from playwright.sync_api import sync_playwright
import re
U="file:///tmp/auditoria-equipes/proto/index.html"
with sync_playwright() as p:
    b=p.chromium.launch(); c=b.new_context(viewport={"width":1280,"height":800}); c.set_default_timeout(4000); g=c.new_page()
    g.on("pageerror",lambda e:print("ERRO JS",e)); cl=[0,0]
    def k(l): cl[0]+=1; l.click(); g.wait_for_timeout(50)
    def bt(t,ex=False): return g.get_by_role("button",name=t,exact=ex)
    def lk(t): return g.locator("main").get_by_role("link",name=t)
    def achar(i,t,nome): cl[1]+=1; g.locator("#"+i).press_sequentially(t); k(g.locator(".sug button").filter(has_text=nome))
    def foto(n): g.screenshot(path=f"capproto/{n}.png",full_page=True)
    g.goto(U); foto("inicio")
    # tarefa 1: do zero
    lk("sem equipe").click(); g.goto(U+"#/b"); foto("b-vazio"); cl[:]=[0,0]
    k(lk("Adicionar pessoas")); achar("novo","mart","Marta Azevedo"); k(g.get_by_label("Presidência da comissão")); foto("b-adicionar"); k(bt("Adicionar 1 pessoa"))
    k(lk("Adicionar pessoas").first); achar("novo","rui","Rui Tavares"); achar("novo","lia","Lia Moura")
    for e in ("Prova objetiva","Análise de títulos","Análise documental"): k(g.get_by_label(e))
    k(bt("Adicionar 2 pessoas")); print("T1 B:",cl, g.locator(".tres").inner_text().replace("\n"," | ")); foto("b-simples-pronto")
    # tarefa 2: trazer
    lk("sem equipe").click(); g.goto(U+"#/b"); cl[:]=[0,0]; k(lk("Trazer de outro Processo").first); foto("b-trazer-lista"); k(lk("Conferir esta equipe").first); foto("b-trazer"); k(bt("Trazer a equipe")); print("T2 B:",cl, g.locator(".pend").inner_text() if g.locator(".pend").count() else "sem pendência"); foto("b-trazido")
    # tarefa 4: substituir
    lk("em andamento").click(); g.goto(U+"#/b"); foto("b-cheio"); g.screenshot(path="capproto/b-cheio-dobra.png"); cl[:]=[0,0]
    k(bt("Por pessoa")); cl[1]+=1; g.locator("#filtro").press_sequentially("rui"); foto("b-pessoa-filtro"); k(lk("Substituir ou retirar").first); achar("entra","daniela","Daniela Rocha"); foto("b-substituir"); k(bt("Substituir por")); print("T4 B:",cl,g.locator(".sucesso").inner_text())
    g.locator("#filtro").fill(""); foto("b-pessoas")
    g.goto(U+"#/b"); bt("Por responsabilidade").click(); bt("Completar",True).click(); foto("b-painel"); g.locator("#busca-t1").press_sequentially("joan"); g.screenshot(path="capproto/b-painel-busca.png"); g.locator(".sug button").first.click(); foto("b-painel-novo"); bt(re.compile("^Salvar")).click(); print(g.locator(".sucesso").inner_text())
    bt("Passar a outra pessoa").click(); foto("b-passar"); bt("Passar as 3").click(); print(g.locator(".sucesso").inner_text())
    # A
    for r in ("a","a/alocacao","a/remover/Rui Tavares"): g.goto(U+"#/"+r); foto(r.replace("/","-").replace(" ","-"))
    # C
    lk("sem equipe").click(); g.goto(U+"#/c"); foto("c-1"); cl[:]=[0,0]; k(g.locator("input[name=o]").first); k(bt("Continuar")); foto("c-2"); k(bt("Continuar")); foto("c-3"); k(bt("Conferir")); foto("c-4"); k(bt("Concluir a montagem")); print("C:",cl,g.url[-6:])
    lk("em andamento").click()
    for w in (1920,768,375):
        g.set_viewport_size({"width":w,"height":812})
        for r in ("","a","a/alocacao","b","b/adicionar","b/trazer/PS-2025-014","b/substituir/Rui Tavares","c"):
            g.goto(U+"#/"+r); g.wait_for_timeout(60); m=g.evaluate("[document.documentElement.scrollWidth,innerWidth,document.documentElement.scrollHeight]"); 
            if m[0]>m[1] or r=="b": print(w,r,m,"TRANSBORDA" if m[0]>m[1] else "")
            if r in("b","b/substituir/Rui Tavares","a/alocacao",""): foto(f"{w}-{r.replace('/','-').replace(' ','-') or 'inicio'}")
        if w==375: g.goto(U+"#/b"); bt("Por pessoa").click(); print("375 pessoas",g.evaluate("[document.documentElement.scrollWidth,innerWidth]")); g.screenshot(path="capproto/375-b-pessoas-dobra.png")
    b.close()
