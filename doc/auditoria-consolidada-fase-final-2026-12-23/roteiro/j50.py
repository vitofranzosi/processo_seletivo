from drv import *
from j18 import portal
D=S/"docs"
def f(s):
    if s.v=="antes": return
    c=s.candidato("cefor-c11r1p02@treinamento.exemplo.test"); u=[q.get_attribute("href") for q in c.locator("main a").all() if "acompanhamento" in (q.get_attribute("href") or "")][0]; c.goto(s.b+u.replace("acompanhamento","convocacao"))
    print(c.locator("main h1").inner_text(),c.locator("main input[type=file]").count(),c.locator("main").inner_text()[200:900])
    for d in c.locator("main details").all(): d.evaluate("e=>e.open=true")
    fs=c.locator("main input[type=file]"); 
    for i in range(min(2,fs.count())): fs.nth(i).set_input_files(str(D/["diploma-cecilia.pdf","residencia-cecilia.pdf"][i]))
    c.wait_for_timeout(300); b=c.locator("main button",has_text=re.compile("^Enviar .*documento")).last; print(b.inner_text()); b.click(); c.wait_for_timeout(1500)
    e=c.locator("#confirmacao"); 
    for w in (1920,1366,1280,1024,768,600,375):
        c.set_viewport_size({"width":w,"height":900}); bb=e.bounding_box(); print(w,round(bb["width"]),"x",round(bb["height"]),e.evaluate("e=>[getComputedStyle(e).display,getComputedStyle(e).gridTemplateColumns,getComputedStyle(e).flexDirection,[...e.children].map(x=>x.tagName+Math.round(x.getBoundingClientRect().width))]"))
        if w in (1366,375): s.foto(c,f"r01-confirmacao-{w}")
if __name__=="__main__": ambos(f)
