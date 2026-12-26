"""O não atendimento e a revisão dele, pelos comandos reais (212)."""

from unittest import mock

from processo_seletivo.convocacao.application import revisao
from processo_seletivo.convocacao.application.desfechar import desfechar
from processo_seletivo.convocacao.domain import desfechos_cabiveis, nomes
from processo_seletivo.convocacao.models import DesfechoDaConvocacao

MOTIVO = "A pessoa entregou os documentos na secretaria, e o protocolo estava em outra pasta."


def dar_por_ausente(curso, lista, inscricao, *, chave):
    """Chama, publica e registra o não atendimento, no curso de três listas. Devolve o registro."""
    ato = curso.chamar(lista, inscricao, chave=f"{chave}-chama", justifica_precedencia=True)
    curso.publicar(ato)
    declarado = curso.desfechar(
        ato["id"], nomes.NAO_ATENDIMENTO, chave=f"{chave}-ausente", outros_canais=True
    )
    return DesfechoDaConvocacao.objects.get(id=declarado["id"])


def como_antes_da_211(edital, gestor, convocacao, *, chave="legado-212"):
    """O não atendimento de quem tinha respondido, que só a regra antiga admitia.

    Sem adiantar o relógio: um registro com data de amanhã sairia fora de ordem no histórico.
    """
    with (
        mock.patch.object(desfechos_cabiveis, "nao_atendimento_com_resposta", return_value=None),
        mock.patch.object(desfechos_cabiveis, "nao_atendimento_prematuro", return_value=None),
    ):
        declarado = desfechar(
            actor=gestor,
            processo_id=edital.processo_id,
            convocacao_id=convocacao.id,
            especie=nomes.NAO_ATENDIMENTO,
            fundamento="O vencimento informado no ato da convocação decorreu sem desfecho.",
            idempotency_key=chave,
            correlation_id="teste-212",
        )
    return DesfechoDaConvocacao.objects.get(id=declarado["id"])


def rever(actor, desfecho, *, hipotese="ERRO", motivo=MOTIVO, chave="rever-212", **extra):
    return revisao.tornar_sem_efeito(
        actor=actor,
        processo_id=desfecho.convocacao.edital.processo_id,
        desfecho_id=desfecho.id,
        hipotese=hipotese,
        motivo=motivo,
        idempotency_key=chave,
        correlation_id="teste-212",
        **extra,
    )


def confirmar(actor, desfecho, *, motivo="Os documentos eram de outra chamada.", chave="mantem"):
    return revisao.confirmar_registro(
        actor=actor,
        processo_id=desfecho.convocacao.edital.processo_id,
        desfecho_id=desfecho.id,
        motivo=motivo,
        idempotency_key=chave,
        correlation_id="teste-212",
    )
