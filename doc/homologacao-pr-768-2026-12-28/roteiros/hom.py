"""Cliente HTTP de verdade contra o servidor em 127.0.0.1:8770 (homologação do PR 768).

Nada em processo: cada pessoa é um navegador com cookies e CSRF; o banco só se lê, para conferir.
"""
import html, http.cookiejar, json, os, re, subprocess, sys, urllib.error, urllib.parse, urllib.request, uuid
from pathlib import Path

BASE = os.environ.get("HOM_BASE", "http://127.0.0.1:8770")
S = Path(__file__).resolve().parent.parent
CORREIO = S / "correio"
APOIO = "/gestao/apoio-ao-atendimento/"


def correio(modo): (CORREIO / "modo").write_text(modo)


def regras(**r):
    (CORREIO / "regras.json").write_text(json.dumps({k.strip("c"): v for k, v in r.items()}))


def caixa(para=None):
    f = CORREIO / "caixa.jsonl"
    ms = [json.loads(x) for x in f.read_text().splitlines() if x.strip()] if f.exists() else []
    return [m for m in ms if not para or para in (m.get("para") or []) or m.get("recusado") == para]


def codigo(para):
    for m in reversed(caixa(para)):
        if a := re.search(r"\b(\d{6})\b", m.get("texto", "")):
            return a.group(1)


def sql(q):
    r = subprocess.run(["psql", "-h", "localhost", "ps_homolog_768", "-X", "-q", "-A", "-t", "-F", "|", "-c", q],
                       capture_output=True, text=True)
    if r.returncode: raise RuntimeError(r.stderr)
    return [l.split("|") for l in r.stdout.splitlines() if l]


class R:
    def __init__(s, status, url, headers, corpo): s.status, s.url, s.headers, s.html = status, url, headers, corpo
    @property
    def path(s): return urllib.parse.urlparse(s.url).path

    def texto(s, tudo=False):
        t = s.html
        if not tudo and (m := re.search(r"<main.*?</main>", t, re.S)): t = m.group(0)
        t = re.sub(r"<(script|style|svg|template).*?</\1>", " ", t, flags=re.S)
        return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t))).strip()


class Nav:
    def __init__(s):
        s.jar = http.cookiejar.CookieJar()
        s.op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(s.jar))
        s.ultima = None

    def _abrir(s, req):
        try: r = s.op.open(req, timeout=60)
        except urllib.error.HTTPError as e: r = e
        c = r.read().decode("utf-8", "replace")
        s.ultima = R(r.status if hasattr(r, "status") else r.code, r.geturl(), dict(r.headers), c)
        return s.ultima

    def get(s, p, headers=None): return s._abrir(urllib.request.Request(BASE + p, headers=headers or {}))

    def csrf(s): return next((c.value for c in s.jar if c.name == "csrftoken"), "")

    def post(s, p, dados=None, arquivos=None, headers=None):
        if not s.csrf(): s.get("/selecoes/acesso")
        d = [("csrfmiddlewaretoken", s.csrf())]
        for k, v in (dados or {}).items(): d += [(k, x) for x in v] if isinstance(v, list) else [(k, v)]
        h = {"Referer": BASE + p, "Origin": BASE, **(headers or {})}
        if arquivos:
            b = uuid.uuid4().hex; corpo = b""
            for k, v in d: corpo += f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
            for k, (n, c, t) in arquivos.items():
                corpo += f'--{b}\r\nContent-Disposition: form-data; name="{k}"; filename="{n}"\r\nContent-Type: {t}\r\n\r\n'.encode() + c + b"\r\n"
            corpo += f"--{b}--\r\n".encode(); h["Content-Type"] = "multipart/form-data; boundary=" + b
        else: corpo = urllib.parse.urlencode(d).encode()
        return s._abrir(urllib.request.Request(BASE + p, data=corpo, headers=h, method="POST"))


class Candidato(Nav):
    def __init__(s, email): super().__init__(); s.email = email
    def pedir(s): return s.post("/selecoes/acesso", {"email": s.email})
    def digitar(s, c): return s.post("/selecoes/acesso/codigo", {"codigo": c})
    def entrar(s):
        import time
        for _ in range(14):
            n = len(caixa(s.email)); s.pedir()
            if len(caixa(s.email)) > n: break
            time.sleep(5)
        return s.digitar(codigo(s.email))


def gestao(papeis, subject):
    n = Nav(); n.get("/gestao/identificar/demonstracao")
    n.post("/gestao/identificar", {"subject": subject, "papeis": papeis}); return n


def procurar(n, termo): return n.post(APOIO, {"termo": termo})


def links(r): return list(dict.fromkeys(re.findall(rf'href="({APOIO}(?:pessoas|enderecos|codigos|equipe)/[^"]+)"', r.html)))


def pdf(t=3000, m=b"a"): return b"%PDF-1.4\n" + m * t + b"\n%%EOF"


def cpf(sem):
    b = [int(d) for d in f"{sem:09d}"]
    for p in (10, 11): b.append((sum(d * (p - i) for i, d in enumerate(b)) * 10 % 11) % 10)
    return "".join(map(str, b))


def edital(numero, unidade="cefor"):
    return sql(f"select id from processos_edital where number='{numero}' and institution_scope='{unidade}'")[0][0]


def inscrever(p, numero, unidade="cefor", nome=None, semente=None, tel="(27) 99700-1122"):
    """Do começo ao rascunho guardado; devolve (id da inscrição, requisitos, base)."""
    e = edital(numero, unidade)
    r = p.get(f"/selecoes/{e}/")
    rota = re.search(r'action="([^"]*/inscrever)"', r.html).group(1)
    r = p.post(rota)
    if "meus-dados" in r.path:
        r = p.post("/selecoes/meus-dados", {"nome": nome, "cpf": cpf(semente), "data_nascimento": "1994-05-17"})
        if "/inscricoes/" not in r.path or r.path.endswith("/inscricoes/"): r = p.post(rota)
    i = re.search(r"inscricoes/([0-9a-f-]{36})", r.path).group(1); base = f"/selecoes/inscricoes/{i}"
    r = p.get(base + "/")
    sel = re.search(r'<select id="modalidade".*?</select>', r.html, re.S)
    mod = re.findall(r'value="([0-9a-f-]{36})"', sel.group(0))[0] if sel else ""
    r = p.post(base + "/", {"modalidade": mod, "telefone": tel, "acao": "guardar"})
    req = list(dict.fromkeys(re.findall(rf"inscricoes/{i}/documentos/([0-9a-f-]{{36}})", r.html)))
    return i, req, base


def anexar(p, base, req, corpo=None, nome="rg.pdf", tipo="application/pdf"):
    return p.post(f"{base}/documentos/{req}", arquivos={"arquivo": (nome, corpo or pdf(), tipo)})


def enviar(p, base, dec=True):
    return p.post(base + "/revisao", {"veracidade": "on", "ciencia": "on"} if dec else {})


def nova_rede():
    """O teto de 30 códigos por hora é por rede, e aqui todos saem de 127.0.0.1: zera-se a origem entre roteiros."""
    sql("update identidade_desafiodeacesso set origem_hash='' where origem_hash<>''")
