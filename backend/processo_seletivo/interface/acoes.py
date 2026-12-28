"""O que se pode fazer com um Edital agora — calculado **uma vez**, num lugar só.

**Por que este módulo existe.** Três lugares respondiam a esta pergunta e não se falavam:
`ACOES_POR_SITUACAO` na listagem, `atos.disponiveis` no detalhe, e um `<li>` fixo com `Retificar`
no template, fora dos dois. O `{% empty %}` observava apenas o terceiro. O resultado era o cartão
que oferece uma ação e, na linha seguinte, afirma que não há ação — o achado 08 da auditoria.

Os achados 07, 08 e 09 têm essa única causa, e por isso se resolvem juntos:

- **08** — a mensagem de ausência passa a derivar do mesmo conjunto que a lista.
- **07** — `Retificar` deixa de ser um `<li>` incondicional e passa a consultar
  `retificacao:elaborar`, permissão que `ACOES_POR_SITUACAO` já declarava e que ninguém lia.
- **09** — a previsão de recusa que a tela de confirmação já fazia passa a valer também onde o ato
  é **oferecido**. `praticar_ato` combinava `atos.impedimento`, as pendências impeditivas e a
  segregação de funções em `recusa_certa`; o detalhe tinha os mesmos dados e não os usava.

**A desabilitação é previsão, não autorização** (FR-025). Quem recusa continua sendo o command.
Aqui só se antecipa o que ele responderia, para que a pessoa não preencha uma tela inteira antes de
descobrir.
"""

from dataclasses import dataclass

from django.db.models import Count
from django.urls import reverse

from processo_seletivo.comissoes.domain.autorizacao import pode_gerir_comissao
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.interface import atos
from processo_seletivo.interface.conceitos import CANAIS
from processo_seletivo.processos.models import Edital
from processo_seletivo.publicacoes.application.leitura_do_nao_publicado import le_o_conteudo
from processo_seletivo.recursos.application import admitir as recursos_admitir
from processo_seletivo.recursos.application.selectors import aguardando_decisao
from processo_seletivo.shared.api.problems import DomainError

# Os nomes são os que `base.html` já define: `.botao` sozinho é a ação primária, e as duas
# variações têm classe própria. Inventar nomes aqui deixaria o estilo sem efeito.
PRIMARIA, SECUNDARIA, PERIGOSA = "", "secundario", "perigoso"

# Onde a prévia faz sentido. Publicado tem documento de verdade, e oferecer uma prévia ao lado dele
# criaria dois documentos concorrentes para o mesmo conteúdo. Mora aqui, e não em `views`, porque
# é o conjunto de ações que precisa dela — e importá-la de `views` seria ciclo.
ESTADOS_COM_PREVIA = (
    Edital.Status.EM_ELABORACAO,
    Edital.Status.EM_REVISAO,
    Edital.Status.HOMOLOGADO,
)


@dataclass(frozen=True)
class Acao:
    chave: str
    rotulo: str
    url: str
    estilo: str = SECUNDARIA
    irreversivel: bool = False
    # A marca contrária, dita só onde a diferença decide o gesto: no cartão "Interromper o
    # Edital", a suspensão se diz reversível ao lado do encerrar e do cancelar (194, UX-1400).
    reversivel: bool = False
    # Vazio significa disponível. Preenchido, a tela mostra o controle desabilitado com este texto
    # ao lado — nem oferecido, nem escondido (FR-024).
    motivo: str = ""
    # O número que o rótulo já carrega, para quem desenha a ação poder esmaecer o zero (057,
    # FR-1050). Fica fora do rótulo **e** dentro dele: o rótulo é o que os testes e a pessoa leem,
    # e extrair o número de lá seria parsear texto. `None` é "esta ação não conta nada".
    quantidade: int | None = None

    @property
    def disponivel(self) -> bool:
        return not self.motivo


# Estados em que existe inscrição a consultar. Em elaboração e em revisão não existe; publicado,
# encerrado e cancelado, sim — e o cancelado é justamente o que mais precisa ser consultável.
ESTADOS_COM_INSCRICOES = ("PUBLICADO", "ENCERRADO", "CANCELADO")


def pode_retificar(edital, ator) -> bool:
    """Esta pessoa pode propor a Retificação **deste** Edital? (037, FR-541a)

    **A pergunta já era feita aqui**, para decidir se `Retificar` entra na lista — o que ela não
    era é consultável de fora. E ela passou a ter mais de um leitor: o aviso de conteúdo imutável
    cala quando a ação está oferecida (`FR-541b`), e a tela do corte só oferece o caminho até a
    regra a quem a alcança (`FR-539b`).

    **Uma derivação, e não duas.** Duas respostas para a mesma pergunta divergem na primeira
    mudança — foi o que a `034` gastou uma feature inteira corrigindo em outra tela —, e o custo
    aqui seria a tela afirmar que alguém não pode ao lado do botão que ele pode clicar.

    **O estado entra no predicado**, e não só a permissão: Edital que não está publicado não se
    retifica, e é por isso que a ação nunca apareceu antes da publicação.
    """
    return retificavel(edital) and ator.can("retificacao:elaborar")


def retificavel(edital) -> bool:
    """A metade de `pode_retificar` que não depende de quem olha: o estado (198, FR-10020).

    O cartão por intenção a pergunta para dizer a quem conduz quem retifica, sem oferecer a ação a
    um Edital que não a admite. Separada, e não repetida, para que as duas não divirjam.
    """
    return edital.status == "PUBLICADO"


def _foi_publicado(edital):
    """Se há o que consultar do publicado. O cancelado pode nunca ter sido (112, FR-3501): só ele
    paga a consulta."""
    if edital.status == "CANCELADO":
        return edital.publicacoes.exists()
    return edital.status in ESTADOS_COM_INSCRICOES


def _navegacao(edital, ator):
    """Ações que levam a outra tela. Não são atos: não confirmam, não registram, não alteram."""
    publicado = _foi_publicado(edital)
    # Cancelado sem publicação, o relatório e o kit não ficarão disponíveis: não aparecem, em vez de
    # aparecerem com "quando o Edital for publicado".
    descartado = edital.status == "CANCELADO" and not publicado
    if ator.can("edital:elaborar") and edital.status == "EM_ELABORACAO":
        yield Acao(
            "elaborar",
            "Elaborar o Edital",
            reverse("interface:compor", args=[edital.id]),
            estilo=PRIMARIA,
        )
    if edital.status in ESTADOS_COM_PREVIA and le_o_conteudo(ator):
        yield Acao("visualizar", "Visualizar Edital", reverse("interface:previa", args=[edital.id]))
    # A permissão que `ACOES_POR_SITUACAO` já declarava desde a `002` e que o template ignorava.
    if pode_retificar(edital, ator):
        yield Acao("retificar", "Retificar", reverse("interface:retificar", args=[edital.id]))
    # Só depois de publicado: antes disso não há inscrição a consultar, e oferecer a tela vazia
    # seria oferecer um beco — exatamente o que a `007` tirou desta página. Cancelado entra na
    # lista pelo motivo oposto: ele **tem** inscrições, e quem as recebeu continua respondendo por
    # elas; tirar o caminho deixaria a tela alcançável só por URL decorada.
    if publicado and ator.can("inscricao:consultar"):
        # Só as submetidas: o rótulo diz "recebidas", e rascunho aberto não foi recebido por
        # ninguém. Contá-lo faria a página anunciar um volume que a lista não confirma.
        #
        # **Só no detalhe, que é um Edital só** (129, FR-4319): a Lista lia esta contagem em lote
        # para a coluna "O que posso fazer", e a coluna saiu (variante V1).
        recebidas = Inscricao.objects.filter(
            edital=edital, status=Inscricao.Status.SUBMETIDA
        ).count()
        yield Acao(
            "inscricoes",
            # O total no próprio rótulo (FR-066): "há inscrições e quantas" é a informação que
            # decide se vale abrir, e obrigar a abrir para descobrir é o atrito que a `007`
            # passou a feature inteira tirando.
            f"Inscrições recebidas ({recebidas})",
            reverse("interface:inscricoes", args=[edital.id]),
            quantidade=recebidas,
        )
    # **As publicações das inscrições** (148, UX-460): relação de recebidas, resultado preliminar da
    # análise, homologação. A porta é a da divulgação de resultado — quem divulga publica, a
    # auditoria consulta —, e é a mesma pergunta que `pode_consultar_a_divulgacao` responde.
    if publicado and pode_consultar_a_divulgacao(ator):
        yield Acao(
            "publicacoes-das-inscricoes",
            CANAIS["inscricoes"],
            reverse("interface:publicacoes-das-inscricoes", args=[edital.id]),
        )
    # Quem julga recurso não tinha por onde chegar ao próprio trabalho: a tela existia e nada
    # apontava para ela. O avaliador tem "Minhas Etapas" no cabeçalho de toda página; o julgador
    # não tem equivalente. O total no rótulo pela mesma razão das inscrições — decide se vale abrir.
    #
    # **O número é de trabalho, e não de histórico** (045, `FR-734`). Ele contava toda peça já
    # recebida, decididas inclusive, e um julgador com a fila vazia lia "Recursos recebidos (7)". A
    # tela para onde a ação leva continua listando todas; o rótulo é o que diz o que espera.
    if publicado and ator.can(recursos_admitir.PERMISSAO):
        aguardando = recursos_aguardando_decisao(edital)
        yield Acao(
            "recursos",
            f"Recursos aguardando decisão ({aguardando})",
            reverse("interface:recursos", args=[edital.id]),
            quantidade=aguardando,
        )
    # A exportação de matrículas (031). **Sem porta, a capacidade não é entregue** — Princípio VI:
    # *"uma capacidade que o domínio sustenta mas que nenhuma interface alcança NÃO DEVE ser
    # considerada entregue"*. A permissão é própria e não é concedida a papel nenhum por padrão, de
    # modo que a ação só aparece para quem a tem (`FR-455`).
    #
    # **Só depois de publicado**, como as inscrições: antes disso não há convocado nem resultado, e
    # oferecer a tela vazia seria oferecer um beco.
    if publicado and ator.can("matricula:exportar") and _pede_requerimento_de_matricula(edital):
        yield Acao(
            "matriculas",
            "Exportar para matrícula",
            reverse("interface:exportar-matriculas", args=[edital.id]),
        )
    # O relatório do Edital (099). Só para quem alcança a porta da Supervisão — gestão do escopo ou
    # presidência deste Processo (D-003) —, e indisponível, com o motivo, antes da publicação: antes
    # dela não há fato público a relatar, e esconder a ação faria a pessoa procurá-la.
    # Uma leitura para as duas ações que perguntam por ela: sem o papel de gestor, cada uma custa
    # uma consulta (225, A-2 do achado da deriva do orçamento).
    gere_a_comissao = pode_gerir_comissao(ator, edital.processo) is not None
    if gere_a_comissao:
        # A tela de instrução do recurso (197). **A porta da iniciativa**: Minhas atividades só
        # cobra o que o GPS sabe que falta — o parecer atacado ainda não anexado (FR-9964) —, e
        # anexar documento por iniciativa, num recurso contra a publicação por exemplo, precisa de
        # um caminho que não dependa da pendência. Sem número no rótulo, e de propósito: contá-los
        # custaria uma consulta a cada abertura do Edital, e a lista diz quantos são.
        if publicado:
            yield Acao(
                "recursos-a-instruir",
                "Recursos a instruir",
                reverse("interface:recursos-a-instruir", args=[edital.id]),
            )
        # Import tardio: a derivação do relatório lê a Supervisão e a Visão Geral, que este módulo
        # não deve carregar só para montar a lista de ações.
        from processo_seletivo.interface.relatorio import INDISPONIVEL
        from processo_seletivo.interface.relatorio_do_edital import ESTADOS_COM_RELATORIO

        if not descartado:
            yield Acao(
                "relatorio",
                "Relatório do Edital",
                reverse("interface:relatorio-do-edital", args=[edital.id]),
                motivo="" if edital.status in ESTADOS_COM_RELATORIO else INDISPONIVEL,
            )
    # O kit de divulgação (111, FR-3401). Pela capacidade e pelo estado, e só: a ação não lê a
    # ficha, para que o detalhe não pague a leitura do conteúdo vigente. Desfecho e período
    # encerrado a deixam disponível, porque a tela é que diz que o material exportado deixou de
    # valer (FR-3445).
    if ator.can("material:gerar") and not descartado:
        from processo_seletivo.interface.kit_de_divulgacao import ESTADOS_COM_KIT
        from processo_seletivo.interface.kit_de_divulgacao import INDISPONIVEL as SEM_KIT

        yield Acao(
            "kit",
            "Kit de divulgação",
            reverse("interface:kit-de-divulgacao", args=[edital.id]),
            motivo="" if edital.status in ESTADOS_COM_KIT else SEM_KIT,
        )
    # A definição dos documentos para a formalização (117, US1). Para quem conduz — presidência ou
    # `comissao:gerir` — e para o auditor, que lê o histórico. Só depois de publicado: antes disso
    # não há documento exigido a definir.
    if publicado and (ator.can("auditoria:consultar") or gere_a_comissao):
        yield Acao(
            "formalizacao",
            "Documentos para a formalização",
            reverse("interface:formalizacao-definicao", args=[edital.id]),
        )
    if ator.can("auditoria:consultar"):
        yield Acao(
            "auditoria",
            "Ver trilha de auditoria",
            reverse("interface:auditoria", args=[edital.id]),
        )


def _pede_requerimento_de_matricula(edital) -> bool:
    """Este Edital coleta Requerimento de Matrícula? (029, `D-002`).

    **É esta declaração que confina a exportação a processos de alunos.** Nem todo certame deste
    sistema matricula alguém: há Editais de professor substituto, de técnico-administrativo, de
    tutores e de bolsistas, e neles a capacidade **não existe** — não fica escondida, não fica
    desabilitada, não existe. É o que o próprio modelo do Edital escreve, e o sistema não tem (nem
    precisa ter) taxonomia de natureza do Processo: quem coleta, declara.

    **Sem isto, a ação aparecia em todo Edital publicado** — e quem a abrisse num certame de
    servidores encontraria ou uma tela sem população, ou uma recusa listando pessoas como se cada
    uma tivesse deixado de declarar algo. As duas são becos, e o segundo acusa gente inocente.

    **Lido do conteúdo publicado, e não da linha de elaboração**: é a identidade estável, e é o que
    a `029` já consulta para decidir se abre o formulário ao candidato. Edital sem versão vigente
    não declarou coisa nenhuma.
    """
    from processo_seletivo.publicacoes.application.selectors import effective_version
    from processo_seletivo.requerimentos.domain.disponibilidade import momento_declarado

    try:
        conteudo = effective_version(edital_id=edital.id).content
    except DomainError:
        return False
    return bool(momento_declarado(conteudo))


def _motivo_previsivel(ato, *, pendencias, segregacao):
    """O que a tela já sabe que o command recusaria.

    Só o que **está na própria tela**: as pendências impeditivas aparecem no cartão ao lado, e a
    segregação de funções é avisada acima. Prever mais do que isso seria duplicar o domínio.
    """
    if ato.chave == "publicar" and segregacao:
        return "Você elaborou e homologou esta revisão; publicar exige outra pessoa autorizada."
    if ato.chave in {"submeter", "publicar"}:
        impeditivas = [item for item in pendencias if item["severidade"] == "erro"]
        if impeditivas:
            quantas = len(impeditivas)
            return (
                f"{quantas} pendência impeditiva precisa ser resolvida antes."
                if quantas == 1
                else f"{quantas} pendências impeditivas precisam ser resolvidas antes."
            )
    return ""


def _da_suspensao(edital, ator):
    """Suspender ou retomar as inscrições, primeiro no cartão "Interromper o Edital" (194, FR-9656).

    **Uma das duas**: com suspensão aberta, retomar; sem, suspender. Indisponível por motivo que não
    depende do que se escreve (nada a suspender, término que passou), aparece desabilitada com a
    frase da recusa (FR-024) — sem botão morto. Só no Edital publicado, só para quem tem a
    capacidade, e nada com a chave desligada (FR-9692).
    """
    from processo_seletivo.inscricoes.application import suspensao_atos

    if suspensao_atos.pode_suspender(ator, edital):
        yield from _suspensao_cabivel(edital)


def _suspensao_cabivel(edital, historico=None):
    """A suspensão ou a retomada que o estado admite, sem perguntar quem olha (198, FR-10020).

    A metade de `_da_suspensao` sem a capacidade: o cartão por intenção a lê só para quem conduz e
    não suspende, para dizer quem o faz — e só quando a ação existiria, sem motivo, para quem pode.

    `historico`, o das suspensões que o Centro já leu, responde qual está aberta sem consulta nova
    (SC-3806); sem ele, a pergunta vai ao banco, como em `_da_suspensao`.
    """
    from processo_seletivo.inscricoes.application import suspensao_atos

    if edital.status != "PUBLICADO" or not suspensao_atos.habilitado():
        return
    aberta = (
        suspensao_atos.suspensao_aberta(edital.id)
        if historico is None
        else suspensao_atos.aberta_no_historico(historico)
    )
    if aberta is not None:
        yield Acao(
            "retomar",
            "Retomar as inscrições",
            reverse("interface:retomar-inscricoes", args=[edital.id]),
            # Sem a marca "reversível": ela contrasta suspender com encerrar e cancelar no cartão
            # "Interromper o Edital", e retomar fica fora dele, entre as ações comuns.
            motivo=suspensao_atos.motivo_para_nao_retomar(edital, historico=historico),
        )
        return
    yield Acao(
        "suspender",
        "Suspender as inscrições",
        reverse("interface:suspender-inscricoes", args=[edital.id]),
        reversivel=True,
        motivo=suspensao_atos.motivo_para_nao_suspender(edital, historico=historico),
    )


def do_edital(edital, ator, *, pendencias=(), segregacao=False):
    """O conjunto completo: o que se pode fazer, e o que não se pode **e por quê**.

    `pendencias` e `segregacao` chegam prontas de quem já as calculou para a tela — recalculá-las
    aqui faria a mesma informação vir de dois lugares, que é o defeito que este módulo corrige.
    """
    conjunto = list(_navegacao(edital, ator))
    conjunto.extend(_da_suspensao(edital, ator))
    for ato in atos.disponiveis(edital, ator):
        conjunto.append(
            Acao(
                ato.chave,
                ato.rotulo,
                reverse("interface:ato", args=[edital.id, ato.chave]),
                estilo=PERIGOSA if ato.interrupcao else SECUNDARIA,
                irreversivel=ato.irreversivel,
                motivo=_motivo_previsivel(ato, pendencias=pendencias, segregacao=segregacao),
            )
        )
    return conjunto


#: As ações que encerram ou interrompem o Edital (057, FR-1044). Vêm por último, separadas das
#: demais e contornadas: o gesto excepcional e irreversível não pode ser o mais forte da tela.
# **Retomar não é terminal** (194): com as inscrições suspensas, é o passo mais provável do Gestor,
# e um cartão recolhido chamado "Interromper o Edital" o escondia atrás do nome do contrário.
# Fica entre as secundárias, à vista, e ao lado da linha das inscrições no Centro.
TERMINAIS = ("suspender", "encerrar", "cancelar")

#: Quem é a ação que o fluxo pede a seguir, em ordem de preferência (057, FR-1043, D-002). Elaborar,
#: quando existe; depois o ato que **avança** o Edital; e, publicado, o trabalho do dia. Devolver e
#: revogar a homologação ficam fora: são retrocessos, e nunca o próximo passo.
PREFERENCIA_DA_PRINCIPAL = ("elaborar", "submeter", "homologar", "publicar", "inscricoes")


@dataclass(frozen=True)
class Hierarquia:
    principal: Acao | None
    secundarias: list
    terminais: list

    def __bool__(self):
        return bool(self.principal or self.secundarias or self.terminais)

    @property
    def tem_reversivel(self):
        """Há suspensão ou retomada das inscrições no cartão (194): a frase dele diz a diferença."""
        return any(acao.reversivel for acao in self.terminais)


def hierarquia(conjunto):
    """O mesmo conjunto, repartido pelo peso que cada ação tem na tela (057, D-002).

    **Reparte, e não decide**: nenhuma ação entra nem sai, e o destino de cada uma é o que
    `do_edital` montou (FR-1064). O que muda é qual delas se desenha cheia, e onde ficam as que
    encerram ou interrompem o Edital.

    **A preferida impedida não é substituída** (FR-1045). Um Edital homologado que espera outra
    pessoa para publicar mostraria "Visualizar Edital" como próximo passo, que é justamente a
    leitura que o motivo ao lado desmente. Ela fica onde está, desabilitada, e nenhuma outra é
    promovida.
    """
    conjunto = list(conjunto)
    por_chave = {acao.chave: acao for acao in conjunto}
    principal = next(
        (por_chave[chave] for chave in PREFERENCIA_DA_PRINCIPAL if chave in por_chave), None
    )
    terminais = [acao for acao in conjunto if acao.chave in TERMINAIS]
    # Por identidade, e não por igualdade: duas `Acao` iguais campo a campo seriam ambas retiradas
    # de uma parte por estar a outra noutra, e a repartição perderia uma ação (FR-1064).
    fora = {id(principal), *map(id, terminais)}
    secundarias = [acao for acao in conjunto if id(acao) not in fora]
    return Hierarquia(principal, secundarias, terminais)


# ---------------------------------------------------------------------------
# A divulgação do resultado (017, FR-069)
# ---------------------------------------------------------------------------


def pode_consultar_a_divulgacao(ator):
    """Quem abre os Resultados divulgados de um marco: quem publica o resultado, ou quem audita.

    **Uma pergunta, três lugares**: a porta da consulta (`_edital_para_publicar` com `consulta`), o
    atalho do Ato de classificação e a trilha da prévia do aviso aberta pelos Resultados divulgados
    (090, `FR-2068`). Com três cópias, a porta podia mudar e a trilha continuar oferecendo o
    caminho de volta a quem ela passou a recusar — o 403 na trilha que a 090 existe para tirar.
    """
    return ator.can("resultado:publicar") or ator.can("auditoria:consultar")


def do_ato_de_ordenacao(ato, ator, *, edital):
    """O que se pode fazer com um ato de classificação emitido.

    Hoje há duas: divulgá-lo e consultar o que já se divulgou. Ficam aqui pela mesma razão que as
    do Edital: a tela do ato não deve decidir sozinha o que oferecer, e a mensagem de ausência
    precisa derivar do mesmo conjunto que a lista.

    **A ação é oferecida na tela do ato** porque é dali que ela é alcançada. Sem isso a tela de
    publicar existiria e ninguém a encontraria — FR-069. A condição é a capacidade, e a
    desabilitação continua sendo previsão e não autorização: quem recusa é o command.
    """
    # **O ato do recorte excedente não oferece divulgar** (122, FR-3901): o comando o recusa, e
    # oferecer o que se vai recusar é pior do que não oferecer. A tela do ato diz por quê, com a
    # frase da origem dele (FR-3904).
    from processo_seletivo.publicacoes.application.papel_do_recorte import frase_do_ato

    if ator.can("resultado:publicar") and not frase_do_ato(ato):
        yield Acao(
            "publicar-resultado",
            "Publicar resultado",
            reverse("interface:previa-de-publicacao", args=[edital.id, ato.marco_id, ato.id]),
            estilo=PRIMARIA,
            irreversivel=True,
        )
    if pode_consultar_a_divulgacao(ator):
        yield Acao(
            "publicacoes-do-marco",
            CANAIS["resultados"],
            reverse("interface:publicacoes-do-marco", args=[edital.id, ato.marco_id]),
        )


# ---------------------------------------------------------------------------
# Passagem de bastão (FR-028 a FR-031)
# ---------------------------------------------------------------------------

# Quem age depois de cada situação. Derivado do mesmo mapa de permissões que governa os atos —
# não é fila, não é atribuição a pessoa, e nada disto é persistido.
PROXIMO_RESPONSAVEL = {
    "EM_ELABORACAO": ("quem elabora", "submeter o Edital para revisão", "submeter"),
    "EM_REVISAO": ("quem homologa", "homologar a revisão submetida", "homologar"),
    "HOMOLOGADO": ("quem publica", "publicar o Edital", "publicar"),
}


# Para quem o ato entrega o bastão. Chave é o ato; valor, o papel que passa a ser aguardado.
ENTREGA_DO_ATO = {
    "submeter": "quem homologa",
    "homologar": "quem publica",
    # Devolver entrega o bastão de volta: é o único ato que anda para trás no fluxo, e dizê-lo
    # antes da confirmação é o que separa devolver de recusar em silêncio.
    "devolver": "quem elabora",
}


def entrega_para(ato):
    """A quem este ato passa o bastão — dito **antes** de praticá-lo.

    Quem submete está entregando o Edital a outra pessoa; saber a quem, na hora de confirmar, é a
    diferença entre um ato e um envio às cegas. `publicar` não aparece: depois dele o Edital é
    público, e não há próximo responsável a aguardar.
    """
    return ENTREGA_DO_ATO.get(ato.chave, "")


def proximo_passo(edital, ator, *, segregacao=False):
    """Situação atual e quem age a seguir — informação derivada, nunca estado novo.

    **O caso que separa isto de uma consulta ao mapa de permissões**: quem elaborou *e* homologou o
    mesmo Edital não pode publicá-lo, ainda que tenha `edital:publicar`. Derivar só do mapa diria
    "é você" a exatamente a pessoa que o domínio vai recusar — e a segregação de funções deixaria de
    ser avisada onde ela importa. Por isso a segregação entra no cálculo.
    """
    responsavel = PROXIMO_RESPONSAVEL.get(edital.status)
    if responsavel is None:
        return None

    papel, ato, chave = responsavel
    if edital.status == "HOMOLOGADO" and segregacao:
        return {
            "papel": papel,
            "ato": ato,
            "sou_eu": False,
            "observacao": (
                "Você elaborou e homologou esta revisão, então o ato exige outra pessoa autorizada."
            ),
        }
    # `do_edital` só devolve atos que este ator pode praticar — a pergunta "sou eu?" é exatamente
    # "o ato que falta está entre os meus". Pendências não entram: quem tem o bastão continua com
    # ele mesmo tendo trabalho a fazer antes.
    meus = {acao.chave for acao in do_edital(edital, ator)}
    return {"papel": papel, "ato": ato, "sou_eu": chave in meus, "observacao": ""}


def recursos_aguardando_decisao(edital):
    """Quantas peças do Edital esperam decisão.

    **Uma consulta, e nenhuma peça materializada.** O detalhe e o andamento (127) contam um Edital
    só; para vários, `recursos_por_edital` conta todos de uma vez.
    """
    return aguardando_decisao().filter(inscricao__edital=edital).count()


def recursos_por_edital(edital_ids):
    """`{edital_id: quantas peças esperam decisão}`, numa consulta para vários Editais (104)."""
    return dict(
        aguardando_decisao()
        .filter(inscricao__edital_id__in=list(edital_ids))
        .values_list("inscricao__edital_id")
        .annotate(quantas=Count("id"))
        .values_list("inscricao__edital_id", "quantas")
    )


# ---------------------------------------------------------------------------
# As ações por intenção (198, OP-2): "Precisa fazer outra coisa?", no Centro
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class LinhaDaIntencao:
    rotulo: str
    #: O canal, ou o nome do GPS em tom menor (FR-10021): a pessoa reconhece a tela ao chegar.
    detalhe: str = ""
    #: Vazio é a linha que a pessoa não pratica: texto, sem link, com `quem_pode` (FR-10020).
    url: str = ""
    quem_pode: str = ""


@dataclass(frozen=True)
class Intencao:
    chave: str
    rotulo: str
    linhas: tuple
    #: Informar e encerrar juntam mais de um ato sob o nome da intenção; as demais são um ato só,
    #: e a linha leva o nome da intenção.
    agrupa: bool = False
    nota: str = ""
    #: Encerrar e cancelar, por último e em peso fraco (UX-1702, D-006).
    fraca: bool = False


#: **Quem pode, pelo papel, e nunca pela permissão** (R-009, FR-10020). Tabela fixa, e não o
#: resolvedor da `161`: o cartão nomeia papéis, que não dependem de quem está na unidade.
QUEM_RETIFICA = "Quem elabora Retificações propõe; depois, homologação e publicação."
QUEM_COMUNICA = "Quem elabora escreve o comunicado; quem publica o publica."
QUEM_CONSULTA = "O Gestor da unidade consulta."
QUEM_SUSPENDE = "O Gestor da unidade suspende e retoma."
QUEM_ENCERRA = "O Gestor da unidade encerra ou cancela."
POR_RETIFICACAO = "por Retificação: homologada e publicada antes de valer"
IRREVERSIVEL = "irreversível"
REVERSIVEL = "reversível: a retomada é publicada como a suspensão"

#: As chaves da `104` que o cartão tira de "Ações e consultas" e de "Interromper o Edital"
#: (FR-10023).
NO_CARTAO = ("retificar", "inscricoes", "suspender", "retomar", "encerrar", "cancelar")


@dataclass(frozen=True)
class PorIntencao:
    intencoes: tuple
    #: As `Acao` da `104` que foram para o cartão, por identidade: a outra repartição as deixa.
    movidas: frozenset
    #: "comunicado" e "aviso", quando foram para o cartão como link: a lista de "Ações e consultas"
    #: deixa de repeti-los (FR-10023).
    links: frozenset

    def __bool__(self):
        return bool(self.intencoes)

    @property
    def chaves(self):
        return frozenset(intencao.chave for intencao in self.intencoes)

    def restantes(self, conjunto):
        """O conjunto sem o que foi para o cartão: cada ação num lugar só (FR-10023)."""
        return [acao for acao in conjunto if id(acao) not in self.movidas]


def por_intencao(
    edital, conjunto, *, comunicado, aviso, conduz, suspensoes=None, acompanhamento=False
):
    """O mesmo conjunto da `104`, repartido pela intenção (198, FR-10016 a FR-10023, D-005).

    **Reparte e nomeia, e não decide** (FR-10017). O que a pessoa pratica é o que `do_edital` já
    lhe ofereceu, **disponível**: a ação com motivo não entra (FR-10018), e fica onde estava. O
    comunicado e o aviso chegam como o Centro os lê — `None` quando não existem para este Edital
    agora (a chave desligada, o estado que os recusa); senão, se a pessoa os pratica.

    **A linha que a pessoa não pratica** (`Q-OP-1`, FR-10020): só a quem conduz, em texto, com o
    papel; só quando a ação nem está no conjunto dela (com motivo, a pessoa pode, e o ato é que não
    cabe); e só quando o estado admite o ato, pela regra da `104` sem a permissão (`retificavel`,
    `_suspensao_cabivel`, as situações do ato). Sem isso, a quem conduz o cartão mostraria em texto
    o que não existe, que a regra do usuário proíbe tanto quanto o link. `suspensoes` é o histórico
    que o Centro já leu: dele sai a suspensão aberta, sem consulta nova (SC-3806).
    """
    tem = {acao.chave for acao in conjunto}
    pode = {acao.chave: acao for acao in conjunto if acao.disponivel}

    def falta(*chaves):
        return conduz and not tem.intersection(chaves)

    intencoes, links = [], set()

    if "retificar" in pode or (falta("retificar") and retificavel(edital)):
        rotulo = "Corrigir o Edital ou mudar uma data"
        acao = pode.get("retificar")
        uma = (
            LinhaDaIntencao(rotulo, POR_RETIFICACAO, acao.url)
            if acao is not None
            else LinhaDaIntencao(rotulo, quem_pode=QUEM_RETIFICA)
        )
        intencoes.append(Intencao("corrigir", rotulo, (uma,)))

    informar = []
    if comunicado or (comunicado is not None and conduz):
        informar.append(
            LinhaDaIntencao(
                CANAIS["comunicados"],
                "informação pública, para todos",
                reverse("interface:comunicados", args=[edital.id]) if comunicado else "",
                "" if comunicado else QUEM_COMUNICA,
            )
        )
        if comunicado:
            links.add("comunicado")
    # Sem linha em texto: quem conduz sempre avisa (`base_do_aviso`, pela gestão da comissão).
    if aviso:
        informar.append(
            LinhaDaIntencao(
                CANAIS["avisos"],
                "sobre um resultado ou chamada",
                reverse("interface:avisos-do-edital", args=[edital.id]),
            )
        )
        links.add("aviso")
    if informar:
        intencoes.append(Intencao("informar", "Informar os candidatos", tuple(informar), True))

    if "inscricoes" in pode:
        acao = pode["inscricoes"]
        rotulo = f"Ver as inscrições recebidas ({acao.quantidade})"
        intencoes.append(Intencao("inscricoes", rotulo, (LinhaDaIntencao(rotulo, url=acao.url),)))
    elif falta("inscricoes") and edital.status in ESTADOS_COM_INSCRICOES:
        # Sem o número: contá-lo custaria uma consulta para dizer o que a pessoa não abre.
        rotulo = "Ver as inscrições recebidas"
        intencoes.append(
            Intencao("inscricoes", rotulo, (LinhaDaIntencao(rotulo, quem_pode=QUEM_CONSULTA),))
        )

    # Quem acompanha as inscrições sem ser da gestão (233, FR-13500). A central é ponta, e daqui sai
    # só o endereço. Quem não convida não lê a linha: não é ato do certame, e não há a quem pedir.
    if acompanhamento:
        rotulo = "Convidar para acompanhar as inscrições"
        endereco = reverse("interface:central-de-captacao-quem-acompanha", args=[edital.id])
        uma = LinhaDaIntencao(rotulo, "só os números, sem dado de candidato", endereco)
        intencoes.append(Intencao("acompanhamento", rotulo, (uma,)))

    suspensao = pode.get("suspender") or pode.get("retomar")
    if suspensao is not None:
        detalhe = REVERSIVEL if suspensao.reversivel else ""
        uma = LinhaDaIntencao(suspensao.rotulo, detalhe, suspensao.url)
        intencoes.append(Intencao("suspensao", suspensao.rotulo, (uma,)))
    elif falta("suspender", "retomar"):
        # Só para quem conduz e não suspende (a presidência sem o papel), e do histórico já lido.
        cabiveis = _suspensao_cabivel(edital, suspensoes)
        cabivel = next((acao for acao in cabiveis if acao.disponivel), None)
        if cabivel is not None:
            uma = LinhaDaIntencao(cabivel.rotulo, quem_pode=QUEM_SUSPENDE)
            intencoes.append(Intencao("suspensao", cabivel.rotulo, (uma,)))

    rotulo = "Encerrar ou cancelar o Edital"
    terminais = [pode[chave] for chave in ("encerrar", "cancelar") if chave in pode]
    if terminais:
        intencoes.append(
            Intencao(
                "encerrar",
                rotulo,
                # A marca "irreversível" acompanha cada ato, como no botão de antes (090, FR-2060):
                # perdeu-se a aparência de botão (UX-1702), e não a informação.
                tuple(
                    LinhaDaIntencao(
                        acao.rotulo, IRREVERSIVEL if acao.irreversivel else "", acao.url
                    )
                    for acao in terminais
                ),
                agrupa=True,
                nota="A tela de cada um mostra antes o que ainda está em aberto.",
                fraca=True,
            )
        )
    elif falta("encerrar", "cancelar") and any(
        edital.status in atos.ATOS[chave].situacoes_exigidas for chave in ("encerrar", "cancelar")
    ):
        uma = LinhaDaIntencao(rotulo, quem_pode=QUEM_ENCERRA)
        intencoes.append(Intencao("encerrar", rotulo, (uma,), fraca=True))

    movidas = frozenset(id(pode[chave]) for chave in NO_CARTAO if chave in pode)
    return PorIntencao(tuple(intencoes), movidas, frozenset(links))
