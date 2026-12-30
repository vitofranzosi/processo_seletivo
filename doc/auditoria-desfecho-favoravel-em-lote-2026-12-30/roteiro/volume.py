import os, sys, time
sys.path.insert(0, os.path.dirname(__file__))
import pytest
from uuid import uuid4
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.core.files.base import ContentFile
from comum import *
from tests.fixtures.atendimento import documentos_na_convocacao, semear_comunicadas
from processo_seletivo.convocacao.models import *
from processo_seletivo.convocacao.application import selectors, resposta
from processo_seletivo.convocacao.application.desfechar import registrar, auditar_desfecho, apuracao_seguinte
from processo_seletivo.comissoes.application import comando_de_comissao
from processo_seletivo.interface import quadro_da_convocacao as quadro
from processo_seletivo.interface import views  # noqa
pytestmark = pytest.mark.django_db(transaction=True)
N = int(os.environ.get("N", "50"))

def test_volume(gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    from processo_seletivo.convocacao import models as m
    edital = d.montar(gestor, api_client, manager_headers, process_payload, documentos=documentos_na_convocacao(2), prefixo="vol")[0]
    convs = semear_comunicadas(edital, N, vencimento=timezone.now() + timedelta(days=5))
    itens = list(m.ItemDaListaDaConvocacao.objects.filter(chamada__in=convs))
    agora = timezone.now()
    aps = m.ApresentacaoDeDocumento.objects.bulk_create(m.ApresentacaoDeDocumento(item=i, numero=1, nome_original="a.pdf", tamanho=10,
        content_hash="a"*64, apresentado_por="cpf:x", unidade_de_atuacao="cefor", apresentado_em=agora, arquivo="x.pdf") for i in itens)
    m.ConferenciaDeDocumento.objects.bulk_create(m.ConferenciaDeDocumento(item=a.item, apresentacao=a, resultado="CONFORME", motivo="", hash_conferido=a.content_hash,
        conferido_por="joao", unidade_de_atuacao="cefor", conferido_em=agora) for a in aps)
    r = dict(edital=edital, perfil_id=PROFILE_ID, marco_id=MARCO)
    t = time.time(); l = selectors.leitura_do_recorte(**r); resposta.anotar(l["linhas"]); quadro.classificar(l["linhas"]); t_leitura = time.time() - t
    prontas = [x for x in l["linhas"] if x["atendimento"].passo == "pronta"]
    # O prototipo do lote: o MESMO `registrar` do individual, em laco, e uma apuracao no fim.
    with CaptureQueriesContext(connection) as q:
        t = time.time()
        with comando_de_comissao(actor=gestor, processo_id=edital.processo_id, operation="auditoria:simular", payload={}, idempotency_key=uuid4().hex) as ctx:
            feitos = []
            for x in prontas:
                k = registrar(ctx, Convocacao.objects.select_related("edital").get(pk=x["convocacao"].pk), actor=gestor, especie="ACEITE", fundamento="Conferida e conforme.")
                auditar_desfecho(ctx, k, gestor, "aud-lote"); feitos.append(k)
            t_reg = time.time() - t
            seg = apuracao_seguinte(ctx, prontas[0]["convocacao"], actor=gestor, quantos=len(feitos), correlation_id="aud-lote")
            ctx.concluir_sem_resultado(201, {"n": len(feitos)})
        total = time.time() - t
    print(f"\n### N={N} prontas={len(prontas)} leitura={t_leitura:.2f}s registro={t_reg:.2f}s total={total:.2f}s consultas={len(q)} por_pessoa={len(q)/max(1,len(prontas)):.1f} desfechos={m.DesfechoDaConvocacao.objects.count()} seguinte={ {k: bool(v) for k, v in seg.items()} }")
