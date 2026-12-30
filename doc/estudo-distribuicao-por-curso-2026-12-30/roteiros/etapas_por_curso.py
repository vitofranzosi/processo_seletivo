# O que acontece com os outros cursos quando so um deles tem Resultado numa Etapa.
import json
from collections import Counter
from uuid import UUID
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.processos.models import Edital
from processo_seletivo.resultados.application.prontidao import panorama_da_etapa
from processo_seletivo.comissoes.domain.etapas import etapas_vigentes
I = json.load(open("/private/tmp/claude-501/estudo-cursos/ids.json")); ed = Edital.objects.get(pk=I["edital"]); curso = {v: k for k, v in I["perfis"].items()}
perfil = {i.id: curso[str(i.profile_id)] for i in Inscricao.objects.filter(edital=ed)}
for nome, e in I["etapas"].items():
    p = panorama_da_etapa(edital=ed, etapa=etapas_vigentes(ed)[UUID(e)])
    print(nome, "| participam:", dict(Counter(perfil[i] for i in p["participantes"])), "| demais:", dict(Counter((perfil[i], s[0]) for i, s in p["estados"].items() if i not in p["participantes"])))
# "Uma Etapa por curso" em sequencia: a Etapa seguinte a uma em que so Pedagogia tem Resultado. Le o conteudo
# publicado sem a Analise documental (que tem corte), em memoria: a anterior da Entrevista passa a ser a de Titulos.
import copy
from processo_seletivo.comissoes.domain.etapas import conteudo_vigente
ct = copy.deepcopy(conteudo_vigente(ed)); doc = I["etapas"]["Análise documental"]; ct["stages"] = [s for s in ct["stages"] if s["id"] != doc]
for p_ in ct["profiles"]:
    for mk in p_["classificationMilestones"]: mk["cutRule"] = None
vig = {UUID(s["id"]): s for s in ct["stages"]}; e = UUID(I["etapas"]["Entrevista"])
p = panorama_da_etapa(edital=ed, etapa=vig[e], etapas_vigentes=vig, conteudo=ct)
print("ETAPA SEGUINTE A UMA QUE SO PEDAGOGIA FEZ | participam:", dict(Counter(perfil[i] for i in p["participantes"])), "| demais:", dict(Counter((perfil[i], s[0]) for i, s in p["estados"].items() if i not in p["participantes"])))
