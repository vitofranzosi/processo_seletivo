"""Gravar, concluir — e a versão que governou o ato.

**Salvar e concluir são atos distintos** (FR-031, FR-032). O rascunho é gravado sem exigir nada
além da pontuação bem formada; concluir é explícito, valida contra a regra publicada e encerra.

**A concorrência é do avaliador, e não do contêiner.** Aqui não há invariante que atravesse linhas:
é uma Avaliação, de uma Atribuição, e `compare_and_swap` sobre a revisão basta. Duas abas do mesmo
avaliador não se sobrescrevem em silêncio, e concluir sobre uma avaliação que a presidência reabriu
no intervalo é recusado pela mesma comparação (FR-081, FR-082).

**A versão é lida dentro da transação que grava** (FR-096). Ler para avisar e outra para gravar
produziria uma Avaliação que afirma obedecer a uma regra contra a qual nunca foi verificada — pior
do que não registrar versão alguma.
"""

from django.db import connection

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.avaliacoes.application.trilha import auditar
from processo_seletivo.avaliacoes.domain import barema, previsao
from processo_seletivo.avaliacoes.domain import pontuacao as regras
from processo_seletivo.avaliacoes.domain.autorizacao import pode_avaliar_inscricao
from processo_seletivo.avaliacoes.domain.formas import Forma
from processo_seletivo.avaliacoes.models import Atribuicao, Avaliacao, ConclusaoAvaliacao
from processo_seletivo.comissoes.domain.autorizacao import pode_atuar_na_etapa
from processo_seletivo.publicacoes.application.selectors import effective_version
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.application.commands import command_context
from processo_seletivo.shared.concurrency import compare_and_swap

GRAVAR = "AVALIACAO_GRAVAR"
CONCLUIR = "AVALIACAO_CONCLUIR"
BASE_DA_MESA = "avaliacao:atribuida"


def _nao_encontrado():
    return DomainError("not_found", "Recurso não encontrado.", 404)


def _obsoleta():
    return DomainError("stale_revision", "A revisão informada está obsoleta.", 412)


def _autorizar(ator, edital, etapa_id, inscricao_id):
    atribuicao = pode_avaliar_inscricao(ator, edital, etapa_id, inscricao_id)
    if atribuicao is None:
        raise _nao_encontrado()
    return atribuicao


def _travar_e_reautorizar(ator, edital, etapa_id, atribuicao):
    """Bloqueia a Atribuição e **reavalia a autorização depois do bloqueio**.

    É a mesma razão que levou a 011 a reautorizar depois do `select_for_update`, aplicada ao par
    que esta feature precisa serializar: **concluir** e **remover atribuição** disputam a mesma
    linha, e sem trava comum a remoção pode ler "pendente", inativar, e a conclusão gravar depois.
    O resultado seria uma avaliação concluída **e** inelegível pela via comum — exatamente o efeito
    sem ato que FR-092 existe para impedir.

    Quem chega depois encontra a Atribuição já inativa e é recusado; quem chega antes conclui, e a
    remoção passa a ver a conclusão e recusa com o motivo nomeado.
    """
    travada = (
        Atribuicao.objects.select_for_update(of=("self",))
        .filter(pk=atribuicao.pk, ativo=True)
        .first()
    )
    if travada is None:
        raise _nao_encontrado()
    if not pode_atuar_na_etapa(ator, edital, etapa_id):
        raise _nao_encontrado()
    return travada


def _avaliacao_de(atribuicao, ator):
    """A Avaliação daquela Atribuição, criada no primeiro salvamento.

    Nasce rascunho, e a tripla que a identifica é copiada **uma vez** — é ela que sustenta a
    unicidade de conclusão por pessoa, inscrição e Etapa (FR-074).
    """
    # `get_or_create` porque a primeira gravação **corre**: duas abas abertas na mesma inscrição
    # disputam o `OneToOne`, e "consultar e depois criar" faria uma delas receber `IntegrityError`
    # — erro interno onde deveria haver a recusa por revisão obsoleta. O Django trata a colisão
    # relendo, e as duas seguem para a comparação de revisão, que é quem decide.
    avaliacao, _ = Avaliacao.objects.get_or_create(
        atribuicao=atribuicao,
        defaults={
            "identity_subject": ator.subject,
            "etapa_id": atribuicao.etapa_id,
            "inscricao_id": atribuicao.inscricao_id,
        },
    )
    return avaliacao


def _versao_e_etapa(edital, etapa_id, agora):
    """A Versão Consolidada vigente **neste instante**, e a Etapa **dentro dela**.

    Uma leitura só, e a Etapa extraída do conteúdo dessa versão — não de uma segunda consulta.
    Resolver a Etapa por fora reabriria a janela que FR-096 fecha: uma Retificação consolidada
    entre as duas leituras faria a pontuação ser validada pela Etapa nova e a versão **antiga**
    ficar gravada, produzindo uma Avaliação que afirma obedecer a uma regra contra a qual nunca
    foi verificada.
    """
    versao = effective_version(edital_id=edital.id, at=agora)
    etapa = next(
        (
            item
            for item in versao.content.get("stages") or []
            if str(item.get("id")) == str(etapa_id)
        ),
        None,
    )
    if etapa is None:
        raise _nao_encontrado()
    return versao, etapa


def _recusar_campo_da_outra_forma(forma, pontuacao, sentido):
    """O envio traz o campo da forma publicada, e não o da outra (FR-122).

    Esconder o campo na tela é apresentação; **recusá-lo é regra**, e ignorá-lo em silêncio faria a
    tela decidir o que é normativo. A recusa é do domínio, e por isso vale no canal HTTP real.
    """
    if forma == Forma.DECISORIA and pontuacao not in (None, ""):
        raise DomainError(
            "forma_incompativel",
            "Esta Etapa é concluída por decisão, e não por nota: o Edital não publicou pontuação "
            "para ela.",
            422,
            campo="pontuacao",
        )
    if forma == Forma.PONTUADA and (sentido or "").strip():
        raise DomainError(
            "forma_incompativel",
            "Esta Etapa é concluída por pontuação: não há decisão a registrar.",
            422,
            campo="sentido",
        )


def _total_do_barema(etapa, pontuacao, criterios, *, exigir):
    """`(total, detalhamento)` na Etapa com barema; `None` na Etapa sem ele (146, FR-5215).

    **Com barema, o total é do servidor.** Uma pontuação enviada junto é recusada, e não somada nem
    ignorada: aceitá-la faria a tela escolher entre dois números para a mesma Avaliação, e
    ignorá-la esconderia de quem forjou o envio que ele não valeu. **Sem barema, o detalhamento é
    recusado** pela mesma razão — a Etapa não publicou critério contra o qual conferi-lo.
    """
    if not barema.tem_barema(etapa):
        if criterios:
            raise DomainError(
                barema.CRITERIO_INVALIDO,
                "Esta Etapa não publicou barema: a pontuação é lançada pelo total.",
                422,
                campo="criterios",
            )
        return None
    if pontuacao not in (None, ""):
        raise DomainError(
            "pontuacao_calculada",
            "Esta Etapa tem barema: o total é calculado pelo sistema a partir dos critérios, e não "
            "é informado.",
            422,
            campo="pontuacao",
        )
    linhas, total = barema.calcular(
        barema.criterios_da_etapa(etapa), criterios or [], exigir=exigir
    )
    return total, linhas


def gravar(
    *,
    ator,
    edital,
    etapa_id,
    inscricao_id,
    pontuacao,
    parecer,
    expected_revision,
    correlation_id,
    sentido=None,
    criterios=None,
):
    """O rascunho, gravado sem exigir conclusão (FR-031).

    Com barema, `criterios` é o detalhamento — critério em branco é aceito, e o total gravado é a
    soma do que já foi respondido (146, FR-5217).
    """
    atribuicao = _autorizar(ator, edital, etapa_id, inscricao_id)
    with command_context() as agora:
        _travar_o_processo_para_concluir(edital)
        from processo_seletivo.coincidencias.application.divergencias import AVALIACAO
        from processo_seletivo.coincidencias.application.participacao import (
            exigir_inscricao_efetiva,
        )

        exigir_inscricao_efetiva(
            inscricao=atribuicao.inscricao,
            instante=agora,
            operacao="gravar a avaliação",
            ator=ator,
            cadeia=AVALIACAO,
        )
        atribuicao = _travar_e_reautorizar(ator, edital, etapa_id, atribuicao)
        avaliacao = _avaliacao_de(atribuicao, ator)
        if avaliacao.estado == Avaliacao.Estado.CONCLUIDA:
            # Concluída é imutável para o avaliador (FR-035). Reabrir é ato da presidência.
            raise DomainError(
                "avaliacao_concluida",
                "Esta avaliação foi concluída e não pode mais ser alterada por você. "
                "A reabertura é ato da presidência.",
                409,
            )
        versao, etapa = _versao_e_etapa(edital, etapa_id, agora)
        # O rascunho valida a **forma**, e não a regra publicada: quem está no meio do trabalho
        # pode salvar um valor que ainda não decidiu, e cobrar a máxima aqui obrigaria a concluir
        # para descobrir se o número passa. A regra normativa é cobrada na conclusão, que é o ato
        # com efeito (FR-031, FR-032, FR-033).
        forma = previsao.forma_publicada(etapa)
        _recusar_campo_da_outra_forma(forma, pontuacao, sentido)
        calculado = _total_do_barema(etapa, pontuacao, criterios, exigir=False)
        if calculado is None:
            valor = None if pontuacao in (None, "") else regras.normalizar(pontuacao)
            detalhamento = []
        else:
            valor, detalhamento = calculado
        escolha = regras.normalizar_sentido(sentido, exigir=False)
        nova = compare_and_swap(
            Avaliacao.objects,
            pk=avaliacao.pk,
            expected_revision=expected_revision,
            pontuacao=valor,
            sentido=escolha,
            parecer=parecer or "",
            criterios=detalhamento,
        )
        auditar(
            actor=ator,
            permissao=BASE_DA_MESA,
            operation=GRAVAR,
            aggregate=avaliacao,
            now=agora,
            correlation_id=correlation_id,
            reason=_motivo(atribuicao),
        )
        avaliacao.refresh_from_db()
        return avaliacao, nova


def concluir(
    *,
    ator,
    edital,
    etapa_id,
    inscricao_id,
    pontuacao,
    parecer,
    expected_revision,
    versao_reconhecida,
    correlation_id,
    sentido=None,
    criterios=None,
):
    """Ato explícito, distinto de salvar (FR-032).

    `versao_reconhecida` é o que o avaliador viu quando escreveu. Se a versão vigente mudou desde
    então, a conclusão é recusada **antes** de gravar: ele reconhece a mudança e conclui de novo,
    contra a regra nova (FR-073). Descobrir a Retificação depois, no parecer de outra pessoa, é o
    que isso existe para impedir.
    """
    atribuicao = _autorizar(ator, edital, etapa_id, inscricao_id)
    with command_context() as agora:
        # **O Processo antes da Atribuição**, e na ordem dos comandos da comissão (RC-62).
        _travar_o_processo_para_concluir(edital)
        from processo_seletivo.coincidencias.application.divergencias import AVALIACAO
        from processo_seletivo.coincidencias.application.participacao import (
            exigir_inscricao_efetiva,
        )

        exigir_inscricao_efetiva(
            inscricao=atribuicao.inscricao,
            instante=agora,
            operacao="concluir a avaliação",
            ator=ator,
            cadeia=AVALIACAO,
        )
        # A trava é aqui, e não só na gravação: é a conclusão que a remoção comum não pode
        # atropelar (FR-092).
        atribuicao = _travar_e_reautorizar(ator, edital, etapa_id, atribuicao)
        avaliacao = _avaliacao_de(atribuicao, ator)
        if avaliacao.estado == Avaliacao.Estado.CONCLUIDA:
            raise DomainError(
                "avaliacao_concluida",
                "Esta avaliação já foi concluída. A reabertura é ato da presidência.",
                409,
            )
        _recusar_se_ja_ha_resultado(edital, etapa_id, inscricao_id)
        versao, etapa = _versao_e_etapa(edital, etapa_id, agora)
        # **Obrigatório, e não opcional.** Deixá-lo cair quando ausente permitiria concluir sem
        # reconhecimento apenas omitindo o campo do envio — desligar FR-073 pelo cliente.
        if not versao_reconhecida:
            raise DomainError(
                "versao_nao_reconhecida",
                "A conclusão precisa declarar a versão do Edital contra a qual foi escrita. "
                "Recarregue a página e conclua novamente.",
                422,
                campo="versao_reconhecida",
            )
        if str(versao_reconhecida) != str(versao.id):
            raise DomainError(
                "versao_mudou",
                "O Edital foi retificado enquanto você avaliava. Confira a pontuação máxima e a "
                "nota mínima que passaram a valer e confirme a conclusão.",
                409,
            )
        # A forma vem **do conteúdo da versão já lida nesta transação** (FR-096), e é ela que fica
        # gravada na conclusão (FR-117). Uma segunda consulta aqui reabriria a janela que FR-096
        # fechou: a Retificação consolidada no intervalo faria validar por uma forma e gravar outra.
        forma = previsao.forma_publicada(etapa)
        _recusar_campo_da_outra_forma(forma, pontuacao, sentido)
        texto = (parecer or "").strip()
        if forma == Forma.DECISORIA:
            escolha = regras.normalizar_sentido(sentido, exigir=True)
            valor = None
            # **A verificação por vídeo** (166, FR-7134): em modo vídeo, o parecer é sobre o
            # vídeo, e exige tê-lo aberto. Por importação local: a Avaliação não depende da app do
            # vídeo, e a Etapa que não o admite responde sem consulta.
            from processo_seletivo.verificacao.application import ganchos

            ganchos.exigir_abertura_para_concluir(
                ator=ator, edital=edital, etapa=etapa, inscricao_id=inscricao_id
            )
            # A decisória não tem barema: a publicação o recusa (FR-5204), e o envio que o traga é
            # recusado aqui pela mesma porta da pontuação.
            _total_do_barema({}, None, criterios, exigir=True)
            detalhamento = []
            if regras.exige_parecer_do_sentido(escolha) and not texto:
                _, desfavoravel = previsao.rotulos(etapa)
                raise DomainError(
                    "parecer_obrigatorio",
                    f"A conclusão {desfavoravel or 'desfavorável'} exige parecer, porque é ele que "
                    "responde a um recurso.",
                    422,
                    campo="parecer",
                )
        else:
            escolha = ""
            # Com barema, o total sai das parcelas — todas respondidas — e passa depois pela mesma
            # validação da pontuação única: a máxima da Etapa é a soma das máximas (D-003), e a
            # regra do parecer obrigatório continua sendo sobre o total (D-008, FR-5218).
            calculado = _total_do_barema(etapa, pontuacao, criterios, exigir=True)
            if calculado is None:
                detalhamento = []
                valor = regras.validar(pontuacao, etapa)
            else:
                total, detalhamento = calculado
                valor = regras.validar(total, etapa)
            if regras.exige_parecer(valor, etapa) and not texto:
                raise DomainError(
                    "parecer_obrigatorio",
                    "Esta Etapa é eliminatória e a pontuação ficou abaixo da nota mínima: o "
                    "parecer é obrigatório, porque é ele que responde a um recurso.",
                    422,
                    campo="parecer",
                )
        nova = compare_and_swap(
            Avaliacao.objects,
            pk=avaliacao.pk,
            expected_revision=expected_revision,
            estado=Avaliacao.Estado.CONCLUIDA,
            forma=forma,
            pontuacao=valor,
            sentido=escolha,
            parecer=texto,
            criterios=detalhamento,
            # **A versão validada é a versão gravada** (FR-071, FR-096).
            versao=versao,
            concluida_em=agora,
            concluida_por=ator.subject,
        )
        # A conclusão preservada: reabrir não destrói o que foi concluído (FR-094).
        ConclusaoAvaliacao.objects.create(
            avaliacao=avaliacao,
            ordem=avaliacao.conclusoes.count() + 1,
            forma=forma,
            pontuacao=valor,
            sentido=escolha,
            parecer=texto,
            # O detalhamento que governou a conclusão, junto da versão que o lê (146, FR-5219).
            criterios=detalhamento,
            versao=versao,
            concluida_em=agora,
            concluida_por=ator.subject,
        )
        auditar(
            actor=ator,
            permissao=BASE_DA_MESA,
            operation=CONCLUIR,
            aggregate=avaliacao,
            now=agora,
            correlation_id=correlation_id,
            reason=_motivo(atribuicao),
        )
        avaliacao.refresh_from_db()
        return avaliacao, nova


def _travar_o_processo_para_concluir(edital):
    """`FOR SHARE` no Processo, para que nenhum Resultado nasça entre a conferência e a conclusão.

    **Sem esta trava a guarda do RC-62 tinha uma janela.** A Ocorrência e a consolidação gravam o
    Resultado sob o `FOR UPDATE` do Processo (`comando_de_comissao`), e a conclusão travava só a
    Atribuição: as duas transações liam "sem Resultado" uma da outra e comitavam, e o par
    contraditório que a guarda existe para impedir voltava à trilha. Com o Processo em `FOR SHARE`,
    a conclusão espera o ato da presidência terminar e lê o Resultado dele.

    **`FOR SHARE`, e não `FOR UPDATE`**: avaliadores não se bloqueiam entre si — a Mesa de uma Etapa
    tem vários concluindo ao mesmo tempo —, e a trava conflita só com o ato que grava Resultado. É o
    idioma de `requerimentos/application/preencher.py`. E **antes** da Atribuição, na ordem em que
    os comandos da comissão travam: Processo, depois as linhas dele. A ordem inversa deixaria a
    conclusão e um ato da presidência que toque a Atribuição esperando um pelo outro.

    Fora do PostgreSQL é no-op, como as outras travas `FOR SHARE` do repositório: o SQLite
    serializa a escrita inteira, e a corrida que ela impede não existe lá.
    """
    if connection.vendor != "postgresql":
        return
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT id FROM processos_processoseletivo WHERE id = %s FOR SHARE",
            [str(edital.processo_id)],
        )


def _recusar_se_ja_ha_resultado(edital, etapa_id, inscricao_id):
    """A Mesa não conclui avaliação de quem já tem Resultado na Etapa (RC-62).

    **Decidido pelo usuário em 28/09** (`doc/registro-pre-piloto-2026-09-28.md`, *O que foi
    decidido*). A `012` e a `013` não escreviam a regra, e a Mesa aceitava: a conclusão tardia não
    alterava o Resultado — ele é imutável —, ficava inelegível, e deixava na trilha um par
    contraditório, a avaliação dizendo uma coisa e o Resultado outra. O caso comum é a Ocorrência:
    a presidência registra que alguém faltou, e o avaliador conclui depois, sobre quem já foi
    eliminado.

    **A exceção é a reavaliação determinada por recurso, ainda não cumprida** (018, `FR-066`,
    `FR-068`). Ela é justamente avaliar quem tem Resultado vigente na própria Etapa, e recusá-la
    tornaria a decisão do julgador inexequível. A pergunta é a mesma que a consolidação faz, pelo
    mesmo selector.

    Lido dentro da transação que grava, depois das travas do Processo e da Atribuição, pelo
    `vigentes`: um Resultado superado por recurso não conta, porque histórico não produz efeito
    (018, `FR-061`). A frase é a de `impedimento_de_concluir`, que a tela da Mesa também lê.
    """
    frase = impedimento_de_concluir(edital, etapa_id, inscricao_id)
    if frase is not None:
        raise DomainError("inscricao_ja_tem_resultado", frase, 409)


def impedimento_de_concluir(edital, etapa_id, inscricao_id):
    """A frase da recusa do RC-62 para este par, ou `None` quando a conclusão é admitida.

    **Uma pergunta para o comando e para a tela** (revisão do PR 221). A Mesa oferecia "Concluir
    avaliação" e a recusa só aparecia depois do clique, com o parecer inteiro escrito — o sistema
    sabia de antemão, e dizia depois. A tela passa a dizê-lo antes, por esta função, e não por uma
    segunda redação dela que pudesse divergir.

    Import local pela razão de sempre: `resultados` e `recursos` leem este app.
    """
    from processo_seletivo.recursos.application.selectors import reavaliacao_pendente_do_par
    from processo_seletivo.resultados.models import ResultadoEtapa

    resultado = (
        ResultadoEtapa.vigentes.filter(edital=edital, etapa_id=etapa_id, inscricao_id=inscricao_id)
        .select_related("inscricao", "edital")
        .first()
    )
    if resultado is None:
        return None
    if reavaliacao_pendente_do_par(resultado.inscricao_id, resultado.etapa_id) is not None:
        return None
    protocolo = resultado.inscricao.protocolo or str(resultado.inscricao_id)
    # O quê, por quê e o que fazer — e a nota não entra, pela mesma razão da reabertura
    # (013, FR-033): quem lê a recusa não é necessariamente quem pode vê-la.
    return (
        f"A inscrição {protocolo} já tem Resultado na Etapa {_nome_da_etapa(resultado)} "
        f"(Resultado {resultado.id}), e esta avaliação não pode ser concluída: concluída agora, "
        "ela não mudaria o Resultado e ficaria registrada contradizendo-o. Se o Resultado "
        "precisa ser corrigido, o caminho é o recurso: a reavaliação que ele determinar é "
        "concluída aqui."
    )


def _motivo(atribuicao):
    """O que a trilha guarda do ato: quem, qual inscrição — **nunca** a nota nem o parecer.

    A trilha registra que o ato aconteceu; o conteúdo vive na Avaliação, que é o registro do
    domínio (FR-054). Por isso o motivo é montado aqui, e não recebido de fora.
    """
    inscricao = atribuicao.inscricao
    return f"inscrição {inscricao.protocolo or inscricao.id}"


def eventos_da_avaliacao(avaliacao):
    """Os atos registrados sobre esta Avaliação — para a trilha e para os testes."""
    return RegistroAuditoria.objects.filter(
        aggregate_type="Avaliacao", aggregate_id=avaliacao.pk
    ).order_by("occurred_at")


REABRIR = "AVALIACAO_REABRIR"


def _recusar_se_fundamenta_resultado(avaliacao):
    """A porta que a `013` fecha: reabrir muda a pontuação, e o Resultado a afirma.

    Recusa **por inteiro**, antes de qualquer efeito — não há aplicação parcial possível quando o
    ato é mutação da fonte. O impedimento é o caso oposto e continua se aplicando inteiro: ele não
    muda pontuação nenhuma, e recusá-lo faria o sistema se recusar a registrar que descobriu tarde
    quem não podia avaliar (013, FR-030, FR-031).

    A frase nomeia a inscrição e a Etapa e **não** mostra a pontuação: quem organiza o trabalho não
    é necessariamente quem pode ver a nota (013, FR-033).

    Import local pelo motivo de sempre: `resultados` lê este app, e lê-lo de volta no topo seria
    ciclo — o mesmo idioma que esta função já usa com `comando_de_comissao` (013, T-001).
    """
    from processo_seletivo.resultados.models import ResultadoEtapa

    resultado = (
        ResultadoEtapa.objects.filter(avaliacao=avaliacao).select_related("inscricao").first()
    )
    if resultado is None:
        # **O parecer que formou uma deliberação também fundamenta** (165, T-012). Reabri-lo
        # trocaria, depois do ato, o texto que o titular lê e a contagem que o Resultado grava.
        resultado = (
            ResultadoEtapa.objects.filter(pareceres_da_deliberacao__avaliacao=avaliacao)
            .select_related("inscricao")
            .first()
        )
    if resultado is None:
        from processo_seletivo.recursos.application.selectors import encerrou_uma_reavaliacao

        if encerrou_uma_reavaliacao(avaliacao):
            # **Ela não fundamenta Resultado, e fundamenta o ato que manteve um** (018, FR-073).
            # Reaberta, voltaria à Mesa sem poder ser concluída, porque a pendência já terminou.
            raise DomainError(
                "avaliacao_encerrou_reavaliacao",
                "Esta avaliação encerrou uma reavaliação determinada por recurso, com o resultado "
                "mantido, e não pode ser reaberta.",
                409,
            )
        return
    protocolo = resultado.inscricao.protocolo or str(resultado.inscricao_id)
    nome_da_etapa = _nome_da_etapa(resultado)
    if _reavaliacao_pendente(resultado):
        raise DomainError(
            "avaliacao_fundamenta_resultado",
            # **Com a reavaliação determinada, "o julgamento de recurso" é o ato que já houve.** A
            # frase geral mandava a presidência a um julgamento que tinha acabado de acontecer — e
            # foi ela que levou o percurso de 07/09 a concluir que a reavaliação era inexequível
            # (E2E18-001), quando o caminho existia. O ato que existe é o que a FR-067 e a FR-068
            # descrevem: distribuir a outro avaliador, avaliar e consolidar.
            f"Esta avaliação fundamenta o Resultado da Etapa {nome_da_etapa} para a inscrição "
            f"{protocolo} (Resultado {resultado.id}) e não pode ser reaberta. O recurso contra "
            "esse Resultado já foi julgado e determinou reavaliação: ela se cumpre distribuindo a "
            "inscrição a outro avaliador da Etapa, que conclui uma nova avaliação, e consolidando "
            "em seguida. O Resultado novo cita a decisão, e este continua como está.",
            409,
        )
    raise DomainError(
        "avaliacao_fundamenta_resultado",
        # **Nomeia os três**: inscrição, Etapa e o Resultado protetor. "Existe um Resultado" manda
        # quem recebeu a recusa procurar qual — e quem responde a um recurso precisa citá-lo. A
        # pontuação **não** entra: quem organiza o trabalho não é necessariamente quem pode vê-la
        # (013, FR-033).
        # **A mensagem deixou de prometer uma "anulação" que não existe** (018, FR-111). Ela
        # mandava procurar um ato inexistente, e quem a recebia saía atrás de uma tela que nunca
        # houve. O ato que existe é o recurso: ele não reabre a avaliação — ele **supera** o
        # Resultado, criando outro que o sucede e deixando o anterior íntegro.
        f"Esta avaliação fundamenta o Resultado da Etapa {nome_da_etapa} para a inscrição "
        f"{protocolo} (Resultado {resultado.id}) e não pode ser reaberta. Corrigir um Resultado "
        "consolidado é ato de outra natureza: o julgamento de recurso o supera por um Resultado "
        "novo, sem alterar este.",
        409,
    )


PARECER_EXPOSTO = (
    "O parecer não pode ser reaberto: quem o deu já teve acesso aos pareceres dos colegas sobre "
    "esta inscrição. Para corrigi-lo, inative a Atribuição e atribua a inscrição a outro membro."
)


def _recusar_se_o_autor_foi_exposto(avaliacao):
    """A reabertura devolveria à pendência quem já sabe o que os colegas decidiram (165, FR-7083).

    O caminho de correção é o de hoje para trocar quem avalia: a inativação da Atribuição por ato
    nomeado, com motivo, e a atribuição a outro membro não exposto (FR-092 da `012`).
    """
    from processo_seletivo.avaliacoes.application import cegas

    atribuicao = avaliacao.atribuicao
    autor = avaliacao.identity_subject or avaliacao.concluida_por
    if cegas.pares_expostos(
        atribuicao.edital_id, atribuicao.etapa_id, [autor], [atribuicao.inscricao_id]
    ):
        raise DomainError("parecer_exposto", PARECER_EXPOSTO, 409)


def _reavaliacao_pendente(resultado):
    """Há reavaliação determinada, e ainda não cumprida, para o par deste Resultado?

    A pergunta pontual que a consolidação já faz, e pelo mesmo selector. Import local pela mesma
    razão das outras funções daqui: `recursos` lê este app.
    """
    from processo_seletivo.recursos.application.selectors import reavaliacao_pendente_do_par

    return reavaliacao_pendente_do_par(resultado.inscricao_id, resultado.etapa_id) is not None


def _nome_da_etapa(resultado):
    """O nome publicado da Etapa, ou a identidade quando o conteúdo não a alcança.

    A frase precisa dizer **qual** Etapa; cair na identidade é pior que o nome e melhor que o
    silêncio, e acontece quando a Etapa saiu do conteúdo vigente por Retificação.
    """
    from processo_seletivo.comissoes.domain.etapas import etapa_vigente

    try:
        etapa = etapa_vigente(resultado.edital, resultado.etapa_id)
    except DomainError:
        etapa = None
    return (etapa or {}).get("name") or resultado.etapa_id


def reabrir(
    *, actor, processo_id, avaliacao_id, motivo, expected_revision, idempotency_key, correlation_id
):
    """Ato da presidência, com motivo, registrado (FR-036).

    Recurso e erro material existem; o que não pode existir é reabertura silenciosa. Por isso o
    invólucro de comando da 011 — que bloqueia, reavalia a autorização depois do bloqueio e
    reserva a idempotência — e por isso o `AtoAdministrativo` com motivo obrigatório.

    **Reabrir não destrói o que foi concluído** (FR-094): a `ConclusaoAvaliacao` daquela conclusão
    já está gravada e é append-only, de modo que "o que aquela pessoa havia concluído antes" segue
    sendo uma consulta, e não arqueologia de trilha.
    """
    from processo_seletivo.comissoes.application import comando_de_comissao, nao_encontrado
    from processo_seletivo.comissoes.application.comissao import identificador

    texto = (motivo or "").strip()
    if not texto:
        raise DomainError(
            "motivo_obrigatorio",
            "A reabertura exige motivo: é ele que separa recurso e erro material de reabertura "
            "silenciosa.",
            422,
            campo="motivo",
        )
    with comando_de_comissao(
        actor=actor,
        processo_id=processo_id,
        operation="avaliacao:reabrir",
        # O motivo e a revisão entram no conteúdo da chave: sem eles, reenviar a mesma chave com
        # outro motivo seria tratado como repetição, e o ato registrado não seria o que se pediu
        # (FR-084).
        payload={
            "avaliacao": str(avaliacao_id),
            "motivo": texto,
            "revisao": expected_revision,
        },
        idempotency_key=idempotency_key,
    ) as ctx:
        avaliacao = (
            Avaliacao.objects.filter(
                pk=identificador(avaliacao_id), atribuicao__edital__processo=ctx.processo
            )
            .select_related("atribuicao")
            .first()
        )
        if avaliacao is None:
            raise nao_encontrado()
        if ctx.repetido:
            return avaliacao
        _recusar_se_fundamenta_resultado(avaliacao)
        if avaliacao.estado != Avaliacao.Estado.CONCLUIDA:
            # Transição inválida, e não "nada a fazer": reabrir um rascunho não tem significado, e
            # responder sucesso faria a tela afirmar um ato que não aconteceu (FR-083).
            raise DomainError(
                "transicao_invalida",
                "Só uma avaliação concluída pode ser reaberta.",
                409,
            )
        _recusar_se_o_autor_foi_exposto(avaliacao)
        compare_and_swap(
            Avaliacao.objects,
            pk=avaliacao.pk,
            expected_revision=expected_revision,
            estado=Avaliacao.Estado.RASCUNHO,
            concluida_em=None,
            concluida_por="",
            # A versão sai do registro **corrente**: o que governou a conclusão anterior está na
            # `ConclusaoAvaliacao`, e mantê-la aqui afirmaria uma conclusão que já não existe.
            versao=None,
        )
        # A Avaliação volta a ser trabalho pendente **na Mesa de quem ainda tem a Atribuição**.
        # Reabrir uma cuja Atribuição já foi inativada é possível e não ressuscita o acesso: a
        # conjunção da autorização continua valendo, e a avaliação segue inelegível até que a
        # presidência redistribua (FR-075, D-004).
        auditar(
            actor=actor,
            permissao=ctx.base.permissao,
            operation=REABRIR,
            aggregate=avaliacao,
            now=ctx.now,
            correlation_id=correlation_id,
            reason=texto,
            idempotency_key=idempotency_key,
            com_ato_administrativo=True,
        )
        avaliacao.refresh_from_db()
        ctx.concluir(avaliacao, 200)
        return avaliacao
