"""Volume e concorrência da medição (266, SC-10003 e SC-10004). Grava `volume.json`. Ver `rodar.sh`.

O volume é de 20 mil jornadas numa seleção, muitas vezes o de um Edital do Cefor. A concorrência são 8 pessoas clicando ao mesmo tempo, com a medição ligada e desligada, intercaladas.
"""

import json
import os
import statistics
import threading
import time
import uuid
from datetime import timedelta
from pathlib import Path

import pytest
from django.db import connections
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.identidade.models import CandidateEmail, CandidateIdentity, DesafioDeAcesso
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.jornada_de_inscricao.fechamento import fechar_as_paradas
from processo_seletivo.jornada_de_inscricao.leitura import numeros, retomadas
from processo_seletivo.jornada_de_inscricao.models import Comeco, JornadaDeInscricao
from tests.fixtures.candidato import PERFIL_DOCENTE

pytestmark = pytest.mark.django_db(transaction=True)
SAIDA = Path(os.environ["PROVA_SAIDA"])
JORNADAS, ABERTAS, CLIENTES, CLIQUES = 20_000, 14_000, 8, 25


def cronometrar(funcao):
    inicio = time.perf_counter()
    valor = funcao()
    return valor, round((time.perf_counter() - inicio) * 1000)


def semear(edital):
    agora = timezone.now() - timedelta(days=40)
    contas = CandidateIdentity.objects.bulk_create(
        [CandidateIdentity(subject=f"cand:{n:032d}", created_at=agora) for n in range(ABERTAS)],
        batch_size=2000)
    CandidateEmail.objects.bulk_create(
        [CandidateEmail(identidade=c, email_canonico=f"v{n}@exemplo.test", principal=True,
                        email_como_informado=f"v{n}@exemplo.test", verified_at=agora,
                        created_at=agora) for n, c in enumerate(contas)], batch_size=2000)
    pedidos = DesafioDeAcesso.objects.bulk_create(
        [DesafioDeAcesso(email_canonico=f"p{n}@exemplo.test", finalidade="ENTRAR", codigo_hash="",
                         expira_em=agora, criado_em=agora) for n in range(JORNADAS - ABERTAS)],
        batch_size=2000)
    # A inscrição só se grava enviada pelo comando: aqui bastam os rascunhos, que se leem igual.
    abertas = Inscricao.objects.bulk_create(
        [Inscricao(identity_subject=c.subject, edital=edital, profile_id=PERFIL_DOCENTE,
                   created_at=agora + timedelta(minutes=9)) for c in contas], batch_size=2000)
    # A trilha de cada uma, com a volta no dia seguinte em um quinto delas.
    RegistroAuditoria.objects.bulk_create(
        [RegistroAuditoria(occurred_at=agora + timedelta(minutes=10 + passo, days=passo * (n % 5 == 0)),
                           actor_subject=i.identity_subject, permission="", institution_scope="cefor",
                           operation=ato, aggregate_type="Inscricao", aggregate_id=i.pk,
                           correlation_id="")
         for n, i in enumerate(abertas) for passo, ato in enumerate(("CRIAR", "GRAVAR", "ANEXAR"))],
        batch_size=2000)
    JornadaDeInscricao.objects.bulk_create(
        [JornadaDeInscricao(edital=edital, perfil_id=PERFIL_DOCENTE, clicou_em=agora, movimento_em=agora,
                            pessoa=c.subject, comeco=Comeco.PRIMEIRO_ACESSO, email_em=agora,
                            codigo_em=agora, cadastro_em=agora) for c in contas]
        + [JornadaDeInscricao(edital=edital, perfil_id=PERFIL_DOCENTE, clicou_em=agora, movimento_em=agora,
                              pedido_id=p.pk, email_em=agora) for p in pedidos], batch_size=2000)


def clicar_juntos(edital, tempos):
    largada = threading.Barrier(CLIENTES)
    trava = threading.Lock()
    url = reverse("portal:inscrever", args=[edital.id, PERFIL_DOCENTE])

    def uma():
        try:
            largada.wait(20)
            for _ in range(CLIQUES):
                cliente = Client()
                inicio = time.perf_counter()
                resposta = cliente.post(url)
                durou = (time.perf_counter() - inicio) * 1000
                assert resposta.status_code == 302
                with trava:
                    tempos.append(durou)
        finally:
            connections.close_all()

    pessoas = [threading.Thread(target=uma) for _ in range(CLIENTES)]
    for p in pessoas:
        p.start()
    for p in pessoas:
        p.join()


def resumo(tempos):
    em_ordem = sorted(tempos)
    return {"cliques": len(em_ordem), "mediana_ms": round(statistics.median(em_ordem), 1),
            "p95_ms": round(em_ordem[int(len(em_ordem) * .95)], 1), "maior_ms": round(em_ordem[-1], 1)}


def test_volume(settings, selecao):
    saida = {}
    tempos = {True: [], False: []}
    clicar_juntos(selecao, [])  # aquece
    JornadaDeInscricao.objects.all().delete()
    for ligada in (True, False, False, True):
        settings.JORNADA_DE_INSCRICAO = ligada
        clicar_juntos(selecao, tempos[ligada])
    settings.JORNADA_DE_INSCRICAO = True
    # Oito ao mesmo tempo, e nenhum clique perdido.
    assert JornadaDeInscricao.objects.count() == 2 * CLIENTES * CLIQUES
    saida["clique_com_a_medicao"] = resumo(tempos[True])
    saida["clique_sem_a_medicao"] = resumo(tempos[False])
    JornadaDeInscricao.objects.all().delete()

    semear(selecao)
    lido, saida["ler_20_mil_ms"] = cronometrar(lambda: numeros(selecao.pk))
    assert lido.chegaram[0] == JORNADAS and lido.abertas == ABERTAS
    voltaram, saida["retomadas_ms"] = cronometrar(lambda: retomadas(selecao.pk))
    assert voltaram == (ABERTAS // 5, 0)

    # A limpeza com gente clicando: quem clica não a espera.
    durante, parar = [], threading.Event()

    def clicando():
        try:
            while not parar.is_set():
                clicou = []
                cliente, inicio = Client(), time.perf_counter()
                cliente.post(reverse("portal:inscrever", args=[selecao.id, PERFIL_DOCENTE]))
                clicou.append((time.perf_counter() - inicio) * 1000)
                durante.extend(clicou)
        finally:
            connections.close_all()

    quem_clica = threading.Thread(target=clicando)
    quem_clica.start()
    # Só as que pararam antes de abrir: o Edital ainda recebe, e o rascunho espera.
    fechadas, saida["fechar_ms"] = cronometrar(fechar_as_paradas)
    parar.set()
    quem_clica.join()
    assert fechadas == JORNADAS - ABERTAS
    saida["clique_durante_a_limpeza"] = resumo(durante)
    novas = JornadaDeInscricao.objects.filter(clicou_em__gte=timezone.now() - timedelta(days=1))
    assert novas.count() == len(durante)
    novas.delete()
    assert numeros(selecao.pk).chegaram == lido.chegaram
    assert uuid.UUID(str(selecao.pk))
    SAIDA.mkdir(parents=True, exist_ok=True)
    (SAIDA / "volume.json").write_text(json.dumps(saida, ensure_ascii=False, indent=2), "utf-8")
