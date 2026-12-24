"""Condutor da auditoria: a mesma jornada, por papéis, nas duas versões (Playwright contra servidor real)."""
import json, re, sys, time, urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright
S = Path(__import__("os").environ.get("AUDITORIA_PASTA", "."))
BASE = {"antes": "http://localhost:8211", "depois": "http://localhost:8212"}
MAIL = {"antes": S/"mail-antes.jsonl", "depois": S/"mail-depois.jsonl"}
VP = {"1366": {"width":1366,"height":900}, "390": {"width":390,"height":844}}
class Sis:
    def __init__(self, v, pw):
        self.v=v; self.b=BASE[v]; self.br=pw.chromium.launch(channel="chromium"); self.log=[]; self.passos=0; self.erros=[]
    def novo(self, vp="1366", estado=None):
        c=self.br.new_context(viewport=VP[vp], locale="pt-BR", timezone_id="America/Sao_Paulo", storage_state=estado)
        p=c.new_page(); p.set_default_timeout(6000); self.dialogos=getattr(self,"dialogos",[]); p.on("dialog", lambda d: (self.dialogos.append(d.message), d.accept()))
        p.on("console", lambda m: self.erros.append(p.url[-60:]+" | "+m.text[:140]) if m.type=="error" and "demonstracao" not in p.url else None)
        p.on("response", lambda r: self.erros.append(f"{r.status} {r.url}") if r.status>=500 else None)
        return p
    def gestao(self, subj, papeis=(), vp="1366"):
        p=self.novo(vp); p.goto(self.b+"/gestao/identificar/demonstracao")
        if p.locator("#subject").count()==0:
            p.goto(self.b+"/gestao/identificar"); p.get_by_role("link",name=re.compile("demonstra")).first.click()
        p.locator("details.avancado").evaluate("d=>d.open=true")
        p.fill("#subject",subj)
        for x in papeis: p.locator(f"input[type=checkbox][name=papeis][value={x}]").check()
        p.get_by_role("button",name="Entrar com esta combinação").click(); p.wait_for_load_state()
        return p
    def mails(self): return [json.loads(l) for l in MAIL[self.v].read_text().splitlines()] if MAIL[self.v].exists() else []
    def candidato(self, email, vp="1366", destino="/selecoes/inscricoes/"):
        arq=S/f"st-{self.v}-{email.split('@')[0]}.json"
        if arq.exists():
            p=self.novo(vp,str(arq)); p.goto(self.b+destino)
            if "acesso" not in p.url: return p
            p.context.close()
        p=self.novo(vp); p.goto(self.b+destino)
        n=len(self.mails()); p.locator("input[type=email]").first.fill(email)
        p.locator("main form button[type=submit], main form button:not([type])").first.click(); p.wait_for_load_state()
        for _ in range(30):
            m=[x for x in self.mails()[n:] if email in x["to"]]
            if m: break
            time.sleep(.1)
        cod=re.search(r"\b(\d{6})\b", m[-1]["subject"]+" "+m[-1]["text"]).group(1)
        p.locator("input[name=codigo]").fill(cod)
        p.locator("main form button[type=submit], main form button:not([type])").first.click(); p.wait_for_load_state()
        p.context.storage_state(path=str(arq)); 
        if destino not in p.url: p.goto(self.b+destino)
        return p
    def passo(self, quem, acao, tipo="clique"):
        self.log.append(dict(quem=quem,acao=acao,tipo=tipo))
    def foto(self, p, nome, cheia=True, alvo=None):
        d=S/"cap"; f=d/f"{nome}-{self.v}.png"
        (p.locator(alvo).first if alvo else p).screenshot(path=str(f), **({} if alvo else {"full_page":cheia}))
        m=p.evaluate("""()=>{const v=e=>{const r=e.getBoundingClientRect();return r.width>1&&r.height>1&&getComputedStyle(e).visibility!='hidden'};
          const M=document.querySelector('main')||document.body;const t=M.innerText;
          return {altura:document.documentElement.scrollHeight,vw:innerWidth,vh:innerHeight,rolagemH:document.documentElement.scrollWidth-innerWidth,
          palavras:t.split(/\\s+/).length,botoes:[...M.querySelectorAll('button,input[type=submit]')].filter(v).length,links:[...M.querySelectorAll('a[href]')].filter(v).length,
          campos:[...M.querySelectorAll('input:not([type=hidden]),select,textarea')].filter(v).length,h1:(document.querySelector('h1')||{}).innerText}}""")
        (d/f"{nome}-{self.v}.txt").write_text(p.url+"\n"+p.locator("main").first.inner_text() if p.locator("main").count() else p.locator("body").inner_text())
        (d/f"{nome}-{self.v}.json").write_text(json.dumps(m,ensure_ascii=False))
        return m
def ambos(fn, versoes=("antes","depois")):
    v=sys.argv[1] if len(sys.argv)>1 else "depois"
    with sync_playwright() as pw:
        s=Sis(v,pw)
        try: fn(s)
        except Exception as e:
            import traceback; tb=[l for l in traceback.format_tb(e.__traceback__) if S.name in l]; print('EXC',tb[-1] if tb else '',str(e)[:700])
        finally:
            if s.erros: print("ERROS",v,s.erros[:8])
            s.br.close()
def ids(v):
    d={}
    for l in (S/f"ids-{v}.txt").read_text().splitlines():
        a=l.split(" "); d["C"+a[0][1:]]=dict(edital=a[1],marco=a[2],status=a[-1])
    return d
