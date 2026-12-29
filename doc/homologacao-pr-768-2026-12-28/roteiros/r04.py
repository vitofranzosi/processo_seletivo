"""Convocado com endereço recusado, documentos devolvidos, recurso."""
from hom import *
correio("normal")
E="@treinamento.exemplo.test"
regras(c550=["osvaldo.leite@exemplo.test","cefor-c26r1p03"+E], c452=["dirce.campos@exemplo.test"])
def t(rot,r,n=300): print(f"  {rot}: {r.status} {r.path} | {r.texto()[:n]}")
print("convocado recusado: SIM26 p03"); c=Candidato("cefor-c26r1p03"+E); t("pede",c.pedir(),80)
def ins(email,num): return sql(f"select i.id,i.protocolo from inscricoes_inscricao i join processos_edital e on e.id=i.edital_id where i.email='{email}' and e.number='{num}' and e.institution_scope='cefor'")[0]
print("SIM26 p01 entra e lê"); c=Candidato("cefor-c26r1p01"+E); c.entrar(); i,p=ins(c.email,"SIM26"); t("convocação",c.get(f"/selecoes/inscricoes/{i}/convocacao"),900)
r=c.get(f"/selecoes/inscricoes/{i}/requerimento"); t("req",r,300)
print("recurso SIM08 p06"); c=Candidato("cefor-c08r1p06"+E); c.entrar(); i,p=ins(c.email,"SIM08"); r=c.get(f"/selecoes/inscricoes/{i}/recorrer"); obj=re.findall(r'<option value="([a-z_]+:[0-9a-f-]{36})"',r.html); print(obj)
if obj:
  t("sem fund",c.post(f"/selecoes/inscricoes/{i}/recorrer",{"objeto":obj[0],"fundamentacao":""}),120)
  t("com",c.post(f"/selecoes/inscricoes/{i}/recorrer",{"objeto":obj[0],"fundamentacao":"Peço revisão do critério 1 (fictício)."}),160)
print("SIM09 p05, sem prazo"); c=Candidato("cefor-c09r1p05"+E); c.entrar(); i,p=ins(c.email,"SIM09"); t("acomp",c.get(f"/selecoes/inscricoes/{i}/acompanhamento"),900); t("post",c.post(f"/selecoes/inscricoes/{i}/recorrer",{"objeto":"resultado:"+i,"fundamentacao":"quero recorrer"}),200)
print("SIM12 p01..03")
for k in (1,2,3):
  c=Candidato(f"cefor-c12r1p0{k}"+E); c.entrar(); i,p=ins(c.email,"SIM12"); t(str(k),c.get(f"/selecoes/inscricoes/{i}/convocacao"),500)
print(sql("select ato,motivo,natureza from apoio_tentativanaoconcluida where ato in ('RECORRER','CANCELAR_INSCRICAO')"))
