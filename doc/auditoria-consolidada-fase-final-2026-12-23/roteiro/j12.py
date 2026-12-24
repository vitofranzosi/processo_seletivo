from drv import *
D=S/"docs"
def f(s):
    # Alice: escolhe os dois arquivos e envia; conta gestos
    c=s.candidato("cefor-c09r1p01@treinamento.exemplo.test"); c.get_by_role("link",name="Ver convocação").first.click(); c.wait_for_load_state()
    f0=c.locator("main input[type=file]"); g=0
    f0.nth(0).set_input_files(str(D/"diploma-alice.pdf")); f0.nth(1).set_input_files(str(D/"residencia-alice.pdf")); g+=2; c.wait_for_timeout(300)
    s.foto(c,"c04-dois-escolhidos")
    if s.v=="antes":
        c.locator("main form button",has_text="Enviar").first.click(); g+=1; c.wait_for_load_state(); s.foto(c,"c05-apos-primeiro-envio")
        ainda=c.locator("main input[type=file]"); print("restam inputs",ainda.count(),"com arquivo?",[x.evaluate("e=>e.files.length") for x in ainda.all()])
        ainda.last.set_input_files(str(D/"residencia-alice.pdf")); g+=1; c.locator("main form button",has_text="Enviar").first.click(); g+=1
    else:
        c.locator("main button",has_text=re.compile("^Enviar (2 )?documentos")).last.click(); g+=1; c.wait_for_timeout(800)
    c.wait_for_load_state(); c.wait_for_timeout(500); s.foto(c,"c06-tudo-enviado"); print("GESTOS",g); print(c.locator("main").inner_text()[:2300])
    # Bernardo: diploma ruim + residencia ; Cecilia nada
    b=s.candidato("cefor-c09r1p02@treinamento.exemplo.test"); b.get_by_role("link",name="Ver convocação").first.click(); b.wait_for_load_state()
    for n in ("diploma","residencia"):
        i=b.locator("main input[type=file]"); (i.first if n=="diploma" else i.last).set_input_files(str(D/f"{n}-bernardo.pdf"))
        if s.v=="antes": b.locator("main form button",has_text="Enviar").first.click(); b.wait_for_load_state()
    if s.v=="depois": b.locator("main button",has_text=re.compile("^Enviar (2 )?documentos")).last.click(); b.wait_for_timeout(1200)
    print("BERNARDO",b.locator("main").inner_text()[:700])
    s.candidato("cefor-c09r1p03@treinamento.exemplo.test")
ambos(f)
