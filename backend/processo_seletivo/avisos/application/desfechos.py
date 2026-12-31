"""O aviso do resultado da convocação: gravado com o desfecho, relido antes de sair (156, §H).

**Só quando quem registra o pede** (FR-6430): é essa a decisão humana que a `FR-084` da `010` exige.
A gravação corre na transação do desfecho (FR-6431), e quem envia é o despacho da `066`.
"""

from processo_seletivo.avisos.application.comando import envio_do_desfecho_habilitado
from processo_seletivo.avisos.domain import desfecho as texto
from processo_seletivo.avisos.domain import nomes
from processo_seletivo.publicacoes.application import atendimento as atendimento_do_edital
from processo_seletivo.shared.api.problems import DomainError

CORRIGIDA = "convocação corrigida depois do aviso"
REVISTO = "o resultado registrado foi substituído"


def recusar_se_desabilitado(avisar):
    """Antes de qualquer gravação (FR-6438): desligado, o pedido recusa o ato inteiro, e o diz."""
    if avisar and not envio_do_desfecho_habilitado():
        raise DomainError(
            nomes.AVISO_ENVIO_DESABILITADO,
            "O aviso do resultado por e-mail está desligado nesta instalação. Nada foi registrado: "
            "registre sem pedir o aviso.",
            409,
        )


def gravar(desfechos, *, edital, endereco_do_portal, actor, agora, idempotency_key, correlation_id):
    """Um aviso por pessoa, e a conta de quem não tem endereço: `{"solicitados", "semEndereco"}`.

    Sem endereço, nada se grava (FR-6436): a confirmação disse antes que ela não seria avisada.
    """
    from processo_seletivo.avisos.models import Aviso, DestinatarioDoAviso
    from processo_seletivo.convocacao.application.comunicar import link_da_convocacao
    from processo_seletivo.identidade.application.endereco import enderecos_das_inscricoes
    from processo_seletivo.unidades.application import identificacao

    por_inscricao = {d.convocacao.inscricao_id: d for d in desfechos}
    enderecos = enderecos_das_inscricoes(d.convocacao.inscricao for d in por_inscricao.values())
    unidade = atendimento_do_edital.do_edital(edital)
    pares = []
    for inscricao_id, desfecho in por_inscricao.items():
        if not enderecos[inscricao_id]:
            continue
        convocacao = desfecho.convocacao
        assunto, corpo = texto.compor(
            instituicao=identificacao.SIGLA_DA_INSTITUICAO,
            assinatura=unidade.rotulo,
            edital=f"Edital {edital.number}/{edital.year}",
            link=link_da_convocacao(endereco_do_portal, inscricao_id),
            atendimento=unidade.canal(),
        )
        aviso = Aviso(
            edital=edital,
            institution_scope=edital.institution_scope,
            origem=nomes.DESFECHO,
            motivo=nomes.PRIMEIRO_AVISO,
            perfil_id=convocacao.perfil_id,
            marco_id=convocacao.marco_id,
            lista_id=convocacao.lista_id,
            assunto=assunto,
            corpo=corpo,
            solicitado_por=actor.subject,
            solicitado_em=agora,
            idempotency_key=idempotency_key,
            correlation_id=correlation_id,
        )
        pares.append((aviso, desfecho))
    Aviso.objects.bulk_create(aviso for aviso, _ in pares)
    DestinatarioDoAviso.objects.bulk_create(
        DestinatarioDoAviso(
            aviso=aviso,
            inscricao=desfecho.convocacao.inscricao,
            convocacao=desfecho.convocacao,
            desfecho=desfecho,
            elegibilidade=nomes.ELEGIVEL,
            endereco=enderecos[desfecho.convocacao.inscricao_id],
        )
        for aviso, desfecho in pares
    )
    return {"solicitados": len(pares), "semEndereco": len(por_inscricao) - len(pares)}


def motivo_para_nao_enviar(destinatario, *, agora):
    """Por que o aviso não deve sair agora, ou `""`: o desfecho citado deixou de valer (FR-6432)."""
    from processo_seletivo.convocacao.application.selectors import desfecho_de
    from processo_seletivo.convocacao.models import Convocacao

    convocacao = Convocacao.objects.prefetch_related("desfechos", "sucessoras").get(
        pk=destinatario.convocacao_id
    )
    if convocacao.sucessoras.all():
        return CORRIGIDA
    vigente = desfecho_de(convocacao)
    return "" if vigente is not None and vigente.id == destinatario.desfecho_id else REVISTO


__all__ = ["gravar", "motivo_para_nao_enviar", "recusar_se_desabilitado"]
