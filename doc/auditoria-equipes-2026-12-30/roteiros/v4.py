from nav import *
n=N(); g=n.entrar("Helena Prado"); pid=IDS["grande"][0]
import subprocess
g.goto(B+f"/gestao/processos/{pid}/comissao"); print(n.medir(), g.locator("div.aviso").count())
n.fim()
import nav
n=N(); g=n.g; g.goto("http://localhost:8292/gestao/identificar"); g.get_by_role("link",name=re.compile("conta institucional")).click(); g.get_by_role("link",name="Helena Prado").click(); g.wait_for_load_state()
g.goto(f"http://localhost:8292/gestao/processos/{pid}/comissao"); print(g.locator("div.aviso").inner_text()); n.foto("90-aviso-por-motivo",False)
g.set_viewport_size({"width":375,"height":812}); g.goto(f"http://localhost:8292/gestao/processos/{pid}/comissao"); print(n.medir()); n.foto("91-aviso-375",False)
n.fim()
