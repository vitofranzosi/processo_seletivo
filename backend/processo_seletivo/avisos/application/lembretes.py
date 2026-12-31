"""O lembrete da convocação: quem recebe, a gravação que o despacho faz e a releitura (213, US1).

**O primeiro e-mail sem gesto humano, e nenhum temporizador novo** (D-001). O comando que já roda a
cada minuto grava os lembretes devidos e, na mesma execução, envia como qualquer aviso. Nada se
agenda ao convocar: o prazo muda, a pessoa responde, e a fila encheria de mensagens a cancelar.

**A janela é o que impede o disparo para o passado.** O lembrete só nasce entre as 9h do segundo dia
antes do vencimento e 12 horas antes dele. Ligar a chave, implantar a versão ou religar um
temporizador parado alcança só quem ainda está nela.

**Um por vencimento, garantido no banco** (FR-11703). A chave do aviso leva a inscrição e o
vencimento, e é única: duas gerações simultâneas colidem, e a convocação corrigida com o mesmo prazo
não repete. O número no fim existe para o lembrete que o próprio despacho interrompeu **sem
enviar**, porque o que falta mudou: o seguinte sai com o texto de agora, e continua sendo o único
que a pessoa recebe (FR-11706, D-003).
"""

import logging
from datetime import timedelta
from zoneinfo import ZoneInfo

from django.conf import settings
from django.db import IntegrityError, transaction

from processo_seletivo.avisos.application.faltas import atende_fora_do_portal, faltas_da
from processo_seletivo.avisos.domain import estado as estado_
from processo_seletivo.avisos.domain import lembrete as dominio
from processo_seletivo.avisos.domain import nomes
from processo_seletivo.publicacoes.application import atendimento as atendimento_do_edital

logger = logging.getLogger("processo_seletivo.avisos")

REGRA = (
    "Lembrete automático: às 9h do segundo dia antes do vencimento, a quem ainda precisa agir "
    "(213, FR-11700)."
)
#: O nome do índice que recusa o segundo lembrete do mesmo vencimento.
UNICO = "uq_aviso_automatico"

# --- O que o despacho encontra antes de enviar (FR-11706) -----------------------------------------

NADA_FALTA = "não falta nada da parte da pessoa"
FORA_DA_JANELA = "faltam menos de 12 horas para o fim do prazo"
O_QUE_FALTA_MUDOU = "o que falta mudou, e outro lembrete sai no lugar"


def _fuso():
    return ZoneInfo(settings.TIME_ZONE)


def _chave(convocacao):
    """A chave sem o número. **Em minutos**: o segundo que o banco guarda não é outro prazo."""
    minuto = convocacao.vencimento.astimezone(ZoneInfo("UTC")).strftime("%Y%m%dT%H%M")
    return f"lembrete:{convocacao.inscricao_id}:{minuto}"


def _comunicada_em(convocacao, por_id=None):
    """Quando a pessoa soube **deste prazo**, ou `None` se a convocação ainda não foi comunicada.

    O primeiro envio que deu certo: reenviar a mensagem não recomeça prazo nenhum. E a correção que
    manteve o vencimento também não: sobe-se a cadeia enquanto o prazo for o mesmo. `por_id` são as
    convocações que quem chama já leu.
    """

    def enviados(elo):
        return [c.enviado_em for c in elo.comunicacoes.all() if c.enviado_em is not None]

    lidos, elo = enviados(convocacao), convocacao
    if not lidos:
        return None
    while elo.convocacao_anterior_id is not None:
        elo = (por_id or {}).get(elo.convocacao_anterior_id) or elo.convocacao_anterior
        if elo.vencimento is None or _chave(elo) != _chave(convocacao):
            break
        lidos += enviados(elo)
    return min(lidos)


def _lidas():
    from processo_seletivo.convocacao.models import Convocacao

    return Convocacao.objects.select_related(
        "edital__processo", "inscricao", "convocacao_anterior"
    ).prefetch_related(
        "desfechos", "comunicacoes", "sucessoras", "convocacao_anterior__comunicacoes"
    )


def _na_janela(agora):
    """As convocações em curso cujo vencimento está na janela do lembrete, uma por inscrição.

    Duas em aberto da mesma pessoa, com o mesmo prazo, são um lembrete só: vale a que a página
    mostra, a mais recente.
    """
    from processo_seletivo.convocacao.application.selectors import desfecho_de
    from processo_seletivo.processos.domain.finalizacao import PROCESSO_FINAL
    from processo_seletivo.processos.models import Edital

    fuso = _fuso()
    por_chave = {}
    for convocacao in (
        _lidas()
        .filter(
            vencimento__gte=agora + dominio.FOLGA_MINIMA,
            vencimento__lt=agora + timedelta(days=dominio.DIAS_ANTES + 1),
            sucessoras__isnull=True,
        )
        .exclude(edital__processo__status__in=PROCESSO_FINAL)
        .exclude(edital__status=Edital.Status.CANCELADO)
        .order_by("criado_em", "id")
    ):
        if desfecho_de(convocacao) is not None:
            continue
        comunicada_em = _comunicada_em(convocacao)
        if (
            comunicada_em is None
            or not dominio.cabe(convocacao.vencimento, comunicada_em, fuso)
            or not dominio.na_janela(convocacao.vencimento, agora=agora, fuso=fuso)
        ):
            continue
        por_chave[_chave(convocacao)] = convocacao
    return por_chave


def _ultimos(convocacoes, *, agora):
    """`{chave: (número, destinatário, estado, aceito_em)}` do lembrete mais recente de cada prazo.

    Pela inscrição, e não pela convocação: o lembrete pode ter saído pela que outra corrigiu.
    """
    from processo_seletivo.avisos.application.selectors import tentativas_de
    from processo_seletivo.avisos.models import DestinatarioDoAviso

    ultimos = {}
    for destinatario in (
        DestinatarioDoAviso.objects.filter(
            aviso__origem=nomes.LEMBRETE, inscricao_id__in={c.inscricao_id for c in convocacoes}
        )
        .select_related("aviso", "aviso__interrupcao")
        .prefetch_related("tentativas__resultado")
    ):
        chave, _, numero = destinatario.aviso.idempotency_key.rpartition(":")
        numero = int(numero)
        if chave in ultimos and ultimos[chave][0] > numero:
            continue
        tentativas = sorted(tentativas_de(destinatario), key=lambda t: t.numero)
        interrupcao = getattr(destinatario.aviso, "interrupcao", None)
        estado = estado_.estado_do_destinatario(
            elegibilidade=destinatario.elegibilidade,
            endereco=destinatario.endereco,
            tentativas=tentativas,
            interrompido=interrupcao is not None,
            solicitado_em=destinatario.aviso.solicitado_em,
            agora=agora,
            max_tentativas=settings.AVISOS_MAX_TENTATIVAS,
            janela_horas=settings.AVISOS_JANELA_DE_DESPACHO_HORAS,
        )
        aceito_em = tentativas[-1].registrado_em if estado == nomes.ESTADO_ACEITA else None
        ultimos[chave] = (numero, destinatario, estado, aceito_em)
    return ultimos


def _cede_a_vez(destinatario, estado):
    """Se outro lembrete pode ocupar o lugar deste: nada saiu, e ninguém mandou parar.

    O que uma pessoa interrompeu fica interrompido, e o que falhou ou pode ter saído não se repete.
    """
    if estado == nomes.EXPIRADA_SEM_ENVIO:
        return True
    return (
        estado == nomes.INTERROMPIDO_ANTES_DO_ENVIO
        and destinatario.aviso.interrupcao.interrompido_por == nomes.SUJEITO_DO_DESPACHO
    )


def _avisadas_da_pendencia(inscricoes):
    """`{inscrição: quando}` do último aviso de pendência que não foi interrompido pelo despacho."""
    from processo_seletivo.avisos.models import DestinatarioDoAviso

    return dict(
        DestinatarioDoAviso.objects.filter(
            aviso__origem=nomes.PENDENCIA, inscricao_id__in=list(inscricoes)
        )
        .exclude(aviso__interrupcao__interrompido_por=nomes.SUJEITO_DO_DESPACHO)
        .order_by("aviso__solicitado_em")
        .values_list("inscricao_id", "aviso__solicitado_em")
    )


def _espera_o_dia_seguinte(avisada_em, *, agora):
    """Um e-mail por pessoa por dia (FR-11732): o lembrete espera as 9h do dia seguinte ao aviso."""
    if avisada_em is None:
        return False
    fuso = _fuso()
    return agora < dominio.as_nove(avisada_em.astimezone(fuso).date() + timedelta(days=1), fuso)


class _Contexto:
    """O que todos os textos de um Edital leem."""

    def __init__(self, edital):
        from processo_seletivo.unidades.application import identificacao

        self.edital = edital
        self.unidade = atendimento_do_edital.do_edital(edital)
        self.instituicao = identificacao.SIGLA_DA_INSTITUICAO

    def compor(self, convocacao, faltas, *, agora):
        from processo_seletivo.convocacao.application.comunicar import link_da_convocacao
        from processo_seletivo.convocacao.domain.prazo_apresentado import apresentar

        return dominio.compor(
            instituicao=self.instituicao,
            assinatura=self.unidade.rotulo,
            edital=f"Edital {self.edital.number}/{self.edital.year}",
            faltas=faltas,
            prazo=apresentar(convocacao.vencimento, agora, _fuso()),
            link=link_da_convocacao(settings.ENDERECO_DO_PORTAL, convocacao.inscricao_id),
            atendimento=self.unidade.canal(),
        )


def _ler_as_respostas(convocacoes):
    """`({id: Resposta}, quantas deram erro)`. Em lote; e uma a uma quando o lote não se lê.

    O lote é o caso de todo minuto. Sem a segunda passada, o dado estranho de uma pessoa deixaria
    todas sem lembrete.
    """
    from processo_seletivo.convocacao.application import resposta

    convocacoes = list(convocacoes)
    try:
        return resposta.respostas_das(convocacoes), 0
    except Exception:  # noqa: BLE001 — a passada seguinte diz de quem é o erro
        lidas, falhas = {}, 0
    for convocacao in convocacoes:
        try:
            lidas |= resposta.respostas_das([convocacao])
        except Exception as erro:  # noqa: BLE001 — o lembrete de uma pessoa não tira o das outras
            _registrar_o_erro(convocacao, erro)
            falhas += 1
    return lidas, falhas


def _registrar_o_erro(convocacao, erro):
    """Só o tipo: a mensagem de um erro de dado traz o dado."""
    logger.error(
        "O lembrete da convocação %s não foi gerado: %s.", convocacao.id, type(erro).__name__
    )


def gerar(*, agora, autor):
    """Grava os lembretes devidos e devolve `(quantos, quantos deram erro)`. O despacho o chama.

    `autor` é quem a trilha registra: o despacho, com o escopo do Edital. **Sem falta, sem endereço
    ou com a renúncia à espera, nada se grava**, e a página da pessoa diz por quê (FR-11702). O erro
    de uma pessoa não tira o lembrete das outras, e se conta no resumo da rotina.
    """
    from processo_seletivo.convocacao.application.renuncia import validas_por_inscricao
    from processo_seletivo.identidade.application.endereco import enderecos_das_inscricoes

    devidas = _na_janela(agora)
    if not devidas:
        return 0, 0
    numeros = {}
    for chave, (numero, destinatario, estado, _) in _ultimos(devidas.values(), agora=agora).items():
        if chave in devidas:
            if _cede_a_vez(destinatario, estado):
                numeros[chave] = numero + 1
            else:
                del devidas[chave]
    inscricoes = {c.inscricao_id for c in devidas.values()}
    renunciaram = validas_por_inscricao(list(inscricoes))
    avisadas = _avisadas_da_pendencia(inscricoes)
    devidas = {
        chave: c
        for chave, c in devidas.items()
        if c.inscricao_id not in renunciaram
        and not _espera_o_dia_seguinte(avisadas.get(c.inscricao_id), agora=agora)
    }
    respostas, falhas = _ler_as_respostas(devidas.values())
    enderecos = enderecos_das_inscricoes([c.inscricao for c in devidas.values()])
    contextos, gerados = {}, 0
    for chave, convocacao in devidas.items():
        if convocacao.id not in respostas:
            continue
        try:
            faltas = faltas_da(respostas[convocacao.id])
            endereco = enderecos[convocacao.inscricao_id]
            if not faltas or not endereco:
                continue
            if convocacao.edital_id not in contextos:
                contextos[convocacao.edital_id] = _Contexto(convocacao.edital)
            gerados += _gravar(
                convocacao,
                contextos[convocacao.edital_id].compor(convocacao, faltas, agora=agora),
                endereco=endereco,
                chave=f"{chave}:{numeros.get(chave, 1)}",
                agora=agora,
                autor=autor(convocacao.edital.institution_scope),
            )
        except Exception as erro:  # noqa: BLE001 — o lembrete de uma pessoa não tira o das outras
            _registrar_o_erro(convocacao, erro)
            falhas += 1
    return gerados, falhas


def _gravar(convocacao, texto, *, endereco, chave, agora, autor):
    """Um lembrete, ou nenhum se outra execução já o gravou: quem decide é o índice único."""
    from processo_seletivo.auditoria.application import record_event
    from processo_seletivo.avisos.models import Aviso, DestinatarioDoAviso

    assunto, corpo = texto
    try:
        with transaction.atomic():
            aviso = Aviso.objects.create(
                edital=convocacao.edital,
                institution_scope=convocacao.edital.institution_scope,
                origem=nomes.LEMBRETE,
                motivo=nomes.PRIMEIRO_AVISO,
                justificativa=REGRA,
                perfil_id=convocacao.perfil_id,
                marco_id=convocacao.marco_id,
                lista_id=convocacao.lista_id,
                assunto=assunto,
                corpo=corpo,
                solicitado_por=nomes.SUJEITO_DO_DESPACHO,
                solicitado_em=agora,
                idempotency_key=chave,
                correlation_id=chave,
            )
            DestinatarioDoAviso.objects.create(
                aviso=aviso,
                inscricao=convocacao.inscricao,
                convocacao=convocacao,
                elegibilidade=nomes.ELEGIVEL,
                endereco=endereco,
            )
            record_event(
                actor=autor,
                permission="",
                operation=nomes.OPERACAO_LEMBRETE,
                aggregate=aviso,
                now=agora,
                correlation_id=chave,
                reason=f"{REGRA} Convocação {convocacao.id}.",
                new_state="",
                new_revision=None,
            )
    except IntegrityError as erro:
        if UNICO not in str(erro):
            raise
        return 0
    return 1


def motivo_para_nao_enviar(destinatario, *, agora):
    """Por que o lembrete não deve sair agora, ou `""`. O despacho a chama sob a trava do aviso.

    As razões da convocação são as do aviso da `214`; as daqui são o que falta e a janela. **O texto
    é comparado inteiro**: o que mudou, seja o que for, faz este parar e o seguinte sair certo.
    """
    from processo_seletivo.convocacao.application import avisar
    from processo_seletivo.convocacao.application.resposta import resposta_da

    if motivo := avisar.motivo_para_nao_enviar(destinatario, agora=agora):
        return motivo
    convocacao = _lidas().get(pk=destinatario.convocacao_id)
    faltas = faltas_da(resposta_da(convocacao))
    if not faltas:
        return NADA_FALTA
    if agora > dominio.ultimo_instante(convocacao.vencimento):
        return FORA_DA_JANELA
    aviso = destinatario.aviso
    atual = _Contexto(convocacao.edital).compor(convocacao, faltas, agora=agora)
    return "" if atual == (aviso.assunto, aviso.corpo) else O_QUE_FALTA_MUDOU


# --- O que a comissão lê (FR-11710, UX-3303) ------------------------------------------------------

DESLIGADO = "os avisos estão desligados nesta instalação, e nenhum sai."


def situacao(convocacao, resposta, *, agora):
    """A situação do lembrete desta convocação, numa frase, ou `""` quando não há o que dizer.

    `convocacao` com desfechos e comunicações em `prefetch`; `resposta` é a da `211`, ou `None` para
    a que já tem resultado ou renúncia. **O que saiu se diz sempre**; o que ainda sairia, só da
    convocação em curso. Vencida a hora sem envio, a frase diz que não saiu: é por ela que se
    percebe o temporizador parado.
    """
    from processo_seletivo.avisos.application.comando import envio_habilitado
    from processo_seletivo.avisos.domain.mensagem import instante
    from processo_seletivo.convocacao.application.avisar import certame_parado
    from processo_seletivo.convocacao.application.situacao_dos_avisos import (
        SituacaoDoEnvio,
        razao_da_interrupcao,
    )
    from processo_seletivo.identidade.application.endereco import endereco_da_inscricao

    vencimento, fuso = convocacao.vencimento, _fuso()
    if not any(c.enviado_em for c in convocacao.comunicacoes.all()):
        return ""
    if vencimento is None:
        return "" if resposta is None else "nenhum: a convocação não tem prazo registrado."
    comunicada_em = _comunicada_em(convocacao)
    ultimo = _ultimos([convocacao], agora=agora).get(_chave(convocacao))
    if ultimo is not None:
        _, destinatario, estado, aceito_em = ultimo
        return SituacaoDoEnvio(
            estado=estado,
            em=aceito_em or destinatario.aviso.solicitado_em,
            interrupcao=razao_da_interrupcao(destinatario.aviso),
        ).frase
    if resposta is None:
        return ""
    if not envio_habilitado():
        return DESLIGADO
    if parado := certame_parado(convocacao.edital):
        return f"nenhum: {parado}."
    if atende_fora_do_portal(resposta) and not faltas_da(resposta):
        return "nenhum: pelo portal não falta nada, e o que se faz fora dele o sistema não vê."
    previsto = instante(dominio.previsto_para(vencimento, fuso))
    if dominio.prazo_curto(vencimento, comunicada_em):
        return "nenhum: o prazo é menor que dois dias."
    if not dominio.cabe(vencimento, comunicada_em, fuso):
        return f"nenhum: o prazo foi comunicado no dia em que ele sairia, {previsto}, ou depois."
    if not endereco_da_inscricao(convocacao.inscricao):
        return "nenhum: a pessoa não tem endereço de e-mail. Procure-a por outro meio."
    if agora < dominio.previsto_para(vencimento, fuso):
        return f"previsto para {previsto}, se ainda faltar algo da pessoa."
    if not faltas_da(resposta):
        return f"não saiu: {NADA_FALTA}."
    if agora > dominio.ultimo_instante(vencimento):
        return "não saiu, e não sai mais: o horário passou sem envio."
    avisada_em = _avisadas_da_pendencia([convocacao.inscricao_id]).get(convocacao.inscricao_id)
    if _espera_o_dia_seguinte(avisada_em, agora=agora):
        return "espera o dia seguinte ao aviso de pendência: é um e-mail por dia."
    return "sai nos próximos minutos."


def previstos(linhas, *, convocacoes, agora):
    """Os lembretes que ainda vão sair deste recorte: `[{"quando", "pessoas"}]`, por horário.

    `linhas` são as da condução, com `resposta` anotada, e `convocacoes`, todas as do recorte, com
    as corrigidas. **Sem consulta**: conta quem deve algo agora, e quem entregar até lá não recebe —
    a tela o diz.
    """
    from processo_seletivo.avisos.application.comando import envio_habilitado
    from processo_seletivo.avisos.domain.mensagem import instante
    from processo_seletivo.convocacao.application.avisar import certame_parado

    if not envio_habilitado() or not linhas or certame_parado(linhas[0]["convocacao"].edital):
        return []
    fuso, por_horario, por_id = _fuso(), {}, {c.id: c for c in convocacoes}
    for linha in linhas:
        convocacao, resposta = linha["convocacao"], linha.get("resposta")
        if resposta is None or convocacao.vencimento is None:
            continue
        comunicada_em = _comunicada_em(convocacao, por_id)
        if comunicada_em is None or not dominio.cabe(convocacao.vencimento, comunicada_em, fuso):
            continue
        previsto = dominio.previsto_para(convocacao.vencimento, fuso)
        if previsto > agora and faltas_da(resposta):
            por_horario[previsto] = por_horario.get(previsto, 0) + 1
    return [
        {"quando": instante(horario), "pessoas": pessoas}
        for horario, pessoas in sorted(por_horario.items())
    ]


__all__ = [
    "FORA_DA_JANELA",
    "NADA_FALTA",
    "O_QUE_FALTA_MUDOU",
    "gerar",
    "motivo_para_nao_enviar",
    "previstos",
    "situacao",
]
