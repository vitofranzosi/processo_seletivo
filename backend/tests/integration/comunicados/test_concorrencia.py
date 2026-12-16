"""SC-3203: publicações e "sem efeito" concorrentes no mesmo Edital (192, FR-9450 a FR-9453).

A serialização é estrutural — a trava do Processo, que todo ato de comunicado toma, a constraint do
número e a unicidade do alvo —, e este teste a exerce de verdade: dois fios, cada um com a sua
conexão e a sua chave, soltos juntos por uma barreira. `COMUNICADOS_PARES_CONCORRENTES` muda o
número de pares, para medir sem esperar.
"""

import os
import threading

import pytest
from django.db import connection, connections

from processo_seletivo.comunicados.application import publicar as publicacao
from processo_seletivo.comunicados.application import rascunhos
from processo_seletivo.comunicados.domain import nomes
from processo_seletivo.comunicados.models import Comunicado
from processo_seletivo.shared.api.problems import DomainError

from .conftest import AUTORIDADE, chave, novo_rascunho, publicar_comunicado

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

PARES = int(os.environ.get("COMUNICADOS_PARES_CONCORRENTES", "100"))


def _em_par(alvo):
    """Roda `alvo(nome)` em dois fios soltos juntos; devolve o desfecho de cada um."""
    partida = threading.Barrier(2, timeout=20)
    desfechos = {}

    def rodar(nome):
        try:
            partida.wait()
            alvo(nome)
            desfechos[nome] = "gravou"
        except DomainError as recusa:
            desfechos[nome] = recusa.code
        finally:
            connections.close_all()

    fios = [threading.Thread(target=rodar, args=(nome,)) for nome in ("a", "b")]
    for fio in fios:
        fio.start()
    for fio in fios:
        fio.join(timeout=40)
    assert not any(fio.is_alive() for fio in fios), desfechos
    return desfechos


def _exigir_postgresql():
    if connection.vendor != "postgresql":
        pytest.skip("concorrência validada somente no PostgreSQL")


def test_publicacoes_concorrentes_nunca_repetem_numero(edital, ambos):
    """Em cada par, um grava e o outro tem a prévia desatualizada; os números seguem sem lacuna."""
    _exigir_postgresql()
    for _ in range(PARES):
        pedidos = {}
        for nome in ("a", "b"):
            rascunho = novo_rascunho(ambos, edital, titulo=f"Par {nome}")
            previa = publicacao.previa(actor=ambos, edital_id=edital.id, rascunho_id=rascunho)
            pedidos[nome] = (rascunho, previa.assinatura)

        def publicar(nome, pedidos=pedidos):
            rascunho, assinatura = pedidos[nome]
            publicacao.publicar(
                actor=ambos,
                edital_id=edital.id,
                rascunho_id=rascunho,
                assinatura_da_previa=assinatura,
                declaracao_marcada=True,
                autoridade_id=AUTORIDADE,
                idempotency_key=f"par-{rascunho}",
            )

        desfechos = _em_par(publicar)
        assert sorted(desfechos.values()) == ["gravou", nomes.PREVIA_DESATUALIZADA], desfechos

    numeros = list(Comunicado.objects.filter(edital=edital).values_list("numero", flat=True))
    assert sorted(numeros) == list(range(1, PARES + 1))


def test_a_mesma_confirmacao_duas_vezes_grava_um(edital, ambos):
    """FR-9451: a repetição pela chave devolve o mesmo comunicado."""
    _exigir_postgresql()
    rascunho = novo_rascunho(ambos, edital)
    previa = publicacao.previa(actor=ambos, edital_id=edital.id, rascunho_id=rascunho)
    respostas = {}

    def publicar(nome):
        respostas[nome] = publicacao.publicar(
            actor=ambos,
            edital_id=edital.id,
            rascunho_id=rascunho,
            assinatura_da_previa=previa.assinatura,
            declaracao_marcada=True,
            autoridade_id=AUTORIDADE,
            idempotency_key="a-mesma-chave",
        )

    desfechos = _em_par(publicar)

    assert list(desfechos.values()) == ["gravou", "gravou"]
    assert respostas["a"] == respostas["b"]
    assert Comunicado.objects.filter(edital=edital).count() == 1


def test_sem_efeito_concorrente_sobre_o_mesmo_alvo_grava_um(edital, ambos):
    """SC-3203: em cada par sobre o mesmo alvo, exatamente um grava."""
    _exigir_postgresql()
    alvos = [publicar_comunicado(ambos, edital, titulo=f"Alvo {n}")["numero"] for n in range(PARES)]

    for numero in alvos:
        pedidos = {}
        for nome in ("a", "b"):
            motivo = f"Motivo do par {numero}, fio {nome}."
            previa = publicacao.previa_do_sem_efeito(
                actor=ambos,
                edital_id=edital.id,
                numero=numero,
                motivo=motivo,
                autoridade_id=AUTORIDADE,
            )
            pedidos[nome] = (motivo, previa.assinatura)

        def tornar(nome, numero=numero, pedidos=pedidos):
            motivo, assinatura = pedidos[nome]
            publicacao.publicar_sem_efeito(
                actor=ambos,
                edital_id=edital.id,
                numero=numero,
                motivo=motivo,
                assinatura_da_previa=assinatura,
                declaracao_marcada=True,
                autoridade_id=AUTORIDADE,
                idempotency_key=f"se-{numero}-{nome}",
            )

        desfechos = _em_par(tornar)
        assert list(desfechos.values()).count("gravou") == 1, desfechos
        assert (
            Comunicado.objects.filter(edital=edital, torna_sem_efeito__numero=numero).count() == 1
        )


def test_gravacao_concorrente_do_rascunho_recusa_a_segunda_sem_perder_nada(edital, ambos):
    """FR-9453: a revisão lida decide; quem perdeu recebe quem gravou e quando."""
    _exigir_postgresql()
    rascunho = novo_rascunho(ambos, edital)

    def gravar(nome):
        rascunhos.gravar_rascunho(
            actor=ambos,
            edital_id=edital.id,
            rascunho_id=rascunho,
            revisao_lida=2,
            titulo=f"Versão {nome}",
            texto="texto",
        )

    desfechos = _em_par(gravar)

    assert sorted(desfechos.values()) == ["gravou", nomes.RASCUNHO_ALTERADO], desfechos
    assert chave()  # o contador das chaves segue intacto para os demais casos
