import json,re,sys
from playwright.sync_api import sync_playwright
B="http://localhost:8295"; S="/private/tmp/claude-501/estudo-cursos"
IDS=json.load(open(S+"/ids.json"))
class N:
    def __init__(s,w=1280,h=800):
        s.p=sync_playwright().start(); s.b=s.p.chromium.launch(); s.w=w;s.h=h; s.novo()
    def novo(s):
        s.c=s.b.new_context(viewport={"width":s.w,"height":s.h},locale="pt-BR",timezone_id="America/Sao_Paulo"); s.c.set_default_timeout(5000); s.g=s.c.new_page(); s.cl=0
        s.g.on("console",lambda m: print("CONSOLE",m.text[:150]) if m.type=="error" else None)
    def entrar(s,nome):
        s.novo(); g=s.g; g.goto(B+"/gestao/identificar"); 
        g.get_by_role("button",name=re.compile("conta institucional")).or_(g.get_by_role("link",name=re.compile("conta institucional"))).first.click()
        g.get_by_role("link",name=nome).click(); g.wait_for_load_state(); return g
    def ir(s,u): s.g.goto(B+u); return s.g
    def foto(s,n,full=True): s.g.screenshot(path=f"{S}/capturas/{n}.png",full_page=full)
    def medir(s):
        return s.g.evaluate("""()=>({url:location.pathname,altura:document.documentElement.scrollHeight,larg:document.documentElement.scrollWidth,janela:innerWidth,palavras:document.querySelector('main').innerText.split(/\\s+/).length,focaveis:document.querySelectorAll('main a[href],main button,main input:not([type=hidden]),main select,main textarea,main summary').length})""")
    def texto(s,lim=2500): return s.g.locator("main").inner_text()[:lim]
    def fim(s): s.b.close(); s.p.stop()
