"""O balcão: a interface, como quem atende a vê. Uso:
  python3 tela.py procurar "termo"      -> digita o termo em Apoio ao atendimento e envia
  python3 tela.py abrir /caminho        -> abre um link que a tela mostrou (ou página pública)
  python3 tela.py foto /caminho x.png   -> fotografa a primeira dobra em 1366x768 (--inteira: a página toda)
O texto preserva títulos (#), listas (-), links [texto](endereço), botões e o que nasce recolhido."""
import html, re, sys
sys.path.insert(0, "/private/tmp/claude-501/s/999066978156/scratchpad/aud2/roteiros")
from hom import *
def legivel(h):
    m = re.search(r"<main.*?</main>", h, re.S); t = m.group(0) if m else h
    t = re.sub(r"<(script|style|svg|template).*?</\1>|<input[^>]*hidden[^>]*>", " ", t, flags=re.S); t = re.sub(r"\s+", " ", t)
    t = re.sub(r"<details(?![^>]*open)[^>]*>\s*<summary[^>]*>(.*?)</summary>", r"\n[RECOLHIDO, abre com um clique] \1\n    ", t)
    t = re.sub(r"<summary[^>]*>(.*?)</summary>", r"\n[ABERTO] \1\n", t)
    t = re.sub(r"<h([1-4])[^>]*>(.*?)</h\1>", lambda m: "\n\n" + "#" * int(m[1]) + " " + m[2] + "\n", t)
    t = re.sub(r'<a [^>]*href="([^"]*)"[^>]*>(.*?)</a>', r"[\2](\1)", t); t = re.sub(r"<button[^>]*>(.*?)</button>", r"<<botão: \1>>", t).replace("<<", "«").replace(">>", "»")
    t = re.sub(r"<li[^>]*>", "\n- ", t); t = re.sub(r"</?(p|div|tr|dt|section|form|ul|ol|table)[^>]*>|<br ?/?>", "\n", t); t = re.sub(r"</t[dh]>|</?dd[^>]*>", " | ", t)
    t = html.unescape(re.sub(r"<[^>]+>", " ", t)); return "\n".join(l for l in (re.sub(r"[ \t]+", " ", x).strip() for x in t.split("\n")) if l and l != "|")
PROTO=Path("/private/tmp/claude-501/s/999066978156/scratchpad/aud2/proto2")
def da_pessoa(c):
    m=re.search(r"/apoio-ao-atendimento/pessoas/([0-9a-f-]{36})$",c); f=m and PROTO/(m[1]+".html"); return f if f and f.exists() else None
if __name__ == "__main__":
    n = gestao(["apoio"], "silvia.moraes"); c = sys.argv[1]
    if c == "procurar": r = procurar(n, sys.argv[2]); print(r.status, r.path); print(legivel(r.html))
    elif c == "abrir" and (f:=da_pessoa(sys.argv[2])): print(200, sys.argv[2]); print(legivel(f.read_text()))
    elif c == "abrir": r = n.get(sys.argv[2].replace(BASE, "")); print(r.status, r.path); print(legivel(r.html))
    elif c == "foto":
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            b = p.chromium.launch(); x = b.new_context(viewport={"width": 1366, "height": 768}, locale="pt-BR"); x.add_cookies([{"name": k.name, "value": k.value, "url": BASE} for k in n.jar])
            g = x.new_page(); f=da_pessoa(sys.argv[2]); g.goto(f.as_uri() if f else BASE + sys.argv[2]); g.screenshot(path=sys.argv[3], full_page="--inteira" in sys.argv); b.close(); print("foto em", sys.argv[3])
