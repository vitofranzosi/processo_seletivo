# Conclui todas as avaliacoes atribuidas na Prova didatica e consolida: a da banca errada passa igual.
import json
from decimal import Decimal
from uuid import UUID, uuid4
from processo_seletivo.avaliacoes.application.avaliacao import concluir
from processo_seletivo.avaliacoes.models import Atribuicao
from processo_seletivo.processos.models import Edital
from processo_seletivo.publicacoes.application.selectors import effective_version
from processo_seletivo.resultados.application.consolidacao import consolidar
from processo_seletivo.seguranca.domain import Actor
I = json.load(open("/private/tmp/claude-501/estudo-cursos/ids.json")); ed = Edital.objects.get(pk=I["edital"]); et = UUID(I["etapas"]["Prova didática"])
curso = {v: k for k, v in I["perfis"].items()}; banca = {m: c for c, ms in I["bancas"].items() for m in ms}
v = effective_version(edital_id=ed.id); at = list(Atribuicao.objects.filter(edital=ed, etapa_id=et, ativo=True).select_related("membro", "inscricao"))
for n, a in enumerate(at):
    concluir(ator=Actor(a.membro.identity_subject, "cefor", frozenset()), edital=ed, etapa_id=et, inscricao_id=a.inscricao_id, pontuacao=Decimal(60 + n % 40), parecer="Parecer fictício.", expected_revision=1, versao_reconhecida=v.id, correlation_id="estudo")
    if curso[str(a.inscricao.profile_id)] != banca[str(a.membro_id)]: print("CONCLUIDA PELA BANCA ERRADA, sem recusa:", a.inscricao.protocolo, curso[str(a.inscricao.profile_id)], "por", a.membro.display_label)
r = consolidar(actor=Actor(I["marta"], "cefor", frozenset()), processo_id=ed.processo_id, edital_id=ed.id, etapa_id=et, inscricao_ids=[a.inscricao_id for a in at], idempotency_key="estudo-consolidar-00001", correlation_id="estudo")
print("CONSOLIDADAS", r if isinstance(r, (int, str)) else (r.get("feitas") if isinstance(r, dict) else type(r)))
