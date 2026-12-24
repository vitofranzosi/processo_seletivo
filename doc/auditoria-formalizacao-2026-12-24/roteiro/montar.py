import sys, json; sys.path.insert(0, "/private/tmp/claude-501/s/203744916769/scratchpad/aud")
from comum import *
from decimal import Decimal
from datetime import date
from django.db import transaction
from processo_seletivo.processos.management.commands.seed_demo import (_relogio_atrasado, ator, cadastrar_autoridade, GERIR_AUTORIDADES, CARGO_DO_EDITAL, CARGO_DO_RESULTADO)
from processo_seletivo.editais.application.requerimento import atualizar_requerimento_de_matricula
from processo_seletivo.treinamento.servico import _correio_inerte
from processo_seletivo.treinamento import servico

DIAS = 20
AUT = [cadastrar_autoridade(actor=ator("gabriel.gestor", GERIR_AUTORIDADES), cargo=k, inicio_vigencia=date.today() - timedelta(days=365), idempotency_key="aud-form-" + k[:20], correlation_id="aud").pk for k in (CARGO_DO_EDITAL, CARGO_DO_RESULTADO)]
NOTAS = {"INF": ["9.8", "9.5", "9.0", "8.8", "8.5", "8.0", "7.5"], "LOG": ["9.4", "9.1", "8.7", "8.2"]}
TITULO = "Cursos técnicos subsequentes — ingresso 2027/1"
with _relogio_atrasado(DIAS), _correio_inerte(), transaction.atomic():
    m = Montagem(codigo="C77", rodada=1, unidade=UNIDADE, autoridade_id=str(AUT[0]), titulo=TITULO)
    m.criar()
    m.elaborar(perfis=cursos(), inicio=m.agora - timedelta(days=10), duracao_dias=40, documentos=documentos())
    m.edital.refresh_from_db()
    atualizar_requerimento_de_matricula(actor=m.ator(c.ELABORACAO), edital_id=m.edital.id, expected_revision=m.edital.revision, momento="AT_CALL",
        declaracao="Declaro, sob as penas da Lei, que as informações prestadas neste Requerimento de Matrícula são verdadeiras.", correlation_id="aud")
    m.edital.refresh_from_db()
    m.publicar()
    insc = {"INF": m.inscrever(7)}
    m.curso = "LOG"; insc["LOG"] = m.inscrever(4, reservada=(9,)); m.curso = "INF"
    m.encerrar_inscricoes(timezone.now())
    m.constituir_comissao(alocar_em=(c.ETAPA_PROVA, c.ETAPA_TITULOS, c.ETAPA_DOCUMENTAL))
    todos = insc["INF"] + insc["LOG"]; notas = NOTAS["INF"] + NOTAS["LOG"]
    m.avaliar(c.ETAPA_PROVA, c.notas_de(todos, notas)); m.avaliar(c.ETAPA_TITULOS, c.notas_de(todos, notas))
    for k in ("INF", "LOG"):
        m.curso = k; ato = m.emitir_ordem(); m.resultado_divulgado = None; m.divulgar(ato)
    m.curso = "INF"; m.avaliar(c.ETAPA_DOCUMENTAL, {i: "FAVORAVEL" for i in todos})
    for k in ("INF", "LOG"): m.curso = k; m.cortar_e_apurar()
from processo_seletivo.convocacao.models import Convocacao
conv = {}
with _correio_inerte():
    for k, n in (("INF", 5), ("LOG", 3)):
        m.curso = k; m.agora = timezone.now()
        for o, i in enumerate(insc[k][:n], 1):
            conv[i.protocolo] = m.convocar(i, o); m.comunicar(conv[i.protocolo], o)
json.dump({"edital": str(m.edital.id), "processo": str(m.processo.id), "pessoas": m.pessoas,
  "inscricoes": {k: [(str(i.id), i.protocolo, i.nome) for i in v] for k, v in insc.items()},
  "convocacoes": {p: str(v.id) for p, v in conv.items()}}, open(sys.path[0] + "/ids.json", "w"), ensure_ascii=False, indent=1, default=str)
print(open(sys.path[0] + "/ids.json").read()[:3000])
