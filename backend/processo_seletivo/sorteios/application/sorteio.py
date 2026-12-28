"""Constituir o sorteio: um comando, uma transação, um ato (021, FR-029, FR-031, FR-032).

**O que este comando não recebe.** Não recebe semente — não existe campo de semente em caminho
algum do sistema (FR-017). Não recebe método — ele consome o que a relação comprometeu ao congelar,
e resolvê-lo aqui seria escolhê-lo depois de conhecer a semente (FR-067, D-014). E não recebe
ordem: a ordem é derivada, e derivada de entradas que já estavam fixadas antes de este comando
existir.

**O que ele lê, na ordem em que lê.** A relação congelada; a ocorrência **já observada e
registrada**, sem ir à rede; o método, pela versão que a relação cita, conferido contra o resumo que
ela gravou. Só então normaliza o material bruto, calcula as chaves e grava — tudo numa transação.

**Não existe "refazer".** A anulação é a constituição de um sorteio **sucessor**, que nasce de
relação nova e ocorrência nova (FR-052, FR-054): um botão de refazer devolveria ao certame a
repetição até o resultado agradar, que é a fresta que a feature inteira existe para fechar.
"""

from django.utils import timezone

from processo_seletivo.avaliacoes.application.trilha import auditar
from processo_seletivo.classificacao.models import AtoDeOrdenacao, OrigemDaOrdem, PosicaoNaOrdem
from processo_seletivo.comissoes.application import comando_de_comissao, nao_encontrado
from processo_seletivo.comissoes.application.comissao import identificador
from processo_seletivo.editais.domain.recortes import exigir_recorte_operacional
from processo_seletivo.processos.models import Edital
from processo_seletivo.publicacoes.application.selectors import effective_version
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.sorteios.domain import chave as dominio_da_chave
from processo_seletivo.sorteios.domain import manifesto as dominio_do_manifesto
from processo_seletivo.sorteios.domain import metodo as dominio_do_metodo
from processo_seletivo.sorteios.domain import normalizacao, substituicao
from processo_seletivo.sorteios.models import OcorrenciaDaFonte, RelacaoDeHabilitados, Sorteio

CONSTITUIR = "SORTEIO_CONSTITUIR"
ATO = "sorteios:constituir"

# O que a `015` grava para quem recebe posição, e é o que o motor já entende (`calculo.py`).
# Reusar o valor mantém uma grafia só para o mesmo estado do motor; renomeá-lo seria mexer na `015`
# por causa da `021`. Ele **não** afirma habilitação no sentido do Edital — quem habilita é a
# análise documental, que nesta feature vem depois e é de outra capacidade (FR-064).
CONSEQUENCIA = "HABILITADA"


def constituir_sorteio(
    *,
    actor,
    processo_id,
    edital_id,
    relacao_id,
    ocorrencia_id,
    idempotency_key,
    correlation_id,
    sorteio_anterior_id=None,
    motivo_da_anulacao="",
):
    """Calcula a ordem e constitui o ato. Atômico e idempotente."""
    payload = {
        "edital": str(edital_id),
        "relacao": str(relacao_id),
        "ocorrencia": str(ocorrencia_id),
        "anterior": str(sorteio_anterior_id or ""),
        "motivo": (motivo_da_anulacao or "").strip(),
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
        edital = _edital_do_processo(ctx.processo, edital_id)
        relacao = _relacao(edital, relacao_id)
        # **A relação excedente já congelada não sorteia** (122, FR-3898; 9ª decisão do usuário).
        # Tirá-la dos botões não basta: ela é alcançável por chamada direta. A pergunta é feita à
        # versão vigente, e não à que a relação cita, porque o que se recusa é o ato de hoje.
        conteudo_vigente = effective_version(edital_id=edital.id, at=ctx.now).content
        exigir_recorte_operacional(
            conteudo_vigente,
            perfil_id=relacao.perfil_id,
            lista_id=relacao.lista_id,
        )
        from processo_seletivo.divulgacao.application.definitivas_da_etapa import (
            definitivas_da_relacao,
        )

        definitivas = definitivas_da_relacao(edital, conteudo_vigente, relacao)
        ocorrencia = _ocorrencia(ocorrencia_id)
        anterior = _anterior(edital, sorteio_anterior_id, motivo_da_anulacao, relacao, ocorrencia)

        # **O método vem antes de qualquer recusa sobre a ocorrência**, e a ordem é a correção de
        # um defeito: sem o método em mãos, não havia como perguntar se **esta** ocorrência é a
        # declarada — e a pergunta não era feita. O método vem da versão que a relação cita, e não
        # do conteúdo vigente: é o que faz a reprodução histórica valer, e o que impede uma
        # Retificação posterior de mudar, em silêncio, a regra sob a qual o certame se comprometeu
        # (FR-039, FR-067).
        metodo, _resumo = dominio_do_metodo.conferir_compromisso(
            relacao.versao.content,
            perfil_id=relacao.perfil_id,
            marco_id=relacao.marco_id,
            metodo_hash=relacao.metodo_hash,
        )
        _recusar_o_que_nao_pode_sortear(
            relacao,
            ocorrencia,
            metodo,
            vigente=dominio_do_metodo.metodo_declarado(
                conteudo_vigente, perfil_id=relacao.perfil_id, marco_id=relacao.marco_id
            ),
            na_anulacao=anterior is not None,
        )
        _recusar_ato_ja_existente(edital, relacao, ocorrencia, anterior)
        semente = normalizacao.normalizar(
            material_bruto=ocorrencia.material_bruto,
            regra=(metodo.get("normalization") or {}).get("rule", ""),
        )
        participantes = list(
            relacao.participantes.select_related("inscricao").order_by("numero_publico")
        )
        recorte = dominio_da_chave.recorte(perfil_id=relacao.perfil_id, lista_id=relacao.lista_id)
        chaves = dominio_da_chave.chaves(
            relation_hash=relacao.resumo,
            draw_scope_id=recorte,
            seed=semente,
            public_numbers=[p.numero_publico for p in participantes],
        )
        ordem = dominio_da_chave.ordenar(chaves)
        _recusar_ordem_incompleta(relacao, ordem)

        sorteio, ato = _gravar(
            actor=actor,
            now=ctx.now,
            edital=edital,
            relacao=relacao,
            ocorrencia=ocorrencia,
            metodo=metodo,
            semente=semente,
            participantes=participantes,
            chaves=chaves,
            ordem=ordem,
            anterior=anterior,
            motivo=(motivo_da_anulacao or "").strip(),
            definitivas=definitivas,
        )
        auditar(
            actor=actor,
            permissao=ctx.base.permissao,
            operation=CONSTITUIR,
            aggregate=sorteio,
            now=ctx.now,
            correlation_id=correlation_id,
            reason=(
                (motivo_da_anulacao or "").strip()
                or f"Sorteio constituído com {len(ordem)} participantes."
            ),
            idempotency_key=idempotency_key,
        )
        declarado = {
            "sorteio": str(sorteio.id),
            "ato": str(ato.id),
            "relacao": str(relacao.id),
            "quantidade": len(ordem),
            "semente": semente,
            "manifestoHash": sorteio.manifesto_hash,
        }
        ctx.concluir_sem_resultado(201, declarado)
        return declarado


def anular_sorteio(
    *,
    actor,
    processo_id,
    edital_id,
    sorteio_anterior_id,
    relacao_id,
    ocorrencia_id,
    motivo,
    idempotency_key,
    correlation_id,
):
    """Anular **é** constituir o sucessor, e não desfazer (FR-052, FR-053, FR-054).

    Não há comando de "refazer" porque não há o que refazer: o ato anterior permanece íntegro,
    legível e verificável, e o novo nasce de relação nova e ocorrência nova. Um comando que
    apagasse ou reexecutasse devolveria ao certame a repetição até o resultado agradar.
    """
    if not (motivo or "").strip():
        raise DomainError(
            "draw_annulment_reason_required",
            "A anulação exige motivo escrito: um sorteio anulado sem razão registrada seria um "
            "ato desfeito sem que ninguém respondesse por isso.",
            422,
            campo="motivo",
        )
    return constituir_sorteio(
        actor=actor,
        processo_id=processo_id,
        edital_id=edital_id,
        relacao_id=relacao_id,
        ocorrencia_id=ocorrencia_id,
        idempotency_key=idempotency_key,
        correlation_id=correlation_id,
        sorteio_anterior_id=sorteio_anterior_id,
        motivo_da_anulacao=motivo,
    )


def _recusar_o_que_nao_pode_sortear(relacao, ocorrencia, metodo, *, vigente, na_anulacao):
    if relacao.sucessoras.exists():
        raise DomainError(
            "relation_superseded",
            "Esta relação foi sucedida: o universo comprometido já não é este. O sorteio nasce da "
            "relação vigente.",
            409,
        )
    if ocorrencia.indisponivel:
        raise DomainError(
            "occurrence_unavailable",
            "A extração registrada é a de uma indisponibilidade. A regra publicada de "
            "substituição indica qual extração a substitui; observe aquela.",
            409,
        )
    # **A ocorrência tem de ser a que o Edital declarou** (FR-013, FR-017). Ela chegava por
    # identidade, e fonte e referência nunca eram comparadas com o método congelado: bastava passar
    # outro UUID para sortear com uma extração que ninguém publicou. A regra de substituição é a
    # única coisa que desloca essa referência, e ela é mecânica.
    indisponiveis = _indisponiveis(metodo)
    if not substituicao.admissivel(metodo, ocorrencia, indisponiveis):
        if substituicao.da_vez(vigente, _indisponiveis(vigente)) == (
            ocorrencia.fonte,
            ocorrencia.referencia,
        ):
            raise _recusa_por_retificacao(
                relacao,
                ocorrencia,
                metodo,
                esperada=substituicao.da_vez(metodo, indisponiveis),
                na_anulacao=na_anulacao,
            )
        esperada = substituicao.proxima_a_observar(metodo, indisponiveis)
        raise DomainError(
            "occurrence_not_declared",
            f"O Edital declara a extração {esperada!r} da fonte "
            f"{(metodo or {}).get('source')!r}, e esta é {ocorrencia.referencia!r} de "
            f"{ocorrencia.fonte!r}. A extração que fixa a semente é a declarada — ou a que a "
            "regra publicada de substituição põe no lugar dela, e essa também não se escolhe.",
            409,
        )
    if ocorrencia.ocorrida_nao_antes_de is None:
        # Sem saber **quando o evento externo aconteceu**, não há como afirmar que ele é posterior
        # ao congelamento: o instante da leitura é escolhido por quem lê (FR-016).
        raise DomainError(
            "occurrence_without_instant",
            "A fonte não informou quando esta extração aconteceu, e sem isso não é possível "
            "afirmar que ela é posterior ao congelamento da relação. Uma extração que o sistema "
            "não sabe datar não semeia sorteio.",
            409,
        )
    if ocorrencia.ocorrida_nao_antes_de <= relacao.publicada_em:
        # A semente **posterior** ao congelamento é a inversão que organiza a feature inteira: uma
        # ocorrência anterior significaria que o universo foi fechado sabendo o resultado.
        #
        # **A comparação é com o limite inferior da ocorrência, e não com a leitura.** Era com a
        # leitura, e a garantia era contornável: bastava congelar depois de ver a extração na
        # televisão e registrá-la em seguida. E o limite inferior é o que a fonte de fato publica —
        # uma data sem horário vale como o início daquele dia, e não como um horário inventado.
        #
        # **Os instantes saem no fuso da tela.** Formatados crus, saíam em UTC: a mensagem dizia
        # 03:00 e 14:20 sob uma tela que dizia 00:00 e 11:20, e quem lia concluía que a fonte
        # informara um horário (doc/achado-sorteio-com-extracao-no-dia-do-congelamento.md).
        raise _recusa_por_precedencia(relacao, ocorrencia)


def _indisponiveis(metodo):
    return set(
        OcorrenciaDaFonte.objects.filter(
            fonte=str((metodo or {}).get("source") or ""), indisponivel=True
        ).values_list("referencia", flat=True)
    )


def _recusa_por_retificacao(relacao, ocorrencia, metodo, *, esperada, na_anulacao):
    """A extração é a do Edital de hoje; a relação é que ficou presa à de antes (102, FR-2661).

    A frase geral dizia "o Edital declara a extração '6117'" a quem acabara de retificá-lo para o
    6128, e não dizia saída nenhuma (Edital 005/2027, 28/12). O código continua o mesmo: a regra não
    mudou, só o que se diz dela.

    **O primeiro passo é sempre retificar de novo**: a extração que chega aqui já aconteceu, e a
    relação nova, congelada agora, nasceria depois dela.

    **Menos na anulação**: o sucessor só aceita a relação que sucede diretamente a do sorteio
    anulado, e mandar suceder outra vez inutilizaria a que existe.
    """
    from processo_seletivo.sorteios.domain import viabilidade
    from processo_seletivo.sorteios.infrastructure.fontes import publica_so_a_data

    por_qual = (
        "de dia posterior ao congelamento da relação nova — se ela for congelada hoje, a partir de "
        f"{viabilidade.primeiro_dia_possivel(timezone.now()):%d/%m/%Y}"
        if publica_so_a_data(ocorrencia.fonte)
        else "que ainda não aconteceu"
    )
    o_que_houve = (
        f"A relação foi congelada em {timezone.localtime(relacao.publicada_em):%d/%m/%Y %H:%M} com "
        f"a extração {metodo.get('occurrence')} de {metodo.get('source')}, e uma Retificação "
        f"trocou a extração do Edital pela {ocorrencia.referencia} de {ocorrencia.fonte}. Uma "
        "relação congelada não acompanha Retificações"
    )
    if na_anulacao:
        qual = f"a {esperada[1]} de {esperada[0]}" if esperada else "a que ela comprometeu"
        return DomainError(
            "occurrence_not_declared",
            f"{o_que_houve}: para anular com ela, a extração precisa ser {qual}. Publicar outra "
            "relação não resolve, porque a anulação só aceita a que sucede diretamente a do "
            "sorteio anulado.",
            409,
        )
    return DomainError(
        "occurrence_not_declared",
        f"{o_que_houve}, e os números da extração nova já foram "
        "obtidos: ela também não serve para uma relação congelada agora. Para sortear, nesta "
        f"ordem: (1) retifique o Edital de novo, trocando a extração por uma {por_qual}; "
        "(2) publique a relação nova, sucedendo esta; (3) só depois observe a nova extração e "
        "realize o sorteio.",
        409,
    )


def _recusa_por_precedencia(relacao, ocorrencia):
    """A recusa, escrita para quem está conduzindo o sorteio ao vivo (102, FR-2662, FR-2663).

    **O que aconteceu, por que, e o que fazer — nessa ordem, e com datas.** A primeira versão dizia
    "não é possível afirmar que a ocorrência aconteceu depois do congelamento" e falava de
    "compromisso do universo"; a saída vinha na quinta frase, depois de quem lê ao vivo já ter
    parado. E "uma extração de dia posterior" obrigava a fazer a conta: a data vem pronta.

    **A saída tem dois atos, e a ordem importa** (D-004). A relação congelada lê o método da versão
    que ela cita, e não o vigente: retificar sem suceder deixa a relação presa à extração antiga, e
    suceder sem retificar congela ainda mais tarde diante dela.
    """
    from processo_seletivo.sorteios.domain import viabilidade
    from processo_seletivo.sorteios.infrastructure.fontes import publica_so_a_data

    fonte = ocorrencia.fonte
    congelada = f"{timezone.localtime(relacao.publicada_em):%d/%m/%Y %H:%M}"
    limite = timezone.localtime(ocorrencia.ocorrida_nao_antes_de)
    extracao = f"a extração {ocorrencia.referencia} de {fonte}"
    if publica_so_a_data(fonte):
        o_que_houve = (
            f"A relação foi congelada em {congelada}, e {extracao} só pode ser datada a partir de "
            f"{limite:%d/%m/%Y %H:%M}: essa fonte publica a data da extração, sem o horário."
        )
        dia = (
            ", trocando a extração por uma de dia posterior ao congelamento da relação nova — se "
            "ela for congelada hoje, a partir de "
            f"{viabilidade.primeiro_dia_possivel(timezone.now()):%d/%m/%Y}"
        )
    else:
        o_que_houve = (
            f"A relação foi congelada em {congelada}, e a fonte situa {extracao} a partir de "
            f"{limite:%d/%m/%Y %H:%M}, antes disso."
        )
        dia = ", trocando a extração por uma posterior ao congelamento da relação nova"
    return DomainError(
        "occurrence_precedes_freeze",
        f"{o_que_houve} O sorteio só vale com extração posterior ao congelamento: é o que prova "
        "que a lista foi fechada sem conhecer o resultado. Para sortear, nesta ordem: "
        f"(1) retifique o Edital{dia}; (2) publique a relação nova, sucedendo esta; (3) observe a "
        "nova extração e realize o sorteio. Publicar a relação nova sem retificar antes não "
        "resolve.",
        409,
    )


def _recusar_ato_ja_existente(edital, relacao, ocorrencia, anterior):
    """A unicidade da FR-031, dita **antes** da escrita e em português.

    **A trava é que torna esta checagem suficiente.** `comando_de_comissao` toma `select_for_update`
    sobre o Processo antes de ceder o contexto, de modo que dois pedidos concorrentes não chegam
    aqui ao mesmo tempo: o segundo espera, entra depois do commit do primeiro, e enxerga o ato que
    ele criou. É por isso que a concorrência produz exatamente um ato **com uma recusa legível**, e
    não com uma violação de constraint no meio da transação.

    As constraints continuam sendo a garantia — elas valem para quem escreva por fora do comando —,
    e a ordem em que elas disparariam é justamente o problema que esta função resolve: o
    `AtoDeOrdenacao` é gravado primeiro, e `uq_ato_raiz_por_marco` falaria antes da
    `uq_sorteio_raiz`, devolvendo à tela o nome de uma constraint em vez do motivo.
    """
    if anterior is not None:
        # O sucessor nasce de relação nova e ocorrência nova, e a unicidade dele é a de sucessão —
        # `uq_sorteio_sucessor_unico` —, não a de raiz.
        return
    ja_sorteado = Sorteio.objects.filter(
        relacao=relacao, ocorrencia=ocorrencia, sorteio_anterior__isnull=True
    ).first()
    if ja_sorteado is not None:
        raise DomainError(
            "draw_already_constituted",
            "Já existe um sorteio para esta relação e esta extração. Recalcular a ordem é livre "
            "e qualquer pessoa pode fazê-lo; emitir outro ato não.",
            409,
        )
    ato_vigente = AtoDeOrdenacao.objects.filter(
        edital=edital,
        perfil_id=relacao.perfil_id,
        marco_id=relacao.marco_id,
        lista_id=relacao.lista_id,
        ato_anterior__isnull=True,
    ).first()
    if ato_vigente is not None:
        raise DomainError(
            "ordering_act_already_exists",
            "Este recorte já tem ato de ordenação raiz. Um sorteio novo para ele nasce como "
            "sucessor, com o motivo da anulação do anterior.",
            409,
        )


def _recusar_ordem_incompleta(relacao, ordem):
    """A ordem cobre **todos**, e não é truncada pelo número de vagas (FR-025)."""
    if len(ordem) != relacao.quantidade:
        raise DomainError(
            "draw_order_incomplete",
            f"A ordem cobriria {len(ordem)} de {relacao.quantidade} participantes. A ordem do "
            "sorteio alcança todos os participantes da relação, e nunca só os que caberiam nas "
            "vagas.",
            422,
        )


def _gravar(
    *,
    actor,
    now,
    edital,
    relacao,
    ocorrencia,
    metodo,
    semente,
    participantes,
    chaves,
    ordem,
    anterior,
    motivo,
    definitivas,
):
    por_numero = {p.numero_publico: p for p in participantes}
    ato = AtoDeOrdenacao.objects.create(
        edital=edital,
        perfil_id=relacao.perfil_id,
        marco_id=relacao.marco_id,
        lista_id=relacao.lista_id,
        origem=OrigemDaOrdem.SORTEIO,
        versao=relacao.versao,
        ato_anterior=anterior.ato if anterior is not None else None,
        motivo_da_sucessao=motivo,
        # As quatro identidades e `stageResults` são exigência da trigger de proveniência; a
        # proveniência do sorteio vem junto, e é a chave `origem` que a leitura usa para despachar.
        universo={
            "editalId": str(edital.id),
            "profileId": str(relacao.perfil_id),
            "milestoneId": str(relacao.marco_id),
            "versionId": str(relacao.versao_id),
            "stageResults": [],
            "origem": OrigemDaOrdem.SORTEIO.value,
            "relacaoId": str(relacao.id),
            "relationHash": relacao.resumo,
            "quantidade": relacao.quantidade,
            **({"publicacoesDefinitivasDasEtapas": definitivas} if definitivas else {}),
        },
        emitido_por=actor.subject,
        emitido_em=now,
    )
    PosicaoNaOrdem.objects.bulk_create(
        [
            PosicaoNaOrdem(
                ato=ato,
                inscricao=por_numero[numero].inscricao,
                posicao=posicao,
                # Sorteio não pontua: não há grandeza a afirmar, e escrever zero afirmaria uma.
                pontuacao_combinada=None,
                modalidade_id=por_numero[numero].inscricao.modality_id,
                consequencia=CONSEQUENCIA,
                motivo="",
                # A ordem é total: o desempate por número público não deixa empate residual.
                empate_residual=False,
                desempate=[],
            )
            for posicao, numero in enumerate(ordem, start=1)
        ]
    )
    # **O resumo do manifesto nasce com o sorteio, e não depois dele.** O agregado é append-only
    # nas três camadas — `save` recusa, a trigger recusa, o privilégio não existe —, então não há
    # segunda gravação a fazer. Derivar antes de salvar é o que torna a proveniência completa desde
    # o primeiro instante, em vez de existir uma janela em que o sorteio existe sem o seu pacote.
    sorteio = Sorteio(
        edital=edital,
        perfil_id=relacao.perfil_id,
        marco_id=relacao.marco_id,
        lista_id=relacao.lista_id,
        relacao=relacao,
        ocorrencia=ocorrencia,
        metodo_hash=relacao.metodo_hash,
        semente_normalizada=semente,
        ato=ato,
        executado_em=now,
        executado_por=actor.subject,
        sorteio_anterior=anterior,
        motivo_da_anulacao=motivo,
    )
    sorteio.manifesto_hash = dominio_do_manifesto.resumo_do_manifesto(
        dominio_do_manifesto.derivar(
            sorteio=sorteio, relacao=relacao, metodo=metodo, chaves=chaves, ordem=ordem
        )
    )
    # Sem `try`: a recusa legível já aconteceu em `_recusar_ato_ja_existente`, sob a trava do
    # comando. Uma violação de constraint **aqui** significaria que alguém escreveu por fora, e
    # abafá-la numa mensagem amigável esconderia exatamente o que precisa aparecer.
    sorteio.save()
    return sorteio, ato


def _relacao(edital, relacao_id):
    relacao = (
        RelacaoDeHabilitados.objects.filter(pk=identificador(relacao_id), edital=edital)
        .select_related("versao")
        .first()
    )
    if relacao is None:
        raise nao_encontrado()
    return relacao


def _ocorrencia(ocorrencia_id):
    ocorrencia = OcorrenciaDaFonte.objects.filter(pk=identificador(ocorrencia_id)).first()
    if ocorrencia is None:
        raise nao_encontrado()
    return ocorrencia


def _anterior(edital, sorteio_anterior_id, motivo, relacao, ocorrencia):
    """O sorteio que este sucede — e as cinco coerências que a sucessão exige (FR-053, FR-054).

    **A verificação era só "pertence ao mesmo Edital"**, e isso deixava passar exatamente o que a
    FR-052 proíbe: encadear um "sucessor" com a mesma relação e a mesma ocorrência é refazer o
    sorteio com os mesmos insumos, com outro nome. Também deixava encadear atos de recortes
    diferentes, o que produziria uma cadeia que não é cadeia de nada.
    """
    if not sorteio_anterior_id:
        return None
    anterior = Sorteio.objects.filter(pk=identificador(sorteio_anterior_id), edital=edital).first()
    if anterior is None:
        raise nao_encontrado()
    if not (motivo or "").strip():
        raise DomainError(
            "draw_annulment_reason_required",
            "O sorteio sucessor exige o motivo da anulação do anterior.",
            422,
            campo="motivo",
        )
    if anterior.sucessores.exists():
        raise DomainError(
            "draw_already_superseded",
            "Este sorteio já foi anulado por um sucessor. A cadeia é linear: anula-se o vigente.",
            409,
        )
    if (
        str(anterior.perfil_id) != str(relacao.perfil_id)
        or str(anterior.marco_id) != str(relacao.marco_id)
        or str(anterior.lista_id or "") != str(relacao.lista_id or "")
    ):
        raise DomainError(
            "draw_succession_across_scopes",
            "O sorteio sucessor é do mesmo recorte que o anulado. Encadear recortes diferentes "
            "produziria uma cadeia que não descreve certame nenhum.",
            409,
        )
    if str(anterior.relacao_id) == str(relacao.id):
        raise DomainError(
            "draw_succession_reuses_relation",
            "O sorteio sucessor nasce de relação **nova**: reusar a relação anulada seria refazer "
            "o sorteio sobre o mesmo universo, que é o 'executar de novo' que não existe.",
            409,
        )
    if str(anterior.ocorrencia_id) == str(ocorrencia.id):
        raise DomainError(
            "draw_succession_reuses_occurrence",
            "O sorteio sucessor nasce de extração **nova**: reusar a semente do ato anulado "
            "produziria a mesma ordem, com outro número de ato.",
            409,
        )
    if str(getattr(relacao.relacao_anterior, "id", "")) != str(anterior.relacao_id):
        raise DomainError(
            "draw_succession_relation_not_linked",
            "A relação do sucessor precisa suceder diretamente a do sorteio anulado. Uma relação "
            "de outra cadeia deixaria o universo do sucessor sem ligação com o que se anulou.",
            409,
        )
    return anterior


def _edital_do_processo(processo, edital_id):
    edital = Edital.objects.filter(
        pk=identificador(edital_id),
        processo=processo,
        institution_scope=processo.institution_scope,
    ).first()
    if edital is None:
        raise nao_encontrado()
    return edital


__all__ = ["ATO", "CONSTITUIR", "anular_sorteio", "constituir_sorteio"]
