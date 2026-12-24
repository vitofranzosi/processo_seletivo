"""Condutor da auditoria: Playwright contra o servidor real, um contexto por papel."""
import json, re, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright
S = Path("/private/tmp/claude-501/s/203744916769/scratchpad"); B = "http://localhost:8230"
CAP = S / "cap"; DL = S / "baixados"; DL.mkdir(exist_ok=True); MAIL = S / "aud/mail.jsonl"
I = json.loads((S / "aud/ids.json").read_text()); ED = f"{B}/gestao/editais/{I['edital']}"; FORM = f"{B}/gestao/formalizacao/editais/{I['edital']}"
P = {v[2].split()[0]: dict(curso=k, insc=v[0], prot=v[1], conv=I["convocacoes"].get(v[1])) for k, l in I["inscricoes"].items() for v in l}
VP = {"1280": (1280, 900), "375": (375, 812)}
class Sis:
    def __init__(s, pw): s.br = pw.chromium.launch(); s.erros = []
    def novo(s, vp="1280", estado=None):
        w, h = VP[vp]; c = s.br.new_context(viewport=dict(width=w, height=h), locale="pt-BR", timezone_id="America/Sao_Paulo", storage_state=estado, accept_downloads=True)
        p = c.new_page(); p.set_default_timeout(7000); p.on("dialog", lambda d: d.accept())
        p.on("console", lambda m: s.erros.append(p.url[-70:] + " | " + m.text[:160]) if m.type == "error" else None)
        p.on("response", lambda r: s.erros.append(f"{r.status} {r.url}") if r.status >= 500 else None); return p
    def demo(s, subj, papeis=(), vp="1280"):
        p = s.novo(vp); p.goto(B + "/gestao/identificar/demonstracao")
        p.locator("details.avancado").evaluate("d=>d.open=true"); p.fill("#subject", subj)
        for x in papeis: p.locator(f"input[type=checkbox][name=papeis][value={x}]").check()
        p.get_by_role("button", name="Entrar com esta combinação").click(); p.wait_for_load_state(); return p
    def inst(s, nome, vp="1280"):
        p = s.novo(vp); p.goto(B + "/gestao/identificar"); p.get_by_role("link", name=re.compile("institucional")).or_(p.get_by_role("button", name=re.compile("institucional"))).first.click()
        p.get_by_role("link", name=re.compile(nome)).click(); p.wait_for_load_state(); return p
    def candidato(s, email, destino="/selecoes/inscricoes/", vp="1280"):
        p = s.novo(vp); p.goto(B + destino); n = len(mails()); p.locator("input[type=email]").first.fill(email)
        p.locator("main form button[type=submit], main form button:not([type])").first.click(); p.wait_for_load_state()
        for _ in range(40):
            m = [x for x in mails()[n:] if email in x["to"]]
            if m: break
            time.sleep(.1)
        if not m: print("SEM CODIGO", txt(p)[:500])
        p.locator("input[name=codigo]").fill(re.search(r"\b(\d{6})\b", m[-1]["subject"] + " " + m[-1]["text"]).group(1))
        p.locator("main form button[type=submit], main form button:not([type])").first.click(); p.wait_for_load_state(); return p
def mails(): return [json.loads(l) for l in MAIL.read_text().splitlines()] if MAIL.exists() else []
def foto(p, nome, cheia=True, alvo=None):
    p.evaluate("document.fonts.ready"); (p.locator(alvo).first if alvo else p).screenshot(path=str(CAP / f"{nome}.png"), **({} if alvo else {"full_page": cheia}))
    m = p.evaluate("""()=>{const v=e=>{const r=e.getBoundingClientRect();return r.width>1&&r.height>1};const M=document.querySelector('main')||document.body;
      return {altura:document.documentElement.scrollHeight,rolagemH:document.documentElement.scrollWidth-innerWidth,palavras:M.innerText.split(/\\s+/).length,botoes:[...M.querySelectorAll('button')].filter(v).length,links:[...M.querySelectorAll('a[href]')].filter(v).length,h1:(document.querySelector('h1')||{}).innerText}}""")
    (CAP / f"{nome}.txt").write_text(p.url + "\n" + txt(p)); (CAP / f"{nome}.json").write_text(json.dumps(m, ensure_ascii=False)); return m
def txt(p): return p.locator("main").first.inner_text() if p.locator("main").count() else p.locator("body").inner_text()
def rodar(fn):
    with sync_playwright() as pw:
        s = Sis(pw)
        try: fn(s); s.ok=True
        except Exception as e:
            import traceback; print("EXC", "".join(traceback.format_exception(e))[-1500:])
        finally:
            if s.erros: print("ERROS", s.erros[:12])
            s.br.close(); sys.exit(0 if getattr(s,"ok",0) else 3)
