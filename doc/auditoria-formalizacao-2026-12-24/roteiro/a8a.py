from conf import *
def f(s):
    c = s.novo(estado=str(S/"aud/st-bernardo.json")); c.goto(f"{B}/selecoes/inscricoes/{P['Bernardo']['insc']}/convocacao")
    c.locator("input[type=file]").first.set_input_files({"name": "historico FINAL (2) frente e verso.pdf", "mimeType": "application/pdf", "buffer": (S/"aud/v2.pdf").read_bytes()}); c.wait_for_timeout(300)
    bs = c.locator("main button").filter(visible=True); print([b.inner_text() for b in bs.all()])
    c.locator("main button", has_text=re.compile("^Enviar")).filter(visible=True).last.click(); c.wait_for_timeout(800); c.wait_for_load_state(); foto(c, "09b-portal-bernardo-corrigiu"); print(txt(c)[:900])
rodar(f)
