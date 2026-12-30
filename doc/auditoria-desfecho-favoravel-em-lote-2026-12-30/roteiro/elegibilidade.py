import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import pytest
from uuid import uuid4
from unittest import mock
from django.db import transaction
from comum import *
from processo_seletivo.convocacao.application import selectors, resposta
from processo_seletivo.convocacao.application.desfechar import desfechar
from processo_seletivo.interface import quadro_da_convocacao as quadro
from processo_seletivo.shared.api.problems import DomainError
pytestmark = pytest.mark.django_db(transaction=True)

def tentar(edital, gestor, conv):
    class Volta(Exception): pass
    try:
        with transaction.atomic():
            desfechar(actor=gestor, processo_id=edital.processo_id, convocacao_id=conv.id, especie="ACEITE", fundamento="x conferido", idempotency_key=uuid4().hex, correlation_id="aud")
            raise Volta
    except Volta: return "ACEITA"
    except DomainError as e: return "recusa:" + e.code

def ler(edital, gestor, rotulos, titulo):
    l = selectors.leitura_do_recorte(edital=edital, perfil_id=PROFILE_ID, marco_id=MARCO)
    resposta.anotar(l["linhas"]); quadro.classificar(l["linhas"])
    print("\n#### " + titulo)
    for x in l["linhas"]:
        c = x["convocacao"]; a = x["atendimento"]; rs = x["resposta"]
        print(f"{rotulos.get(c.inscricao_id,'?'):46} | grupo={a.grupo:11} passo={a.passo:12} pronta={str(rs.pronta) if rs else '-':5} | individual: {tentar(edital, gestor, c)}")

def test_estados(gestor, api_client, manager_headers, process_payload, raiz_de_arquivos, settings):
    edital, g = certame(gestor, api_client, manager_headers, process_payload, 12, extra=True)
    c = convocar(edital, gestor, 12)
    R = {}
    def caso(i, nome, itens, conf, req=True, facs=()):
        p = g[i]; R[p.id] = nome
        enviar(p, c[p.id], *itens, req=req)
        for it, res, kw in conf: d.conferir(gestor, c[p.id], it, res, chave=uuid4().hex, **kw)
    ok = [(REQ_DOC, "CONFORME", {}), (IDENT, "CONFORME", {}), (COND, "CONFORME", {})]; tudo = (REQ_DOC, IDENT, COND)
    caso(0, "01 tudo conforme, requerimento enviado", tudo, ok)
    caso(1, "02 tudo conforme, requerimento nao enviado", tudo, ok, req=False)
    caso(2, "03 um documento sem conferir", tudo, ok[:2])
    caso(3, "04 um obrigatorio pendente", tudo, ok[:1] + [(IDENT, "PENDENTE", {"motivo": "Falta o verso."})] + ok[2:])
    caso(4, "05 obrigatorio nao enviado", (REQ_DOC, COND), [ok[0], ok[2]])
    caso(5, "06 facultativo enviado e nao conferido", (*tudo, FAC), ok)
    caso(6, "07 facultativo conferido como pendente", (*tudo, FAC), ok + [(FAC, "PENDENTE", {"motivo": "Ilegível."})])
    caso(7, "08 condicional: nao se aplica", (REQ_DOC, IDENT), ok[:2] + [(COND, "NAO_SE_APLICA", {"motivo": "Mulher."})])
    caso(8, "09 condicional sem envio e sem analise", (REQ_DOC, IDENT), ok[:2])
    caso(9, "10 pendente e reenviado", tudo, ok[:1] + [(IDENT, "PENDENTE", {"motivo": "Falta o verso."})] + ok[2:])
    d.apresentar(g[9], c[g[9].id], IDENT, corpo=b"novo")
    caso(10, "11 conforme, requerimento reaberto (rascunho)", tudo, ok)
    j.abrir_rascunho(g[10])
    R[g[11].id] = "12 nada enviado"
    ler(edital, gestor, R, "PRAZO EM CURSO")
    # reenviar documento ja conforme
    try: d.apresentar(g[0], c[g[0].id], IDENT, corpo=b"outro"); print("REENVIO de conforme: aceito")
    except DomainError as e: print("REENVIO de conforme:", e.code)
    with mock.patch("django.utils.timezone.now", return_value=timezone.now() + timedelta(days=6)):
        ler(edital, gestor, R, "PRAZO VENCIDO")

def test_sem_exigencia(gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    edital, _, g = montar_cenario_da_ocupacao(gestor, api_client, manager_headers, process_payload, prefixo="se", geral=3, cut=regra(targetCount=3), forma="INDIVIDUAL_MESSAGE")
    habilitar_na_etapa_governada(edital, g[:3]); apurar(edital, gestor, chave="se-ap")
    convocar(edital, gestor, 3); ler(edital, gestor, {}, "EDITAL SEM DOCUMENTO E SEM REQUERIMENTO")
