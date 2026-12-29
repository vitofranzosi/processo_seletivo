"""Falhas de página: duas pessoas no mesmo ato, uma falha na gestão, outra de quem só tem inscrição na Serra."""
from hom import *
nova_rede()
E="@treinamento.exemplo.test"; RT="processo_seletivo_runtime"
def cand(email):
    c=Candidato(email); c.entrar(); return c, sql(f"select id from inscricoes_inscricao where email='{email}' limit 1")[0][0]
a,ia=cand("cefor-c10r1p01"+E); b,ib=cand("cefor-c10r1p02"+E); o=Candidato("otavio.serrano@exemplo.test"); o.entrar(); io=sql("select id from inscricoes_inscricao where email='otavio.serrano@exemplo.test'")[0][0]
g=gestao(["gestor"],"gustavo.nogueira"); ref=lambda r: (re.search(r"referência: (\S+)",r.texto()) or [0,None])[1]
sql(f"revoke select on recursos_recurso from {RT}")
try:
    ra=[ref(a.get(f"/selecoes/inscricoes/{ia}/acompanhamento")) for _ in range(2)]; rb=ref(b.get(f"/selecoes/inscricoes/{ib}/acompanhamento")); ro=ref(o.get(f"/selecoes/inscricoes/{io}/acompanhamento"))
finally: sql(f"grant select on recursos_recurso to {RT}")
sql(f"revoke select on processos_processoseletivo from {RT}")
try: r=g.get("/gestao/"); rg=ref(r); print("gestao",r.status,rg)
finally: sql(f"grant select on processos_processoseletivo to {RT}")
print(ra,rb,ro)
ap=gestao(["apoio"],"silvia.moraes")
for n,c in (("A",ra[0]),("B",rb),("Serra",ro),("gestão",rg),("inexistente","ABCD-EFGH")):
    if c: r=ap.get(APOIO+"codigos/"+c); print("\n#",n,c,r.status,r.texto()[:900])
