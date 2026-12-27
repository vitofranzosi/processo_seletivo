"""A releitura de um não atendimento registrado: torná-lo sem efeito, ou confirmá-lo (212).

**O registro continua lá.** Torná-lo sem efeito é uma linha que o nega, no molde de
`RenunciaSemEfeito` (208), e a negação do efeito dele na vaga, na porta da `016`. A chamada volta ao
ponto em que estava, com o vencimento de antes: prazo novo é só o da correção da convocação
(FR-11604).

**Ninguém perde a vaga por este ato** (FR-11611). Quem foi chamado no lugar recebeu ato regular. Se
faltar vaga para todos, a tela diz quantas pessoas há para quantas vagas, quem revê declara que
sabe, e a diferença é decisão administrativa: vaga acrescida, ou a próxima que surgir.

**A recusa e a tela leem a mesma função** (`impedimento`): um formulário que o comando sempre recusa
ensinaria a desconfiar da página.
"""

from dataclasses import dataclass, field

from django.db.models import Sum
from django.utils import timezone

from processo_seletivo.avaliacoes.application.trilha import auditar
from processo_seletivo.comissoes.application import comando_de_comissao
from processo_seletivo.comissoes.application.comissao import identificador
from processo_seletivo.convocacao.application import noutra_lista, selectors
from processo_seletivo.convocacao.application.desfechar import apuracao_seguinte
from processo_seletivo.convocacao.application.resposta import respostas_das
from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.convocacao.domain import resposta as dominio_da_resposta
from processo_seletivo.convocacao.models import (
    Convocacao,
    DesfechoDaConvocacao,
    RevisaoDoNaoAtendimento,
)
from processo_seletivo.ocupacao.application import efeitos as porta_de_efeitos
from processo_seletivo.ocupacao.domain import apuracao as calculo
from processo_seletivo.ocupacao.models import MovimentoDeVaga
from processo_seletivo.processos.domain.finalizacao import PROCESSO_FINAL
from processo_seletivo.processos.models import Edital
from processo_seletivo.shared.api.problems import DomainError

TORNAR_SEM_EFEITO = "CONVOCACAO_NAO_ATENDIMENTO_SEM_EFEITO"
CONFIRMAR = "CONVOCACAO_NAO_ATENDIMENTO_CONFIRMADO"
ROTULO_DA_ORIGEM = "revisão do não atendimento"

SEM_EFEITO = RevisaoDoNaoAtendimento.Decisao.SEM_EFEITO
CONFIRMADO = RevisaoDoNaoAtendimento.Decisao.CONFIRMADO
Hipotese = RevisaoDoNaoAtendimento.Hipotese


# ---------------------------------------------------------------------------
# A leitura
# ---------------------------------------------------------------------------


def _dia(instante):
    return f"{timezone.localtime(instante):%d/%m/%Y}"


def _do_registro(desfecho):
    """O impedimento que é do próprio registro, ou `None`: já revisto, sucedido ou corrigido."""
    if desfecho.especie != nomes.NAO_ATENDIMENTO:
        return nomes.REVISAO_SO_DO_NAO_ATENDIMENTO, "Só o não atendimento pode ser revisto assim."
    if desfecho.sem_efeito:
        revisao = desfecho.revisoes.get(decisao=SEM_EFEITO)
        return (
            nomes.NAO_ATENDIMENTO_JA_REVISTO,
            f"Este não atendimento já foi tornado sem efeito em {_dia(revisao.registrada_em)}.",
        )
    # **O vigente, e não o que não tem sucessor**: o não atendimento registrado sobre outro, e
    # depois tornado sem efeito, devolve o primeiro, que tem sucessor e vale.
    vigente = selectors.desfecho_de(desfecho.convocacao)
    if vigente != desfecho or desfecho.convocacao.sucessoras.exists():
        return (
            nomes.NAO_ATENDIMENTO_SUPERADO,
            "Este não atendimento não vale mais: outro registro o substituiu depois.",
        )
    return None


def impedimento(desfecho, *, at=None):
    """`(código, frase)` do que impede torná-lo sem efeito agora, ou `None` (FR-11605)."""
    from processo_seletivo.convocacao.application.renuncia import valida

    achado = _do_registro(desfecho)
    if achado is not None:
        return achado
    convocacao = desfecho.convocacao
    edital = convocacao.edital
    if edital.processo.status in PROCESSO_FINAL or edital.status == Edital.Status.CANCELADO:
        # O Processo, o comando já recusa antes; aqui, para a tela não oferecer. O Edital cancelado
        # é interrupção: não há vaga a devolver. O encerrado continua convocando, e revê.
        return "invalid_state", "Este processo seletivo ou este Edital não recebe mais atos."
    recorte = {
        "edital": edital,
        "perfil_id": convocacao.perfil_id,
        "marco_id": convocacao.marco_id,
        "lista_id": convocacao.lista_id,
        "inscricao_id": convocacao.inscricao_id,
    }
    renuncia = valida(convocacao.inscricao_id)
    if renuncia is not None:
        return (
            nomes.DESISTENCIA_NO_PERFIL,
            f"Esta pessoa renunciou à vaga em {_dia(renuncia.confirmada_em)}. A última decisão é "
            "dela, e o não atendimento não se revê por cima.",
        )
    saida = porta_de_efeitos.exclusao_do_perfil(
        edital=edital, perfil_id=convocacao.perfil_id, inscricao_id=convocacao.inscricao_id
    )
    if saida is not None:
        return (
            nomes.DESISTENCIA_NO_PERFIL,
            f"Esta pessoa desistiu da vaga neste curso em {_dia(saida.registrado_em)}. A última "
            "decisão é dela, e o não atendimento não se revê por cima.",
        )
    noutra = noutra_lista.do_recorte(**recorte, at=at)
    if noutra:
        # **Com aceite ou só chamada** (223): reabrir esta deixaria a pessoa com duas em aberto.
        [situacao] = noutra.values()
        fato = "aceite" if situacao.aceita else "convocação em aberto"
        return (
            nomes.CHAMADA_EM_OUTRO_RECORTE,
            f"Esta pessoa tem {fato} pela lista {situacao.lista}, de {_dia(situacao.desde)}, e "
            "cada pessoa ocupa uma vaga só no curso.",
        )
    if Convocacao.objects.filter(**recorte, chamada__gt=convocacao.chamada).exists():
        return (
            nomes.NAO_ATENDIMENTO_SUPERADO,
            "Esta pessoa foi chamada de novo nesta lista depois deste registro: a chamada que vale "
            "é a nova.",
        )
    return None


@dataclass(frozen=True)
class Vaga:
    """Quem fica para as vagas da lista se o registro deixar de valer, e quantas vagas há."""

    pessoas: int
    vagas: int
    #: A pessoa volta a contar como quem ocupa, ou só como quem tem chamada em aberto (FR-11610).
    ocupa: bool
    #: `{"nome", "protocolo", "situacao"}` de quem foi chamado depois do registro.
    chamadas_depois: list = field(default_factory=list)
    nao_preenchidas: int = 0
    mudaram_de_lista: int = 0

    @property
    def falta(self):
        return max(self.pessoas - self.vagas, 0)


def a_vaga(desfecho, *, at=None):
    """A conta do recorte **sem** o efeito deste registro (FR-11612, FR-11613).

    É a da apuração, com quem tem chamada em aberto somado: a suplente que ainda não respondeu não
    ocupa pela contagem, e foi chamada para aquela vaga do mesmo jeito.
    """
    convocacao = desfecho.convocacao
    contexto = selectors.contexto_do_recorte(
        edital=convocacao.edital,
        perfil_id=convocacao.perfil_id,
        marco_id=convocacao.marco_id,
        lista_id=convocacao.lista_id,
        at=at,
    )
    ocupando = calculo.ocupantes(
        titulares=contexto["titulares"],
        habilitadas=contexto["habilitadas"],
        efeitos_lidos=porta_de_efeitos.efeitos_lidos_por(
            [e for e in contexto["efeitos"] if e.id != desfecho.efeito_id]
        ),
    )
    chave = calculo.chave_da_inscricao
    dela = chave(convocacao.inscricao_id)
    # Reaberta a chamada, ela está para a vaga; voltando a valer um desfecho, diz a conta.
    reaberta = {dela} if o_que_volta(desfecho) is None else set()
    apuracao = contexto["apuracao"]
    movidas = 0
    if convocacao.lista_id is not None:
        # A reversão que tirou vaga desta lista depois do registro não se desfaz (*Edge Cases*).
        movidas = MovimentoDeVaga.objects.filter(
            apuracao__edital=convocacao.edital,
            apuracao__perfil_id=convocacao.perfil_id,
            apuracao__marco_id=convocacao.marco_id,
            origem_lista_id=convocacao.lista_id,
            registrado_em__gte=desfecho.registrado_em,
            # A destinação desfeita devolveu a vaga à lista (155).
            desfazimentos__isnull=True,
        ).aggregate(total=Sum("quantidade"))["total"]
    return Vaga(
        pessoas=len(ocupando | {chave(i) for i in contexto["emAberto"]} | reaberta),
        vagas=selectors.vagas_a_preencher(apuracao),
        ocupa=dela in ocupando,
        chamadas_depois=_chamadas_depois(contexto["convocacoes"], desfecho),
        nao_preenchidas=apuracao.nao_preenchidas,
        mudaram_de_lista=movidas or 0,
    )


def _chamadas_depois(convocacoes, desfecho):
    """Quem foi chamado depois do registro e ainda está para a vaga, na ordem das chamadas.

    Quem foi chamado e já se encerrou não disputa vaga nenhuma, e não entra.
    """
    from processo_seletivo.convocacao.application.documentos import raizes_das
    from processo_seletivo.convocacao.application.renuncia import a_espera
    from processo_seletivo.formalizacao.application.saida_da_pessoa import ultima_saida

    vigentes = [
        c
        for c in selectors.vigentes(convocacoes)
        if c.inscricao_id != desfecho.convocacao.inscricao_id
    ]
    raizes = raizes_das(vigentes)
    achadas = []
    for convocacao in vigentes:
        dela = selectors.desfecho_de(convocacao)
        encerrada = dela is not None and dela.especie not in nomes.DESFECHOS_QUE_INCLUEM
        if raizes[convocacao.id].criado_em > desfecho.registrado_em and not encerrada:
            achadas.append((convocacao, dela))
    pessoas = selectors.identidades_de({c.inscricao_id for c, _ in achadas})
    renuncias = a_espera([c.inscricao_id for c, _ in achadas])
    saida = []
    for convocacao, dela in achadas:
        if convocacao.inscricao_id in renuncias:
            situacao = "renunciou à vaga, e falta registrar a renúncia"
        elif dela is None:
            situacao = f"convocada em {_dia(convocacao.criado_em)}, ainda sem desfecho"
        else:
            especie = dela.get_especie_display().lower()
            situacao = f"com {especie} registrado em {_dia(dela.registrado_em)}"
            enviada = ultima_saida(edital=convocacao.edital, inscricao_id=convocacao.inscricao_id)
            if enviada is not None:
                situacao += f", e os dados dela já foram ao setor em {_dia(enviada)}"
        pessoa = pessoas[convocacao.inscricao_id]
        saida.append(
            {"nome": pessoa["nome"], "protocolo": pessoa["protocolo"], "situacao": situacao}
        )
    return saida


def resposta_no_registro(desfecho):
    """O que constava da pessoa **no dia do registro**, e não hoje (211, FR-11516)."""
    convocacao = desfecho.convocacao
    return respostas_das([convocacao], ate={convocacao.id: desfecho.registrado_em})[convocacao.id]


def hipoteses(resposta):
    """As hipóteses que cabem: "tinha respondido" só com resposta registrada (FR-11601)."""
    respondeu = resposta.situacao in dominio_da_resposta.RECUSAM_O_NAO_ATENDIMENTO
    return [
        (valor, rotulo)
        for valor, rotulo in Hipotese.choices
        if respondeu or valor != Hipotese.RESPONDEU
    ]


def ultima_da_chamada(convocacao):
    """A revisão mais recente desta convocação, enquanto nada foi registrado depois, ou `None`.

    É o que o portal conta enquanto a chamada está reaberta: registrado outro desfecho, a palavra é
    dele. **Só consulta quando há o que contar.**
    """
    if not selectors.reaberta(convocacao):
        return None
    return (
        RevisaoDoNaoAtendimento.objects.filter(desfecho__convocacao=convocacao, decisao=SEM_EFEITO)
        .select_related("desfecho")
        .latest("registrada_em")
    )


def o_que_volta(desfecho):
    """O desfecho que volta a valer sem este registro, ou `None`: a chamada reabre (FR-11603)."""
    anterior = desfecho.desfecho_anterior
    while anterior is not None and anterior.sem_efeito:
        anterior = anterior.desfecho_anterior
    return anterior


def historico(convocacoes):
    """`[(convocação, [ato])]` das que tiveram o não atendimento relido, na ordem dos fatos.

    **Os três atos em ordem** (FR-11623): o registro, a revisão e o que veio depois. Cada ato é o
    próprio desfecho ou a própria revisão. Uma consulta, sobre as convocações que a tela já leu.
    """
    por_desfecho = {}
    for lida in RevisaoDoNaoAtendimento.objects.filter(
        desfecho__convocacao__in=[c.id for c in convocacoes]
    ).order_by("registrada_em", "id"):
        por_desfecho.setdefault(lida.desfecho_id, []).append(lida)
    saida = []
    for convocacao in convocacoes:
        atos = []
        for desfecho in sorted(convocacao.desfechos.all(), key=lambda d: d.registrado_em):
            atos.append({"desfecho": desfecho, "em": desfecho.registrado_em})
            atos += [
                {"revisao": lida, "em": lida.registrada_em}
                for lida in por_desfecho.get(desfecho.id, [])
            ]
        if any("revisao" in ato for ato in atos):
            saida.append((convocacao, sorted(atos, key=lambda ato: ato["em"])))
    return saida


# ---------------------------------------------------------------------------
# Os dois atos
# ---------------------------------------------------------------------------


def tornar_sem_efeito(
    *,
    actor,
    processo_id,
    desfecho_id,
    hipotese,
    motivo,
    idempotency_key,
    correlation_id,
    ciencia_da_vaga=False,
):
    """O não atendimento deixa de valer, e a chamada volta ao ponto em que estava (FR-11600)."""
    hipotese = (hipotese or "").strip()
    with comando_de_comissao(
        actor=actor,
        processo_id=processo_id,
        operation=TORNAR_SEM_EFEITO,
        payload={"desfecho": str(desfecho_id), "hipotese": hipotese},
        idempotency_key=idempotency_key,
    ) as ctx:
        if ctx.repetido:
            return ctx.desfecho_anterior
        desfecho = _do_processo(ctx.processo, desfecho_id)
        achado = impedimento(desfecho, at=ctx.now)
        if achado is not None:
            _recusar(*achado)
        resposta = resposta_no_registro(desfecho)
        if hipotese not in dict(hipoteses(resposta)):
            raise DomainError(
                nomes.HIPOTESE_INVALIDA,
                "O sistema não registra resposta desta pessoa antes do não atendimento. Escolha "
                "outra hipótese."
                if hipotese == Hipotese.RESPONDEU
                else "Escolha por que o não atendimento não vale.",
                422,
                campo="hipotese",
            )
        texto = _motivo(motivo)
        vaga = a_vaga(desfecho, at=ctx.now)
        if vaga.falta and not ciencia_da_vaga:
            raise DomainError(
                nomes.CIENCIA_DA_VAGA_OBRIGATORIA,
                f"Com esta revisão, a lista fica com {vaga.pessoas} pessoas para {vaga.vagas} "
                "vaga(s). Confirme que sabe disso. Nada foi gravado.",
                409,
                campo="ciencia_da_vaga",
            )
        revisao = RevisaoDoNaoAtendimento(
            desfecho=desfecho,
            decisao=SEM_EFEITO,
            hipotese=hipotese,
            motivo=texto,
            registrada_por=str(getattr(actor, "subject", actor)),
            registrada_em=ctx.now,
        )
        revisao.efeito = porta_de_efeitos.negar_efeito(
            desfecho.efeito,
            fundamento=texto,
            ato_de_origem_id=revisao.id,
            rotulo_da_origem=ROTULO_DA_ORIGEM,
            registrado_por=revisao.registrada_por,
            registrado_em=ctx.now,
        )
        revisao.save()
        auditar(
            actor=actor,
            permissao=ctx.base.permissao,
            operation=TORNAR_SEM_EFEITO,
            aggregate=revisao,
            now=ctx.now,
            correlation_id=correlation_id,
            reason=(
                f"Não atendimento {desfecho.id} da convocação {desfecho.convocacao_id}, inscrição "
                f"{desfecho.convocacao.inscricao_id}, tornado sem efeito. Hipótese: "
                f"{revisao.get_hipotese_display()}. Motivo: {texto} Resposta da pessoa no dia do "
                f"registro: {resposta.situacao}. {vaga.pessoas} pessoa(s) para {vaga.vagas} "
                "vaga(s)." + (" Com ciência de que falta vaga." if vaga.falta else "")
            ),
            idempotency_key=idempotency_key,
        )
        seguinte = apuracao_seguinte(
            ctx,
            desfecho.convocacao,
            actor=actor,
            motivo="Não atendimento à convocação tornado sem efeito no mesmo ato.",
            correlation_id=correlation_id,
        )
        declarado = {
            "desfecho": str(desfecho.id),
            "pessoas": vaga.pessoas,
            "vagas": vaga.vagas,
            "falta": vaga.falta,
            "reabriu": o_que_volta(desfecho) is None,
            **seguinte,
        }
        ctx.concluir_sem_resultado(201, declarado)
        return declarado


def confirmar_registro(*, actor, processo_id, desfecho_id, motivo, idempotency_key, correlation_id):
    """O registro está certo, com o motivo de quem leu (FR-11621). Nada na vaga muda."""
    with comando_de_comissao(
        actor=actor,
        processo_id=processo_id,
        operation=CONFIRMAR,
        payload={"desfecho": str(desfecho_id)},
        idempotency_key=idempotency_key,
    ) as ctx:
        if ctx.repetido:
            return ctx.desfecho_anterior
        desfecho = _do_processo(ctx.processo, desfecho_id)
        achado = _do_registro(desfecho)
        if achado is None and desfecho.ultima_revisao == CONFIRMADO:
            achado = (nomes.NAO_ATENDIMENTO_JA_REVISTO, "Este não atendimento já foi confirmado.")
        if achado is not None:
            _recusar(*achado)
        revisao = RevisaoDoNaoAtendimento(
            desfecho=desfecho,
            decisao=CONFIRMADO,
            motivo=_motivo(motivo),
            registrada_por=str(getattr(actor, "subject", actor)),
            registrada_em=ctx.now,
        )
        revisao.save()
        auditar(
            actor=actor,
            permissao=ctx.base.permissao,
            operation=CONFIRMAR,
            aggregate=revisao,
            now=ctx.now,
            correlation_id=correlation_id,
            reason=(
                f"Não atendimento {desfecho.id} da convocação {desfecho.convocacao_id} relido e "
                f"mantido. Motivo: {revisao.motivo}"
            ),
            idempotency_key=idempotency_key,
        )
        declarado = {"desfecho": str(desfecho.id)}
        ctx.concluir_sem_resultado(201, declarado)
        return declarado


def _motivo(texto):
    texto = (texto or "").strip()
    if not texto:
        raise DomainError(nomes.MOTIVO_OBRIGATORIO, "Escreva o motivo.", 422, campo="motivo")
    return texto


def _recusar(codigo, frase):
    raise DomainError(codigo, f"{frase} Nada foi gravado agora.", 409)


def _do_processo(processo, desfecho_id):
    """O registro deste Processo, lido **depois** da trava: é ela que põe em fila quem revê, quem
    convoca o próximo e quem desfecha."""
    desfecho = (
        DesfechoDaConvocacao.objects.filter(
            pk=identificador(desfecho_id), convocacao__edital__processo=processo
        )
        .select_related("convocacao__edital__processo", "convocacao__inscricao", "efeito")
        .first()
    )
    if desfecho is None:
        raise DomainError("not_found", "Recurso não encontrado.", 404)
    return desfecho


__all__ = [
    "a_vaga",
    "confirmar_registro",
    "historico",
    "hipoteses",
    "impedimento",
    "o_que_volta",
    "resposta_no_registro",
    "tornar_sem_efeito",
    "ultima_da_chamada",
]
