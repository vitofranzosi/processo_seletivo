# Um recurso com reavaliacao determinada: o que o rodizio e o lote manual fazem com ela.
import json
from decimal import Decimal
from uuid import UUID, uuid4
from django.utils import timezone
from processo_seletivo.avaliacoes.application import distribuicao as d
from processo_seletivo.avaliacoes.application.avaliacao import concluir
from processo_seletivo.avaliacoes.models import Atribuicao
from processo_seletivo.processos.models import Edital
from processo_seletivo.publicacoes.application.selectors import effective_version
from processo_seletivo.recursos.application.julgar import julgar
from processo_seletivo.recursos.application.selectors import reavaliacoes_pendentes
from processo_seletivo.resultados.application.consolidacao import consolidar
from processo_seletivo.seguranca.domain import Actor
from processo_seletivo.treinamento import construcao as c, identificadores as ids
P = "/private/tmp/claude-501/estudo-cursos/"
I = json.load(open(P + "ids.json")); ed = Edital.objects.get(pk=I["edital"]); prova = UUID(I["etapas"]["Prova didática"]); tit = UUID(I["etapas"]["Análise de títulos"])
curso = {v: k for k, v in I["perfis"].items()}; banca = {m: x for x, ms in I["bancas"].items() for m in ms}; marta = Actor(I["marta"], "cefor", frozenset())
m = c.Montagem(codigo="C91", rodada=1, unidade="cefor", autoridade_id="00000000-0000-0000-0000-000000000601", titulo="x"); m.edital, m.processo = ed, ed.processo
m.pessoas = [ids.pessoa("cefor", "C91", 1, n) for n in range(1, 21)]
v = effective_version(edital_id=ed.id)
ped = [a.inscricao for a in Atribuicao.objects.filter(edital=ed, etapa_id=prova, ativo=True).select_related("inscricao") if curso[str(a.inscricao.profile_id)] == "PED"]
from processo_seletivo.recursos.models import Recurso
from processo_seletivo.resultados.models import ResultadoEtapa
r = Recurso.objects.filter(inscricao__edital=ed).first()
if r is None:
    d.distribuir(actor=marta, processo_id=ed.processo_id, edital_id=ed.id, etapa_id=tit, membro_ids=[I["bancas"]["PED"][0]], inscricao_ids=[i.id for i in ped], idempotency_key="estudo-titulos-0000001", correlation_id="estudo")
    for a in Atribuicao.objects.filter(edital=ed, etapa_id=tit, ativo=True).select_related("membro"):
        concluir(ator=Actor(a.membro.identity_subject, "cefor", frozenset()), edital=ed, etapa_id=tit, inscricao_id=a.inscricao_id, pontuacao=Decimal(50), parecer="Parecer fictício.", expected_revision=1, versao_reconhecida=v.id, correlation_id="estudo")
    consolidar(actor=marta, processo_id=ed.processo_id, edital_id=ed.id, etapa_id=tit, inscricao_ids=[i.id for i in ped], idempotency_key="estudo-consolidar-00002", correlation_id="estudo")
    ato = m.emitir_ordem(quem=I["marta"]) if I["marta"] in c._PERMISSOES else None
    if ato is None:
        c._PERMISSOES[I["marta"]] = (); ato = m.emitir_ordem(quem=I["marta"])
    m.divulgar(ato)
    alvo = next(i for i in ped if any(p["subject"] == i.identity_subject for p in m.pessoas))
    r = m.recorrer(alvo, "Peço nova avaliação da prova", "um"); m.admitir_recurso(r, "um")
    from processo_seletivo.resultados.models import ResultadoEtapa
alvo = r.inscricao
vigente = ResultadoEtapa.objects.filter(inscricao=alvo, etapa_id=prova).order_by('-consolidado_em').first()
julgar(actor=m.ator(c.JULGAMENTO), recurso_id=r.id, especie="REAVALIACAO_DETERMINADA", motivacao="Reavaliação determinada (fictício).", etapa_id=prova, idempotency_key="estudo-julgar-000000001", correlation_id="estudo", assinatura_do_resultado=str(vigente.pk))
print("PENDENTES", [str(k[0]) for k in reavaliacoes_pendentes(ed)], alvo.protocolo)
todos = [UUID(x) for ms in I["bancas"].values() for x in ms]
_, _, pares, _, fora, _ = d._plano_do_rodizio(ed.processo, ed, prova, todos, instante=timezone.now(), ator=marta)
print("RODIZIO COM A REAVALIACAO PENDENTE:", len(pares), "pares propostos;", len(fora), "fora")
res = d.distribuir(actor=marta, processo_id=ed.processo_id, edital_id=ed.id, etapa_id=prova, membro_ids=[I["bancas"]["MAT"][0]], inscricao_ids=[alvo.id], idempotency_key="estudo-reavaliar-000001", correlation_id="estudo")
print("REAVALIACAO DE PEDAGOGIA ENTREGUE A BANCA DE MATEMATICA, NO LOTE MANUAL:", res["feitas"], "atribuida;", res["recusadas"], "recusadas")
json.dump({"recurso": str(r.id), "alvo": alvo.protocolo}, open(P + "recurso.json", "w"))
