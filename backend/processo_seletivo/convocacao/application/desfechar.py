"""O que a pessoa respondeu, ou o que a Administração concluiu — e o que isso faz na contagem (019).

**Um desfecho por convocação** (`FR-273`), e a constraint o garante. Dois desfechos para a mesma
chamada seriam duas respostas contraditórias sobre a mesma vaga, e o sistema não teria como dizer
qual vale.

**O efeito de cada espécie é declarado, nunca inferido** (`R-006`). Duas linhas incluem — aceite e
regularização — e cinco excluem. Sem a inclusão, quatro desfechos desceriam o número e nenhum o
subiria: a suplente que aceita nunca entraria na contagem.

**Nenhuma apuração é reescrita aqui** (`D-006`). O efeito entra pela porta da `016`, a apuração
vigente passa a aparecer **obsoleta** com a causa nomeada, e o número novo sai na emissão seguinte.
Escrever na apuração seria `UPDATE` em tabela append-only, e a proibição está instalada no banco em
duas camadas.

**O desfecho e o efeito são um fato só**, e por isso nascem na mesma transação: gravar um sem o
outro deixaria ou uma exclusão sem causa, ou um desfecho que prometeu mexer no número e não mexeu.
"""

from datetime import timedelta
from uuid import uuid4

from django.utils import timezone

from processo_seletivo.avaliacoes.application.trilha import auditar
from processo_seletivo.avisos.application import desfechos as avisos_do_desfecho
from processo_seletivo.avisos.domain import nomes as nomes_do_aviso
from processo_seletivo.comissoes.application import comando_de_comissao
from processo_seletivo.comissoes.application.comissao import identificador
from processo_seletivo.convocacao.application import liberacao, noutra_lista, selectors
from processo_seletivo.convocacao.application.dependentes import chamadas_dependentes
from processo_seletivo.convocacao.domain import desfechos_cabiveis, nomes, prazo
from processo_seletivo.convocacao.models import (
    AtestadoDeFatoExterno,
    Convocacao,
    DesfechoDaConvocacao,
)
from processo_seletivo.ocupacao.application import efeitos as porta_de_efeitos
from processo_seletivo.ocupacao.domain import apuracao as calculo_da_ocupacao
from processo_seletivo.ocupacao.domain.apuracao import chave_da_inscricao
from processo_seletivo.ocupacao.domain.nomes import ALCANCE_PERFIL
from processo_seletivo.shared.api.problems import DomainError

DESFECHAR = "CONVOCACAO_DESFECHAR"
ATO = "convocacao:desfechar"

#: O rótulo que a porta da `016` guarda ao lado do `ato_de_origem_id` opaco. Sem ele a trilha diria
#: *"efeito de origem `3f2a…`"*, que não é linguagem humana nenhuma (`FR-296`).
ROTULO_DA_ORIGEM = "desfecho de convocação"


def desfechar(
    *,
    actor,
    processo_id,
    convocacao_id,
    especie,
    fundamento,
    idempotency_key,
    correlation_id,
    atestado_id=None,
    resultado_sucessor=None,
    motivo="",
    ciencia=None,
    ciencia_do_aceite=False,
    depois_do_aceite=False,
    ciencia_da_saida=False,
    outros_canais=False,
    ciencia_do_prazo=False,
    avisar=False,
    endereco_do_portal="",
):
    """Registra o desfecho, escreve o efeito na porta, e devolve o que o ato declarou.

    `ciencia` é `{"assinatura": str, "marcada": bool}`, a confirmação de quem desfecha sobre os
    obrigatórios considerados não aplicáveis (131, FR-4468). Só o aceite e a regularização a leem.

    **E emite a apuração seguinte, quando a única coisa que mudou foi este desfecho** (050,
    `D-005`). Antes da `050`, a apuração vigente envelhecia aqui e a convocação seguinte era
    recusada até alguém abrir a tela da ocupação e emitir outra — um passo à mão que não decidia
    nada.

    **A desistência expressa encerra mais que esta convocação** (208, FR-11200, FR-11203): toda
    convocação da inscrição no Perfil, em qualquer lista. `ciencia_do_aceite` é a de quem conduz
    quando uma delas, em outra lista, tem aceite que também deixa de valer (FR-11209).

    **`depois_do_aceite` é o gesto próprio de quem já tinha aceitado** (208, FR-11261): sucede o
    aceite desta convocação com o motivo derivado do fato. Sem ele, a convocação com desfecho
    continua recusando outro — a repetição de um formulário antigo não pode suceder nada.
    `ciencia_da_saida` é a de quem sabe que os dados já saíram do GPS (FR-11262).

    `outros_canais` é a declaração de quem registra o não atendimento onde o GPS nada exigiu (211,
    FR-11522). A quem respondeu ela não serve: a recusa vale com ou sem ela.

    `ciencia_do_prazo` é a de quem indefere enquanto a pessoa ainda pode enviar ou corrigir (152,
    FR-5805). Só o indeferimento a lê.

    `avisar` pede o e-mail que diz só que há resultado registrado (156, FR-6430): um por pessoa,
    gravado nesta transação e enviado depois, pelo despacho.
    """
    avisos_do_desfecho.recusar_se_desabilitado(avisar)
    payload = {
        "convocacao": str(convocacao_id),
        "especie": (especie or "").strip(),
    }
    with comando_de_comissao(
        actor=actor,
        processo_id=processo_id,
        operation=ATO,
        payload=payload,
        idempotency_key=idempotency_key,
    ) as ctx:
        if ctx.repetido:
            return ctx.desfecho_anterior
        convocacao = _convocacao_do_processo(ctx.processo, convocacao_id)
        if liberacao.alcance_do_desfecho(_especie(especie)) == ALCANCE_PERFIL:
            declarado = encerrar_no_perfil(
                ctx,
                convocacao,
                actor=actor,
                fundamento=fundamento,
                motivo=motivo,
                ciencia_do_aceite=ciencia_do_aceite,
                depois_do_aceite=depois_do_aceite,
                ciencia_da_saida=ciencia_da_saida,
                correlation_id=correlation_id,
                idempotency_key=idempotency_key,
                avisar=avisar,
                endereco_do_portal=endereco_do_portal,
            )
            ctx.concluir_sem_resultado(201, declarado)
            return declarado
        desfecho = registrar(
            ctx,
            convocacao,
            actor=actor,
            especie=especie,
            fundamento=fundamento,
            atestado_id=atestado_id,
            resultado_sucessor=resultado_sucessor,
            motivo=motivo,
            ciencia=ciencia,
            outros_canais=outros_canais,
            ciencia_do_prazo=ciencia_do_prazo,
        )
        auditar_desfecho(ctx, desfecho, actor, correlation_id, idempotency_key)
        seguinte = apuracao_seguinte(
            ctx, convocacao, actor=actor, quantos=1, correlation_id=correlation_id
        )
        declarado = {**declarado_do_desfecho(desfecho), **seguinte}
        if avisar:
            declarado["avisos"] = pedir_avisos(
                ctx,
                [desfecho],
                actor=actor,
                endereco_do_portal=endereco_do_portal,
                idempotency_key=idempotency_key,
                correlation_id=correlation_id,
            )
        ctx.concluir_sem_resultado(201, declarado)
        return declarado


def pedir_avisos(ctx, desfechos, *, actor, endereco_do_portal, idempotency_key, correlation_id):
    """O aviso de cada pessoa e o pedido na trilha, na transação do ato: no lote e no individual."""
    edital = desfechos[0].convocacao.edital
    contagens = avisos_do_desfecho.gravar(
        desfechos,
        edital=edital,
        endereco_do_portal=endereco_do_portal,
        actor=actor,
        agora=ctx.now,
        idempotency_key=idempotency_key,
        correlation_id=correlation_id,
    )
    auditar(
        actor=actor,
        permissao=ctx.base.permissao,
        operation=nomes_do_aviso.OPERACAO_CONFIRMAR,
        aggregate=edital,
        now=ctx.now,
        correlation_id=correlation_id,
        reason=(
            f"Aviso do resultado da convocação pedido para {contagens['solicitados']} pessoa(s); "
            f"{contagens['semEndereco']} sem endereço."
        ),
        idempotency_key=idempotency_key,
    )
    return contagens


def alcancadas_no_perfil(*, edital, perfil_id, inscricao_id):
    """As convocações da inscrição que uma desistência encerra: `[(convocacao, desfecho)]` (208).

    **Em aberto, ou com desfecho que inclui** (FR-11203), em qualquer lista e marco do Perfil. A que
    já se encerrou por outro desfecho tem a resposta dela e não ganha outra. A tela lê esta mesma
    função para dizer o que o registro alcança (FR-11209).
    """
    convocacoes = selectors.vigentes(
        Convocacao.objects.filter(edital=edital, perfil_id=perfil_id, inscricao_id=inscricao_id)
        .select_related("edital")
        .prefetch_related("desfechos", "comunicacoes", "sucessoras")
        .order_by("criado_em", "id")
    )
    lidas = [(c, selectors.desfecho_de(c)) for c in convocacoes]
    return [(c, d) for c, d in lidas if d is None or d.especie in nomes.DESFECHOS_QUE_INCLUEM]


def encerrar_no_perfil(
    ctx,
    convocacao,
    *,
    actor,
    fundamento,
    correlation_id,
    idempotency_key,
    motivo="",
    ciencia_do_aceite=False,
    depois_do_aceite=False,
    ciencia_da_saida=False,
    renuncia=None,
    avisar=False,
    endereco_do_portal="",
):
    """A desistência no curso inteiro: um desfecho por convocação, num ato só (208, D-007).

    **A nomeada passa pelas recusas de sempre**, inclusive a do desfecho já registrado — sucedê-lo
    pede o motivo de quem o faz, e não um derivado aqui; as outras entram porque a pessoa é a mesma
    e o curso é o mesmo. Cada uma ganha o próprio desfecho — a
    `FR-273` continua valendo linha a linha —, e onde havia aceite o novo o sucede, com o motivo
    derivado do fato.

    `renuncia` é a da própria pessoa, quando é ela que se registra (208, FR-11251): cada desfecho a
    cita, e o alcance é o do curso mesmo com a chave desligada — foi o que ela declarou (FR-11283).

    Devolve o declarado do ato: o da nomeada, os das outras, e as apurações.
    """
    alcancadas = alcancadas_no_perfil(
        edital=convocacao.edital,
        perfil_id=convocacao.perfil_id,
        inscricao_id=convocacao.inscricao_id,
    )
    outras = [(c, d) for c, d in alcancadas if c.id != convocacao.id]
    com_aceite = [c for c, d in outras if d is not None]
    if com_aceite and not ciencia_do_aceite:
        raise DomainError(
            nomes.CIENCIA_DO_ACEITE_OBRIGATORIA,
            "A desistência vale para todas as listas do curso, e esta pessoa tem aceite ou "
            "regularização em outra lista. Confirme que sabe que ele também deixa de valer.",
            409,
            campo="ciencia_do_aceite",
        )
    _exigir_a_ciencia_da_saida(convocacao, ciencia_da_saida)
    texto_do_motivo = (motivo or "").strip()
    if depois_do_aceite and not texto_do_motivo:
        texto_do_motivo = _motivo_da_desistencia(convocacao, renuncia)
    desfechos = []
    for alvo in [convocacao, *(c for c, _ in outras)]:
        desfechos.append(
            registrar(
                ctx,
                alvo,
                actor=actor,
                especie=nomes.DESISTENCIA_EXPRESSA,
                fundamento=fundamento,
                motivo=(
                    texto_do_motivo
                    if alvo is convocacao
                    else _motivo_da_desistencia(alvo, renuncia)
                ),
                renuncia=renuncia,
            )
        )
    for desfecho in desfechos:
        auditar_desfecho(
            ctx,
            desfecho,
            actor,
            correlation_id,
            idempotency_key if desfecho is desfechos[0] else "",
        )
    seguinte = apuracao_seguinte(
        ctx,
        convocacao,
        actor=actor,
        quantos=len(desfechos),
        correlation_id=correlation_id,
        no_perfil=True,
    )
    declarado = {**declarado_do_desfecho(desfechos[0]), **seguinte}
    if len(desfechos) > 1:
        declarado["encerradasJunto"] = [declarado_do_desfecho(d) for d in desfechos[1:]]
    if avisar:
        declarado["avisos"] = pedir_avisos(
            ctx,
            desfechos[:1],
            actor=actor,
            endereco_do_portal=endereco_do_portal,
            idempotency_key=idempotency_key,
            correlation_id=correlation_id,
        )
    return declarado


def _exigir_a_ciencia_da_saida(convocacao, ciencia_da_saida):
    """Quem registra sabe que o que saiu do GPS não volta (208, FR-11262).

    **Qualquer saída, e não só a posterior ao aceite**: o setor tem os dados do mesmo jeito, e o GPS
    não tem como avisá-lo.
    """
    if ciencia_da_saida:
        return
    from processo_seletivo.formalizacao.application.saida_da_pessoa import ultima_saida

    saida = ultima_saida(edital=convocacao.edital, inscricao_id=convocacao.inscricao_id)
    if saida is None:
        return
    raise DomainError(
        nomes.CIENCIA_DA_PASSAGEM_OBRIGATORIA,
        f"Os dados desta pessoa já saíram do GPS em {timezone.localtime(saida):%d/%m/%Y}, e o que "
        "saiu não volta. Confirme que sabe que o setor precisa ser avisado.",
        409,
        campo="ciencia_da_saida",
    )


def _motivo_da_desistencia(convocacao, renuncia=None):
    """O motivo da sucessão, derivado do desfecho que incluía; vazio quando não há um (FR-11261).

    Só o que inclui se sucede sem motivo escrito por alguém: a razão é o próprio fato novo. Suceder
    um não atendimento continua pedindo o motivo de quem o faz.
    """
    anterior = _vigente_da_convocacao(convocacao)
    if anterior is None or anterior.especie not in nomes.DESFECHOS_QUE_INCLUEM:
        return ""
    return (
        f"{'Renúncia à vaga posterior' if renuncia else 'Desistência posterior'} ao registro de "
        f"{anterior.get_especie_display().lower()} "
        f"de {timezone.localtime(anterior.registrado_em):%d/%m/%Y}."
    )


def registrar(
    ctx,
    convocacao,
    *,
    actor,
    especie,
    fundamento,
    atestado_id=None,
    resultado_sucessor=None,
    motivo="",
    ciencia=None,
    renuncia=None,
    outros_canais=False,
    ciencia_do_prazo=False,
    resposta=None,
):
    """O registro de **um** desfecho, com as recusas, o efeito e a linha — e nada além disso.

    **Um caminho só para o desfecho individual e para o gesto dos vencidos** (050, `D-013`). O gesto
    chama esta função N vezes dentro da sua transação; um segundo caminho de registro poderia
    divergir deste na primeira regra nova, e a `FR-880` exige que o desfecho do gesto seja
    indistinguível do individual.

    `resposta` é a que o gesto já leu sob as mesmas travas (211): sem ela, lida aqui, por pessoa.
    """
    especie = _especie(especie)
    texto = (fundamento or "").strip()
    if not texto:
        raise DomainError(
            nomes.FUNDAMENTO_OBRIGATORIO,
            "Declare o fundamento do desfecho.",
            422,
            campo="fundamento",
        )
    if renuncia is None:
        # **Com renúncia à espera, só ela se registra** (208, FR-11234). Aqui, e não em cada tela:
        # o desfecho individual e o gesto dos vencidos passam os dois por esta função, e um não
        # atendimento gravado por cima diria que a pessoa sumiu quando ela respondeu.
        from processo_seletivo.convocacao.application.renuncia import recusar_a_espera

        recusar_a_espera([convocacao.inscricao_id], fazer="registrar outro desfecho")
    _recusar_convocacao_sucedida(convocacao)
    anterior = _vigente_da_convocacao(convocacao)
    texto_do_motivo = (motivo or "").strip()
    if anterior is not None and not texto_do_motivo:
        raise DomainError(
            nomes.DESFECHO_JA_REGISTRADO,
            "Esta convocação já tem desfecho registrado. Um fato posterior — o cancelamento "
            "por inércia de quem havia aceitado, por exemplo — o sucede, e a sucessão exige "
            "motivo; o desfecho anterior continua legível.",
            409,
        )
    _recusar_depois_da_desistencia(convocacao, anterior, especie=especie)
    _recusar_desfecho_incompativel(convocacao, especie=especie)
    _recusar_nao_atendimento_prematuro(convocacao, especie=especie, agora=ctx.now)
    resposta = _ler_a_resposta(convocacao, especie=especie, lida=resposta)
    _recusar_nao_atendimento_de_quem_respondeu(
        especie=especie, resposta=resposta, outros_canais=outros_canais
    )
    _recusar_inercia_sem_ocupacao(convocacao, especie=especie, agora=ctx.now)
    em_curso = _recusar_indeferimento_sem_ciencia(
        convocacao,
        especie=especie,
        resposta=resposta,
        ciencia_do_prazo=ciencia_do_prazo,
        agora=ctx.now,
    )
    _recusar_segundo_aceite(convocacao, especie=especie, agora=ctx.now)
    _recusar_volta_a_vaga_destinada(convocacao, especie=especie, agora=ctx.now)
    cientes = _recusar_inclusao_sem_documentos(
        convocacao, especie=especie, ciencia=ciencia, resposta=resposta, agora=ctx.now
    )
    atestado = _atestado(especie, atestado_id, convocacao)
    # **O identificador do desfecho nasce antes dele**, e a ordem é a mesma que a `016` usa para
    # o movimento de vaga: o Resultado sucessor precisa citar o desfecho que o produziu, e o
    # desfecho precisa citar o Resultado. Gerar o id primeiro quebra o ovo sem afrouxar
    # constraint nenhuma — as duas linhas nascem completas, na mesma transação.
    identidade = uuid4()
    if especie == nomes.REGULARIZACAO and resultado_sucessor is None:
        resultado_sucessor = _suceder_o_resultado(
            convocacao, desfecho_id=identidade, actor=actor, agora=ctx.now, fundamento=texto
        )

    efeito = porta_de_efeitos.registrar_efeito(
        edital=convocacao.edital,
        perfil_id=convocacao.perfil_id,
        marco_id=convocacao.marco_id,
        lista_id=convocacao.lista_id,
        inscricao_id=convocacao.inscricao_id,
        especie=nomes.EFEITO_POR_DESFECHO[especie],
        alcance=ALCANCE_PERFIL if renuncia else liberacao.alcance_do_desfecho(especie),
        fundamento=texto,
        # **O ato de origem é o desfecho, e não a convocação** — é ele que produz o efeito, e
        # é o que o rótulo ao lado diz. Apontar para a convocação faria a trilha da `016` citar
        # a chamada como causa de uma exclusão que ela não causou: quem convoca não exclui
        # ninguém, e a mesma chamada pode ter um desfecho sucedido por outro.
        ato_de_origem_id=identidade,
        rotulo_da_origem=ROTULO_DA_ORIGEM,
        registrado_por=str(getattr(actor, "subject", actor)),
        registrado_em=ctx.now,
    )
    # **A cadeia continua da ponta, valha ela ou não** (212, FR-11623): sobre o não atendimento que
    # deixou de valer, a constraint admite um sucessor, e não uma segunda raiz.
    ponta = selectors.ultimo_registrado(convocacao)
    desfecho = DesfechoDaConvocacao(
        id=identidade,
        convocacao=convocacao,
        especie=especie,
        fundamento=texto,
        atestado=atestado,
        resultado_sucessor=resultado_sucessor,
        efeito=efeito,
        desfecho_anterior=ponta,
        motivo_da_sucessao=(
            ""
            if ponta is None
            else texto_do_motivo or "O não atendimento registrado antes foi tornado sem efeito."
        ),
        renuncia=renuncia,
        registrado_por=str(getattr(actor, "subject", actor)),
        registrado_em=ctx.now,
    )
    desfecho.save()
    # As conferências de que houve ciência, para a trilha do ato (131, FR-4469). Não é coluna: o
    # conjunto se reconstitui das conferências, que são append-only, e a trilha diz quais se viram.
    desfecho.inaplicabilidades_cientes = cientes
    # O que se leu da resposta da pessoa, e a declaração, também só para a trilha (211, FR-11523).
    desfecho.resposta_lida = resposta
    desfecho.declarou_outros_canais = desfechos_cabiveis.exige_os_outros_canais(
        especie=especie, resposta=resposta
    )
    desfecho.prazo_em_curso = em_curso
    return desfecho


#: Os desfechos que leem o que a pessoa fez: dois decidem com isso, e o indeferimento o registra.
_LEEM_A_RESPOSTA = (nomes.NAO_ATENDIMENTO, nomes.INDEFERIMENTO, *nomes.DESFECHOS_QUE_INCLUEM)


def _ler_a_resposta(convocacao, *, especie, lida=None):
    """A situação da resposta, com a inscrição travada (211, FR-11514, FR-11535).

    **A trava é a da Inscrição**, que o envio de documento e o do requerimento tomam: um arquivo a
    meio caminho termina antes, e é visto; o que vier depois encontra o desfecho e é recusado.
    """
    if especie not in _LEEM_A_RESPOSTA:
        return None
    if lida is not None:
        return lida
    from processo_seletivo.convocacao.application.resposta import resposta_da
    from processo_seletivo.inscricoes.models import Inscricao

    Inscricao.objects.select_for_update().filter(pk=convocacao.inscricao_id).first()
    return resposta_da(convocacao)


def _recusar_nao_atendimento_de_quem_respondeu(*, especie, resposta, outros_canais):
    """Não atendimento é não ter respondido (211, FR-11520 a FR-11522)."""
    _recusar(
        desfechos_cabiveis.nao_atendimento_com_resposta(especie=especie, resposta=resposta), 409
    )
    if outros_canais or not desfechos_cabiveis.exige_os_outros_canais(
        especie=especie, resposta=resposta
    ):
        return
    raise DomainError(
        nomes.DECLARACAO_DOS_OUTROS_CANAIS,
        "O GPS nada registra que esta pessoa devesse enviar por aqui. Confirme que verificou os "
        "outros canais.",
        409,
        campo="outros_canais",
    )


def prazo_em_curso(convocacao, *, especie, resposta, agora):
    """O que ainda corre para a pessoa quando se indefere, ou `None` (152, FR-5803, FR-5804).

    A conferência e o comando perguntam aqui: a tela pede a marca onde o comando a exigiria. O
    Requerimento de Matrícula pedido na chamada conta como um obrigatório, como na `211` (FR-11524).
    """
    if especie != nomes.INDEFERIMENTO:
        return None
    pendentes = [lido.nome for lido in resposta.documentos.pendencias_para_incluir]
    if resposta.requerimento.falta_na_chamada:
        pendentes.append("Requerimento de Matrícula")
    enviado_em = selectors.envio_de(convocacao)
    if not desfechos_cabiveis.exige_ciencia_do_prazo(
        especie=especie,
        pendentes=pendentes,
        enviado_em=enviado_em,
        vencimento=convocacao.vencimento,
        agora=agora,
    ):
        return None
    return {
        "vencimento": convocacao.vencimento,
        "enviado_em": enviado_em,
        "pendentes": pendentes,
    }


def _recusar_indeferimento_sem_ciencia(convocacao, *, especie, resposta, ciencia_do_prazo, agora):
    """Indeferir quem ainda está no prazo é decisão, e não descuido (152, FR-5805, D-003).

    Devolve o que corria, para a trilha.
    """
    em_curso = prazo_em_curso(convocacao, especie=especie, resposta=resposta, agora=agora)
    if em_curso is None or ciencia_do_prazo:
        return em_curso
    raise DomainError(
        nomes.CIENCIA_DO_PRAZO_EM_CURSO,
        "Esta pessoa ainda pode atender à convocação: falta "
        f"{', '.join(em_curso['pendentes'])}, e o prazo dela não terminou. Confirme que sabe disso "
        "para indeferir agora. Nada foi gravado.",
        422,
        campo="ciencia_do_prazo",
    )


def _recusar_segundo_aceite(convocacao, *, especie, agora):
    """Uma vaga por pessoa no curso (223, FR-12510), sob a trava do Processo.

    Os dois aceites confirmados no mesmo instante passam aqui um depois do outro, e o segundo já lê
    o primeiro. Vale também para o aceite que sucede outro desfecho (FR-12511).
    """
    if especie not in nomes.DESFECHOS_QUE_INCLUEM:
        return
    _recusar(
        desfechos_cabiveis.segundo_aceite(
            especie=especie, noutra=noutra_lista.do_aceite(convocacao, at=agora)
        ),
        409,
    )


def _recusar_volta_a_vaga_destinada(convocacao, *, especie, agora):
    """Quem saiu da lista não volta à vaga que já foi destinada à ampla (155).

    O indeferimento corrigido por um aceite depois da destinação gravava em silêncio, e ficavam mais
    pessoas do que vagas: a da lista já era de outra. **Só a vaga destinada por ato próprio**, só
    quem um desfecho tirou da lista, e só quando não sobra vaga nela: o resto continua como estava.
    """
    if especie not in nomes.DESFECHOS_QUE_INCLUEM or convocacao.lista_id is None:
        return
    from processo_seletivo.ocupacao.application import destinacao, efeitos
    from processo_seletivo.ocupacao.application.selectors import apuracao_vigente
    from processo_seletivo.ocupacao.domain import destinacao as conta

    recorte = {
        "edital": convocacao.edital,
        "perfil_id": convocacao.perfil_id,
        "marco_id": convocacao.marco_id,
        "lista_id": convocacao.lista_id,
    }
    destinadas = destinacao.destinacoes_de_pe(**recorte)
    if not destinadas:
        return
    sairam = conta.excluidos_por_efeito(
        efeitos.efeitos_lidos_por(efeitos.efeitos_do_recorte(**recorte))
    )
    if conta.chave(convocacao.inscricao_id) not in sairam:
        return
    vigente = apuracao_vigente(**recorte)
    if vigente is not None and vigente.faltando:
        return
    impedidas = [
        destinacao.previa_do_desfazimento_da_destinacao(
            edital=convocacao.edital,
            movimento_id=movimento.id,
            chamadas_dependentes=chamadas_dependentes,
            at=agora,
        )["recusa"]
        for movimento in destinadas
    ]
    if None in impedidas:
        raise DomainError(
            nomes.VAGA_JA_DESTINADA,
            "A vaga desta lista já foi destinada à ampla concorrência, e aqui não sobra vaga para "
            "esta pessoa. Desfaça antes a destinação, com motivo, na ocupação; depois registre "
            "este desfecho.",
            409,
        )
    raise DomainError(
        nomes.VAGA_JA_DESTINADA,
        "A vaga desta lista já foi destinada à ampla concorrência, e a destinação não se desfaz "
        f"agora. {impedidas[-1][1]} Dar a vaga a esta pessoa é decisão administrativa, que o GPS "
        "não toma.",
        409,
    )


def _recusar_inclusao_sem_documentos(convocacao, *, especie, resposta, agora, ciencia=None):
    """Aceite e regularização só com os obrigatórios conferidos (115, FR-3592), e com o
    Requerimento de Matrícula que o Edital exige enviado (211, FR-11530).

    **Vale para o desfecho raiz e para o sucessor**: a guarda é sobre incluir alguém na ocupação, e
    um aceite que sucede outro desfecho inclui do mesmo jeito. Os outros cinco desfechos não leem o
    estado documental (FR-3593) — e nenhum desfecho nasce dele.

    A leitura é feita sob a trava do Processo, que o desfecho já detém, e com a linha da inscrição
    travada, para que um envio do candidato não atravesse a decisão.
    """
    if especie not in nomes.DESFECHOS_QUE_INCLUEM:
        return []
    from processo_seletivo.convocacao.application.documentos import faltas_na_lista

    # **Antes das pendências, e não junto delas** (FR-4401, D-020). A leitura só vê os itens
    # gravados: sem a lista, ela diz "sem exigência" e o aceite passa — foi assim que o gesto de
    # titulares registrou aceite sem documento nenhum. A falta é do registro, e não da pessoa
    # convocada, e a recusa diz isso, em vez de mandar conferir o que ninguém pode apresentar.
    faltas = faltas_na_lista(convocacao)
    if faltas:
        raise DomainError(
            nomes.LISTA_DA_CONVOCACAO_INCOMPLETA,
            "Esta convocação foi registrada sem a lista de documentos que o Edital pede a esta "
            f"pessoa — falta: {', '.join(faltas)}. Sem a lista não há como saber se os documentos "
            "foram apresentados e conferidos, e este desfecho não pode ser registrado. Nada foi "
            "gravado. A falha é do registro da convocação, e não da pessoa convocada: comunique o "
            "suporte do sistema.",
            409,
        )
    leitura = resposta.documentos
    # A frase é a do predicado que a tela também lê (152, FR-5838): a nota do seletor e esta recusa
    # dizem a mesma coisa porque são a mesma função.
    _recusar(
        desfechos_cabiveis.inclusao_por_conferir(
            especie=especie, pendentes=leitura.pendencias_para_incluir
        ),
        409,
    )
    if resposta.requerimento.falta:
        # O envio só é lido quando a recusa o usa: é uma consulta que o aceite comum não paga.
        _recusar(
            desfechos_cabiveis.inclusao_sem_requerimento(
                especie=especie,
                requerimento=resposta.requerimento,
                prazo_decorrido=prazo.decorrido(
                    vencimento=convocacao.vencimento,
                    enviado_em=selectors.envio_de(convocacao),
                    agora=agora,
                ),
            ),
            409,
        )
    return _conferir_a_ciencia(leitura, ciencia)


def _conferir_a_ciencia(leitura, ciencia):
    """Quem desfecha viu cada obrigatório considerado não aplicável (131, FR-4468, D-014).

    Lida sob a trava do desfecho, depois da lista e das pendências. Sem inaplicabilidade, nada se
    pede — o aceite fica como era. Devolve as conferências de que houve ciência, para a trilha.
    """
    inaplicaveis = leitura.inaplicabilidades
    if not inaplicaveis:
        return []
    ciencia = ciencia or {}
    if not ciencia.get("marcada"):
        raise DomainError(
            nomes.CIENCIA_DAS_INAPLICABILIDADES,
            "Para registrar este desfecho, confirme que viu os documentos obrigatórios "
            "considerados não aplicáveis.",
            409,
        )
    if (ciencia.get("assinatura") or "") != leitura.assinatura_das_inaplicabilidades:
        raise DomainError(
            nomes.INAPLICABILIDADES_MUDARAM,
            "A conferência dos documentos mudou desde que você abriu este formulário. Nada foi "
            "gravado: confira a lista abaixo antes de confirmar.",
            409,
        )
    return [str(lido.conferencia.id) for lido in inaplicaveis]


def _recusar_depois_da_desistencia(convocacao, anterior, *, especie):
    """Quem desistiu do curso não volta a ele por um desfecho (208, D-023).

    **Duas portas para o mesmo erro.** Suceder a própria desistência incluiria a pessoa nesta lista
    e a deixaria excluída nas outras; e um aceite que sucedesse o desfecho antigo de outra lista
    faria o mesmo pelo avesso. Rever uma desistência registrada é decisão administrativa, e não
    tem gesto aqui.
    """
    if anterior is not None and anterior.efeito.alcance == ALCANCE_PERFIL:
        raise DomainError(
            nomes.DESISTENCIA_NAO_SE_SUCEDE,
            "Esta convocação se encerrou por desistência da vaga, que vale para todas as listas do "
            "curso. Outro desfecho não a substitui: a revisão depende de decisão administrativa.",
            409,
        )
    if especie in nomes.DESFECHOS_QUE_INCLUEM and porta_de_efeitos.exclusao_do_perfil(
        edital=convocacao.edital,
        perfil_id=convocacao.perfil_id,
        inscricao_id=convocacao.inscricao_id,
    ):
        raise DomainError(
            nomes.DESISTENCIA_NO_PERFIL,
            "Esta pessoa desistiu da vaga neste curso, e a desistência vale para todas as listas "
            "dele: não há aceite nem regularização a registrar.",
            409,
        )


def apuracao_seguinte(
    ctx, convocacao, *, actor, correlation_id, quantos=1, no_perfil=False, motivo=""
):
    """A apuração seguinte do recorte e, quando ele é a ampla, as das reservadas que ela alcança.

    **As reservadas vêm junto** (achado da revisão da `184`, FR-252 da `016`): o desfecho na ampla
    muda quem ocupa pela ampla, e a reservada computa a concorrência concomitante a partir disso. A
    reservada cuja única causa é esse efeito sai no mesmo ato; a que tem outra causa fica obsoleta,
    com a causa dita na ocupação, como a do próprio recorte.

    **A desistência alcança todas as listas, nos dois sentidos** (208, D-006): `no_perfil` percorre
    também a ampla quando o ato foi numa reservada.

    `motivo` é o de quem não registrou desfecho: a revisão do não atendimento (212, FR-11614).
    """
    declarado = _apuracao_do_recorte(
        ctx,
        convocacao,
        actor=actor,
        motivo=motivo
        or f"Efeito de {quantos} desfecho(s) de convocação registrado(s) no mesmo ato.",
        correlation_id=correlation_id,
    )
    if convocacao.lista_id is None or no_perfil:
        outras = _apuracoes_das_outras_listas(
            ctx,
            convocacao,
            actor=actor,
            motivo=motivo
            or (
                f"Efeito de {quantos} desfecho(s) de convocação que vale(m) para todas as listas "
                "do Perfil."
                if no_perfil
                else f"Efeito de {quantos} desfecho(s) na ampla concorrência, que muda quem "
                "este recorte computa pela concorrência concomitante."
            ),
            correlation_id=correlation_id,
        )
        if outras:
            declarado = {**declarado, "apuracoesDasReservadas": outras}
    return declarado


def _apuracoes_das_outras_listas(ctx, convocacao, *, actor, motivo, correlation_id):
    from django.db import transaction

    from processo_seletivo.editais.domain.recortes import recortes_do_perfil
    from processo_seletivo.ocupacao.application import selectors as ocupacao_selectors
    from processo_seletivo.ocupacao.application.emissao import emitir_sucessora_por_efeito
    from processo_seletivo.ocupacao.domain import nomes as nomes_da_ocupacao
    from processo_seletivo.publicacoes.application.selectors import effective_version

    conteudo = effective_version(edital_id=convocacao.edital_id, at=ctx.now).content
    emitidas = []
    for lista_id, _rotulo in recortes_do_perfil(conteudo, perfil_id=convocacao.perfil_id):
        if calculo_da_ocupacao.mesma_lista(lista_id, convocacao.lista_id):
            continue
        vigente = ocupacao_selectors.apuracao_vigente(
            edital=convocacao.edital,
            perfil_id=convocacao.perfil_id,
            marco_id=convocacao.marco_id,
            lista_id=lista_id,
        )
        causas = {
            c["causa"] for c in ocupacao_selectors.causas_de_obsolescencia(vigente, at=ctx.now)
        }
        if vigente is None or causas != {nomes_da_ocupacao.CAUSA_EFEITO_POSTERIOR}:
            continue
        try:
            with transaction.atomic():
                seguinte = emitir_sucessora_por_efeito(
                    actor=actor,
                    permissao=ctx.base.permissao,
                    edital=convocacao.edital,
                    perfil_id=convocacao.perfil_id,
                    marco_id=convocacao.marco_id,
                    lista_id=lista_id,
                    motivo=motivo,
                    now=ctx.now,
                    correlation_id=correlation_id,
                )
        except DomainError:
            continue
        if seguinte is not None:
            emitidas.append(seguinte)
    return emitidas


def _apuracao_do_recorte(ctx, convocacao, *, actor, motivo, correlation_id):
    """Emite a apuração seguinte do recorte, quando a única causa de obsolescência é o desfecho.

    **Três condições, e cada uma protege uma coisa** (050, `D-005`):

    - **só `efeito_posterior`**: uma apuração obsoleta por ordem sucedida, corte novo, quadro
      retificado ou movimento de vaga é um fato que alguém precisa ver na ocupação, e não algo que o
      desfecho deva varrer para baixo do tapete (`FR-884`);
    - **sem mover vaga**: se a conta cederia vaga pela reversão, nada é gravado, e a emissão com o
      movimento continua sendo ato de quem está na tela da ocupação (`FR-885`, `FR-270`);
    - **num *savepoint***: a recusa da emissão não desfaz o desfecho. O desfecho é decisão sobre uma
      pessoa, e uma conta que não fecha não pode impedi-lo — ela fica obsoleta, como antes.

    Devolve o que entra no declarado do ato: `apuracaoSeguinte` ou `apuracaoPendente`.
    """
    from django.db import transaction

    from processo_seletivo.ocupacao.application import selectors as ocupacao_selectors
    from processo_seletivo.ocupacao.application.emissao import emitir_sucessora_por_efeito
    from processo_seletivo.ocupacao.domain import nomes as nomes_da_ocupacao

    apuracao = ocupacao_selectors.apuracao_vigente(
        edital=convocacao.edital,
        perfil_id=convocacao.perfil_id,
        marco_id=convocacao.marco_id,
        lista_id=convocacao.lista_id,
    )
    causas = {c["causa"] for c in ocupacao_selectors.causas_de_obsolescencia(apuracao, at=ctx.now)}
    if not causas:
        return {"apuracaoSeguinte": None, "apuracaoPendente": None}
    if causas - {nomes_da_ocupacao.CAUSA_EFEITO_POSTERIOR}:
        return _pendente(
            nomes.OUTRA_CAUSA_DE_OBSOLESCENCIA,
            "A apuração deste recorte já estava obsoleta por outra causa: emita a seguinte na "
            "ocupação, onde a causa é dita.",
        )
    try:
        with transaction.atomic():
            declarado = emitir_sucessora_por_efeito(
                actor=actor,
                permissao=ctx.base.permissao,
                edital=convocacao.edital,
                perfil_id=convocacao.perfil_id,
                marco_id=convocacao.marco_id,
                lista_id=convocacao.lista_id,
                motivo=motivo,
                now=ctx.now,
                correlation_id=correlation_id,
            )
    except DomainError as recusa:
        return _pendente(recusa.code, recusa.detail)
    if declarado is None:
        return _pendente(
            nomes.MOVERIA_VAGA,
            "A apuração seguinte moveria vaga deste recorte para a ampla concorrência, pela "
            "reversão que o Edital declarou: emita-a na ocupação, onde o movimento é ato próprio.",
        )
    return {"apuracaoSeguinte": declarado, "apuracaoPendente": None}


def _pendente(codigo, detalhe):
    return {"apuracaoSeguinte": None, "apuracaoPendente": {"codigo": codigo, "detalhe": detalhe}}


def _suceder_o_resultado(convocacao, *, desfecho_id, actor, agora, fundamento):
    """O Resultado sucessor que a regularização produz (019, `D-008`, `R-005`).

    **Pelo mecanismo da `018`, e não por um caminho próprio de habilitação.** A alternativa — um
    ato só da `019` que marcasse a pessoa como apta — criaria um segundo caminho de habilitação,
    invisível para a contagem da `016`: a `Q-3` a recusou por escrito.

    **A fonte jurídica é o desfecho, e não uma `DecisaoRecurso`.** Ninguém interpôs recurso aqui;
    reusar aquela FK com um recurso sintético registraria um recurso que não existiu.

    **O indeferido continua existindo, sucedido.** Nada é apagado: a linha anterior permanece
    legível, com o motivo do indeferimento, e é ela que explica por que houve convocação para
    regularizar.
    """
    from processo_seletivo.classificacao.models import Corte
    from processo_seletivo.resultados.models import ResultadoEtapa

    etapa = (
        Corte.objects.filter(id=convocacao.corte_id)
        .values_list("etapa_governada_id", flat=True)
        .first()
        if convocacao.corte_id
        else None
    )
    if etapa is None:
        # Marco que não corta não tem Etapa governada, e sem ela não há Resultado a suceder. A
        # regularização ali não teria o que regularizar — e inventar a Etapa seria decidir qual
        # requisito a pessoa deixou de cumprir.
        raise DomainError(
            nomes.REGULARIZACAO_EXIGE_SUCESSOR,
            "Este recorte não tem Etapa governada pelo corte: não há Resultado a suceder, e a "
            "regularização não tem o que regularizar.",
            409,
        )
    superado = (
        ResultadoEtapa.vigentes.filter(
            inscricao_id=convocacao.inscricao_id, edital=convocacao.edital, etapa_id=etapa
        )
        .order_by("-consolidado_em")
        .first()
    )
    if superado is None or superado.consequencia != ResultadoEtapa.Consequencia.ELIMINADA:
        raise DomainError(
            nomes.REGULARIZACAO_EXIGE_SUCESSOR,
            "Esta Inscrição não tem Resultado indeferido vigente nesta Etapa: não há o que "
            "regularizar.",
            409,
        )
    # **Posterior ao superado, e por forma**: a trigger exige a cronologia monotônica, sem a qual
    # "o mais recente" e "o vigente" poderiam divergir na auditoria.
    consolidado_em = max(agora, superado.consolidado_em + timedelta(seconds=1))
    return ResultadoEtapa.objects.create(
        inscricao_id=convocacao.inscricao_id,
        edital=convocacao.edital,
        etapa_id=etapa,
        origem=ResultadoEtapa.Origem.REGULARIZACAO,
        avaliacao=None,
        versao=convocacao.versao,
        # Sem forma, sem pontuação e sem sentido: a regularização não mede nada — ela constata que
        # o que faltava foi entregue. É o mesmo ramo que a Ocorrência usa.
        forma="",
        pontuacao=None,
        sentido="",
        consequencia=ResultadoEtapa.Consequencia.HABILITADA,
        motivo=fundamento,
        consolidado_em=consolidado_em,
        consolidado_por=str(getattr(actor, "subject", actor)),
        resultado_anterior=superado,
        motivo_da_superacao=fundamento,
        decisao=None,
        desfecho_de_convocacao_id=desfecho_id,
        # A regularização corrige a documentação que faltava, e não o grupo considerado (204).
        grupo_comprovado_id=superado.grupo_comprovado_id,
        motivo_do_grupo=superado.motivo_do_grupo,
    )


def _especie(valor):
    especie = (valor or "").strip()
    if especie not in nomes.ESPECIES_DE_DESFECHO:
        raise DomainError(
            nomes.ESPECIE_DE_DESFECHO_INVALIDA,
            "O desfecho é um dos sete que os Editais nomeiam, e nada mais.",
            422,
            campo="especie",
        )
    return especie


def _vigente_da_convocacao(convocacao):
    """O desfecho que ninguém sucedeu, ou `None` — a mesma leitura que a tela faz."""
    return selectors.desfecho_de(convocacao)


def _recusar_desfecho_incompativel(convocacao, *, especie):
    """Nem toda espécie cabe em toda chamada (`nomes.DESFECHOS_POR_ESPECIE`).

    **O enum diz que a espécie existe; esta recusa diz que ela não cabe aqui.** Sem ela, uma
    convocação **para regularizar** podia terminar em `ACEITE` — incluindo a pessoa na contagem de
    ocupantes sem que Resultado nenhum a habilitasse —, e uma chamada para vaga podia terminar em
    `REGULARIZACAO`, produzindo sucessor de um Resultado que não estava indeferido.

    O registro é append-only: a transição impossível entraria uma vez e ficaria.
    """
    _recusar(
        desfechos_cabiveis.desfecho_incompativel(
            especie_da_chamada=convocacao.especie,
            especie=especie,
            rotulo_da_chamada=convocacao.get_especie_display(),
        ),
        422,
        campo="especie",
    )


def _recusar_nao_atendimento_prematuro(convocacao, *, especie, agora):
    """Não atender pressupõe ter tido como atender (`FR-269a`, `FR-269b`).

    **Duas condições, e as duas são do prazo.** A comunicação precisa ter sido enviada — sem envio
    o relógio não corre, e dar por não atendida uma chamada que nunca partiu puniria a pessoa por
    uma falha do sistema. E o vencimento informado precisa ter passado: antes dele, a pessoa ainda
    está dentro do prazo dela.

    **Sem vencimento informado, basta o envio.** O Edital que não publica prazo deixa o juízo a
    quem conduz o certame, e não é o sistema que vai inventar um.

    Isto não contraria a `FR-274`: o decurso continua **não produzindo** desfecho nenhum sozinho.
    O que ele faz é abrir a porta para o ato de quem conduz.
    """
    if especie != nomes.NAO_ATENDIMENTO:
        return
    enviado_em = selectors.envio_de(convocacao)
    # A frase do canal (125, FR-4001): na publicação, nada foi enviado. **Lido só quando a recusa
    # o usa**, como antes do predicado: com o prazo correndo, o canal não entra na frase, e lê-lo
    # seria uma consulta a mais em todo não atendimento.
    canal = None if prazo.prazo_corre(enviado_em=enviado_em) else selectors.canal_de(convocacao)
    _recusar(
        desfechos_cabiveis.nao_atendimento_prematuro(
            especie=especie,
            enviado_em=enviado_em,
            vencimento=convocacao.vencimento,
            agora=agora,
            canal=canal,
        ),
        409,
    )


def _recusar_inercia_sem_ocupacao(convocacao, *, especie, agora):
    """O cancelamento por inércia alcança **quem já ocupava** e desapareceu (§6 da spec).

    Registrá-lo sobre quem nunca ocupou vaga nenhuma cancelaria uma matrícula que não existe — e o
    desfecho certo ali é outro: não atendimento à convocação, que é a resposta que falta.
    """
    if especie != nomes.INERCIA:
        return
    contexto = selectors.contexto_do_recorte(
        edital=convocacao.edital,
        perfil_id=convocacao.perfil_id,
        marco_id=convocacao.marco_id,
        lista_id=convocacao.lista_id,
        at=agora,
    )
    _recusar(
        desfechos_cabiveis.inercia_sem_ocupacao(
            especie=especie,
            ocupando=chave_da_inscricao(convocacao.inscricao_id) in contexto["ocupando"],
        ),
        409,
    )


def _recusar_convocacao_sucedida(convocacao):
    """Desfechar um ato já corrigido registraria a resposta contra a chamada errada.

    **Não está no contrato, e é uma consequência da sucessão.** Corrigida a convocação, é a
    sucessora que vale; gravar o desfecho na anterior o deixaria invisível para a leitura do
    recorte, que só olha as vigentes — e a pessoa apareceria como não tendo respondido.
    """
    if convocacao.sucessoras.exists():
        raise DomainError(
            nomes.CONVOCACAO_SUCEDIDA,
            "Esta convocação foi corrigida por uma sucessora: registre o desfecho na convocação "
            "vigente desta Inscrição.",
            409,
        )


def _atestado(especie, atestado_id, convocacao):
    """O atestado de fato externo, obrigatório na inércia (`FR-277`, `atestado_obrigatorio`).

    **Fato externo sem atestante não entra.** O cancelamento por inércia decide a vaga de alguém, e
    *"o prazo venceu"* não é uma pessoa responsável — a `D-004` exige que alguém competente tenha
    concluído, e a constraint do banco diz o mesmo por forma.
    """
    if especie != nomes.INERCIA:
        return None
    _recusar(
        desfechos_cabiveis.inercia_sem_atestado(
            especie=especie, tem_atestado=atestado_id is not None
        ),
        422,
        campo="atestado",
    )
    atestado = AtestadoDeFatoExterno.objects.filter(id=identificador(atestado_id)).first()
    if atestado is None or atestado.inscricao_id != convocacao.inscricao_id:
        # O atestado é de **outra** pessoa: aceitá-lo cancelaria a matrícula de quem nunca foi
        # atestado, com a trilha apontando para o fato de um terceiro.
        raise DomainError(
            nomes.ATESTADO_OBRIGATORIO,
            "O atestado informado não é desta Inscrição.",
            422,
            campo="atestado",
        )
    return atestado


def auditar_desfecho(ctx, desfecho, actor, correlation_id, idempotency_key=""):
    convocacao = desfecho.convocacao
    auditar(
        actor=actor,
        permissao=ctx.base.permissao,
        operation=DESFECHAR,
        aggregate=desfecho,
        now=ctx.now,
        correlation_id=correlation_id,
        reason=(
            f"Desfecho {desfecho.especie} da convocação {convocacao.id}, inscrição "
            f"{convocacao.inscricao_id} no marco {convocacao.marco_id}, lista "
            f"{convocacao.lista_id or 'ampla concorrência'}. Efeito na ocupação: "
            f"{desfecho.efeito.especie}. Fundamento: {desfecho.fundamento}"
            + (f". Renúncia {desfecho.renuncia.protocolo}" if desfecho.renuncia_id else "")
            + _ciencia_na_trilha(desfecho)
            + _resposta_na_trilha(desfecho)
            + _prazo_na_trilha(desfecho)
        ),
        idempotency_key=idempotency_key,
        detalhe=_detalhe_do_prazo(desfecho),
    )


def _prazo_na_trilha(desfecho):
    """O indeferimento registrado com o prazo em curso, e a ciência de quem o fez (152, FR-5806)."""
    em_curso = getattr(desfecho, "prazo_em_curso", None)
    if em_curso is None:
        return ""
    if em_curso["vencimento"] is None:
        return " Com ciência do prazo em curso, sem vencimento informado."
    vencimento = timezone.localtime(em_curso["vencimento"])
    return f" Com ciência do prazo em curso, vencendo em {vencimento:%d/%m/%Y %H:%M}."


def _detalhe_do_prazo(desfecho):
    """O vencimento como dado, e não só na frase: é o que a auditoria compara (152, R-001)."""
    em_curso = getattr(desfecho, "prazo_em_curso", None)
    if em_curso is None:
        return None
    return {
        "cienciaDoPrazo": {
            "vencimento": em_curso["vencimento"] and em_curso["vencimento"].isoformat(),
            "enviadoEm": em_curso["enviado_em"] and em_curso["enviado_em"].isoformat(),
            "pendentes": em_curso["pendentes"],
        }
    }


def _ciencia_na_trilha(desfecho):
    """As conferências de que houve ciência, por identificador e sem o motivo (131, FR-4469).

    O motivo fica fora pela regra da trilha da `115` (FR-3603): ele está na conferência, que é
    append-only, e o identificador basta para chegar a ele.
    """
    cientes = getattr(desfecho, "inaplicabilidades_cientes", None) or []
    if not cientes:
        return ""
    return f" Com ciência de {len(cientes)} inaplicabilidade(s): {', '.join(cientes)}."


def _resposta_na_trilha(desfecho):
    """O que constava da pessoa quando o desfecho foi registrado (211, FR-11516, FR-11523).

    Estados e identificador, e nunca nome de arquivo: a trilha da `115` já não os leva (FR-3603).
    """
    lida = getattr(desfecho, "resposta_lida", None)
    if lida is None:
        return ""
    if desfecho.especie in nomes.DESFECHOS_QUE_INCLUEM:
        return (
            f" Requerimento de Matrícula {lida.requerimento.id}."
            if lida.requerimento.exigido
            else ""
        )
    texto = f" Resposta da pessoa: {lida.situacao}."
    if lida.entrega_incompleta:
        texto += " Entrega incompleta."
    if lida.documentacao_desconforme:
        texto += " Documentação desconforme."
    if lida.requerimento.comecado:
        texto += " Requerimento começado e não enviado."
    if desfecho.declarou_outros_canais:
        texto += " Com a declaração de que os outros canais foram verificados."
    return texto


def declarado_do_desfecho(desfecho):
    return {
        "id": str(desfecho.id),
        "convocacao": str(desfecho.convocacao_id),
        "especie": desfecho.especie,
        "efeito": desfecho.efeito.especie,
    }


def _recusar(impedimento, status, **extra):
    """A recusa de uma guarda, a partir do predicado que a tela também lê (152, R-005).

    O código e a frase são do predicado; o status e o campo continuam da guarda, que é quem sabe
    como o comando responde.
    """
    if impedimento is not None:
        raise DomainError(impedimento.codigo, impedimento.frase, status, **extra)


def _convocacao_do_processo(processo, convocacao_id):
    convocacao = (
        Convocacao.objects.filter(id=identificador(convocacao_id), edital__processo=processo)
        .select_related("edital")
        .first()
    )
    if convocacao is None:
        raise DomainError("convocacao_nao_encontrada", "Convocação não encontrada.", 404)
    return convocacao


__all__ = ["apuracao_seguinte", "auditar_desfecho", "desfechar", "pedir_avisos", "registrar"]
