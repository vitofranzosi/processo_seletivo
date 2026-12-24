from drv import *
import base64
u=lambda f:"data:image/png;base64,"+base64.b64encode(Path(f).read_bytes()).decode()
def f(s):
    c,pr=S/"cap",S/"proto"
    L=[("C1-primeira-exportacao","Primeira exportação, 4 pessoas",c/"28-setor-edital.png",pr/"P1-primeira-entrega-1280.png"),
       ("C2-segunda-leva","Uma pessoa nova e uma que desistiu depois de exportada",c/"54-setor-depois-da-desistencia.png",pr/"P1b-segunda-leva-1280.png"),
       ("C3-minhas-atividades","Entrada do setor",c/"50-setor-atividade-nova-chamada.png",pr/"P3-atividades-1280.png"),
       ("C4-presidencia","Definir documentos e designar",c/"22-definicao-vazia.png",pr/"P4-entrega-ao-setor-1280.png"),
       ("C5-celular","Celular, 375 px",c/"70-setor-375.png",pr/"P1-primeira-entrega-375.png")]
    for n,t,a,b in L:
        w=900 if "cel" in n else 1900; p=s.br.new_page(viewport=dict(width=w,height=600))
        p.set_content(f'''<style>body{{margin:0;padding:16px;font:600 18px system-ui;background:#e9ecef}}h1{{font-size:22px;margin:0 0 12px}}.d{{display:grid;grid-template-columns:1fr 1fr;gap:18px;align-items:start}}img{{width:100%;display:block;border:1px solid #888}}p{{margin:0;padding:8px 12px;color:#fff}}.h{{background:#333}}.q{{background:#7a4b00}}</style><h1>{t}</h1><div class=d><div><p class=h>HOJE · sistema em execução</p><img src="{u(a)}"></div><div><p class=q>PROPOSTA · protótipo, não implementado</p><img src="{u(b)}"></div></div>'''); p.wait_for_timeout(200)
        p.screenshot(path=str(S/"comp"/f"{n}.jpg"),full_page=True,type="jpeg",quality=82); p.close()
rodar(f)
