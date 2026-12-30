from playwright.sync_api import sync_playwright
import re
U="file:///tmp/auditoria-equipes/proto/index2.html"
with sync_playwright() as p:
    b=p.chromium.launch(); c=b.new_context(viewport={"width":1280,"height":800}); c.set_default_timeout(4000); g=c.new_page()
    g.on("pageerror",lambda e:print("ERRO JS",e)); cl=[0,0]
    def k(l): cl[0]+=1; l.click(); g.wait_for_timeout(15)
    bt=lambda t,ex=False: g.get_by_role("button",name=t,exact=ex)
    def achar(i,t,nome): cl[1]+=1; g.locator("#"+i).press_sequentially(t); k(g.locator(".sug button").filter(has_text=nome).first)
    foto=lambda n,f=True: g.screenshot(path=f"capproto2/{n}.png",full_page=f)
    pront=lambda: g.locator(".pronta").inner_text().replace("\n"," | ")
    def cen(v): g.goto(U); g.locator(f"[data-a='cen:{v}']").click(); cl[:]=[0,0]
    cen("vazio"); foto("1-vazio"); achar("novo","mart","Marta"); achar("novo","rui","Rui"); achar("novo","lia","Lia"); k(bt("Todas as Etapas")); foto("2-adicionar"); k(bt("Adicionar 3 pessoas")); foto("3-pronta"); print("T1 3 pessoas:",cl,g.locator(".num").inner_text(),"|",pront())
    # 20 pessoas coladas + 5 Etapas
    cen("vazio"); nomes="marta.azevedo rui.tavares lia.moura beatriz.nunes caio.freitas daniela.rocha eduardo.lins fernanda.melo gustavo.pires heloisa.dutra igor.bastos julia.campos kleber.matos larissa.vieira marcos.teles natalia.porto orlando.reis patricia.guedes sandra.cunha aline.couto".split()
    g.evaluate("S.eds[0].et=ET5"); cl[1]+=1; g.locator("#novo").fill("\n".join(n+"@exemplo.test" for n in nomes)); k(bt("Adicionar 20 pessoas"))
    cols=5
    for i in range(1,20): k(g.locator(".tb tbody tr").nth(i).locator(".m button").nth(i%cols))
    foto("4-vinte"); k(bt("Salvar",True)); print("T2 20 pessoas, 5 Etapas:",cl,g.locator(".num").inner_text(),"|",pront())
    # reaproveitar parcial
    cen("vazio"); k(bt("reaproveite")); k(bt("Ver a equipe").first); k(g.get_by_label("Orlando")); k(g.locator("tr").filter(has_text="Lia Moura").get_by_role("button",name="Análise de títulos")); foto("5-reaproveitar"); k(bt(re.compile("^Trazer"))); print("T3 reaproveitar parcial:",cl,g.locator(".num").inner_text(),"|",pront()); foto("6-reaproveitada")
    cen("cheio"); foto("7-andamento"); foto("7-dobra",False); print("andamento:",g.locator(".num").inner_text(),"|",pront())
    k(bt("Substituir Rui")); achar("ent","daniela","Daniela"); foto("8-substituir"); k(bt("Substituir",True)); print("T5 avaliador:",cl,g.locator(".sucesso").inner_text())
    cl[:]=[0,0]; k(bt("Substituir Marta")); achar("ent","aline","Aline"); foto("9-presidente"); k(bt("Substituir",True)); print("T4 presidente:",cl,g.locator(".sucesso").inner_text())
    cl[:]=[0,0]; k(bt("Escolher").first); foto("10-coluna"); k(bt("Eduardo Lins em Análise documental")); k(bt("Salvar",True)); print("T6 Etapa sem ninguém:",cl)
    k(bt("Passar adiante")); foto("14-passar",False); k(bt("Confirmar",True)); print(g.locator(".sucesso").inner_text())
    bt("Lia Moura em Prova didática").click(); foto("11-aviso-salvar"); print(g.locator(".salva").inner_text().replace("\n"," ")); bt("Desfazer").click()
    bt("Responsabilidades").click(); foto("12-responsabilidades"); bt("Adicionar pessoas").first.click(); g.locator("#novo").press_sequentially("andre"); 
    foto("13-ja-na-equipe",False); g.keyboard.press("Escape"); bt("Cancelar").click(); cen("vazio"); g.locator("#novo").press_sequentially("andre"); foto("13-homonimos",False)
    for w in (1920,768,375):
        g.set_viewport_size({"width":w,"height":812})
        for cn in("vazio","cheio"):
            cen(cn)
            if cn=="vazio": achar("novo","mart","Marta"); achar("novo","rui","Rui")
            m=g.evaluate("[document.documentElement.scrollWidth,innerWidth,document.documentElement.scrollHeight]"); print(w,cn,m,"TRANSBORDA" if m[0]>m[1] else ""); foto(f"{w}-{cn}",cn=="cheio" and w!=375)
        if w==375: g.evaluate("scrollTo(0,430)"); foto("375-lista",False); bt("Responsabilidades").click(); print("resp",g.evaluate("[document.documentElement.scrollWidth,innerWidth]"))
    b.close()
