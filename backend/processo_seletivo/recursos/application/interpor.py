"""Interpor recurso: o ato do candidato, e as quatro recusas que o antecedem.

**Uma capacidade, dois objetos atacáveis** (D-001). Publicação de marco e `ResultadoEtapa` do par
percorrem o **mesmo** fluxo e produzem a mesma espécie de peça: o que muda é qual identidade a peça
nomeia. Construir dois fluxos duplicaria a máquina inteira para variar um campo.

**A titularidade é a porta, e a recusa é 404** — nunca 403. Dizer "existe, mas não é seu" já
entrega que existe, e é o contrato que `exigir_titularidade` já sustenta em todo o portal.

**A janela é gravada, e não recalculada depois.** A peça registra se havia prazo computável e qual
era: recalcular na leitura responderia com a norma de hoje sobre um ato de ontem (FR-024).

A idempotência é a do projeto — a mesma `reserve`/`finish` que a submissão da inscrição usa, com o
`Actor` sem permissão alguma que `ator_do_candidato` monta. O duplo clique reserva a mesma chave e
devolve a mesma peça; a unicidade persistente por titular × objeto é a segunda barreira, e é ela
que responde se duas requisições escaparem por caminhos diferentes (FR-010, FR-011).
"""

import uuid

from django.db import IntegrityError, transaction
from django.utils import timezone

from processo_seletivo.inscricoes.application.rascunho import ator_do_candidato
from processo_seletivo.inscricoes.domain.titularidade import exigir_titularidade
from processo_seletivo.publicacoes.application.selectors import selecao_publica
from processo_seletivo.recursos.domain import protocolo as protocolo_do_recurso
from processo_seletivo.recursos.models import Recurso
from processo_seletivo.resultados.application.selectors import resultados_visiveis
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.application.commands import command_context
from processo_seletivo.shared.idempotency import finish, reserve
from processo_seletivo.shared.leitura_unica import uma_vez

OPERACAO = "recurso:interpor"

PECA_SEM_FUNDAMENTO = "Recurso sem fundamentação não é peça: escreva a razão da sua contestação."
OBJETO_SUPERADO = (
    "O que você está contestando deixou de ser o vigente enquanto esta página estava aberta. "
    "Abra o resultado atual e, se ainda quiser recorrer, interponha sobre ele."
)
JA_INTERPOSTO = "Você já recorreu deste mesmo resultado, pelo recurso {protocolo}."


def interpor(
    *,
    identidade,
    inscricao,
    publicacao=None,
    resultado=None,
    fundamentacao,
    assinatura_do_objeto,
    idempotency_key,
    correlation_id="",
):
    """Grava a peça, ou recusa antes de gravar coisa alguma.

    `assinatura_do_objeto` é a identidade do que a tela apresentou. Divergência entre o lido e o
    vigente recusa em vez de interpor: quem clicou "recorrer" numa página aberta há dez minutos
    pode estar contestando um ato que já foi sucedido, e a peça nasceria contra o objeto errado
    (FR-009).
    """
    exigir_titularidade(inscricao, identidade)
    if (publicacao is None) == (resultado is None):
        raise DomainError("not_found", "Recurso não encontrado.", 404)
    if not (fundamentacao or "").strip():
        raise DomainError("appeal_reason_required", PECA_SEM_FUNDAMENTO, 422)

    ator = ator_do_candidato(identidade, inscricao.edital)
    with command_context() as agora:
        # **A interposição serializa com a publicação definitiva** (spec §concorrência).
        # Sem este bloqueio, a aferição de definitividade lê "zero recursos pendentes" enquanto uma
        # interposição é gravada na transação vizinha, e as duas confirmam: nasce um resultado
        # definitivo com recurso pendente dentro dele — que é exatamente o defeito que o E2E17-005
        # registrou, agora por corrida em vez de por seletor livre.
        #
        # O ponto de bloqueio é o `ProcessoSeletivo`, o mesmo que emitir, publicar e consolidar já
        # travam. Travar em outro lugar criaria uma segunda ordem de bloqueio, que é como nascem os
        # *deadlocks* entre comandos que hoje convivem.
        _travar_o_processo(inscricao, ator)
        from processo_seletivo.coincidencias.application.divergencias import RECURSO
        from processo_seletivo.coincidencias.application.participacao import (
            exigir_inscricao_efetiva,
        )

        # **O recurso não espera o fim do período de inscrições** (193, revisão do #625). Ele
        # parte de um Resultado já publicado, e o prazo dele corre: uma Retificação que reabrisse
        # as inscrições depois do Resultado faria o prazo vencer sem que o candidato pudesse
        # recorrer. O caso de CPF pendente continua recusando.
        exigir_inscricao_efetiva(
            inscricao=inscricao,
            instante=agora,
            operacao="interpor recurso",
            ator=ator,
            cadeia=RECURSO,
            exigir_periodo=False,
        )
        reserva = reserve(
            actor=ator,
            operation=f"{OPERACAO}:{inscricao.pk}",
            key=idempotency_key,
            payload={
                "fundamentacao": fundamentacao,
                # **O pedido inteiro, e não só a razão** (FR-098). Sem o objeto na reserva, a mesma
                # chave usada contra outro Resultado devolveria a primeira peça em vez de conflitar
                # — e quem recorreu de duas coisas receberia o protocolo de uma só, sem saber.
                "objeto": str(getattr(publicacao or resultado, "pk", "")),
                "tipo": "publicacao" if publicacao is not None else "resultado",
            },
        )
        if reserva.result_id:
            return Recurso.objects.get(pk=reserva.result_id)

        alvo = publicacao or resultado
        if str(alvo.pk) != str(assinatura_do_objeto):
            raise DomainError("appeal_target_superseded", OBJETO_SUPERADO, 409)
        _recusar_se_superado(publicacao, resultado)
        _recusar_se_invisivel(inscricao, resultado)
        _recusar_se_repetido(inscricao, publicacao, resultado)

        versao = selecao_publica(edital_id=inscricao.edital_id)
        abriu, fecha = _janela(inscricao, publicacao, resultado, agora)
        desfecho_publicado = _desfecho_publicado_na_preliminar(resultado) if resultado else None
        peca = _gravar(
            protocolo=protocolo_do_recurso.gerar(agora.year),
            inscricao=inscricao,
            interposto_por=identidade.subject,
            interposto_em=agora,
            fundamentacao=fundamentacao.strip(),
            publicacao_atacada=publicacao,
            resultado_atacado=resultado,
            desfecho_publicado_da_etapa=desfecho_publicado,
            versao=versao,
            # **Gravada, e não recalculada depois** (FR-024). Recalcular na leitura responderia
            # com a norma de hoje sobre um ato de ontem. Os dois vêm sempre preenchidos desde a
            # `209` (FR-11321): sem prazo que o sistema saiba contar, `_janela` recusa antes. As
            # colunas continuam admitindo vazio pelas peças anteriores, e só por elas.
            janela_abriu_em=abriu,
            janela_fecha_em=fecha,
        )
        _auditar(ator, peca, agora, correlation_id, idempotency_key)
        finish(reserva, peca, 201)
        return peca


def _gravar(**campos):
    """A gravação e a **segunda** barreira da unicidade — a que responde sob concorrência.

    Cobertura dupla, e deliberada, como em `publicar_resultado`: a idempotência responde ao
    **mesmo** pedido repetido, e `_recusar_se_repetido` escreve a mensagem que nomeia o protocolo.
    A constraint parcial responde a **dois pedidos distintos** que atravessaram a leitura prévia
    ao mesmo tempo —
    duas abas, duas chaves —, e sem esta tradução essa corrida viraria erro 500 numa tela de
    candidato (FR-011, FR-098).
    """
    try:
        with transaction.atomic():
            return Recurso.objects.create(**campos)
    except IntegrityError as exc:
        anterior = Recurso.objects.filter(
            inscricao=campos["inscricao"],
            publicacao_atacada=campos["publicacao_atacada"],
            resultado_atacado=campos["resultado_atacado"],
        ).first()
        protocolo = anterior.protocolo if anterior is not None else ""
        raise DomainError(
            "appeal_already_filed", JA_INTERPOSTO.format(protocolo=protocolo), 409
        ) from exc


NAO_PREVISTO = "appeal_not_provided"

NAO_ADMITE = (
    "O Edital não prevê recurso contra este resultado pelo sistema. Se você discorda do que foi "
    "decidido, procure a comissão do certame."
)

# **Não é a negativa** (209, FR-11322): nenhum prazo corre agora, e pode vir a correr — o marco
# que admite recurso contra esta Etapa ainda não divulgou resultado. Dizer "o Edital não prevê"
# aqui seria falso.
SEM_PRAZO_ABERTO = (
    "Não há prazo de recurso aberto para este resultado agora. O prazo é contado da divulgação do "
    "resultado, conforme o Edital; acompanhe as publicações do certame."
)

FORA_DO_PRAZO = (
    "O prazo para recorrer deste resultado encerrou-se em {fecha}. Ele foi de {dias} dias "
    "corridos, contados da divulgação de {abre}, conforme o Edital."
)


def _janelas_pertinentes(inscricao, publicacao, resultado, agora):
    """As janelas que alcançam o objeto, e se todas negam. O instante não muda a resposta."""
    return _janelas_do_objeto(inscricao, publicacao, resultado)


@uma_vez
def _janelas_do_objeto(inscricao, publicacao, resultado):
    """As janelas abertas ou fechadas que alcançam este objeto, na versão que o ato citou.

    **Vários marcos podem enumerar a mesma Etapa** (FR-027), e a interposição contra o
    `ResultadoEtapa` é possível enquanto **qualquer** uma delas estiver aberta: prazo que restringe
    direito interpreta-se a favor de quem recorre. Contra a publicação, a janela é a daquele marco,
    e só.

    **A janela de ato divulgado é a da versão que o ato citou, salvo o que a vigente concede**
    (RC-121, decisão de 28/09): a declaração — se admite, e por quanto — sai de
    `declaracao_aplicavel`, e a Retificação que encurta ou retira não alcança o ato já divulgado.
    O vigente continua dizendo **quais** marcos enumeram a Etapa, que é estrutura e não se
    retifica, e a negativa do marco que ainda não divulgou nada, onde não há ato a citar.

    **O marco sem resposta conta como o que nega** (209, FR-11320): `admite_recurso` responde
    `False` para a ausência, e é daqui que a interposição, a oferta da ação e o parecer a herdam.
    """
    from processo_seletivo.comissoes.domain.etapas import conteudo_vigente
    from processo_seletivo.divulgacao.application.selectors import vigente_do_marco
    from processo_seletivo.recursos.application.selectors import (
        conteudo_citado,
        janela_da_publicacao_divulgada,
    )
    from processo_seletivo.recursos.domain.janela import (
        admite_recurso,
        declaracao_aplicavel,
        declaracao_do_marco,
    )
    from processo_seletivo.resultados.domain import efeito as efeito_do_desfecho

    edital = inscricao.edital
    conteudo = conteudo_vigente(edital)
    if publicacao is None and resultado is not None:
        etapa = next(
            (
                item
                for item in conteudo.get("stages") or []
                if str(item["id"]) == str(resultado.etapa_id)
            ),
            {},
        )
        # **O prazo é o da primeira preliminar que publicou este resultado** (185, FR-8716, D-008).
        # A correção que só o republica não reabre o recurso; o resultado que ela publica pela
        # primeira vez tem o prazo dela. O desfecho que o recurso cita continua o da última.
        desfecho = _desfecho_publicado_na_preliminar(resultado, primeira=True)
        if desfecho or etapa.get("ownResultPublication") is True:
            from processo_seletivo.divulgacao.application.etapas import janela_de_recurso

            preliminar = desfecho.publicacao if desfecho else None
            return ([janela_de_recurso(preliminar)], False) if preliminar else ([], True)
    if publicacao is not None:
        marcos = [str(publicacao.marco_id)]
    else:
        # Os marcos que **leem** a Etapa, e não só os que a enumeram (164, FR-7032): a Etapa
        # restrita nunca é enumerada, e o prazo do Resultado dela é o do marco cuja ordem o leu.
        etapas = {str(item.get("id")): item for item in conteudo.get("stages") or []}
        marcos = [
            str(marco.get("id"))
            for perfil in conteudo.get("profiles") or []
            if str(perfil.get("id")) == str(inscricao.profile_id)
            for marco in perfil.get("classificationMilestones") or []
            if str(resultado.etapa_id) in efeito_do_desfecho.etapas_lidas_pelo_marco(marco, etapas)
        ]
        if not marcos:
            marcos = _marcos_que_divulgaram_a_etapa(inscricao, resultado)

    janelas, negados = [], []
    for marco_id in marcos:
        # **Contra a publicação, a conta é a mesma que a página pública diz** (047, `FR-769`): uma
        # função só, para que a data anunciada ao público e a data aplicada a quem recorre não
        # possam divergir. Contra o Resultado da Etapa, o prazo é o da publicação vigente do marco,
        # e pela mesma função.
        divulgada = (
            publicacao
            if publicacao is not None
            else vigente_do_marco(edital=edital, marco_id=marco_id)
        )
        citado = conteudo_citado(divulgada) if divulgada is not None else conteudo
        declaracao = declaracao_aplicavel(
            declaracao_do_marco(citado, marco_id), declaracao_do_marco(conteudo, marco_id)
        )
        negados.append(not admite_recurso(declaracao))
        computada = (
            janela_da_publicacao_divulgada(divulgada, conteudo=citado, vigente=conteudo)
            if divulgada is not None
            else None
        )
        if computada is not None:
            janelas.append(computada)
    if resultado is not None and publicacao is None:
        _janela_da_publicacao_das_inscricoes(edital, resultado, janelas, negados)
    return janelas, bool(negados) and all(negados)


def _marcos_que_divulgaram_a_etapa(inscricao, resultado):
    """Os marcos que leem a Etapa **na versão que a divulgação vigente deles citou**.

    Só quando o conteúdo vigente não tem marco nenhum lendo a Etapa — o marco que uma Retificação
    removeu depois de divulgar. O Resultado continua visível ao titular, porque a visibilidade lê a
    versão citada (`resultados_visiveis`), e a divulgação continua valendo com o prazo que citou.
    Até a `209` o caso passava sem ser visto: sem marco não havia janela, e a peça nascia sem
    prazo. Com a recusa do recurso sem prazo (FR-11321), o candidato seria recusado **dentro** do
    prazo que o ato divulgado lhe deu. Achado da revisão do PR da `209`.

    Uma consulta, e só neste caso: o caminho comum não a paga.
    """
    from processo_seletivo.divulgacao.models import PublicacaoResultado
    from processo_seletivo.recursos.application.selectors import conteudos_citados
    from processo_seletivo.resultados.domain import efeito as efeito_do_desfecho

    publicacoes = list(
        PublicacaoResultado.objects.filter(
            edital_id=inscricao.edital_id,
            perfil_id=inscricao.profile_id,
            sucessoras__isnull=True,
        ).only("ato_id", "marco_id")
    )
    citados = conteudos_citados(publicacoes) if publicacoes else {}
    achados = []
    for publicacao in publicacoes:
        citado = citados.get(publicacao.ato_id) or {}
        etapas = {str(item.get("id")): item for item in citado.get("stages") or []}
        for perfil in citado.get("profiles") or []:
            if str(perfil.get("id")) != str(inscricao.profile_id):
                continue
            for marco in perfil.get("classificationMilestones") or []:
                if str(marco.get("id")) == str(publicacao.marco_id) and str(
                    resultado.etapa_id
                ) in efeito_do_desfecho.etapas_lidas_pelo_marco(marco, etapas):
                    achados.append(str(publicacao.marco_id))
    return list(dict.fromkeys(achados))


def _desfecho_publicado_na_preliminar(resultado, *, primeira=False):
    from processo_seletivo.divulgacao.models import DesfechoPublicadoDaEtapa, PublicacaoDaEtapa

    ordem = ("publicacao__publicado_em", "publicacao_id")
    return (
        DesfechoPublicadoDaEtapa.objects.filter(
            resultado=resultado,
            publicacao__natureza=PublicacaoDaEtapa.Natureza.PRELIMINAR,
        )
        .select_related("publicacao")
        .order_by(*(ordem if primeira else [f"-{campo}" for campo in ordem]))
        .first()
    )


def _das_levas(edital, etapa_id, resultados, preliminares):
    """`{resultado: ato}`, com o primeiro preliminar que publicou cada resultado, preferindo o que
    abriu prazo; `None` fora da análise que o corte alimenta."""
    from processo_seletivo.comissoes.domain.etapas import conteudo_vigente
    from processo_seletivo.divulgacao.application.inscricoes import analise_pelo_corte
    from processo_seletivo.divulgacao.models import InscricaoNaPublicacao

    if not analise_pelo_corte(edital, conteudo_vigente(edital), etapa_id):
        return None
    em = {}
    for resultado, ato in InscricaoNaPublicacao.objects.filter(
        publicacao__in=preliminares, resultado_id__in=resultados
    ).values_list("resultado_id", "publicacao_id"):
        em.setdefault(resultado, set()).add(ato)
    levas = {}
    for resultado, publicados in em.items():
        dela = [ato for ato in preliminares if ato.pk in publicados]
        levas[resultado] = next((ato for ato in dela if ato.admite_recurso), dela[0])
    return levas


def _da_leva(edital, resultado, preliminares):
    if len(preliminares) < 2:
        return None
    levas = _das_levas(edital, resultado.etapa_id, [resultado.pk], preliminares)
    return (levas or {}).get(resultado.pk)


def prazos_da_analise(edital, etapa_id, resultados):
    """Até quando se recorre destes resultados da análise das inscrições (148), um por ato.

    **A mesma regra da interposição, para quem espera o prazo de várias pessoas** (155, FR-6306): o
    da leva de cada uma, ou, na análise que não segue o corte, o do último preliminar. O resultado
    que nenhum ato publicou não tem prazo a contar, e o de outra leva não é o dele.
    """
    from processo_seletivo.divulgacao.models import PublicacaoDasInscricoes

    preliminares = list(
        PublicacaoDasInscricoes.objects.filter(
            edital=edital, etapa_id=etapa_id, natureza="PRELIMINAR"
        )
        .defer("documento", "conteudo_publico")
        .order_by("publicado_em")
    )
    if not preliminares:
        return []
    levas = _das_levas(edital, etapa_id, resultados, preliminares)
    atos = [preliminares[-1]] if levas is None else levas.values()
    return [ato.recurso_ate for ato in atos if ato.admite_recurso and ato.recurso_ate]


def _janela_da_publicacao_das_inscricoes(edital, resultado, janelas, negados):
    """A janela do resultado preliminar da análise das inscrições, quando é desta Etapa (148).

    **Soma-se às dos marcos**, e não as substitui (FR-5417): a Etapa de análise raramente está num
    marco, mas se estiver vale a mais generosa, que é o que esta função já aplica entre marcos.

    O prazo é o do **último** preliminar da cadeia — a correção que republica o preliminar declara
    o seu. Declarado "não prevê recurso", é negativa; homologação publicada sem preliminar algum
    também é: o Edital não abriu prazo contra a análise, e a homologação é definitiva. Sem ato que
    publique a Etapa, nada se acrescenta, e o comportamento de antes continua.

    **Na análise que segue as chamadas, o prazo é o da leva da pessoa** (148, D-007, revista em
    27/12/2026): o do primeiro preliminar que publicou este resultado abrindo prazo. Cada leva
    republica as anteriores, e o prazo da nova reabriria, encurtaria ou fecharia o delas — a mesma
    razão da FR-8716 da `185`.
    """
    from processo_seletivo.divulgacao.models import PublicacaoDasInscricoes

    atos = list(
        PublicacaoDasInscricoes.objects.filter(edital=edital, etapa_id=resultado.etapa_id)
        .order_by("publicado_em")
        .only("natureza", "admite_recurso", "recurso_ate", "publicado_em")
    )
    if not atos:
        return
    preliminares = [ato for ato in atos if ato.natureza == "PRELIMINAR"]
    if preliminares:
        ultimo = _da_leva(edital, resultado, preliminares) or preliminares[-1]
        if ultimo.admite_recurso and ultimo.recurso_ate is not None:
            janelas.append((ultimo.publicado_em, ultimo.recurso_ate))
            negados.append(False)
        else:
            negados.append(True)
        return
    negados.append(True)


def _janela(inscricao, publicacao, resultado, agora):
    """A janela que se grava na peça — e a recusa quando nenhuma está aberta.

    **Sem prazo que o sistema saiba contar, não se interpõe** (209, FR-11321, D-004). Até a `209`,
    nenhuma janela declarada devolvia `(None, None)` e a interposição seguia — sem prazo, contra o
    preliminar, contra o definitivo e depois do encerramento (018, FR-028). Era a regra, e não um
    defeito; o defeito era ela ser o padrão da tela.
    """
    janelas, so_negativas = _janelas_pertinentes(inscricao, publicacao, resultado, agora)
    if so_negativas:
        # **`admits: false` é norma** (FR-113), e o marco sem resposta é lido como ela (209,
        # FR-11320): os dois recusam, pela mesma razão — "cabe recurso para sempre" não é o que
        # Edital nenhum publicou.
        #
        # **Código próprio, e não o da janela encerrada**: um só obrigaria quem recebe a ler a
        # mensagem para distinguir "chegue mais cedo" de "não é por aqui", e as duas orientações são
        # opostas. A recusa nomeia a norma, porque é ela que a pessoa tem direito de conferir.
        raise DomainError(NAO_PREVISTO, NAO_ADMITE, 422)
    if not janelas:
        raise DomainError(NAO_PREVISTO, SEM_PRAZO_ABERTO, 422)

    abertas = [(abre, fecha) for abre, fecha in janelas if agora <= fecha]
    if abertas:
        # A mais generosa entre as abertas: prazo que restringe direito interpreta-se a favor de
        # quem recorre, e é o que a FR-027 manda fazer quando dois marcos alcançam a mesma Etapa.
        return max(abertas, key=lambda par: par[1])

    abre, fecha = max(janelas, key=lambda par: par[1])
    dias = (fecha.date() - abre.astimezone(fecha.tzinfo).date()).days
    raise DomainError(
        "appeal_window_closed",
        FORA_DO_PRAZO.format(fecha=_instante(fecha), dias=dias, abre=_data(abre)),
        422,
    )


def _data(momento):
    from processo_seletivo.shared.tempo import ZONA

    return momento.astimezone(ZONA).strftime("%d/%m/%Y")


def _instante(momento):
    """O encerramento com a hora, como a recusa irmã da definitividade já escreve.

    **A abertura é data; o encerramento é instante**, e a assimetria é do que cada um responde. A
    abertura diz de quando o prazo correu — a hora ali é ruído, porque ninguém precisava agir
    naquele minuto. O encerramento diz até quando, e a janela fecha às 23h59: quem enviou às 23h50
    do próprio dia leria uma data igual à de hoje e não entenderia por que foi recusado (FR-024).
    """
    from processo_seletivo.shared.tempo import ZONA

    return momento.astimezone(ZONA).strftime("%d/%m/%Y às %Hh%M")


def _travar_o_processo(inscricao, ator):
    """Bloqueia o Processo do Edital da Inscrição, e devolve-o.

    O escopo institucional entra no filtro porque o `Actor` do candidato o carrega — e porque
    encontrar o Processo de outra unidade aqui seria alcançar o que a autorização não alcança.
    """
    from processo_seletivo.processos.models import ProcessoSeletivo

    processo = (
        ProcessoSeletivo.objects.select_for_update()
        .filter(pk=inscricao.edital.processo_id, institution_scope=ator.institution_scope)
        .first()
    )
    if processo is None:
        raise DomainError("not_found", "Recurso não encontrado.", 404)
    return processo


def _recusar_se_superado(publicacao, resultado):
    """O objeto atacado precisa ser o **vigente** — a peça não nasce contra história.

    Recorrer de um ato já sucedido não é contestação: é contestar o que a instituição já corrigiu.
    O caminho é o objeto vigente, e a mensagem o diz.

    `sucessor` é o reverso de uma **chave estrangeira**, e não de um um-para-um: a unicidade do
    sucessor mora em `uq_resultado_sucessor_unico`, no banco. Perguntar por `hasattr` devolveria
    `True` sempre — o gerenciador reverso existe com ou sem linha —, e o primeiro teste de
    interposição encontrou exatamente isso: nenhum recurso contra Resultado nascia.
    """
    if publicacao is not None and publicacao.sucessoras.exists():
        raise DomainError("appeal_target_superseded", OBJETO_SUPERADO, 409)
    if resultado is not None and resultado.sucessor.exists():
        raise DomainError("appeal_target_superseded", OBJETO_SUPERADO, 409)


def _recusar_se_invisivel(inscricao, resultado):
    """Não se recorre do que ainda não foi divulgado — nem do que é só do próprio titular.

    O Resultado existe no banco desde a consolidação, e existir não o torna contestável: o fato que
    abre o recurso é o mesmo que abre a leitura, a publicação vigente de um marco do Perfil que
    enumera aquela Etapa (D-003, FR-014). Sem ele não há ato administrativo a atacar, e a peça
    nasceria contra um número que a instituição ainda não afirmou.

    A recusa é `404`, e não 422: o objeto **não é visível**, e dizer "existe, mas você ainda não
    pode vê-lo" antecipa o resultado — que é exatamente o que a não divulgação protege.
    """
    if resultado is None:
        return
    visiveis = {item["id"] for item in resultados_visiveis(inscricao)}
    if resultado.pk not in visiveis:
        raise DomainError("appeal_not_visible", "Recurso não encontrado.", 404)


def _recusar_se_repetido(inscricao, publicacao, resultado):
    """Um recurso por titular e objeto, pendente **ou já decidido** (FR-011, FR-012).

    A leitura prévia existe para a mensagem nomear o protocolo da primeira peça; a garantia é da
    constraint parcial, que é quem responde sob concorrência.
    """
    anterior = Recurso.objects.filter(
        inscricao=inscricao,
        publicacao_atacada=publicacao,
        resultado_atacado=resultado,
    ).first()
    if anterior is not None:
        raise DomainError(
            "appeal_already_filed", JA_INTERPOSTO.format(protocolo=anterior.protocolo), 409
        )


def _auditar(ator, peca, agora, correlation_id, idempotency_key):
    """A trilha existente, e **sem a fundamentação**.

    Fundamentação é conteúdo do juízo, e não registro de que houve juízo — a mesma linha que a 012
    traçou ao manter parecer e pontuação fora da trilha (FR-094).

    Sem `permissao`: interpor não atravessa `require_permission`. O candidato prova o controle de
    um e-mail e a titularidade da própria Inscrição, e é só isso que a autorização dele é — a 010
    removeu de propósito o provedor que deixava alguém declarar quem era.
    """
    from processo_seletivo.avaliacoes.application.trilha import auditar

    auditar(
        actor=ator,
        permissao="",
        operation=OPERACAO,
        aggregate=peca,
        now=agora,
        correlation_id=correlation_id,
        # **O ato, e não o conteúdo dele** (FR-094, FR-095). A trilha responde "houve interposição,
        # por quem, quando e contra o quê"; a fundamentação continua fora, porque ela é conteúdo do
        # juízo e copiá-la criaria uma segunda cópia do dado sensível, sob outro regime de acesso.
        reason=f"Recurso {peca.protocolo} interposto contra {_objeto_auditavel(peca)}.",
        idempotency_key=idempotency_key,
    )


def _objeto_auditavel(peca):
    if peca.publicacao_atacada_id is not None:
        return f"a publicação {peca.publicacao_atacada_id}"
    return f"o resultado de etapa {peca.resultado_atacado_id}"


def objeto_atacado(inscricao, tipo, identificador):
    """O objeto que a tela apresentou — **inclusive quando ele já foi superado**.

    A busca nasce restrita ao universo do titular: o Resultado é da Inscrição dele, e a publicação
    é do par Edital × Perfil dela. É a mesma fronteira que o gatilho `recurso_coerente` sustenta no
    banco, e aqui ela recusa com 404 em vez de erro de integridade.

    **Sem filtro de vigência, e é deliberado.** Quem deixou a página aberta enquanto o resultado era
    corrigido precisa achar o objeto que clicou para receber a recusa que explica o que aconteceu e
    aponta o vigente (FR-009). Filtrar aqui devolveria "não encontrado", e quem lê isso conclui que
    o sistema perdeu o resultado dela. Quem decide sobre a vigência é `_recusar_se_superado`.
    """
    from processo_seletivo.divulgacao.models import PublicacaoResultado
    from processo_seletivo.resultados.models import ResultadoEtapa

    try:
        alvo = uuid.UUID(str(identificador))
    except ValueError:
        raise DomainError("not_found", "Recurso não encontrado.", 404) from None

    if tipo == "publicacao":
        achado = PublicacaoResultado.objects.filter(
            pk=alvo, edital_id=inscricao.edital_id, perfil_id=inscricao.profile_id
        ).first()
    elif tipo == "resultado":
        achado = ResultadoEtapa.objects.filter(pk=alvo, inscricao=inscricao).first()
    else:
        achado = None

    if achado is None:
        raise DomainError("not_found", "Recurso não encontrado.", 404)
    return achado


@uma_vez
def objetos_recorriveis(inscricao):
    """O que o titular pode contestar agora — e é daqui que a tela decide oferecer a ação.

    **A ação não aparece quando a interposição não é possível** (FR-013). A recusa existe para quem
    chega por outro caminho, e não como comportamento normal da tela: oferecer um botão que sempre
    recusa é pior do que não oferecê-lo.
    """
    from processo_seletivo.coincidencias.application.participacao import perdeu_o_efeito
    from processo_seletivo.divulgacao.application.selectors import situacoes_do_candidato

    # Uma consulta, e não duas: os dois campos vêm da mesma varredura das peças do titular. Duas
    # leituras idênticas variando a coluna é o tipo de custo que passa despercebido com uma peça e
    # aparece com dez.
    ja_recorridos = {
        identificador
        for par in Recurso.objects.filter(inscricao=inscricao).values_list(
            "publicacao_atacada_id", "resultado_atacado_id"
        )
        for identificador in par
        if identificador is not None
    }

    agora = timezone.now()
    publicacoes = [
        {
            "tipo": "publicacao",
            "id": item["publicacao"].id,
            "rotulo": item["marco"] or item["natureza_rotulo"],
            "fecha_em": _fecha_em(inscricao, item["publicacao"], None, agora),
        }
        for item in situacoes_do_candidato(inscricao)
        if item["publicacao"].id not in ja_recorridos
        and _no_prazo(inscricao, item["publicacao"], None, agora)
    ]
    resultados = [
        {
            "tipo": "resultado",
            "id": item["id"],
            "rotulo": item["etapa"],
            "fecha_em": _fecha_em(inscricao, None, _resultado(inscricao, item["id"]), agora),
        }
        for item in resultados_visiveis(inscricao)
        if item["id"] not in ja_recorridos
        and _no_prazo(inscricao, None, _resultado(inscricao, item["id"]), agora)
    ]
    achados = publicacoes + resultados
    # A pergunta só se faz a quem teria o que contestar: nos demais, nenhuma consulta.
    return [] if achados and perdeu_o_efeito(inscricao) else achados


def _fecha_em(inscricao, publicacao, resultado, agora):
    """Quando o prazo daquele objeto fecha — `None` quando nenhum prazo corre.

    **É a mesma escolha da interposição**, e tem de ser: mostrar uma data e aceitar até outra faria
    a tela mentir. Entre janelas abertas vale a mais generosa, porque é ela que a FR-027 aplica.

    Quem oferece a ação é `_no_prazo`, e ele só a oferece com prazo aberto (209, FR-11321): na
    lista de `objetos_recorriveis`, este valor nunca é `None`.
    """
    janelas, so_negativas = _janelas_pertinentes(inscricao, publicacao, resultado, agora)
    if so_negativas or not janelas:
        return None
    abertas = [fecha for _abre, fecha in janelas if agora <= fecha]
    return max(abertas) if abertas else None


@uma_vez
def _resultado(inscricao, identificador):
    from processo_seletivo.resultados.models import ResultadoEtapa

    return ResultadoEtapa.objects.filter(pk=identificador, inscricao=inscricao).first()


PRAZO_ABERTO = "aberto"
PRAZO_ENCERRADO = "encerrado"
PRAZO_NAO_ADMITIDO = "nao_admitido"


def situacao_do_prazo(inscricao, *, publicacao=None, resultado=None, agora=None):
    """Como está a janela recursal daquele objeto **agora** — a primeira condição da `FR-522` (036).

    Três respostas, e não duas, porque **"o prazo fechou" e "o Edital não prevê recurso" não são a
    mesma frase**. A `FR-524` obriga a tela a dizer *por quê* o parecer saiu, e dizer "o prazo
    encerrou" sobre um marco que nunca admitiu recurso seria a tela mentindo com precisão.

    ```text
    aberto        há prazo aberto, ou ele ainda vai abrir — o marco que admite não divulgou
    encerrado     havia prazo, e ele fechou
    nao_admitido  o Edital não admite recurso contra aquilo pelo sistema — ou não respondeu
    ```

    **O marco sem resposta responde `nao_admitido`** (209, FR-11323): era "aberto", pela mesma
    regra que aceitava a interposição sem prazo. O caso sem janela que continua "aberto" é outro,
    e raro: nenhum prazo corre **ainda**, porque o marco que admite recurso contra a Etapa não
    divulgou resultado. Ali o prazo não fechou, e o parecer não tem por que sair.

    Deriva do mesmo cálculo que a interposição faz, e não de um segundo: o parecer aparece
    *enquanto recorrer for possível*, e computar essa data por outra conta faria a tela do candidato
    prometer um prazo e o comando aceitar outro — o defeito que `_fecha_em` já registra do outro
    lado.

    Ela difere de `objetos_recorriveis` num ponto que importa aqui: aquela função exclui o que **já
    foi recorrido**, porque oferece a ação de interpor. Esta responde só pela janela, e é o que a
    `FR-522` pede — quem já recorreu continua no prazo, e a segunda condição é outra pergunta.
    """
    from django.utils import timezone

    agora = agora or timezone.now()
    janelas, so_negativas = _janelas_pertinentes(inscricao, publicacao, resultado, agora)
    if so_negativas:
        return PRAZO_NAO_ADMITIDO
    if not janelas or any(agora <= fecha for _abre, fecha in janelas):
        return PRAZO_ABERTO
    return PRAZO_ENCERRADO


def prazo_da_publicacao(inscricao, publicacao, agora):
    """Quando fecha, ou fechou, o prazo contra esta publicação; `None` se ela não admite recurso.

    Para quem explica à pessoa por que não se recorre mais (247): a mesma conta da interposição.
    """
    janelas, so_negativas = _janelas_pertinentes(inscricao, publicacao, None, agora)
    return None if so_negativas or not janelas else max(fecha for _abre, fecha in janelas)


def _no_prazo(inscricao, publicacao, resultado, agora):
    """Se ainda cabe recorrer deste objeto **hoje**, pela janela declarada.

    **A ação não é oferecida quando a interposição não é possível** (FR-013): um botão que sempre
    recusa ensina a pessoa a desconfiar da tela. Sem prazo aberto a resposta é não (209, FR-11321)
    — era sim, e era por aqui que o Edital calado oferecia "Recorrer de um resultado" sem data.
    """
    if resultado is None and publicacao is None:
        return False
    janelas, so_negativas = _janelas_pertinentes(inscricao, publicacao, resultado, agora)
    if so_negativas:
        return False
    return any(agora <= fecha for _abre, fecha in janelas)
