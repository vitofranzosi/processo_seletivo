import copy, json
from datetime import timedelta
from django.utils import timezone
from processo_seletivo.seguranca.autenticacao import resolver_pessoa
from processo_seletivo.seguranca.application import acessos
from processo_seletivo.seguranca.domain import Actor
from processo_seletivo.treinamento import construcao as c
from processo_seletivo.treinamento.identificadores import do_molde
from processo_seletivo.processos.application.commands import create_process_with_first_edital, add_edital
from processo_seletivo.processos.models import Edital, ProcessoSeletivo
from processo_seletivo.comissoes.application.comissao import adicionar_varios
from types import SimpleNamespace as NS
import inspect, processo_seletivo.seguranca.provedores as pv
AGORA = timezone.now()
AUT="00000000-0000-0000-0000-000000000601"
def pessoa(nome):
    ident = ".".join([nome.lower().split()[0], nome.lower().split()[-1]])
    import unicodedata
    ident = unicodedata.normalize("NFD", ident).encode("ascii","ignore").decode()
    p,_ = resolver_pessoa(NS(provedor="homologacao", identificador=ident, nome=nome, email=f"{ident}@exemplo.test"))
    return p
ACES = Actor("implantacao.demo","cefor",frozenset({"acesso:gerir","acesso:consultar"}))
def papel(p,*papeis):
    for x in papeis:
        try: acessos.conceder(ACES,pessoa=p,escopo="cefor",papel=x,motivo="Ambiente de simulação da auditoria.",now=timezone.now())
        except Exception as e: print("papel",x,e)
glenda=pessoa("Helena Prado"); papel(glenda,"gestor")          # administra a unidade
celso=pessoa("Celso Viana")
papel(pessoa("Bianca Lopes"),"elaborador"); papel(pessoa("Paulo Nery"),"publicador"); papel(pessoa("Joana Freire"),"julgador")
papel(pessoa("Rita Salgado"),"formalizacao"); papel(pessoa("Otto Mendes"),"formalizacao")
NOMES="""Marta Azevedo;Rui Tavares;Lia Moura;André Paiva;Beatriz Nunes;Caio Freitas;Daniela Rocha;Eduardo Lins;Fernanda Melo;Gustavo Pires;Heloísa Dutra;Igor Bastos;Júlia Campos;Kleber Matos;Larissa Vieira;Marcos Teles;Natália Porto;Orlando Reis;Patrícia Guedes;Rafael Moraes;Sandra Cunha;Tiago Borges;Úrsula Ramos;Vítor Sales;Wanda Leite;Yuri Barreto;Zélia Fontes;Aline Couto;Bruno Farias;Clara Meireles;Diego Amaral;Elisa Barros;Fábio Queiroz;Gabriela Assis;Hugo Peixoto;Irene Valadares;João Serpa;Karen Lacerda;Leandro Brito;Mônica Torres;Nilo Sampaio;Olívia Castro""".split(";")
elenco=[pessoa(n) for n in NOMES]
ETAPAS_NOMES={"Prova objetiva":"Prova didática"}
class M(c.Montagem):
    proc_existente=None; cod=""; num="";titulo_proc="";titulo_ed=""
    @property
    def numero(self): return self.num
    @property
    def codigo_do_processo(self): return self.cod
    def criar(self):
        ed={"number":self.num,"year":self.ano,"contactEmail":"selecao@exemplo.test","title":self.titulo_ed,"description":"Edital fictício da simulação."}
        if self.proc_existente is None:
            self.processo,_=create_process_with_first_edital(actor=self.ator(c.GESTAO),data={"institutionalCode":self.cod,"title":self.titulo_proc,"firstEdital":ed},idempotency_key=self.chave("processo"),correlation_id=self.correlacao)
            self.edital=Edital.objects.get(processo=self.processo)
        else:
            self.processo=self.proc_existente
            self.edital,_=add_edital(actor=self.ator(c.GESTAO),processo_id=self.processo.id,data=ed,idempotency_key=self.chave("edital-novo"),correlation_id=self.correlacao)
def montar(codigo,cod,num,tp,te,*,existente=None,muitas=False,inscritos=0,publicar=True):
    m=M(codigo=codigo,rodada=1,unidade="cefor",autoridade_id=AUT,titulo=te)
    m.proc_existente=existente;m.cod=cod;m.num=num;m.titulo_proc=tp;m.titulo_ed=te
    m.criar()
    perfis=c.perfil_de_notas()
    if muitas:
        import uuid
        base=perfis[0]; perfis=[]
        for n,(cod_,curso) in enumerate([("PED","Pedagogia"),("LET","Letras"),("MAT","Matemática"),("INF","Informática")]):
            if n==0: q=copy.deepcopy(base)
            else:
                texto=json.dumps(base,default=str)
                import re as _re
                etapas_ids={do_molde(x) for x in ("d1","d2","d3","d4","d5")}
                troca={}
                def sub(m):
                    v=m.group(0)
                    if v in etapas_ids or v[-2:].startswith(("c","d","7")): return v
                    return troca.setdefault(v,str(uuid.uuid5(uuid.NAMESPACE_URL,f"{num}-{curso}-{v}")))
                q=json.loads(_re.sub(r"00000000-0000-0000-0099-[0-9a-f]{12}",sub,texto))
            q["code"]=cod_; q["name"]=f"Docente formador — {curso}"; q["description"]=f"Curso de {curso}."
            perfis.append(q)
    a_mais=[];ev=[]
    if muitas:
        a_mais=[c.etapa_da_verificacao(),{**c.etapa_da_entrevista(),"order":4}]
        ev=[c.evento_da_verificacao(m.agora-timedelta(hours=1),m.agora+timedelta(days=7)),c.evento_da_entrevista(m.agora+timedelta(days=8),m.agora+timedelta(days=12))]
    m.elaborar(perfis=perfis,inicio=m.agora-timedelta(days=10),duracao_dias=40,documentos=[d for d in c.documentos_de_notas() if not (muitas and 'Autodeclara' in d['name'])],etapas_a_mais=a_mais,eventos_a_mais=ev,ordem_cronologica=muitas)
    if not publicar: return m,[]
    m.publicar()
    ins=m.inscrever(inscritos,reservada=(inscritos,)) if inscritos else []
    if inscritos: m.encerrar_inscricoes(timezone.now())
    return m,ins
a,_=montar("C91","PS-2026-011","11","Tutores a distância — Informática na Educação","Tutores de Informática na Educação",inscritos=6)
b1,ib=montar("C92","PS-2026-020","20","Docentes e tutores UAB","Docentes formadores UAB",muitas=True,inscritos=12)
b2,_=montar("C93","PS-2026-020","21","","Tutores UAB",existente=b1.processo,muitas=True)
d,_=montar("C94","PS-2026-030","30","Professor substituto — Matemática","Professor substituto",publicar=False)
adicionar_varios(actor=a.ator(c.GESTAO),processo_id=b1.processo.id,entradas=[(p.username,p.first_name) for p in elenco[1:]],funcao="MEMBRO",idempotency_key="grande-membros-000001",correlation_id="sim")
adicionar_varios(actor=a.ator(c.GESTAO),processo_id=b1.processo.id,entradas=[(elenco[0].username,elenco[0].first_name)],funcao="PRESIDENTE",idempotency_key="grande-membros-000002",correlation_id="sim")
json.dump({"simples":[str(a.processo.id),str(a.edital.id)],"grande":[str(b1.processo.id),str(b1.edital.id),str(b2.edital.id)],"rascunho":[str(d.processo.id),str(d.edital.id)],"pessoas":{p.first_name:p.username for p in elenco}},open("/tmp/auditoria-equipes/ids.json","w"),ensure_ascii=False,indent=1)
print("ok")
