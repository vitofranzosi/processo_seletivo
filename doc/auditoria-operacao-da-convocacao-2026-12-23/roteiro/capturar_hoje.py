"""Captura as telas de hoje e as sondas da auditoria. Copie para backend/tests/navegador/test_zz_operador.py e rode com AUD=<pasta>, contra PostgreSQL e com o grupo navegador. Não é teste da suíte."""
import json
import os
from datetime import timedelta
from pathlib import Path

import pytest

pytest.importorskip("playwright.sync_api")
from django.core import mail
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.convocacao.application import fluxo, selectors
from processo_seletivo.convocacao.models import (
    ComunicacaoEmitida, Convocacao, PublicacaoDeConvocados,
)
from processo_seletivo.auditoria.models import *  # noqa
from tests.fixtures.autoridades import AUTORIDADE_DO_RESULTADO
from tests.fixtures.convocacao import montar_cenario_da_convocacao
from tests.fixtures.corte import MARCO, regra
from tests.fixtures.edital import PROFILE_ID
from tests.navegador.test_jornada_da_convocacao_121 import CELULAR, DESKTOP, tela  # noqa: F401

pytestmark = pytest.mark.django_db(transaction=True)
SAIDA = Path(os.environ["AUD"])

MEDIR = """() => {
 const m=document.querySelector('main');
 const vis=[...m.querySelectorAll('button,a,input:not([type=hidden]),select,textarea,summary')].map(e=>{const r=e.getBoundingClientRect(),c=getComputedStyle(e);return {t:e.tagName,txt:(e.innerText||e.name||'').slice(0,80),y:Math.round(r.y+scrollY),h:Math.round(r.height),w:Math.round(r.width),bg:c.backgroundColor,cor:c.color,req:e.required||false}});
 return {altura:document.documentElement.scrollHeight,transborda:document.documentElement.scrollWidth>innerWidth,palavras:m.innerText.trim().split(/\\s+/).length,controles:vis};
}"""


def foto(p, nome):
    p.screenshot(path=str(SAIDA / f"{nome}.png"), full_page=True)
    (SAIDA / f"{nome}.json").write_text(json.dumps(p.evaluate(MEDIR), ensure_ascii=False, indent=1))
    (SAIDA / f"{nome}.txt").write_text(p.locator("main").inner_text())
    (SAIDA / f"{nome}.html").write_text(p.content())


def cenario(gestor, api_client, manager_headers, process_payload, prefixo, forma="PUBLICATION", **kw):
    edital, _, _ = montar_cenario_da_convocacao(
        gestor, api_client, manager_headers, process_payload, prefixo=prefixo, forma=forma, **kw)
    return edital


def url(tela, edital):
    return tela.servidor.url + reverse("interface:convocacao", args=[edital.id, MARCO])


def ate_a_conferencia(tela, edital, viewport=DESKTOP):
    p = tela.gestao("carlos", ["gestor"], viewport) if viewport != DESKTOP else tela.gestao("carlos", ["gestor"])
    p.goto(url(tela, edital))
    return p


def conferir_uma(p, dias=5):
    p.locator("summary", has_text="Chamar uma pessoa da fila").click()
    form = p.locator("form.confirmar", has=p.locator("select[name=inscricao]")).first
    sel = form.locator("select[name=inscricao]")
    sel.select_option(index=1 if sel.locator("option").first.get_attribute("value") == "" else 0)
    form.locator("input[name=vencimento]").fill((timezone.localtime() + timedelta(days=dias)).strftime("%Y-%m-%dT%H:%M"))
    form.locator("button[type=submit]").click()
    p.wait_for_load_state()


def test_individual(tela, gestor, api_client, manager_headers, process_payload):
    SAIDA.mkdir(parents=True, exist_ok=True)
    e = cenario(gestor, api_client, manager_headers, process_payload, "aud-ind")
    notas = {}
    p = ate_a_conferencia(tela, e)
    foto(p, "01-recorte-1280")
    conferir_uma(p)
    foto(p, "02-conferir-uma-gps-1280")
    p.set_viewport_size(CELULAR); foto(p, "02-conferir-uma-gps-375"); p.set_viewport_size(DESKTOP)
    # 1. confirmar no GPS sem a declaração
    p.locator("select[name=autoridade]").select_option(value=str(AUTORIDADE_DO_RESULTADO))
    p.locator("textarea[name=complemento]").fill("")
    p.locator("button[value=confirmar-gps]").click(); p.wait_for_load_state()
    notas["sem_declaracao_vai_para"] = p.url
    notas["sem_declaracao_convocacoes"] = Convocacao.objects.count()
    foto(p, "03-sem-declaracao-1280")
    # 2. Enter no campo da declaração
    p.goto(url(tela, e)); conferir_uma(p)
    p.locator("select[name=autoridade]").select_option(value=str(AUTORIDADE_DO_RESULTADO))
    p.locator("input[name=declaracao_do_veiculo]").fill("x")
    p.locator("input[name=declaracao_do_veiculo]").press("Enter"); p.wait_for_load_state(); p.wait_for_timeout(600)
    ato = PublicacaoDeConvocados.objects.first()
    notas["enter_publicou"] = bool(ato)
    notas["declaracao_gravada"] = ato and ato.declaracao_do_veiculo
    notas["correio"] = len(mail.outbox)
    foto(p, "04-depois-gps-1280")
    if ato:
        q = tela._nova(DESKTOP)
        q.goto(tela.servidor.url + reverse("portal:convocados", args=[ato.id])); foto(q, "05-publica-1280")
        notas["declaracao_na_pagina_publica"] = "item 7" in q.content()
        com = ComunicacaoEmitida.objects.first()
        p.goto(tela.servidor.url + reverse("interface:aviso-da-chamada", args=[e.id, MARCO]) + f"?comunicacao={com.id}")
        foto(p, "06-aviso-1280")
        p.goto(tela.servidor.url + f"/gestao/editais/{e.id}/convocacoes/publicacao"); foto(p, "07-publicacoes-1280")
        notas["conteudo_publico"] = bytes(ato.conteudo_publico).decode()[:1800]
        from processo_seletivo.auditoria import models as am
        for m in vars(am).values():
            if hasattr(m, "objects") and hasattr(m, "reason") and hasattr(m, "operation"):
                notas["trilha"] = [r for r in m.objects.filter(operation__startswith="CONVOCACAO").values_list("operation", "reason")]
    (SAIDA / "notas-individual.json").write_text(json.dumps(notas, ensure_ascii=False, indent=1, default=str))


def test_externo(tela, gestor, api_client, manager_headers, process_payload):
    e = cenario(gestor, api_client, manager_headers, process_payload, "aud-ext")
    p = ate_a_conferencia(tela, e)
    conferir_uma(p)
    p.locator("button[value=confirmar-externo]").click(); p.wait_for_load_state()
    foto(p, "08-depois-externo-1280")
    n = {"conv": Convocacao.objects.count(), "com": ComunicacaoEmitida.objects.count()}
    (SAIDA / "notas-externo.json").write_text(json.dumps(n))


@pytest.mark.parametrize("forma", ["PUBLICATION", "INDIVIDUAL_MESSAGE"])
def test_titulares(tela, gestor, api_client, manager_headers, process_payload, forma):
    e = cenario(gestor, api_client, manager_headers, process_payload, "aud-t" + forma[:3].lower(), forma, geral=2, cut=regra(surplusCount=1))
    p = ate_a_conferencia(tela, e)
    foto(p, f"09-recorte-titulares-{forma[:3]}-1280")
    form = p.locator("form.confirmar", has=p.locator("input[name=alcance]")).first
    form.locator("input[name=vencimento]").fill((timezone.localtime() + timedelta(days=5)).strftime("%Y-%m-%dT%H:%M"))
    form.locator("button[type=submit]").click(); p.wait_for_load_state()
    foto(p, f"10-conferir-titulares-{forma[:3]}-1280")


def test_registrar_outra_depois_do_gps(tela, gestor, api_client, manager_headers, process_payload):
    e = cenario(gestor, api_client, manager_headers, process_payload, "aud-reg")
    p = ate_a_conferencia(tela, e)
    conferir_uma(p)
    p.locator("textarea[name=complemento]").fill("Frase digitada na conferência.")
    p.locator("select[name=autoridade]").select_option(value=str(AUTORIDADE_DO_RESULTADO))
    p.locator("input[name=declaracao_do_veiculo]").fill("item 7.2 do Edital")
    p.locator("button[value=confirmar-gps]").click(); p.wait_for_load_state()
    n = {"editou_e_confirmou_url": p.url, "convocacoes": Convocacao.objects.count(), "aviso": p.locator("main [role=alert]").all_inner_texts(),
         "autoridade_volta": p.locator("select[name=autoridade]").input_value(), "declaracao_volta": p.locator("input[name=declaracao_do_veiculo]").input_value()}
    p.locator("button[value=confirmar-gps]").click(); p.wait_for_load_state()
    conv = Convocacao.objects.get()
    cand = tela.candidato(conv.inscricao, DESKTOP)
    u = tela.servidor.url + reverse("portal:convocacao", args=[conv.inscricao_id])
    cand.goto(u); antes = cand.locator("main").inner_text(); foto(cand, "11-portal-antes")
    p.wait_for_timeout(1200)
    p.locator("input[name=referencia_da_publicacao]").first.fill("site do campus, 23/12/2026")
    p.get_by_role("button", name="Registrar outra publicação").click(); p.wait_for_load_state()
    foto(p, "12-outra-publicacao")
    cand.goto(u); depois = cand.locator("main").inner_text()
    n["comunicacoes"] = [(str(c.enviado_em), c.referencia_da_publicacao) for c in ComunicacaoEmitida.objects.order_by("enviado_em")]
    n["portal_antes"] = [l for l in antes.splitlines() if "ublicad" in l or "publica" in l]
    n["portal_depois"] = [l for l in depois.splitlines() if "ublicad" in l or "publica" in l or "campus" in l]
    (SAIDA / "notas-outra.json").write_text(json.dumps(n, ensure_ascii=False, indent=1))
