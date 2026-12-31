"""O laco do lote, num roteiro descartavel: mesmos efeitos do individual, corrida, repeticao, tudo ou nada."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import pytest
from uuid import uuid4
from django.test import override_settings
from comum import *
from processo_seletivo.convocacao.application import selectors, resposta
from processo_seletivo.convocacao.application.desfechar import desfechar, registrar, auditar_desfecho, apuracao_seguinte
from processo_seletivo.convocacao.models import DesfechoDaConvocacao as Desf
from processo_seletivo.ocupacao.models import *
from processo_seletivo.comissoes.application import comando_de_comissao
from processo_seletivo.interface import quadro_da_convocacao as quadro
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.formalizacao.application import conjunto
pytestmark = pytest.mark.django_db(transaction=True)
R = dict(perfil_id=PROFILE_ID, marco_id=MARCO)

def linhas(edital):
    l = selectors.leitura_do_recorte(edital=edital, **R); resposta.anotar(l["linhas"]); quadro.classificar(l["linhas"]); return l
def lote(edital, gestor, ids, chave):
    with comando_de_comissao(actor=gestor, processo_id=edital.processo_id, operation="auditoria:simular", payload={"ids": sorted(map(str, ids))}, idempotency_key=chave) as ctx:
        if ctx.repetido: return "repetido"
        fs = []
        for i in ids:
            k = registrar(ctx, Convocacao.objects.select_related("edital").get(pk=i), actor=gestor, especie="ACEITE", fundamento="Conferida e conforme."); auditar_desfecho(ctx, k, gestor, "lote"); fs.append(k)
        s = apuracao_seguinte(ctx, fs[0].convocacao, actor=gestor, quantos=len(fs), correlation_id="lote")
        ctx.concluir_sem_resultado(201, {"n": len(fs)}); return s

def test_lote(gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    from processo_seletivo.ocupacao.application.selectors import apuracao_vigente
    edital, g = certame(gestor, api_client, manager_headers, process_payload, 6)
    c = convocar(edital, gestor, 6)
    for p in g: enviar(p, c[p.id], REQ_DOC, IDENT); conformar(gestor, c[p.id], REQ_DOC, IDENT)
    v0 = apuracao_vigente(edital=edital, lista_id=None, **R); print("\nVAGAS", v0.efetivas, "faltando", v0.faltando)
    # individual: uma apuracao por desfecho
    n0 = type(v0).objects.count()
    for p in g[:2]:
        desfechar(actor=gestor, processo_id=edital.processo_id, convocacao_id=c[p.id].id, especie="ACEITE", fundamento="Conferida e conforme.", idempotency_key=uuid4().hex, correlation_id="ind")
    n1 = type(v0).objects.count(); print("APURACOES do individual (2 pessoas):", n1 - n0)
    # corrida: entre a previa e o clique, outra pessoa da comissao revoga uma conferencia
    ids = [x["convocacao"].id for x in linhas(edital)["linhas"] if x["atendimento"].passo == "pronta"]; print("PRONTAS", len(ids))
    d.conferir(gestor, c[g[5].id], IDENT, "PENDENTE", chave=uuid4().hex, motivo="Falta o verso.", motivo_da_substituicao="Reli o arquivo.")
    try: lote(edital, gestor, ids, "k1"); print("corrida: PASSOU")
    except DomainError as e: print("corrida: recusado", e.code, "| desfechos gravados do lote:", Desf.objects.count() - 2)
    ids = [x["convocacao"].id for x in linhas(edital)["linhas"] if x["atendimento"].passo == "pronta"]
    print("lote:", {k: bool(v) for k, v in lote(edital, gestor, ids, "k2").items()}, "| repeticao:", lote(edital, gestor, ids, "k2"))
    print("APURACOES do lote (3 pessoas):", type(v0).objects.count() - n1)
    ind, lo = Desf.objects.filter(convocacao=c[g[0].id]).values().get(), Desf.objects.filter(convocacao=c[g[2].id]).values().get()
    print("CAMPOS DIFERENTES:", [k for k in ind if ind[k] != lo[k]]); print("EFEITOS:", {(x.efeito.especie, x.efeito.alcance) for x in Desf.objects.select_related("efeito")})
    try: lote(edital, gestor, ids[:1], "k3"); print("segunda chave: PASSOU")
    except DomainError as e: print("segunda chave (outro operador): recusado", e.code)

@override_settings(RENUNCIA_A_VAGA=True)
def test_renuncia_e_sem_vaga(gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    from tests.fixtures.renuncia import renunciar
    edital, g = certame(gestor, api_client, manager_headers, process_payload, 3, prefixo="rn")
    c = convocar(edital, gestor, 3)
    for p in g: enviar(p, c[p.id], REQ_DOC, IDENT); conformar(gestor, c[p.id], REQ_DOC, IDENT)
    renunciar(g[0])
    for x in linhas(edital)["linhas"]:
        try:
            r = desfechar(actor=gestor, processo_id=edital.processo_id, convocacao_id=x["convocacao"].id, especie="ACEITE", fundamento="ok conferido", idempotency_key=uuid4().hex, correlation_id="r") and "ACEITA"
        except DomainError as e: r = e.code
        print("RENUNCIA" if x["renuncia"] else "normal", x["atendimento"].passo, r)

def test_atualizar_requerimento(gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    from processo_seletivo.requerimentos.application import preencher
    edital, g = certame(gestor, api_client, manager_headers, process_payload, 2, prefixo="rq")
    c = convocar(edital, gestor, 2); p = g[0]
    enviar(p, c[p.id], REQ_DOC, IDENT); conformar(gestor, c[p.id], REQ_DOC, IDENT)
    print("\nPRONTA antes:", next(x for x in linhas(edital)["linhas"] if x["convocacao"].id == c[p.id].id)["resposta"].pronta)
    try: a = preencher.autorizacao_para_atualizar(p); print("ATUALIZAR O REQUERIMENTO JA CONFERIDO:", a)
    except Exception as e: print("ATUALIZAR:", type(e).__name__, e)
