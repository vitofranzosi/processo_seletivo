from drv import *
def f(s):
    I=ids(s.v)["C09"]; E=f"{s.b}/gestao/editais/{I['edital']}"; ET="0c6ca48b-b0a0-54fb-8ca7-406971c9064d"
    p=s.gestao("treino.presidencia"); p.goto(f"{E}/distribuicao/{ET}")
    if p.get_by_role("button",name="Consolidar as 6 prontas").count():
        p.get_by_role("button",name="Consolidar as 6 prontas").click(); p.wait_for_load_state()
        p.get_by_role("button",name="Consolidar 6 inscrições").click(); p.wait_for_load_state()
    print("POS-CONS",p.locator("main").inner_text()[:900])
    p.goto(f"{E}/marcos/{I['marco']}/ocupacao"); s.foto(p,"g11-ocupacao"); print("==OCUP",p.locator("main").inner_text()[:3000]); print([b.inner_text() for b in p.locator("main button").all()])
    p.locator("main button",has_text=re.compile("Apurar|apurar|Emitir a apura|Distribuir as vagas|Confirmar")).first.click(); p.wait_for_load_state(); s.foto(p,"g12-ocupacao-apurada"); print("==POS",p.url,p.locator("main").inner_text()[:2200],[b.inner_text() for b in p.locator("main button").all()])
ambos(f)
