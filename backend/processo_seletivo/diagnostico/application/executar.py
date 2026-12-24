"""Uma execução do diagnóstico: trava, limites, consolidação e registro (222, FR-12411 a FR-12415).

**Uma por vez, e a segunda não espera** (D-005). Duas execuções simultâneas dobrariam a carga sobre
o correio e o diretório sem acrescentar informação; esperar empilharia execuções quando uma demora.

**Tempo-limite cooperativo, sem thread e sem sinal** (D-004). Thread por verificação obrigaria a
abrir uma conexão de banco por thread e a decidir o que fazer com a que não volta; sinal não
funciona nos workers da aplicação. Cada sonda recebe o prazo dela no `Contexto` e o repassa à
biblioteca que usa. O que esta função garante é que **nenhum resultado atrasado vira verde**: a
verificação que passou do tempo, ou que quebrou, é "não verificado".

**Nada daqui toca dado do certame** (FR-12401): a única gravação é a `ExecucaoDoDiagnostico`.
"""

import hashlib
import logging
import time
import uuid
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import timedelta

from django.conf import settings
from django.db import connection, transaction
from django.utils import timezone
from django.utils.module_loading import import_string

from processo_seletivo.diagnostico import catalogo
from processo_seletivo.diagnostico.domain import consolidacao, nomes, tolerancias
from processo_seletivo.diagnostico.domain.erro import sem_mensagem
from processo_seletivo.diagnostico.sondas.base import Contexto

logger = logging.getLogger("processo_seletivo.diagnostico")

#: A trava da execução, no mesmo molde das do despacho e do envio ao ifes-ads.
TRAVA = int.from_bytes(hashlib.sha256(b"diagnostico:execucao").digest()[:8], "big") >> 1


class EmCurso(Exception):
    """Outra verificação está em curso. Não é falha do ambiente: é a vez de outro."""


class Impossivel(Exception):
    """A execução não pôde nem começar ou não pôde gravar — o banco não respondeu."""


@dataclass
class Resultado:
    """O que uma execução produz. `registro` é nulo quando a gravação não foi possível."""

    dados: dict
    registro: object = None


@contextmanager
def _trava():
    # Fora do PostgreSQL é no-op, como nas outras travas: o SQLite serializa a escrita inteira.
    if connection.vendor != "postgresql":
        yield True
        return
    with connection.cursor() as cursor:
        cursor.execute("SELECT pg_try_advisory_lock(%s)", [TRAVA])
        obtida = cursor.fetchone()[0]
    try:
        yield obtida
    finally:
        if obtida:
            with connection.cursor() as cursor:
                cursor.execute("SELECT pg_advisory_unlock(%s)", [TRAVA])


def ambiente():
    return (
        nomes.PRODUCAO
        if getattr(settings, "AMBIENTE_DE_PRODUCAO", False)
        else nomes.DESENVOLVIMENTO
    )


def _nao_verificado(motivo):
    return nomes.NAO_VERIFICADO, motivo


def _rodar(verificacao, *, agora, conjunto, fim_da_execucao):
    """Roda uma sonda e devolve `(situacao, evidencia, duracao_ms)`, sem nunca propagar."""
    inicio = time.monotonic()
    if inicio >= fim_da_execucao:
        # FR-12413: esgotado o tempo da execução, o que resta fica como não verificado.
        return (*_nao_verificado("O tempo da execução se esgotou antes desta verificação."), 0)
    limite = verificacao.tempo.total_seconds()
    prazo = min(inicio + limite, fim_da_execucao)
    try:
        sonda = import_string(verificacao.sonda)
        contexto = Contexto(agora=agora, conjunto=conjunto, prazo=prazo)
        if connection.in_atomic_block:
            # Quem chamou já tinha uma transação aberta — a página, um teste. Sem o ponto de
            # salvamento, um erro de banco nesta sonda abortaria a transação inteira: as
            # verificações seguintes falhariam com "transação abortada", e a execução nem seria
            # gravada.
            with transaction.atomic():
                leitura = sonda(contexto)
        else:
            leitura = sonda(contexto)
        situacao, evidencia = leitura.situacao, leitura.evidencia
        if situacao not in nomes.SITUACOES:
            raise ValueError("situação fora do vocabulário")
    except Exception as erro:  # noqa: BLE001 — a verificação relata, e nunca derruba a execução
        # Só a classe do erro, na saída **e no log**: a mensagem de uma exceção pode trazer
        # endereço, conta ou conteúdo (FR-12403). Por isso não é `logger.exception`.
        logger.error(
            "A verificação quebrou: %s.",
            sem_mensagem(erro),
            extra={"code": "diagnostico_verificacao_quebrou", "operation": verificacao.codigo},
        )
        situacao, evidencia = _nao_verificado(
            f"A verificação não concluiu ({type(erro).__name__})."
        )
    duracao = time.monotonic() - inicio
    if duracao > limite and situacao == nomes.OPERACIONAL:
        # FR-12411: o que chegou depois do tempo não vale como evidência **de que funciona**. Só o
        # resultado positivo é anulado. A falha que a sonda constatou continua sendo falha: o
        # servidor de correio que descarta pacotes responde justamente por tempo esgotado, e
        # rebaixá-lo a "não verificado" trocaria "comprometido" por "falta evidência" no caso mais
        # comum de queda.
        situacao, evidencia = _nao_verificado(
            f"A verificação passou do tempo-limite de {limite:.0f} s."
        )
    return situacao, evidencia, round(duracao * 1000)


def _resultado(verificacao, situacao, evidencia, *, verificado_em, duracao_ms):
    return {
        "codigo": verificacao.codigo,
        "nome": verificacao.nome,
        "grupo": verificacao.grupo,
        "criticidade": verificacao.criticidade,
        "aplicabilidade": verificacao.aplicabilidade,
        "situacao": situacao,
        "nivel": verificacao.nivel,
        "origem": verificacao.origem,
        "evidencia": evidencia,
        "depende": verificacao.depende,
        "o_que_fazer": verificacao.o_que_fazer,
        "responsavel": verificacao.responsavel,
        "verificado_em": verificado_em.isoformat(),
        "vale_ate": (verificado_em + verificacao.validade).isoformat(),
        "duracao_ms": duracao_ms,
    }


def consolidar(resultados):
    """O veredito e as capacidades de uma lista de resultados — o único caminho (FR-12452)."""
    itens = [(r["codigo"], r["criticidade"], r["situacao"]) for r in resultados]
    conclusao = consolidacao.concluir(itens)
    capacidades = [
        {**capacidade, "nome": catalogo.NOME_DA_CAPACIDADE[capacidade["codigo"]]}
        for capacidade in consolidacao.capacidades(itens, catalogo.DEPENDENCIAS)
    ]
    return conclusao, capacidades


def executar(*, conjunto, origem, autor=None) -> Resultado:
    """Roda o conjunto, consolida e grava. Levanta `EmCurso` ou `Impossivel`."""
    if conjunto not in nomes.CONJUNTOS or origem not in nomes.ORIGENS_DA_EXECUCAO:
        raise ValueError("conjunto ou origem fora do vocabulário")
    from processo_seletivo.diagnostico.models import ExecucaoDoDiagnostico
    from processo_seletivo.diagnostico.sondas import ambiente as sondas_do_ambiente

    try:
        with _trava() as obtida:
            if not obtida:
                raise EmCurso("Há outra verificação em curso.")
            agora = timezone.now()
            inicio = time.monotonic()
            fim = inicio + tolerancias.TEMPO_DA_EXECUCAO.total_seconds()
            resultados = []
            for verificacao in catalogo.do_conjunto(conjunto):
                situacao, evidencia, duracao_ms = _rodar(
                    verificacao, agora=agora, conjunto=conjunto, fim_da_execucao=fim
                )
                resultados.append(
                    _resultado(
                        verificacao,
                        situacao,
                        evidencia,
                        verificado_em=agora + timedelta(seconds=time.monotonic() - inicio),
                        duracao_ms=duracao_ms,
                    )
                )
            conclusao, capacidades = consolidar(resultados)
            versao = sondas_do_ambiente.ler_versao()
            identificador = uuid.uuid4()
            dados = {
                "esquema": 1,
                "ambiente": ambiente(),
                "versao": versao,
                "execucao": {
                    "id": str(identificador),
                    "conjunto": conjunto,
                    "origem": origem,
                    "iniciada_em": agora.isoformat(),
                    "duracao_ms": round((time.monotonic() - inicio) * 1000),
                },
                "veredito": conclusao.veredito,
                "pesam": list(conclusao.pesam),
                "capacidades": capacidades,
                "verificacoes": resultados,
            }
            registro = ExecucaoDoDiagnostico.objects.create(
                id=identificador,
                conjunto=conjunto,
                origem=origem,
                autor=autor,
                iniciada_em=agora,
                duracao_ms=dados["execucao"]["duracao_ms"],
                ambiente=dados["ambiente"],
                versao=(versao or {}).get("commit", ""),
                veredito=conclusao.veredito,
                capacidades=capacidades,
                resultados=resultados,
            )
            return Resultado(dados=dados, registro=registro)
    except EmCurso:
        raise
    except Exception as erro:  # noqa: BLE001 — banco fora do ar: a execução não se sustenta
        logger.error(
            "O diagnóstico não pôde executar: %s.",
            sem_mensagem(erro),
            extra={"code": "diagnostico_impossivel"},
        )
        raise Impossivel(type(erro).__name__) from erro
