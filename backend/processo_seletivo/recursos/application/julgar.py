"""A decisão de mérito — e, na correção fixada, o Resultado sucessor **na mesma transação**.

```text
require_permission(recurso:julgar)                          ← fora da transação
────────────────────────────────────────────────────────────
abre transação
  travar: select_for_update no ProcessoSeletivo, no escopo do ator
                                          ← serializa com emitir, publicar, consolidar
  reserve(chave); se já há resultado, devolve a decisão     ← FR-097: repetição não é ato novo
  só para ato novo:
    as cinco perguntas do impedimento, pelo par alcançado   ← FR-039, FR-043
    a admissão da peça                                      ← FR-036
    revalida a assinatura do que foi lido                   ← FR-100
  grava a DecisaoRecurso, imutável
  se CORRECAO_FIXADA:
      lê o Resultado vigente do par (a trava é a do Processo)
      verifica non reformatio contra ele                    ← FR-070; pior ⇒ indeferimento
      cria EXATAMENTE UM sucessor, citando-o e citando a decisão
  se REAVALIACAO_DETERMINADA:
      nenhum sucessor; a decisão declara o efeito e cita o Resultado protegido
  se PROVIDENCIA_A_JUSANTE ou INDEFERIDO:
      nenhum efeito sobre Resultado
  audita — um evento por agregado
  finish(chave)
────────────────────────────────────────────────────────────
qualquer invariante que falhe derruba a transação inteira:
não fica decisão sem efeito, nem efeito sem decisão.
```

**A atomicidade é a substância, e não um detalhe de implementação.** Decisão sem sucessor é um
deferimento que o candidato lê e que não valeu; sucessor sem decisão é um Resultado alterado sem
fonte jurídica. As duas metades são inúteis, e a única forma de nunca ter uma delas é nunca gravar
uma sem a outra (FR-056).

**A quarta espécie nomeia a providência e não a executa** (FR-049). Executá-la aqui daria a quem
julga a autoridade da 015 e da 017 — que é exatamente a separação que a D-005 protege. O
cumprimento se prova pela citação que o ato sucessor carrega, quando ele é publicado.
"""

from django.db import IntegrityError, transaction

from processo_seletivo.avaliacoes.application.trilha import auditar
from processo_seletivo.editais.domain import grupos as grupos_de_prioridade
from processo_seletivo.inscricoes.application.rascunho import nome_da_modalidade
from processo_seletivo.publicacoes.application.selectors import selecao_publica
from processo_seletivo.recursos.application.porta import exigir_elegibilidade, travar
from processo_seletivo.recursos.domain.consequencia import derivar
from processo_seletivo.recursos.domain.pejus import MENSAGEM as PIORARIA
from processo_seletivo.recursos.domain.pejus import PIORA, piora, piora_no_grupo
from processo_seletivo.recursos.models import DecisaoRecurso
from processo_seletivo.resultados.domain import efeito as efeito_do_desfecho
from processo_seletivo.resultados.models import ResultadoEtapa
from processo_seletivo.seguranca.application.authorization import require_permission
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.application.commands import command_context
from processo_seletivo.shared.idempotency import finish, reserve

PERMISSAO = "recurso:julgar"
OPERACAO = "recurso:julgar"

SEM_MOTIVACAO = "Toda decisão é motivada, inclusive o indeferimento: escreva a razão."
NAO_ADMITIDO = "Este recurso não foi admitido, ou ainda não teve a admissibilidade apreciada."
JA_JULGADO = "Este recurso já foi julgado."
RESULTADO_MUDOU = (
    "O resultado vigente desta Etapa mudou enquanto esta página estava aberta. Recarregue e "
    "confira antes de decidir."
)
FALTA_O_GRUPO = (
    "Diga em que grupo de prioridade a pessoa concorre depois da decisão: o resultado contestado a "
    "considerou num grupo diferente do declarado."
)
SEM_RESULTADO = "Não há resultado vigente desta Etapa para corrigir."

# O que a trilha escreve de cada espécie: o **efeito**, em uma frase, e nada do conteúdo.
ESPECIE_NA_TRILHA = {
    DecisaoRecurso.Especie.INDEFERIDO: "indeferido",
    DecisaoRecurso.Especie.CORRECAO_FIXADA: "deferido com correção fixada",
    DecisaoRecurso.Especie.REAVALIACAO_DETERMINADA: "deferido com reavaliação determinada",
    DecisaoRecurso.Especie.PROVIDENCIA_A_JUSANTE: "deferido com providência a jusante",
}

COM_EFEITO = {
    DecisaoRecurso.Especie.CORRECAO_FIXADA,
    DecisaoRecurso.Especie.REAVALIACAO_DETERMINADA,
}


def julgar(
    *,
    actor,
    recurso_id,
    especie,
    motivacao,
    etapa_id=None,
    pontuacao=None,
    sentido="",
    assinatura_do_resultado="",
    idempotency_key,
    correlation_id="",
    criterios=None,
    grupo_id=None,
):
    """Grava a decisão e o que ela produz, ou não grava nada.

    `grupo_id` é o grupo de prioridade depois da correção (204), exigido quando o Resultado
    contestado não considerou o declarado: um recurso só sobre a nota não pode devolver o grupo em
    silêncio, nem deixar de devolvê-lo sem que quem julga o diga.

    `criterios` é o detalhamento da correção fixada numa Etapa com barema (146, FR-5227): o total
    sai dele, pela função da Mesa, e não de `pontuacao`.
    """
    require_permission(actor, PERMISSAO, recurso_id=recurso_id)
    if not (motivacao or "").strip():
        raise DomainError("appeal_reason_required", SEM_MOTIVACAO, 422)
    especie = _especie(especie)

    with command_context() as agora:
        peca = travar(actor, recurso_id)
        # **A repetição é respondida antes do impedimento** (FR-097; ver
        # `doc/achado-repeticao-da-correcao-fixada.md`). A correção fixada cria um sucessor que a
        # própria julgadora consolida, e o impedimento, perguntado de novo, a acusava de ter
        # consolidado o Resultado que a decisão alcança: o reenvio do formulário depois de um
        # julgamento que deu certo respondia `403`. A reserva é por pessoa, escopo e peça, e só
        # tem resultado se quem pede já passou pelo impedimento ao praticar o ato — devolvê-lo
        # não pratica ato novo. A permissão e o escopo continuam conferidos acima, e a reserva
        # nasce dentro da transação: se o ato novo for recusado adiante, ela some junto.
        reserva = reserve(
            actor=actor,
            operation=f"{OPERACAO}:{peca.pk}",
            key=idempotency_key,
            payload={
                "especie": str(especie),
                "motivacao": motivacao,
                "etapa": str(etapa_id or ""),
                "pontuacao": str(pontuacao or ""),
                "sentido": str(sentido or ""),
                # O detalhamento entra na chave: reenviar a mesma chave com outra ficha não é a
                # repetição do mesmo ato (FR-097).
                "criterios": criterios or [],
                **({"grupo": str(grupo_id)} if grupo_id else {}),
            },
        )
        if reserva.result_id:
            return DecisaoRecurso.objects.get(pk=reserva.result_id), None

        # **O impedimento é reavaliado pelo par que a decisão alcança**, e não só pelo objeto
        # atacado (FR-039, FR-043). Um recurso contra a publicação que corrige a Etapa 2 é julgado
        # sobre o Resultado da Etapa 2 — e quem o avaliou ou consolidou não pode julgá-lo.
        exigir_elegibilidade(actor, peca, etapa_id=etapa_id)
        _exigir_admissao(peca)

        # **A norma da decisão é a vigente no instante do julgamento, e não a da interposição**
        # (FR-045, FR-059). Havendo Retificação entre as duas, gravar `peca.versao` faria a decisão
        # afirmar ter sido tomada sob regra que já não vale — e a consequência sairia de uma nota
        # mínima revogada. A versão que a peça cita continua registrada nela: é a regra sob a qual
        # se **recorreu**, e responde outra pergunta.
        versao = selecao_publica(edital_id=peca.inscricao.edital_id)
        protegido = _protegido(peca, especie, etapa_id, assinatura_do_resultado)
        _recusar_reavaliacao_colegiada(especie, protegido, versao, etapa_id)
        efeito, motivo_da_regra, conclusao = _conclusao(
            peca, versao, especie, etapa_id, pontuacao, sentido, criterios
        )
        if efeito == ResultadoEtapa.Consequencia.RETIRADA_DA_RESERVA:
            # O motivo diz a reserva perdida e a ampla mantida (164, FR-7008), como na consolidação.
            motivo_da_regra = efeito_do_desfecho.motivo_com_a_reserva(
                motivo_da_regra,
                nome_da_modalidade(
                    versao.content, peca.inscricao.profile_id, peca.inscricao.modality_id
                ),
            )
        _recusar_se_piora(especie, protegido, efeito, conclusao)
        grupo = _grupo_do_sucessor(versao.content, especie, protegido, grupo_id, peca)

        decisao = _gravar(
            recurso=peca,
            especie=especie,
            motivacao=motivacao.strip(),
            versao=versao,
            decidido_por=actor.subject,
            decidido_em=agora,
            resultado_protegido=protegido if especie in COM_EFEITO else None,
            etapa_id=etapa_id if especie in COM_EFEITO else None,
            consequencia=efeito,
            forma=conclusao.forma if conclusao is not None else "",
            pontuacao=conclusao.pontuacao if conclusao is not None else None,
            sentido=conclusao.sentido if conclusao is not None else "",
            criterios=list(conclusao.criterios) if conclusao is not None else [],
        )
        sucessor = None
        if especie == DecisaoRecurso.Especie.CORRECAO_FIXADA:
            sucessor = _superar(protegido, decisao, motivo_da_regra, agora, actor, grupo)

        auditar(
            actor=actor,
            permissao=PERMISSAO,
            operation=OPERACAO,
            aggregate=decisao,
            now=agora,
            correlation_id=correlation_id,
            # **O ato, e não a motivação nem a grandeza** (FR-094, FR-095): a trilha diz que houve
            # decisão, de que espécie e sobre qual peça. A motivação e a pontuação são conteúdo, e
            # copiá-las aqui criaria uma segunda cópia sob outro regime de acesso.
            reason=f"Recurso {peca.protocolo} julgado: {ESPECIE_NA_TRILHA[especie]}.",
            idempotency_key=idempotency_key,
        )
        if sucessor is not None:
            # **Um evento por agregado** (FR-094): a decisão e a superação são dois atos gravados,
            # e a trilha que registrasse só um deixaria a alteração do Resultado sem rastro.
            auditar(
                actor=actor,
                permissao=PERMISSAO,
                operation="resultado:superar",
                aggregate=sucessor,
                now=agora,
                correlation_id=correlation_id,
                reason=(
                    f"Resultado superado em cumprimento da decisão no recurso {peca.protocolo}."
                ),
                idempotency_key=idempotency_key,
            )
        finish(reserva, decisao, 201)
        return decisao, sucessor


REAVALIACAO_COLEGIADA = (
    "A reavaliação determinada não está disponível contra o Resultado de uma Etapa colegiada. O "
    "recurso pode ser decidido por correção fixada, informando o desfecho."
)


def _recusar_reavaliacao_colegiada(especie, protegido, versao, etapa_id):
    """Na Etapa colegiada, o recurso corrige o desfecho, e não reavalia (165, FR-7071, D-007).

    **Antes de gravar**: a reserva de idempotência nasceu nesta transação e some com a recusa, e
    nenhuma decisão impossível de cumprir chega a existir. **E sem converter**: se quem julga quer
    uma nova avaliação, a correção fixada não é a mesma coisa, e escolher outra espécie é dele. Quem
    reavalia, com que composição e por que procedimento é a P-5.
    """
    from processo_seletivo.avaliacoes.domain.previsao import etapa_do_conteudo
    from processo_seletivo.resultados.domain import deliberacao

    if especie != DecisaoRecurso.Especie.REAVALIACAO_DETERMINADA:
        return
    colegiada = getattr(protegido, "origem", None) == ResultadoEtapa.Origem.DELIBERACAO or (
        deliberacao.colegiada(etapa_do_conteudo(versao.content, etapa_id))
    )
    if colegiada:
        raise DomainError("reavaliacao_colegiada_indisponivel", REAVALIACAO_COLEGIADA, 422)


def _especie(valor):
    escolhas = {str(item) for item in DecisaoRecurso.Especie}
    if str(valor) not in escolhas:
        raise DomainError("not_found", "Recurso não encontrado.", 404)
    return DecisaoRecurso.Especie(str(valor))


def _exigir_admissao(peca):
    """Julgar o mérito exige juízo positivo — e a recusa acontece antes de gravar (FR-036).

    A trigger `decisao_recurso_coerente` também responde, e é ela que vale contra qualquer caminho
    de gravação. Aqui a leitura existe para que a tela receba uma frase em vez de um erro de banco.
    """
    juizo = next(iter(peca.juizos.all()), None)
    if juizo is None or not juizo.admitido:
        raise DomainError("appeal_not_admitted", NAO_ADMITIDO, 409)


def _protegido(peca, especie, etapa_id, assinatura):
    """O Resultado vigente do par, lido **sob a trava do Processo** — e conferido contra a tela.

    **Sem `select_for_update` na linha, e de propósito** (A-01 da auditoria de prontidão de
    31/10/2026). A trava que esteve aqui pedia `UPDATE` sobre `resultados_resultadoetapa`, que é
    append-only: a política nega esse privilégio à role de runtime, e toda correção fixada e toda
    reavaliação determinada terminavam em `permission denied` — `500` na tela de quem julga. A
    suíte, que roda como superusuário, nunca viu.

    E ela não fazia falta. `travar` já tomou `FOR UPDATE` no `ProcessoSeletivo`, e todo caminho que
    cria Resultado — consolidar, registrar ocorrência, desfechar convocação e este — passa pelo
    mesmo bloqueio. Quem chega em segundo espera, e a leitura abaixo, que é uma instrução nova em
    `READ COMMITTED`, já enxerga o sucessor do primeiro: a assinatura não confere e a resposta é
    `409`. Atrás disso, `uq_resultado_sucessor_unico` responde no banco (`_superar`). Não se
    contorna o erro concedendo `UPDATE` à tabela: isso desfaria a segunda camada da imutabilidade.
    """
    if especie not in COM_EFEITO:
        return None
    if etapa_id is None:
        raise DomainError(
            "appeal_correction_incomplete", "A decisão precisa dizer a que Etapa se refere.", 422
        )
    vigente = ResultadoEtapa.vigentes.filter(
        inscricao_id=peca.inscricao_id, etapa_id=etapa_id
    ).first()
    if vigente is None:
        raise DomainError("appeal_correction_incomplete", SEM_RESULTADO, 422)
    # **A ausência da assinatura é recusa, e não dispensa** (FR-100). Enquanto ela era opcional, um
    # `POST` que omitisse o campo decidia sobre qualquer Resultado do par — inclusive um que já
    # tivesse sido corrigido entre a leitura da tela e a confirmação.
    if str(vigente.pk) != str(assinatura or ""):
        raise DomainError("stale_stage_result", RESULTADO_MUDOU, 409)
    return vigente


def _conclusao(peca, versao, especie, etapa_id, pontuacao, sentido, criterios=None):
    """A consequência **derivada** da regra publicada, e nunca digitada (FR-059).

    O desfecho sem grandeza é o ramo do recurso contra Ocorrência: nem a decisão nem o sucessor
    carregam forma, pontuação ou sentido, e a consequência é declarada diretamente porque não há
    conclusão a converter. Distingui-lo pela **origem do Resultado protegido**, e não por um
    interruptor no pedido, é o que impede alguém de declarar `HABILITADA` sem grandeza numa Etapa
    que tem uma.
    """
    if especie != DecisaoRecurso.Especie.CORRECAO_FIXADA:
        return "", "", None

    protegido = _vigente_do_par(peca, etapa_id)
    if protegido is not None and protegido.forma == "":
        efeito = ResultadoEtapa.Consequencia.HABILITADA
        return str(efeito), "recurso deferido: a ocorrência não subsiste", None

    efeito, motivo, conclusao = derivar(
        versao=versao,
        etapa_id=etapa_id,
        pontuacao=pontuacao,
        sentido=sentido,
        criterios=criterios,
    )
    # **Quem fixou o sentido foi a decisão, e não a avaliação** (185, visto no teste pela tela): o
    # motivo da regra decisória diz "a avaliação concluiu", e o sucessor o herdava — o candidato lia
    # que a banca o tinha confirmado, quando quem o confirmou foi o recurso.
    if motivo.startswith("a avaliação concluiu "):
        motivo = "a decisão do recurso fixou " + motivo.removeprefix("a avaliação concluiu ")
    return str(efeito), motivo, conclusao


def _vigente_do_par(peca, etapa_id):
    return ResultadoEtapa.vigentes.filter(inscricao_id=peca.inscricao_id, etapa_id=etapa_id).first()


def _recusar_se_piora(especie, protegido, efeito, conclusao):
    """A correção que pioraria não vira sucessor — e **nenhum** sucessor nasce (FR-070).

    A recusa é da decisão inteira, e não só do efeito: gravar a decisão e omitir o sucessor deixaria
    um deferimento sem efeito, que é a metade que a atomicidade existe para impedir. Quem quer
    manter o resultado como está indefere, e é isso que a espécie `INDEFERIDO` diz.
    """
    if especie != DecisaoRecurso.Especie.CORRECAO_FIXADA or protegido is None:
        return
    if piora(
        protegido=protegido,
        consequencia=efeito,
        pontuacao=conclusao.pontuacao if conclusao is not None else None,
    ):
        raise DomainError(PIORA, PIORARIA, 422)


def _grupo_do_sucessor(conteudo, especie, protegido, grupo_id, peca):
    """O grupo de prioridade que o Resultado sucessor registra (204, FR-10824, research T-006).

    O declarado volta como nulo, que é o que ele sempre quis dizer; o que continua rebaixado leva o
    motivo que já tinha; e o intermediário cita a decisão, porque foi ela que o fixou.
    """
    if especie != DecisaoRecurso.Especie.CORRECAO_FIXADA or protegido is None:
        return {}
    considerado = protegido.grupo_comprovado_id
    informado = str(grupo_id or "").strip()
    if not informado:
        if considerado is None:
            return {}
        raise DomainError("appeal_group_required", FALTA_O_GRUPO, 422, campo="grupo")
    if informado not in grupos_de_prioridade.por_id(conteudo):
        raise DomainError(
            "group_not_available", "O Edital vigente não declara este grupo.", 422, campo="grupo"
        )
    if piora_no_grupo(conteudo=conteudo, protegido=protegido, grupo_id=informado):
        raise DomainError(PIORA, PIORARIA, 422)
    if informado == str(protegido.inscricao.grupo_id):
        return {}
    if informado == str(considerado):
        motivo = protegido.motivo_do_grupo
    elif informado in {
        str(grupo["id"])
        for grupo in grupos_de_prioridade.inferiores(conteudo, protegido.inscricao.grupo_id)
    }:
        motivo = f"Grupo fixado pela decisão no recurso {peca.protocolo}."
    else:
        # Acima do declarado: o recurso devolve o que se tirou, e não dá o que não se pediu.
        raise DomainError(
            "group_not_lower",
            "O recurso não leva ninguém a um grupo de prioridade maior que o declarado.",
            422,
            campo="grupo",
        )
    return {"grupo_comprovado_id": informado, "motivo_do_grupo": motivo}


def _gravar(**campos):
    """A segunda barreira: `uq_decisao_por_recurso` responde a dois julgadores simultâneos."""
    try:
        with transaction.atomic():
            return DecisaoRecurso.objects.create(**campos)
    except IntegrityError as exc:
        raise DomainError("appeal_already_judged", JA_JULGADO, 409) from exc


def _superar(protegido, decisao, motivo_da_regra, agora, actor, grupo):
    """O sucessor, com origem `RECURSO` e **sem citar Avaliação nenhuma** (FR-057, FR-058).

    Ele não é uma correção do anterior: é um Resultado novo, que cita o que superou e a decisão que
    o autorizou. O anterior permanece íntegro, com a pontuação, a consequência e o motivo que
    afirmou — e é isso que distingue superar de reescrever (D-003 da decisão C).

    `consolidado_em` é o instante do julgamento, e a trigger exige que ele seja posterior ao do
    superado: sem a cronologia monotônica, "o mais recente" e "o vigente" poderiam divergir na
    auditoria.
    """
    motivo_da_superacao = (
        f"Resultado corrigido em cumprimento da decisão no recurso {decisao.recurso.protocolo}"
    )
    # **O vídeo só confirma** (166, FR-7139): a correção fixada também não grava desfavorável sobre
    # inscrição em modo vídeo. Por importação local, sem consulta na Etapa sem vídeo.
    from processo_seletivo.verificacao.application import ganchos

    ganchos.recusar_desfavoravel_pelo_video(
        edital=protegido.edital_id,
        etapa_id=protegido.etapa_id,
        inscricao_id=protegido.inscricao_id,
        sentido=decisao.sentido,
    )
    try:
        with transaction.atomic():
            return ResultadoEtapa.objects.create(
                inscricao_id=protegido.inscricao_id,
                edital_id=protegido.edital_id,
                etapa_id=protegido.etapa_id,
                origem=ResultadoEtapa.Origem.RECURSO,
                avaliacao=None,
                versao=decisao.versao,
                forma=decisao.forma,
                pontuacao=decisao.pontuacao,
                sentido=decisao.sentido,
                consequencia=decisao.consequencia,
                motivo=motivo_da_regra or motivo_da_superacao,
                consolidado_em=max(agora, protegido.consolidado_em),
                consolidado_por=actor.subject,
                resultado_anterior=protegido,
                motivo_da_superacao=motivo_da_superacao,
                decisao=decisao,
                **grupo,
            )
    except IntegrityError as exc:
        # `uq_resultado_sucessor_unico` — dois deferimentos sobre o mesmo Resultado. A corrida é
        # resolvida no banco, e não por leitura prévia, exatamente como `uq_ato_sucessor_unico` já
        # resolve a emissão simultânea de dois sucessores do mesmo ato (FR-099).
        raise DomainError("stale_stage_result", RESULTADO_MUDOU, 409) from exc
