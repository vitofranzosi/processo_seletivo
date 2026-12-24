from conf import *
import shutil, os
A=S/"arquivos/convocacoes/0cde71fe-5fc5-46cc-8886-079a1a5c6e62"; f=A/"6905878a53c448cc894e41eaf11c86a6.pdf"; g=A/"7dc3e0e25b6a4c3c8a6efa311e815068.pdf"
def h(s):
    b=s.inst("Bia"); og=g.read_bytes(); os.rename(f,str(f)+".fora")
    try:
        b.goto(FORM); a=b.locator("article",has_text="Bernardo"); u=B+a.locator("li",has_text="CPF").first.locator("a").first.get_attribute("href"); b.goto(u); print("AUSENTE",txt(b)[:300])
        b.goto(FORM); b.locator("article",has_text="Bernardo").get_by_role("button",name="Exportar esta pessoa").click(); b.wait_for_load_state(); foto(b,"63-pessoa-com-falha"); print("PESSOA",txt(b)[:400])
        b.goto(FORM); b.get_by_role("button",name=re.compile("todos os aptos")).click(); b.wait_for_load_state(); foto(b,"64-verificacao-parcial"); print("LOTE",txt(b)[:1200])
        os.rename(str(f)+".fora",f)  # restaurado entre os dois passos: a verificação envelheceu
        b.get_by_role("button",name=re.compile("Baixar pacote")).click(); b.wait_for_load_state(); foto(b,"65-defasada"); print("DEFASADA",txt(b)[:400])
        g.write_bytes(og+b"x"); b.goto(FORM); b.locator("article",has_text="Bernardo").get_by_role("button",name="Exportar esta pessoa").click(); b.wait_for_load_state(); print("ADULTERADO",txt(b)[:400])
    finally:
        g.write_bytes(og); os.path.exists(str(f)+".fora") and os.rename(str(f)+".fora",f)
    b.goto(FORM); b.locator("article",has_text="Fernando").locator("input[type=checkbox]").check(); b.get_by_role("button",name=re.compile("as marcadas")).click(); b.wait_for_load_state(); print("SELECAO",txt(b)[:300]); 
    with b.expect_download() as d: b.get_by_role("button",name=re.compile("Baixar pacote")).click()
    d.value.save_as(DL/("3-"+d.value.suggested_filename)); print(d.value.suggested_filename)
    p=s.demo("treino.presidencia"); p.goto(ED.rstrip("/")+"/trilha"); print(p.url,txt(p)[:200])
rodar(h)
