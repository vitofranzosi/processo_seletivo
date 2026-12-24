from drv import *
def f(s):
    I=ids(s.v)["C09"]; E=f"{s.b}/gestao/editais/{I['edital']}"; ET="0c6ca48b-b0a0-54fb-8ca7-406971c9064d"
    p=s.gestao("treino.presidencia"); p.goto(f"{E}/distribuicao/{ET}")
    if p.locator("input[name=membro_id]").count():
        fo=p.locator("main form",has=p.get_by_role("button",name="Propor distribuição"))
        fo.locator("label",has_text="treino.avaliacao1").click(); fo.locator("button").click(); p.wait_for_load_state()
        s.foto(p,"g08-proposta"); print([b.inner_text() for b in p.locator("main button").all()])
        p.locator("main button",has_text=re.compile("Confirmar|Gravar|Distribuir")).first.click(); p.wait_for_load_state()
    print(p.url,p.locator("main").inner_text()[:500])
    a=s.gestao("treino.avaliacao1"); a.goto(a.url)
    t=a.locator("main").inner_text(); i=t.find("SIM09"); print("AV",t[max(0,i-200):i+300])
    hrefs=[(x.inner_text(),x.get_attribute("href")) for x in a.locator("main a").all() if ET in (x.get_attribute("href") or "")]
    print(hrefs)
    a.goto(f"{s.b}/gestao/minhas-etapas/{I['edital']}/{ET}") if not hrefs else a.goto(s.b+hrefs[0][1])
    print(a.url); print(a.locator("main").inner_text()[:900]); print([(x.inner_text()[:40],x.get_attribute("href")) for x in a.locator("main a").all()][:14])
ambos(f)
