# Processo com quatro cursos (Perfis) numa mesma Etapa: 18/12/9/15 inscritos (1/10 de 180/120/90/150)
# e quatro bancas de duas pessoas. Tudo ficticio. Rodar por `manage.py shell < semear.py`.
import copy, json, random, re, unicodedata, uuid
from datetime import timedelta
from decimal import Decimal
from types import SimpleNamespace as NS
from django.utils import timezone
from processo_seletivo.comissoes.application.alocacao import alocar_varios
from processo_seletivo.comissoes.application.comissao import adicionar_varios
from processo_seletivo.comissoes.models import MembroComissao
from processo_seletivo.publicacoes.application.selectors import effective_version
from processo_seletivo.seguranca.application import acessos
from processo_seletivo.seguranca.autenticacao import resolver_pessoa
from processo_seletivo.seguranca.domain import Actor
from processo_seletivo.treinamento import construcao as c
from processo_seletivo.treinamento.identificadores import do_molde
from processo_seletivo.treinamento import identificadores as ids

PASTA = "/private/tmp/claude-501/estudo-cursos"
AUT = "00000000-0000-0000-0000-000000000601"
CURSOS = [("PED", "Pedagogia", 18), ("LET", "Letras", 12), ("MAT", "Matemática", 9), ("INF", "Informática", 15)]
BANCAS = {"PED": ["Ana Pedagogia", "Bento Pedagogia"], "LET": ["Cora Letras", "Davi Letras"],
          "MAT": ["Elza Matematica", "Fred Matematica"], "INF": ["Gina Informatica", "Hugo Informatica"]}

def pessoa(nome):
    ident = unicodedata.normalize("NFD", ".".join(nome.lower().split())).encode("ascii", "ignore").decode()
    return resolver_pessoa(NS(provedor="homologacao", identificador=ident, nome=nome, email=f"{ident}@exemplo.test"))[0]

ACES = Actor("implantacao.demo", "cefor", frozenset({"acesso:gerir", "acesso:consultar"}))
def papel(p, *papeis):
    for x in papeis:
        acessos.conceder(ACES, pessoa=p, escopo="cefor", papel=x, motivo="Simulação do estudo.", now=timezone.now())

papel(pessoa("Helena Gestora"), "gestor"); papel(pessoa("Joana Julgadora"), "julgador")
marta = pessoa("Marta Presidente")
bancas = {cod: [pessoa(n) for n in nomes] for cod, nomes in BANCAS.items()}

class M(c.Montagem):
    """A Etapa que cada banca avalia (uma avaliacao por inscricao: com duas, a Etapa pontuada nao publica)."""
    @staticmethod
    def _etapas(escolhidas):
        etapas = c.Montagem._etapas(escolhidas)
        return [{**e, "name": "Prova didática"} if e["order"] == 1 else e for e in etapas]

m = M(codigo="C91", rodada=1, unidade="cefor", autoridade_id=AUT, titulo="Docentes formadores — quatro cursos")
m.criar()
base = c.perfil_de_notas()[0]; perfis = []
for n, (cod, curso, _) in enumerate(CURSOS):
    if n == 0:
        q = copy.deepcopy(base)
    else:
        fixos = {do_molde(x) for x in ("d1", "d2", "d3", "d4", "d5")}; troca = {}
        def sub(achado):
            v = achado.group(0)
            if v in fixos or v[-2:].startswith(("c", "d", "7")):
                return v
            return troca.setdefault(v, str(uuid.uuid5(uuid.NAMESPACE_URL, f"estudo-{curso}-{v}")))
        q = json.loads(re.sub(r"00000000-0000-0000-0099-[0-9a-f]{12}", sub, json.dumps(base, default=str)))
    q["code"], q["name"], q["description"] = cod, f"Docente formador — {curso}", f"Curso de {curso}."
    perfis.append(q)
entrevista = {**c.etapa_da_entrevista(), "order": 4}
m.elaborar(perfis=perfis, inicio=m.agora - timedelta(days=10), duracao_dias=40,
           documentos=[d for d in c.documentos_de_notas() if "Autodeclara" not in d["name"]],
           etapas_a_mais=[entrevista],
           eventos_a_mais=[c.evento_da_entrevista(m.agora + timedelta(days=8), m.agora + timedelta(days=12))],
           ordem_cronologica=True)
m.publicar()
conteudo = effective_version(edital_id=m.edital.id).content
print("ETAPAS", [(e["name"], e["order"], e.get("evaluationsPerRegistration")) for e in conteudo["stages"]])
por_codigo = {p["code"]: p for p in conteudo["profiles"]}

from processo_seletivo.inscricoes.application.rascunho import abrir_inscricao, anexar_documento, gravar_dados
from processo_seletivo.inscricoes.application.submissao import enviar_inscricao
fila = [cod for cod, _, q in CURSOS for _ in range(q)]
random.Random(2026).shuffle(fila)  # a ordem de envio nao tem relacao com o curso, como no certame
for ordem, cod in enumerate(fila, 1):
    perfil = por_codigo[cod]
    p = ids.pessoa("cefor", f"C9{1 + (ordem - 1) // 20}", 1, (ordem - 1) % 20 + 1); m.dar_acesso(p); quem = m.identidade(p)
    i = abrir_inscricao(identidade=quem, edital_id=m.edital.id, profile_id=perfil["id"], correlation_id="estudo")
    ampla = next(x for x in perfil["competitionModalities"] if x["code"] != "PPP")
    i = gravar_dados(identidade=quem, inscricao=i, dados={"modality_id": ampla["id"], "telefone": f"(27) 99999-{ordem:04d}"}, correlation_id="estudo")
    anexar_documento(identidade=quem, inscricao=i, requirement_id=m.id(c.DOC_IDENTIFICACAO),
                     arquivo=c.arquivo_ficticio(f"Identificacao de {p['nome']}", "identificacao-ficticia.pdf"), correlation_id="estudo")
    enviar_inscricao(identidade=quem, inscricao=i, declaracoes={"veracidade": True, "ciencia": True},
                     idempotency_key=f"estudo-inscricao-{ordem:04d}", correlation_id="estudo")
m.encerrar_inscricoes(timezone.now())

gestora = m.ator(c.GESTAO)
adicionar_varios(actor=gestora, processo_id=m.processo.id, entradas=[(marta.username, marta.first_name)], funcao="PRESIDENTE", idempotency_key="estudo-presidencia-0001", correlation_id="estudo")
adicionar_varios(actor=gestora, processo_id=m.processo.id, entradas=[(p.username, p.first_name) for b in bancas.values() for p in b], funcao="MEMBRO", idempotency_key="estudo-membros-000001", correlation_id="estudo")
membros = {x.identity_subject: x for x in MembroComissao.objects.filter(processo=m.processo, ativo=True)}
for n, e in enumerate(conteudo["stages"]):
    alocar_varios(actor=gestora, processo_id=m.processo.id, edital_id=m.edital.id, etapa_id=e["id"],
                  membro_ids=[membros[p.username].id for b in bancas.values() for p in b],
                  idempotency_key=f"estudo-alocar-{n:08d}", correlation_id="estudo")
json.dump({"processo": str(m.processo.id), "edital": str(m.edital.id),
           "etapas": {e["name"]: e["id"] for e in conteudo["stages"]},
           "perfis": {cod: por_codigo[cod]["id"] for cod, *_ in CURSOS},
           "bancas": {cod: [str(membros[p.username].id) for p in ps] for cod, ps in bancas.items()},
           "marta": marta.username}, open(PASTA + "/ids.json", "w"), ensure_ascii=False, indent=1)
print("SEMEADO", len(fila))
