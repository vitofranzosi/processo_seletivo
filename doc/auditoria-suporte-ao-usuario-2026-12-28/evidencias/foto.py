"""foto.py <papel> <largura> <altura> <saida.png> <caminho> [termo da busca] — a tela real, sem o painel."""
import re, subprocess, sys
from pathlib import Path
P=Path(__file__).parent; sys.path.insert(0,str(P))
import django; django.setup()
from django.test import Client
def cliente(papel, subject="silvia.moraes"):
    c=Client(HTTP_HOST="localhost"); c.post("/gestao/identificar",{"subject":subject,"papeis":papel.split(",") if papel else []}); return c
def pagina(c, caminho, termo=None):
    if termo is not None: c.post("/gestao/apoio-ao-atendimento/",{"termo":termo})
    return c.get(caminho, follow=True)
def fotografar(resposta, saida, largura, altura, abrir=()):
    t=resposta.content.decode().replace("<head>",'<head><base href="http://localhost:8236/">',1)
    for a in abrir: t=t.replace(a, a+" open",1)
    if largura<500:
        (P/"_dentro.html").write_text(t)
        t=f'<body style="margin:0;background:#fff"><iframe src="_dentro.html" style="border:0;width:{largura}px;height:{altura}px"></iframe>'
    (P/"_foto.html").write_text(t)
    subprocess.run(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome","--headless=new",f"--user-data-dir={P}/chrome","--hide-scrollbars","--allow-file-access-from-files",f"--window-size={max(largura,500)},{altura}","--force-device-scale-factor=1",f"--screenshot={saida}",f"file://{P}/_foto.html"],capture_output=True,timeout=60)
    if largura<500: subprocess.run(["sips","-c",str(altura),str(largura),"--cropOffset","1","1",str(saida)],capture_output=True)
if __name__=="__main__":
    papel,l,a,saida,caminho=sys.argv[1:6]; c=cliente(papel)
    r=pagina(c,caminho,sys.argv[6] if len(sys.argv)>6 else None); print(r.status_code); fotografar(r,saida,int(l),int(a))
