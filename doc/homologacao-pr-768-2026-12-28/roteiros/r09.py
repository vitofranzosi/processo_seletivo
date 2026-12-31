"""Matriz de papéis: quem abre o quê; e o que o papel Apoio abre fora da tela dele."""
from hom import *
import re
papeis=re.findall(r'"([a-z_]+)": \(',(Path(os.environ["RAIZ"] + "/backend/processo_seletivo/interface/identidade.py").read_text().split("PAPEIS = {")[1].split("\n}\n")[0]))
nid=sql("select id from identidade_candidateidentity where nome like 'Nádia%'")[0][0]
iid,ed,pr=sql("select i.id,i.edital_id,e.processo_id from inscricoes_inscricao i join processos_edital e on e.id=i.edital_id where i.email='nadia.quintela@exemplo.test'")[0]
end=sql("select id from identidade_desafiodeacesso where email_canonico='olavo.pires@gmial.com'")[0][0]
rotas={"procura":APOIO,"pessoa":f"{APOIO}pessoas/{nid}","endereco":f"{APOIO}enderecos/{end}","codigo":f"{APOIO}codigos/F8UE-B75K","equipe":f"{APOIO}equipe/treino.avaliacao1","ficha":f"/gestao/inscricoes/{iid}","trilha":"/gestao/trilha-da-unidade"}
print("papel".ljust(16),*rotas)
for p in papeis+[None]:
    g=gestao([p] if p else [],"p."+str(p)); print(str(p).ljust(16),[g.get(u).status for u in rotas.values()], g.post(f"{APOIO}pessoas/{nid}/inscricoes/{iid}/reenviar-confirmacao").status if p!="gestor" else "-")
a=gestao(["apoio"],"silvia.moraes"); r=a.get("/gestao/"); print("entrada do apoio:",r.path,r.status,r.texto()[:300])
print("menu:",re.sub(r"\s+"," ",re.sub(r"<[^>]+>"," ",re.search(r'<nav[^>]*class="[^"]*(?:barra|lateral|menu)[^"]*".*?</nav>',r.html,re.S).group(0))) if re.search(r'<nav[^>]*class="[^"]*(?:barra|lateral|menu)[^"]*".*?</nav>',r.html,re.S) else re.findall(r'href="(/gestao/[^"]*)"',r.html)[:20])
for u in ["/gestao/minhas-atividades","/gestao/visao-geral","/gestao/agenda",f"/gestao/processos/{pr}",f"/gestao/editais/{ed}",f"/gestao/editais/{ed}/inscricoes"]: print(u[:40],a.get(u).status)
