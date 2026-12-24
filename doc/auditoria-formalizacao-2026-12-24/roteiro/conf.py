from drv import *
M = json.loads((S/"aud/marcos.json").read_text())
def url(q, x="/documentos"): return B + M[P[q]["curso"]] + "/" + P[q]["conv"] + x
def conferir(p, q, pend=None):
    """Confere tudo o que há a conferir da pessoa; `pend` = {trecho do nome: motivo}."""
    pend = pend or {}; n = 0
    p.goto(url(q))
    while True:
        fs = p.locator("main [id^=item-]", has_text=re.compile("aguardando (nova )?conferência")).locator("form").filter(has=p.get_by_role("button", name="Registrar conferência"))
        if n >= 8 or not fs.count(): break
        fm = fs.first; it = fm.locator("xpath=ancestor::*[starts-with(@id,'item-')][1]"); nome = it.inner_text().split("\n")[0]
        ab = it.locator("a", has_text=re.compile("^Abrir")).last
        if n == 0: ab.click(); p.wait_for_timeout(300); fe = p.locator("dialog[open] button", has_text="Fechar"); fe.count() and fe.first.click()
        else: assert p.request.get(B + ab.get_attribute("href")).ok
        mot = next((m for k, m in pend.items() if k in nome), None)
        fm.locator(f"input[value={'PENDENTE' if mot else 'CONFORME'}]").check(force=True)
        if mot: fm.locator("[name=motivo]").fill(mot)
        fm.get_by_role("button", name="Registrar conferência").click(); p.wait_for_timeout(350); p.goto(url(q)); n += 1
    return n
