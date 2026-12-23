"""O modelo "chamada pública por sorteio" de ponta a ponta: do Edital derivado ao desfecho (23/12/2026).

Copie para backend/tests/navegador/ (depende das fixtures da suíte), rode com AUDITORIA_SAIDA=<pasta> e apague.
"""
import json, os
from datetime import datetime, timedelta
from pathlib import Path
from unittest import mock
from zoneinfo import ZoneInfo

import pytest
pytest.importorskip("playwright.sync_api")
from django.core import mail
from django.utils import timezone

from processo_seletivo.shared.api.problems import DomainError
from tests.conftest import ator_institucional
from tests.fixtures.autoridades import AUTORIDADE_DO_RESULTADO
from tests.fixtures.modelos_de_edital import _criar_edital, aplicar_referencia, impedimentos
from tests.navegador.test_jornada_da_convocacao_121 import CELULAR, DESKTOP, tela  # noqa

pytestmark = pytest.mark.django_db(transaction=True)
S = Path(os.environ.get("AUDITORIA_SAIDA", "/tmp/m2"))
TZ = ZoneInfo("America/Sao_Paulo")
LOG = []
def log(*a):
    LOG.append(" ".join(str(x) for x in a)); (S / "modelo2-log.txt").write_text("\n".join(LOG))

def em(quando):
    return mock.patch("django.utils.timezone.now", return_value=quando)

def tentar(rotulo, f):
    try:
        r = f(); log("OK     ", rotulo, "->", str(r)[:300]); return r
    except DomainError as e:
        log("RECUSA ", rotulo, "->", e.code, "|", e.detail); return None

def test_modelo2(tela, api_client, gestor, raiz_de_arquivos, settings):
    from processo_seletivo.editais.models.perfis import MarcoClassificatorio
    from processo_seletivo.processos.models import Edital
    from tests.fixtures.publicacao import levar_a_publicacao
    from processo_seletivo.publicacoes.application.selectors import effective_version
    from tests.fixtures.comissao import constituir, inscrever
    from processo_seletivo.comissoes.domain.funcoes import Funcao
    from processo_seletivo.sorteios.application.ocorrencia import observar_ocorrencia
    from processo_seletivo.sorteios.application.relacao import publicar_relacao
    from processo_seletivo.sorteios.application.sorteio import constituir_sorteio
    from processo_seletivo.sorteios.infrastructure.fontes.loteria_federal import FonteDeTeste
    from tests.fixtures.sorteio import presidente

    S.mkdir(parents=True, exist_ok=True)
    edital = _criar_edital(api_client, "cefor", "PS-M2", "90", "m2-processo-00001")
    ator = ator_institucional("elaboradora", "edital:elaborar", "edital:submeter")
    hoje = timezone.localtime(timezone.now()).date()
    aplicar_referencia(edital, ator, chave="chamada-publica-por-sorteio", ancora=hoje.isoformat())
    edital.refresh_from_db()
    for e in edital.cronograma.eventos.order_by("order"):
        log("evento", e.order, e.type, e.description, timezone.localtime(e.start_at), e.end_at and timezone.localtime(e.end_at), "|", e.location)
    fim_insc = edital.cronograma.eventos.get(is_registration_period=True).end_at
    dia = timezone.localtime(fim_insc).date() + timedelta(days=1)
    while dia.weekday() != 5: dia += timedelta(days=1)
    extr = {"occurrence": "5900", "occurrenceAt": f"{dia}T19:00:00-03:00"}
    if edital.metodo_de_sorteio_comum:
        Edital.objects.filter(pk=edital.pk).update(metodo_de_sorteio_comum={**edital.metodo_de_sorteio_comum, **extr})
    for m in MarcoClassificatorio.objects.filter(perfil__edital=edital):
        if m.metodo_de_sorteio:
            m.metodo_de_sorteio = {**m.metodo_de_sorteio, **extr}; m.save(update_fields=["metodo_de_sorteio"])
    log("impedimentos à publicação:", impedimentos(edital))
    edital = levar_a_publicacao(api_client, edital, regravar_rascunho=False, chave="m2-publicar-0001")
    log("Edital publicado:", edital.status)
    versao = effective_version(edital_id=edital.id); cont = versao.content
    perfil = cont["profiles"][0]; marco = perfil["classificationMilestones"][0]
    P, M = perfil["id"], marco["id"]
    constituir(gestor, edital.processo, [("maria", Funcao.PRESIDENTE)], prefixo="m2")
    insc = inscrever(edital, 8, primeiro=801, perfil=P)
    ids = dict(actor=presidente(), processo_id=edital.processo_id)
    t = fim_insc + timedelta(hours=10)
    with em(t):
        rel = publicar_relacao(**ids, edital_id=edital.id, perfil_id=P, marco_id=M, lista_id=None, idempotency_key="m2-rel-1", correlation_id="m2")["relacao"]
    t = datetime.fromisoformat(extr["occurrenceAt"]) + timedelta(hours=2)
    from tests.fixtures.sorteio import METODO
    met = cont.get("drawMethod") or marco["drawMethod"]
    with em(t):
        oc = observar_ocorrencia(**ids, fonte=met["source"], referencia="5900", idempotency_key="m2-oc-1", correlation_id="m2", fonte_externa=FonteDeTeste())["ocorrencia"]
        constituir_sorteio(**ids, edital_id=edital.id, relacao_id=rel, ocorrencia_id=oc, idempotency_key="m2-sort-1", correlation_id="m2")
        from processo_seletivo.classificacao.application import corte as calc
        from tests.fixtures import corte as fx_corte
        with mock.patch.object(fx_corte, "PROFILE_ID", P), mock.patch.object(fx_corte, "MARCO", M):
            fx_corte.emitir(edital, gestor, chave="m2-corte-1")
        from processo_seletivo.ocupacao.application.emissao import emitir_apuracao
        ap = emitir_apuracao(actor=gestor, processo_id=edital.processo_id, edital_id=edital.id, perfil_id=P, marco_id=M, lista_id=None, idempotency_key="m2-ap-1", correlation_id="m2")
        log("apuração", ap)
        from processo_seletivo.convocacao.application import fluxo
        previa = fluxo.previa_dos_titulares(edital=edital, perfil_id=P, marco_id=M)
        eventos = fluxo.eventos_do_cronograma(versao, agora=t)
        log("eventos oferecidos como vencimento:", [(x["rotulo"], str(x["fim"])) for x in eventos])
        entrega = next(x for x in cont["schedule"] if x["type"] == "MATRICULA")
        r = fluxo.convocar_titulares(actor=gestor, processo_id=edital.processo_id, edital_id=edital.id, perfil_id=P, marco_id=M, alcance_confirmado=previa["assinatura"], idempotency_key="m2-conv-1", evento_id=entrega["id"], autoridade=str(AUTORIDADE_DO_RESULTADO), veiculo=fluxo.VEICULO_GPS, declaracao_do_veiculo="seção Como será a convocação?")
    log("convocadas", len(r["convocadas"]), "mensagens", len(mail.outbox))
    from processo_seletivo.convocacao.models import Convocacao
    from processo_seletivo.convocacao.application import documentos as D
    from tests.fixtures.documentos_da_convocacao import Titular, pdf, abrir
    convs = list(Convocacao.objects.filter(edital=edital).select_related("inscricao").order_by("inscricao__protocolo"))
    presencial, portal = convs[0], convs[1]
    durante = t + timedelta(days=1)
    with em(durante):
        for rot, vp in (("1280", DESKTOP), ("375", CELULAR)):
            pg = tela.candidato(presencial.inscricao, vp)
            pg.goto(f"{tela.servidor.url}/selecoes/inscricoes/{presencial.inscricao_id}/convocacao")
            pg.screenshot(path=str(S / f"modelo2-convocacao-{rot}.png"), full_page=True)
            if rot == "1280": (S / "modelo2-convocacao.txt").write_text(pg.locator("main").inner_text())
        leitura = D.leitura_da_chamada(presencial)
        obrig = [l for l in leitura.pedidos if l.obrigatorio]
        log("itens pedidos no portal", len(leitura.pedidos), "obrigatórios", len(obrig))
        # Entregou tudo em papel: a comissão tenta conferir sem arquivo.
        tentar("conferir CONFORME o documento entregue em papel", lambda: D.conferir(actor=gestor, item_id=obrig[0].item.id, apresentacao_id=None, resultado="CONFORME", idempotency_key="m2-c-1", correlation_id="m2"))
        tentar("conferir NAO_SE_APLICA documento sem condição", lambda: D.conferir(actor=gestor, item_id=obrig[0].item.id, apresentacao_id=None, resultado="NAO_SE_APLICA", motivo="Entregue em papel na Secretaria", idempotency_key="m2-c-2", correlation_id="m2"))
        from processo_seletivo.convocacao.application.desfechar import desfechar
        tentar("ACEITE de quem entregou tudo em papel", lambda: desfechar(actor=gestor, processo_id=edital.processo_id, convocacao_id=presencial.id, especie="ACEITE", fundamento="Compareceu e entregou todos os documentos.", idempotency_key="m2-d-1", correlation_id="m2"))
        # Quem só enviou pelo portal, sem comparecer.
        for n, l in enumerate(D.leitura_da_chamada(portal).pedidos):
            a = pdf(f"x{n}".encode())
            D.apresentar(identidade=Titular(portal.inscricao), inscricao_id=portal.inscricao_id, item_id=l.item.id, arquivo=a, nome_original=a.name, correlation_id="m2")
        for n, l in enumerate(D.leitura_da_chamada(portal).pedidos):
            abrir(gestor, l.vigente)
            D.conferir(actor=gestor, item_id=l.item.id, apresentacao_id=l.vigente.id, resultado="CONFORME", idempotency_key=f"m2-p-{n}", correlation_id="m2")
        tentar("ACEITE de quem só enviou pelo portal, sem comparecer", lambda: desfechar(actor=gestor, processo_id=edital.processo_id, convocacao_id=portal.id, especie="ACEITE", fundamento="Conferido no portal.", idempotency_key="m2-d-2", correlation_id="m2"))
    depois = presencial.vencimento + timedelta(days=1)
    with em(depois):
        prev = fluxo.previa_dos_vencidos(edital=edital, perfil_id=P, marco_id=M)
        log("no lote do não atendimento:", len(prev["linhas"]), "| quem entregou em papel está nele?", any(l["convocacao"].id == presencial.id for l in prev["linhas"]))
        g = tela.gestao("carlos", ["gestor"])
        g.goto(f"{tela.servidor.url}/gestao/editais/{edital.id}/marcos/{M}/convocacao")
        g.screenshot(path=str(S / "modelo2-gestao-1280.png"), full_page=True)
