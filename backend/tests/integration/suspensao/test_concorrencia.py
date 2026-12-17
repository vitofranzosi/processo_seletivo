"""SC-3401, SC-3402: envio × suspensão, e suspensões e retomadas concorrentes (194, FR-9670).

A serialização é estrutural — a trava do Processo, que a suspensão toma `FOR UPDATE` e o envio
`FOR SHARE`, o gatilho da suspensão aberta única e o `OneToOne` da retomada —, e este teste a exerce
de verdade: dois fios, cada um com a sua conexão, soltos juntos por uma barreira.

**`SUSPENSAO_PARES_CONCORRENTES` muda o número de pares.** O padrão é 25, e não os 100 da
SC-3401: cada par do envio compõe dois documentos e anexa arquivos, e cem pares custariam minutos à
suíte. A medição com 100 se faz uma vez, com a variável, e fica registrada na matriz de
rastreabilidade.
"""

import os
import threading

import pytest
from django.db import connection, connections

from processo_seletivo.inscricoes.application.rascunho import abrir_inscricao
from processo_seletivo.inscricoes.application.submissao import enviar_inscricao
from processo_seletivo.inscricoes.models import (
    Inscricao,
    RetomadaDasInscricoes,
    SuspensaoDasInscricoes,
)
from processo_seletivo.portal.identidade import IdentidadeDoCandidato
from processo_seletivo.shared.api.problems import DomainError
from tests.fixtures.cancelamento import DECLARACOES, preencher
from tests.fixtures.candidato import NASCIMENTO_PADRAO, PERFIL_DOCENTE, registrar
from tests.fixtures.suspensao import retomar, suspender

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

PARES = int(os.environ.get("SUSPENSAO_PARES_CONCORRENTES", "25"))


def _exigir_postgresql():
    if connection.vendor != "postgresql":
        pytest.skip("concorrência validada somente no PostgreSQL")


def _cpf(base):
    """Um CPF válido a partir de nove dígitos, para dar a cada par uma pessoa própria."""
    digitos = [int(c) for c in f"{base:09d}"]
    for peso in (10, 11):
        soma = sum(d * p for d, p in zip(digitos, range(peso, 1, -1), strict=False))
        resto = (soma * 10) % 11
        digitos.append(0 if resto == 10 else resto)
    texto = "".join(map(str, digitos))
    return f"{texto[:3]}.{texto[3:6]}.{texto[6:9]}-{texto[9:]}"


def _pessoa(indice):
    identidade = IdentidadeDoCandidato(
        f"cand:{indice:032d}",
        f"Pessoa {indice}",
        _cpf(100000000 + indice * 7919),
        f"p{indice}@ex.br",
        NASCIMENTO_PADRAO,
    )
    registrar(identidade)
    return identidade


def _em_par(a, b):
    """Roda `a()` e `b()` em dois fios soltos juntos; devolve o desfecho de cada um."""
    partida = threading.Barrier(2, timeout=20)
    desfechos = {}

    def rodar(nome, alvo):
        try:
            partida.wait()
            alvo()
            desfechos[nome] = "gravou"
        except DomainError as recusa:
            desfechos[nome] = recusa.code
        finally:
            connections.close_all()

    fios = [
        threading.Thread(target=rodar, args=(nome, alvo)) for nome, alvo in (("a", a), ("b", b))
    ]
    for fio in fios:
        fio.start()
    for fio in fios:
        fio.join(timeout=60)
    assert not any(fio.is_alive() for fio in fios), desfechos
    return desfechos


def test_nenhum_envio_e_aceito_depois_do_instante_da_suspensao(selecao):
    """SC-3401: o envio que termina antes vale; o que chega depois é recusado."""
    _exigir_postgresql()
    for indice in range(PARES):
        pessoa = _pessoa(indice + 1)
        rascunho = preencher(
            abrir_inscricao(identidade=pessoa, edital_id=selecao.id, profile_id=PERFIL_DOCENTE),
            pessoa,
        )

        def enviar(rascunho=rascunho, pessoa=pessoa, indice=indice):
            enviar_inscricao(
                identidade=pessoa,
                inscricao=rascunho,
                declaracoes=DECLARACOES,
                idempotency_key=f"par-{indice}",
            )

        desfechos = _em_par(lambda: suspender(selecao), enviar)

        assert desfechos["a"] == "gravou", desfechos
        assert desfechos["b"] in ("gravou", "registration_closed"), desfechos
        ato = SuspensaoDasInscricoes.objects.get(edital=selecao, retomada__isnull=True)
        enviada = Inscricao.objects.get(pk=rascunho.pk)
        if desfechos["b"] == "gravou":
            assert enviada.submitted_at <= ato.desde
        else:
            assert enviada.status == Inscricao.Status.RASCUNHO
        retomar(selecao)


def test_suspensoes_concorrentes_gravam_uma_por_par(selecao):
    """SC-3402: das duas, exatamente uma grava; a outra é recusada."""
    _exigir_postgresql()
    for _ in range(PARES):
        desfechos = _em_par(lambda: suspender(selecao), lambda: suspender(selecao))

        assert sorted(desfechos.values()).count("gravou") == 1, desfechos
        assert (
            SuspensaoDasInscricoes.objects.filter(edital=selecao, retomada__isnull=True).count()
            == 1
        )
        retomar(selecao)


def test_retomadas_concorrentes_gravam_uma_por_par(selecao):
    """SC-3402: das duas retomadas da mesma suspensão, exatamente uma grava."""
    _exigir_postgresql()
    for _ in range(PARES):
        suspender(selecao)

        desfechos = _em_par(lambda: retomar(selecao), lambda: retomar(selecao))

        assert sorted(desfechos.values()).count("gravou") == 1, desfechos
    assert RetomadaDasInscricoes.objects.count() == PARES
