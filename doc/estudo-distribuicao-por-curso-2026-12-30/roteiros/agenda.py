# Uma banca da agenda por curso: em que banca o preenchimento automatico poe cada pessoa.
import json
from collections import Counter
from datetime import time, timedelta
from uuid import UUID
from django.utils import timezone
from processo_seletivo.agendamento.application import configurar, montar
from processo_seletivo.agendamento.domain.horarios import Banca, Configuracao
from processo_seletivo.agendamento.domain.nomes import PRESENCIAL
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.processos.models import Edital
from processo_seletivo.seguranca.domain import Actor
I = json.load(open("/private/tmp/claude-501/estudo-cursos/ids.json")); ed = Edital.objects.get(pk=I["edital"]); et = UUID(I["etapas"]["Prova didática"]); marta = Actor(I["marta"], "cefor", frozenset())
curso = {v: k for k, v in I["perfis"].items()}; dia = __import__('datetime').date(2027, 1, 24)  # o dia do cronograma ficticio
bancas = tuple(Banca(f"banca-{n}", nome, "Sala fictícia", n) for n, nome in enumerate(("Banca de Pedagogia", "Banca de Letras", "Banca de Matemática", "Banca de Informática"), 1))
configurar.salvar(actor=marta, edital=ed, etapa_id=et, configuracao=Configuracao(PRESENCIAL, 20, 10, ((dia, ((time(8), time(12)), (time(13), time(17)))),), bancas, "Fictício."), correlation_id="estudo")
previa = montar.previa_do_preenchimento(actor=marta, edital=ed, etapa_id=et)
pr = getattr(previa, "proposta", previa); perfil = {str(i.id): curso[str(i.profile_id)] for i in Inscricao.objects.filter(edital=ed)}
from processo_seletivo.agendamento.models import BancaDaAgenda
nome = {str(b.id): b.nome for b in BancaDaAgenda.objects.filter(agenda__edital=ed)}
chave = {"Banca de Pedagogia": "PED", "Banca de Letras": "LET", "Banca de Matemática": "MAT", "Banca de Informática": "INF"}
t = Counter((perfil[str(p.inscricao_id)], chave[nome[str(h.banca_id)]]) for p, h in pr.pares)
print("AGENDA AUTOMATICA:", len(pr.pares), "pessoas; na banca do proprio curso", sum(n for (a, b), n in t.items() if a == b))
montar.aplicar_preenchimento(actor=marta, edital=ed, etapa_id=et, assinatura=previa.assinatura, correlation_id="estudo")
