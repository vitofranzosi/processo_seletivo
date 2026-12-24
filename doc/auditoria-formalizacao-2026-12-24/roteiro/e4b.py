from conf import *
def h(s):
    e=s.inst("Edu"); mk=M["INF"].split("/")[-2]; e.goto(ED.rstrip("/")+"/matriculas?populacao=CONVOCACAO:"+mk); foto(e,"42-matriculas-previa"); print(txt(e)[600:2600])
    with e.expect_download() as d: e.locator("main form[method=post] button").last.click()
    d.value.save_as(DL/d.value.suggested_filename); print(d.value.suggested_filename)
rodar(h)
