import re,sys
from pathlib import Path
from playwright.sync_api import sync_playwright
C=Path('/private/tmp/claude-501/s/641355634752/scratchpad/cap'); D=Path(sys.argv[1]); R=D.parents[1]
F=R/'backend/processo_seletivo'
def css(h):
    def um(m):
        p=m.group(1).split('?')[0].replace('/static/','')
        for app in ('shared','interface','portal'):
            f=F/app/'static'/p
            if f.exists(): return '<style>'+f.read_text()+'</style>'
        raise SystemExit(p)
    return re.sub(r'<link rel="stylesheet" href="([^"]+)">',um,re.sub(r'<script.*?</script>','',h,flags=re.S))
CURSO='Curso Técnico Subsequente em Multimeios Didáticos'
def troca(h):
    for a,b in (('Candidata 601','Davi Souza Martins'),('INS-2026-0601','INS-2027-0112'),('Candidata 602','Bruno Teixeira Lima'),('INS-2026-0602','INS-2027-0131'),('Candidata 603','Elisa Prado Nunes'),('INS-2026-0603','INS-2027-0098'),('Perfil «Perfil»',f'Perfil «{CURSO}»'),('Perfil — Ampla',CURSO+' — Ampla'),('Perfil <strong>Perfil</strong>',f'Perfil <strong>{CURSO}</strong>'),('01/2026','003/2027'),('PS-2026-001','PS-2027-003')): h=h.replace(a,b)
    return h
with sync_playwright() as p:
    b=p.chromium.launch()
    for src,dst,w in (('02-conferir-uma-gps-1280','1-conferir-uma-1280',1280),('02-conferir-uma-gps-1280','1-conferir-uma-375',375),('03-sem-declaracao-1280','2-sem-o-item-1280',1280),('10-conferir-titulares-PUB-1280','3-conferir-titulares-1280',1280),('04-depois-gps-1280','4-depois-de-publicar-1280',1280),('06-aviso-1280','5-aviso-manual-1280',1280),('01-recorte-1280','0-tela-da-convocacao-1280',1280)):
        pg=b.new_page(viewport={'width':w,'height':900 if w>400 else 812}); pg.set_content(troca(css((C/f'{src}.html').read_text())))
        pg.evaluate("document.querySelectorAll('select[name=autoridade]').forEach(s=>{if(s.options.length>1)s.selectedIndex=1})")
        pg.screenshot(path=str(D/f'capturas/hoje/{dst}.jpg'),type='jpeg',quality=82,full_page=True)
        print(dst,pg.evaluate("document.documentElement.scrollHeight"),pg.evaluate("document.querySelector('main').innerText.trim().split(/\\s+/).length")); pg.close()
    # Enter no protótipo: qual botão o formulário aciona
    pg=b.new_page(); pg.goto((D/'prototipos/2-primeira-vez-no-gps.html').as_uri())
    pg.evaluate("document.querySelector('form.confirmar').addEventListener('submit',e=>{window.quem=e.submitter.value})")
    pg.locator('#item').press('Enter'); print('enter aciona:',pg.evaluate('window.quem'))
    pg.locator('#v-fora').check(); print('fora:',pg.locator('.botao.perigoso').inner_text(), pg.locator('#item').is_visible()); b.close()
