"""O contexto de um ato de aviso: transação, trava, autorização pela origem, reserva (`R-009`).

**Irmão de `comando_de_comissao`, e não ele.** A ordem é a mesma — transação, `select_for_update` do
Processo filtrado pelo escopo, autorização, estado do Processo, reserva da idempotência —, mas a
porta não: o aviso de resultado é de quem tem `aviso:enviar`, e o publicador não tem base de
comissão. Reaproveitar o comando da comissão o barraria (`D-004`).

**A trava do Processo é o que impede dois avisos sobre as mesmas publicações.** A conferência de "já
avisada" corre sob ela: duas confirmações simultâneas se enfileiram, e a segunda encontra a primeira
gravada. O Processo é mutável, e o lock é permitido — ao contrário das tabelas do aviso, que são
append-only e que a role de runtime não pode travar com `FOR UPDATE` (`R-002`).
"""

from contextlib import contextmanager

from django.conf import settings

from processo_seletivo.avisos.domain import nomes
from processo_seletivo.comissoes.domain.autorizacao import Base, pode_gerir_comissao
from processo_seletivo.processos.domain.finalizacao import PROCESSO_FINAL
from processo_seletivo.processos.models import ProcessoSeletivo
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.application.commands import command_context
from processo_seletivo.shared.idempotency import reservar


def nao_encontrado():
    """A mesma resposta para tudo que o ator não alcança: existir já seria informação."""
    return DomainError("not_found", "Recurso não encontrado.", 404)


def envio_habilitado():
    return bool(getattr(settings, "AVISOS_AOS_CANDIDATOS", False))


def envio_do_desfecho_habilitado():
    """As duas chaves (156, FR-6437): a do resultado da convocação só vale com a geral ligada."""
    return envio_habilitado() and bool(getattr(settings, "AVISOS_DE_DESFECHO", False))


def origens_em_espera():
    """As origens que o despacho segura agora, sem interromper: a da chave desligada (FR-6438).

    O diagnóstico lê a mesma resposta, para não tomar por parado o que se segura de propósito.
    """
    return [] if envio_do_desfecho_habilitado() else [nomes.DESFECHO]


def recusar_se_desabilitado():
    """`FR-1282`: com a chave desligada, ninguém confirma aviso nem reenvio."""
    if not envio_habilitado():
        raise DomainError(
            nomes.AVISO_ENVIO_DESABILITADO,
            "O envio de avisos aos candidatos está desabilitado nesta instalação. Ele depende da "
            "validação institucional de proteção de dados e da infraestrutura de correio.",
            409,
        )


def base_do_aviso(actor, processo, *, origem):
    """A base que autoriza avisar sobre um ato desta origem, ou `None` (`D-004`).

    - **Resultado**: `aviso:enviar` (publicador e gestor), ou a presidência ativa da comissão, que
      entra pelo vínculo, como em `comissao:gerir`.
    - **Chamada**: só a base de gestão da comissão — a mesma porta da comunicação da convocação. A
      convocação é ato da comissão, e o publicador sozinho não basta.
    - **Pendência** (134, D-010): a mesma da chamada, para ler e interromper pelas telas da `066`.
      O gesto que a grava tem porta própria, a da conferência (`pendencias.avisar_pendencias`).
    - **Agenda** (167, `D-013`): a mesma, porque o ato que o aviso cita — publicar, remarcar,
      incluir — é da gestão da comissão; o gesto que o grava é o próprio ato da agenda.
    - **Convocação publicada** (214, FR-11843): a mesma. A permissão geral de avisos não a lê, não a
      interrompe e não a reenvia.
    - **Resultado da convocação** (156): a mesma, que é a de quem registra o desfecho.
    - **Lembrete e comprovante** (213): a mesma, para ler e interromper. Ninguém os confirma.
    - **Programação** (179, FR-8230): a mesma, porque quem distribui e avisa é quem gere a comissão.
    - **Passo** (171, FR-7316): a do resultado — `aviso:enviar`, ou a presidência ativa. O passo é
      fato do Edital publicado, como o resultado, e quem divulga resultado pode anunciá-lo.
    """
    if actor is None or actor.institution_scope != processo.institution_scope:
        return None
    if origem in (
        nomes.CHAMADA,
        nomes.PENDENCIA,
        nomes.AGENDA,
        nomes.CONVOCACAO,
        nomes.DESFECHO,
        nomes.PROGRAMACAO,
        *nomes.AUTOMATICAS,
    ):
        return pode_gerir_comissao(actor, processo)
    if actor.no(processo.pk).can(nomes.PERMISSAO):
        return Base(nomes.PERMISSAO)
    return pode_gerir_comissao(actor, processo)


def pode_consultar(actor, processo):
    """Quem lê o histórico: quem pode enviar por alguma origem, ou quem audita."""
    if actor is None or actor.institution_scope != processo.institution_scope:
        return False
    return (
        actor.can("auditoria:consultar")
        or base_do_aviso(actor, processo, origem=nomes.RESULTADO) is not None
    )


def processo_do_ator(actor, processo_id):
    """O Processo, se o ator o alcança pelo escopo — sem trava, para as leituras e as prévias."""
    if actor is None:
        raise nao_encontrado()
    processo = ProcessoSeletivo.objects.filter(
        pk=processo_id, institution_scope=actor.institution_scope
    ).first()
    if processo is None:
        raise nao_encontrado()
    return processo


def exigir_base(actor, processo, *, origem):
    base = base_do_aviso(actor, processo, origem=origem)
    if base is None:
        raise nao_encontrado()
    return base


def recusar_processo_em_estado_final(processo):
    """`FR-1244`: Processo encerrado ou cancelado não recebe aviso, como não recebe alteração."""
    if processo.status in PROCESSO_FINAL:
        raise DomainError(
            nomes.AVISO_PROCESSO_EM_ESTADO_FINAL,
            "Este Processo Seletivo está encerrado ou cancelado e não recebe avisos novos.",
            409,
        )


class Contexto:
    def __init__(self, *, now, processo, base, reserva, criada):
        self.now = now
        self.processo = processo
        self.base = base
        self.reserva = reserva
        self.criada = criada

    @property
    def repetido(self):
        return self.reserva.response_status is not None

    @property
    def desfecho_anterior(self):
        return self.reserva.result_payload


@contextmanager
def comando_de_aviso(
    *,
    actor,
    processo_id,
    origem,
    operation,
    payload,
    idempotency_key,
    protetor=False,
):
    """Abre a transação, trava o Processo, autoriza pela origem, confere o estado e reserva.

    **O ato protetor passa onde o que envia não passa** (`protetor=True`). Interromper só impede
    mensagens de saírem: recusá-lo com a chave desligada, ou com o Processo encerrado, deixaria sem
    freio justamente o envio que alguém quer parar (`FR-1282`, `D-006`).
    """
    if not protetor:
        recusar_se_desabilitado()
    with command_context() as now:
        processo = (
            ProcessoSeletivo.objects.select_for_update()
            .filter(pk=processo_id, institution_scope=actor.institution_scope)
            .first()
            if actor is not None
            else None
        )
        if processo is None:
            raise nao_encontrado()
        base = exigir_base(actor, processo, origem=origem)
        if not protetor:
            recusar_processo_em_estado_final(processo)
        reserva, criada = reservar(
            actor=actor, operation=operation, key=idempotency_key, payload=payload
        )
        yield Contexto(now=now, processo=processo, base=base, reserva=reserva, criada=criada)


__all__ = [
    "Contexto",
    "base_do_aviso",
    "comando_de_aviso",
    "envio_do_desfecho_habilitado",
    "envio_habilitado",
    "exigir_base",
    "nao_encontrado",
    "origens_em_espera",
    "pode_consultar",
    "processo_do_ator",
    "recusar_processo_em_estado_final",
    "recusar_se_desabilitado",
]
