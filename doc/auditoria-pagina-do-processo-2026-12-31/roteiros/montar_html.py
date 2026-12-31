"""Junta o antes e o depois dos cenários num arquivo só, com as folhas reais embutidas."""
import json,re,urllib.request,base64
D='/tmp/auditoria/proc/'
N=[("1-campus-gestor","1. Recém-criado, sem Elaborador (gestor do campus)"),("1-acumula","1b. O mesmo, para quem também concede acessos"),("2-cefor-gestor","2. Recém-criado, com equipe permanente (gestor)"),("3-elaborador","3. O mesmo Processo, para quem elabora"),("4-revisao-gestor","4. Aguardando homologação (gestor)"),("4-revisao-campus","4b. Aguardando homologação, sem Homologador"),("4-revisao-homologador","4c. Aguardando homologação, para quem homologa"),("4-homologado-publicador","4d. Homologado, para quem publica"),("5-ativo-gestor","5. Ativo, com pendências e sem presidência"),("5-ativo-rico","5b. Ativo, três Editais publicados"),("5-sem-atencao","5c. Ativo, sem nada a pedir (publicador)"),("6-quatro","6. Quatro Editais"),("6-trinta-e-um","6b. Trinta e um Editais"),("7-encerrado","7. Encerrado"),("7-cancelado","7b. Cancelado")]
css={}
def folha(h,porta):
    k=h.split('?')[0]
    if k not in css:
        t=urllib.request.urlopen(f'http://localhost:{porta}{h}').read().decode()
        def f(m):
            u=m.group(1).strip('"\'')
            if u.startswith('data:'): return m.group(0)
            try:
                full=urllib.request.urljoin(f'http://localhost:{porta}{k}',u) if False else __import__('urllib.parse').parse.urljoin(f'http://localhost:{porta}{k}',u)
                b=urllib.request.urlopen(full).read(); mime='font/woff2' if 'woff2' in u else 'image/svg+xml'
                return f'url(data:{mime};base64,{base64.b64encode(b).decode()})'
            except Exception as e: print('falta',u,e); return m.group(0)
        css[k]=re.sub(r'url\(([^)]+)\)',f,t)
    return k
P={}
for n,_ in N:
    for fase,porta in(('antes',8761),('depois',8762)):
        s=open(f'{D}fotos/{fase}-{n}.html').read()
        ks=[folha(h,porta) for h in re.findall(r'<link rel="stylesheet" href="([^"]+)"',s)]
        corpo=s[s.index('<body'):s.index('</body>')]
        corpo=re.sub(r'<script.*?</script>','',corpo,flags=re.S)
        corpo=re.sub(r'<input type="hidden"[^>]*>','',corpo)
        def img(m):
            b=urllib.request.urlopen(f'http://localhost:{porta}{m.group(1)}').read()
            return f'src="data:image/svg+xml;base64,{base64.b64encode(b).decode()}"'
        corpo=re.sub(r'src="(/static[^"]+)"',img,corpo)
        corpo=re.sub(r'href="/[^"]*"','href="#"',corpo); corpo=re.sub(r'action="/[^"]*"','action="#"',corpo)
        P[f'{fase}|{n}']={'c':ks,'b':corpo}
dados=json.dumps({'css':css,'p':P,'n':N},ensure_ascii=False).replace('</','<\\/')
open('../doc/auditoria-pagina-do-processo-2026-12-31/prototipo-pagina-do-processo.html','w').write('''<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Protótipo: a página do Processo, antes e depois</title><style>
body{margin:0;font:15px system-ui,sans-serif;background:#e9ebe9;color:#1c1c1c}header{position:sticky;top:0;z-index:2;display:flex;flex-wrap:wrap;gap:.75rem 1.25rem;align-items:center;padding:.6rem 1rem;background:#fff;border-bottom:1px solid #ccc}
select,button{font:inherit;padding:.35rem .6rem;border:1px solid #888;border-radius:6px;background:#fff}button[aria-pressed=true]{background:#146c37;color:#fff;border-color:#146c37}
main{display:flex;gap:1rem;padding:1rem;align-items:flex-start}figure{margin:0;flex:1 1 0;min-width:0}figcaption{font-weight:600;margin-bottom:.4rem}.q{overflow:hidden;background:#fff;border:1px solid #bbb}iframe{border:0;transform-origin:0 0;display:block}</style></head><body>
<header><label>Cenário <select id="c"></select></label><span role="group" aria-label="Tela"><button id="d" aria-pressed="true">Computador</button> <button id="m" aria-pressed="false">Celular</button></span><span>Pessoas e dados fictícios. Os links não navegam.</span></header>
<main><figure><figcaption>Hoje</figcaption><div class="q"><iframe id="antes" title="Hoje"></iframe></div></figure><figure><figcaption>Proposta</figcaption><div class="q"><iframe id="depois" title="Proposta"></iframe></div></figure></main>
<script>const X='''+dados+''';let cel=false;const $=i=>document.getElementById(i);X.n.forEach(([k,t])=>$('c').add(new Option(t,k)));
function medir(f){const q=f.parentNode,L=cel?390:1366,e=Math.min(1,q.parentNode.clientWidth/L);f.style.width=L+'px';f.style.transform='scale('+e+')';const h=Math.max(f.contentDocument.documentElement.scrollHeight,cel?844:768);f.style.height=h+'px';q.style.height=h*e+'px';q.style.width=L*e+'px'}
function ver(){for(const w of['antes','depois']){const p=X.p[w+'|'+$('c').value],f=$(w);f.style.height='100px';f.onload=()=>{medir(f);f.contentDocument.addEventListener('click',e=>{const a=e.target.closest('a,button');if(a)e.preventDefault()});f.contentDocument.addEventListener('toggle',()=>medir(f),true)};f.srcdoc='<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><style>'+p.c.map(k=>X.css[k]).join('\\n').replace(/<\\//g,'<\\\\/')+'</style></head>'+p.b+'</body></html>'}}
$('c').onchange=ver;$('d').onclick=$('m').onclick=e=>{cel=e.target.id==='m';$('d').setAttribute('aria-pressed',!cel);$('m').setAttribute('aria-pressed',cel);ver()};onresize=()=>['antes','depois'].forEach(w=>medir($(w)));ver()</script></body></html>''')
