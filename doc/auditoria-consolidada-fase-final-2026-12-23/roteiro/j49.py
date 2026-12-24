from drv import *
D=S/"docs"
def f(s):
    if s.v=="antes": return
    # refaz a confirmação com o C11 (candidata 03, que ainda deve documentos) em várias larguras, sem reenviar: recarrega a confirmação na sessão
    for n in ("01","03","02"):
        c=s.candidato(f"cefor-c11r1p{n}@treinamento.exemplo.test"); u=[q.get_attribute("href") for q in c.locator("main a").all() if "acompanhamento" in (q.get_attribute("href") or "")][0]; c.goto(s.b+u.replace("acompanhamento","convocacao")); k=c.locator("main input[type=file]").count(); print(n,"inputs",k,c.locator("main h1").inner_text())
        falta=[x for x in c.locator("main input[type=file]").all() if x.evaluate("e=>!e.closest('details')")]
        if len(falta)>=2:
            for i,x in enumerate(falta): x.set_input_files(str(D/["diploma-cecilia.pdf","residencia-cecilia.pdf","diploma-estela.pdf"][i%3]))
            c.wait_for_timeout(300); b=c.locator("main button",has_text=re.compile("^Enviar .*documento")).last; print(b.inner_text()); b.click(); c.wait_for_timeout(1500)
            q=c.locator("main").locator(":text('Recebemos')").first
            box=c.evaluate("""()=>{const e=[...document.querySelectorAll('main *')].filter(x=>/^Recebemos/.test(x.innerText||'')).pop().closest('[role],[class]');const p=[...document.querySelectorAll('main *')].find(x=>/^Recebemos/.test(x.innerText||'')&&getComputedStyle(x).display!='inline');return [p.tagName+'.'+p.className+'#'+p.id,p.getAttribute('role'),getComputedStyle(p).display,getComputedStyle(p).gridTemplateColumns,p.outerHTML.slice(0,600)]}"""); print(box)
            for w in (1920,1366,1280,1024,768,375):
                c.set_viewport_size({"width":w,"height":900}); h=c.evaluate("""()=>[...document.querySelectorAll('main *')].find(x=>/^Recebemos/.test(x.innerText||'')&&getComputedStyle(x).display!='inline').getBoundingClientRect().height"""); print(w,"altura da confirmação",round(h))
                if w in (1366,375): s.foto(c,f"r01-confirmacao-{w}")
            break
if __name__=="__main__": ambos(f)
