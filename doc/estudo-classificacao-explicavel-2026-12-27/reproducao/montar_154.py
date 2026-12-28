"""Monta, num banco descartável, o Edital do modelo 4 (referência: 154/2025) com população fictícia, pelos comandos do GPS."""
import os, sys, random
sys.path.insert(0, os.getcwd());
import django; django.setup()
from django.conf import settings; settings.ALLOWED_HOSTS=["*"]
from datetime import date, timedelta
from django.utils import timezone
from rest_framework.test import APIClient
from tests.fixtures.modelos_de_edital import _criar_edital, aplicar_referencia, ELABORADORA
from tests.fixtures.publicacao import levar_a_publicacao, encerrar_inscricoes
from tests.fixtures.comissao import alocar_em, constituir
from tests.fixtures.mesa import distribuir_para
from tests.conftest import ator_institucional
from tests.fixtures.relatorio import cpf_valido
from processo_seletivo.comissoes.domain.funcoes import Funcao
from processo_seletivo.inscricoes.models import Inscricao, ValorDeFato
from processo_seletivo.avaliacoes.application.avaliacao import concluir
from processo_seletivo.resultados.application.consolidacao import consolidar
from tests.fixtures.autoridades import garantir_o_cefor
garanti=garantir_o_cefor()
api=APIClient(); gestor=ator_institucional("carlos","comissao:gerir")
e=_criar_edital(api,"cefor","PS-2026-154","154","estudo-classificacao-0001")
aplicar_referencia(e,ator_institucional(*ELABORADORA),chave="ingresso-por-titulos-com-reserva",ancora=timezone.localdate()-timedelta(days=5))
def unidade_oferta(ed): pass
e=levar_a_publicacao(api,e,regravar_rascunho=False)
v=e.versoes_consolidadas.latest("materialized_at"); c=v.content
P=next(p for p in c["profiles"] if p["code"]=="P01"); L={m["code"]:m["id"] for m in P["competitionModalities"]}
F={f["code"]:f["id"] for f in P["declaredFacts"]}; T=next(s for s in c["stages"] if s["forma"]=="PONTUADA")
print(P["name"],P["vacancyTable"],L,F)
NOMES="Adriana Alves|Bernardo Bastos|Camila Coutinho|Daniel Dutra|Eliane Esteves|Felipe Fraga|Giovana Gomes|Heitor Horta|Isabela Ivo|Jorge Jardim|Karina Klein|Leandro Lopes|Marcela Mattos|Nelson Neves|Olívia Ourique|Paulo Peçanha|Quésia Queiroz|Rodrigo Rangel|Simone Salles|Tiago Tavares|Úrsula Uchoa|Vinícius Vidal|Wanda Wagner|Xavier Ximenes|Yara Yunes|Zélia Zanotti|André Araújo|Beatriz Braga|César Campos|Débora Dias|Eduardo Emerick|Fernanda Faria|Gustavo Garcia|Helena Holanda|Igor Imperial|Juliana Justo|Kleber Kister|Larissa Lima|Márcio Moraes|Natália Nunes|Otávio Oliveira|Priscila Pinto|Rafaela Ramos|Sérgio Souza|Tatiana Teles|Ubirajara Uliana|Valéria Viana|Wesley Wandermurem|Ana Paula Zago|Bruno Zorzal|Cíntia Amorim|Diego Bicalho|Érica Caldas|Fábio Demoner|Gláucia Elias|Hugo Ferraz|Ingrid Guimarães|João Pedro Hott|Kelly Inácio|Luciano Jorge|Mônica Krüger|Nilton Lacerda".split("|")
R=random.Random(154)
# (reside, vínculo, docente, gestor, outros em meses, experiência declarada, nascimento)
pop=[]
for k in range(62):
    d=R.randint(4,36); g=R.choice([0,0,0,0,6,12,18,24,36]); o=R.choice([0,0,0,4,8,16])
    pop.append([R.choice([0,10,10]),R.choice([0,10,10,10]),d,g,o,min(240,d+g+R.randint(0,60)),date(R.randint(1966,1999),R.randint(1,12),R.randint(1,28))])
mod={}
for k in (6,23,38,55): mod[k]="PcD"
for k in (1,4,9,12,16,20,26,29,33,37,42,46,50,53,57,60): mod[k]="PPI"
def pts(x): return x[0]+x[1]+x[2]+x[3]+x[4]/2
# Empates plantados onde eles decidem: na fronteira das 25 vagas da ampla e das 9 da PPI.
ordem=sorted(range(61),key=lambda k:-pts(pop[k]))
ppi=[k for k in ordem if mod.get(k)=="PPI"]; a2,b2=ppi[8],ppi[9]; pop[b2][:5]=pop[a2][:5]; pop[a2][5]=pop[b2][5]=36; pop[a2][6]=date(1979,3,14); pop[b2][6]=date(1984,8,2)
ordem=sorted(range(61),key=lambda k:-pts(pop[k])); livres=[k for k in ordem[22:32] if k not in mod]; a=next(k for k in ordem[24:] if k not in mod); 
b=next(k for k in ordem[ordem.index(a)+1:] if k not in mod); alvo=pts(pop[ordem[24]])
pop[a][:5]=[10,10,int(alvo-20-6),6,0]; pop[b][:5]=[0,10,int(alvo-10-6),6,0]; pop[ordem[24]][5]=62 if ordem[24]!=a else 58; pop[a][5]=58; pop[b][5]=41
print("fronteira",pts(pop[a]),pts(pop[b]),alvo)
agora=timezone.now(); ins=[]
for k,n in enumerate(NOMES):
    i=Inscricao.objects.create(created_at=agora,identity_subject=f"cpf:estudo-{k:04d}",edital=e,profile_id=P["id"],nome=n,cpf=cpf_valido(810000000+k),cpf_normalizado=cpf_valido(810000000+k).replace(".","").replace("-",""),email=f"estudo{k}@exemplo.test")
    ValorDeFato.objects.bulk_create([ValorDeFato(inscricao=i,fato_id=F["EXPERIENCIA"],valor_inteiro=pop[k][5],congelado_em=agora,versao=v),ValorDeFato(inscricao=i,fato_id=F["NASCIMENTO"],valor_data=pop[k][6],congelado_em=agora,versao=v)])
    Inscricao.objects.filter(pk=i.pk).update(status="SUBMETIDA",protocolo=f"INS-2026-{k+1:04d}",submitted_at=agora,versao_aceita=v,declaracoes_aceitas_em=agora,modality_id=L[mod[k]] if k in mod else L["AC"])
    ins.append(i)
e=encerrar_inscricoes(api,e,timezone.now()-timedelta(minutes=1))
membros=constituir(gestor,e.processo,[("maria",Funcao.PRESIDENTE),("joao",Funcao.MEMBRO)])
for et in c["stages"]: alocar_em(gestor,e.processo,membros["joao"],e,et["id"])
cen={"edital":e,"processo":e.processo,"membros":membros,"etapa":T["id"]}
feitas=[i for k,i in enumerate(ins) if k!=61]          # Nilton Lacerda fica sem avaliação, de propósito
distribuir_para(cen,gestor,["joao"],ins,chave="lote-0001")
v2=e.versoes_consolidadas.latest("materialized_at")
def ficha(k):
    x=pop[k]; vals=[("pontos",x[0]),("pontos",x[1]),("quantidade",x[2]),("quantidade",x[3]),("quantidade",x[4])]
    return [{"criterionId":cr["id"],t:str(q),"justificativa":""} for cr,(t,q) in zip(T["criteria"],vals)]
for i in feitas:
    concluir(ator=ator_institucional("joao"),edital=e,etapa_id=T["id"],inscricao_id=i.id,pontuacao=None,sentido=None,criterios=ficha(ins.index(i)),parecer="Conferido.",expected_revision=1,versao_reconhecida=v2.id,correlation_id="estudo")
consolidar(actor=ator_institucional("maria"),processo_id=e.processo.id,edital_id=e.id,etapa_id=T["id"],inscricao_ids=[i.id for i in feitas],idempotency_key="consolidar-estudo-1",correlation_id="estudo")
print("EDITAL",e.id,"MARCO",P["classificationMilestones"][0]["id"],"LISTAS",L)
