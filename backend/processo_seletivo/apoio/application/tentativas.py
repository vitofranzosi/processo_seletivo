"""O registro das tentativas não concluídas (235, FR-13700 a FR-13706).

**Observa de fora.** O portal envolve a chamada do comando com `observar`: a recusa passa por aqui
já com a transação do comando desfeita, o registro nasce numa transação própria, e a exceção segue
o caminho dela. Dentro do comando, ele sumiria junto com o ato.

**Nada aqui muda a resposta à pessoa.** Uma falha ao gravar vai ao log e acaba nele.
"""

import logging
from contextlib import contextmanager
from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from processo_seletivo.apoio.domain import nomes
from processo_seletivo.shared import requisicao
from processo_seletivo.shared.api.problems import DomainError

logger = logging.getLogger("processo_seletivo.apoio")

#: O teto por pessoa, ou por endereço, em cada dia: quem repete a mesma recusa — ou um robô — não
#: enche a tabela. Acima dele, só o log (FR-13706).
TETO_POR_DIA = 100
#: O pedido de código barrado pelo limite da rede: um robô troca de endereço a cada pedido, e o teto
#: por endereço não o alcançaria.
LIMITE_POR_ORIGEM = "limite_por_origem"
TETO_DA_REDE_POR_HORA = 100


@contextmanager
def observar(ato, *, pessoa="", inscricao=None, edital_id=None, **detalhe):
    """Registra a recusa e a falha do que acontece dentro, e as deixa passar.

    A recusa **404** não é registrada (FR-13706): é a inscrição alheia ou inexistente, e quem monta
    endereço não escreve aqui. A falha não é gravada neste ponto: quem a grava é a página de erro,
    que é onde se sabe que ela chegou à pessoa.
    """
    contexto = {
        "pessoa": pessoa or getattr(inscricao, "identity_subject", ""),
        "inscricao_id": getattr(inscricao, "pk", None),
        "edital_id": edital_id or getattr(inscricao, "edital_id", None),
        "detalhe": {chave: valor for chave, valor in detalhe.items() if valor is not None},
    }
    try:
        yield
    except DomainError as recusa:
        if recusa.status != 404:
            if recusa.achados:
                contexto["detalhe"]["requisitos"] = [str(item) for item in recusa.achados]
            registrar(ato, motivo=recusa.code, **contexto)
        raise
    except Exception:
        requisicao.anotar_ato({"ato": ato, **contexto})
        raise


def recusada(ato, motivo, *, inscricao=None, **detalhe):
    """A recusa que não é exceção: o código errado, o formulário sem arquivo."""
    registrar(
        ato,
        motivo=motivo,
        pessoa=getattr(inscricao, "identity_subject", ""),
        inscricao_id=getattr(inscricao, "pk", None),
        edital_id=getattr(inscricao, "edital_id", None),
        detalhe=detalhe,
    )


def registrar(
    ato,
    *,
    motivo,
    natureza=nomes.RECUSA,
    pessoa="",
    endereco="",
    inscricao_id=None,
    edital_id=None,
    detalhe=None,
    correlacao="",
):
    """Grava uma tentativa. Devolve se gravou, e nunca levanta."""
    from processo_seletivo.apoio.models import TentativaNaoConcluida

    correlacao = correlacao or requisicao.correlacao()
    try:
        with transaction.atomic():
            if _no_teto(natureza, motivo, pessoa, endereco, detalhe):
                logger.warning(
                    "tentativa_acima_do_teto", extra={"code": motivo, "operation": ato.lower()}
                )
                return False
            TentativaNaoConcluida.objects.create(
                ocorrida_em=requisicao.chegada(),
                ato=ato,
                natureza=natureza,
                motivo=motivo[:100],
                pessoa=pessoa,
                endereco=endereco,
                inscricao_id=inscricao_id,
                edital_id=edital_id,
                detalhe=detalhe or {},
                correlacao=correlacao,
                referencia=requisicao.referencia(correlacao),
            )
    except Exception as erro:  # noqa: BLE001 — o registro não pode mudar a resposta à pessoa
        # Só a classe: a mensagem de um erro de banco repete o que se quis gravar.
        logger.error(
            "A tentativa não concluída não foi registrada (%s).",
            type(erro).__name__,
            extra={"code": "registro_da_tentativa_falhou", "operation": ato.lower()},
        )
        return False
    return True


def _no_teto(natureza, motivo, pessoa, endereco, detalhe):
    from processo_seletivo.apoio.models import TentativaNaoConcluida

    agora = timezone.localtime()
    if motivo == LIMITE_POR_ORIGEM:
        # Cada pedido pode trazer um endereço diferente, e o teto por endereço não o alcança.
        da_rede = TentativaNaoConcluida.objects.filter(
            motivo=motivo, ocorrida_em__gte=agora - timedelta(hours=1)
        )
        if da_rede.count() >= TETO_DA_REDE_POR_HORA:
            return True
    # Cada natureza com o seu: quem repetiu muitas recusas e depois sofreu uma falha recebeu um
    # código de referência, e ele precisa ser achado.
    consulta = TentativaNaoConcluida.objects.filter(
        natureza=natureza,
        pessoa=pessoa,
        endereco=endereco,
        ocorrida_em__gte=agora.replace(hour=0, minute=0, second=0, microsecond=0),
    )
    if not pessoa and not endereco:
        # Ninguém a quem ligar: conta por página, para que uma que quebre não cale as outras.
        consulta = consulta.filter(detalhe__pagina=(detalhe or {}).get("pagina", ""))
    return consulta.count() >= TETO_POR_DIA


__all__ = ["TETO_POR_DIA", "observar", "recusada", "registrar"]
