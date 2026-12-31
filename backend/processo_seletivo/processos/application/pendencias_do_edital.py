"""O que está pendente num Edital publicado, dito por tipo (113, FR-3528 a FR-3536).

**Uma regra para duas leituras.** O relatório do Edital (`099`) chama de *providências* o que
ainda falta depois de encerrar; o encerramento (`113`) pergunta o que impede encerrar e o que só se
adverte. As duas perguntas leem os mesmos fatos, e por isso os tipos moram aqui, e não no relatório:
uma lista própria da confirmação divergiria do relatório na primeira mudança (D-004 da `113`).

**Mora em `processos`, e lê `recursos`, `divulgacao` e `publicacoes`.** É o sentido contrário ao de
sempre — essas apps importam `processos.models` —, e foi escolhido: quem aplica a regra é o
encerramento, que é deste app (R-001 da `113`). Para que carregar `processos` não puxe as outras
apps, os imports delas ficam **dentro das funções**.

Nada aqui é gravado: as situações são derivadas no instante em que se pergunta.
"""

from dataclasses import dataclass
from datetime import datetime

IMPEDIMENTO = "IMPEDIMENTO"
ADVERTENCIA = "ADVERTENCIA"

# Os tipos que a `099` já tinha, com o mesmo nome — o relatório os importa daqui.
RESULTADO_NAO_DIVULGADO = "RESULTADO_NAO_DIVULGADO"
DEFINITIVO_NAO_PUBLICADO = "DEFINITIVO_NAO_PUBLICADO"
REAVALIACAO_PENDENTE = "REAVALIACAO_PENDENTE"
PROVIDENCIA_PENDENTE = "PROVIDENCIA_PENDENTE"
APURACAO_DESATUALIZADA = "APURACAO_DESATUALIZADA"
# A apuração cuja atualidade não dá para conferir enquanto a comissão não decide um caso de CPF
# coincidente do Perfil. Não é "desatualizada": pode continuar valendo, a depender da decisão.
APURACAO_AGUARDA_CPF = "APURACAO_AGUARDA_CPF"
CONVOCACAO_AGUARDANDO = "CONVOCACAO_AGUARDANDO"
CONVOCACAO_VENCIDA = "CONVOCACAO_VENCIDA"
# A convocação cuja comunicação não saiu (126, FR-4029). Ela não aguarda resposta — o prazo dela
# não começou (`convocacao/domain/prazo`) — e não está vencida pela mesma razão: o que falta é
# emitir a comunicação, e é de quem conduz.
CONVOCACAO_SEM_COMUNICACAO = "CONVOCACAO_SEM_COMUNICACAO"
# A renúncia à vaga que a pessoa confirmou no portal e a comissão ainda não registrou (208,
# FR-11254). A convocação dela não aguarda resposta: a resposta veio.
RENUNCIA_SEM_REGISTRO = "RENUNCIA_SEM_REGISTRO"
RECURSO_AGUARDANDO = "RECURSO_AGUARDANDO"
# As pessoas aptas para formalização cujos documentos ainda não foram disponibilizados ao setor
# (153, FR-6124, FR-6127). Do Edital inteiro, como o recurso aguardando: a contagem por Perfil
# identificaria a pessoa no Perfil pequeno. A regra é a da `formalizacao` (`passagem.py`).
APTAS_SEM_DISPONIBILIZACAO = "APTAS_SEM_DISPONIBILIZACAO"

# Os que a `113` acrescenta.
PERIODO_EM_CURSO = "PERIODO_EM_CURSO"
PERIODO_POR_ABRIR = "PERIODO_POR_ABRIR"
# A da `194` (FR-9661): suspensas, as inscrições podem ser retomadas, e encerrar seria fechar o
# certame sobre um conjunto que ainda pode crescer — como com o período aberto.
PERIODO_SUSPENSO = "PERIODO_SUSPENSO"
PERIODO_SEM_TERMINO = "PERIODO_SEM_TERMINO"
PRAZO_RECURSAL_EM_CURSO = "PRAZO_RECURSAL_EM_CURSO"
RETIFICACAO_HOMOLOGADA = "RETIFICACAO_HOMOLOGADA"
RETIFICACAO_EM_CURSO = "RETIFICACAO_EM_CURSO"
RASCUNHOS_NAO_ENVIAVEIS = "RASCUNHOS_NAO_ENVIAVEIS"

# Os que a `256` acrescenta: o recurso deferido cuja correção não chegou ao resultado publicado, e o
# resultado cuja divulgação ainda abriria prazo de recurso.
CORRECAO_POR_PUBLICAR = "CORRECAO_POR_PUBLICAR"
RESULTADO_POR_DIVULGAR = "RESULTADO_POR_DIVULGAR"

#: Os que continuam a correr num Edital já encerrado, e que o encerramento do **Processo** deixaria
#: sem como cumprir: ele recusa redistribuir, consolidar, classificar e divulgar. Impedem os dois
#: encerramentos (256, FR-16000; revê a D-003 da `130`).
TIPOS_NO_PROCESSO = frozenset(
    {
        PRAZO_RECURSAL_EM_CURSO,
        RECURSO_AGUARDANDO,
        REAVALIACAO_PENDENTE,
        PROVIDENCIA_PENDENTE,
        CORRECAO_POR_PUBLICAR,
        RESULTADO_POR_DIVULGAR,
    }
)


@dataclass(frozen=True)
class Situacao:
    especie: str
    tipo: str
    quantidade: int = 1
    #: O nome publicado do marco — ou da Etapa, no que não é de marco nenhum (256) —, nas situações
    #: de prazo, resultado e recurso.
    marco: str = ""
    #: O id do marco, para a tela levar até a condução dele (R-006).
    marco_id: str = ""
    #: O fim do período, do prazo recursal, ou o vencimento mais distante.
    ate: datetime | None = None
    retificacao_id: object = None
    #: A Retificação em curso não tem número: é identificada pela data de criação, como na `103`.
    criada_em: datetime | None = None
    #: Só nas Retificações em curso: `EM_ELABORACAO` ou `EM_REVISAO`.
    situacao_da_retificacao: str = ""


def recurso_pendente_do_marco(*, edital, marco):
    """`(reavaliação pendente, providência pendente)` do marco — as perguntas da publicabilidade.

    Só para marco com resultado publicado: sem publicação não há decisão de recurso a cumprir.
    Extraído do relatório da `099` (`_pendencias_de_recurso`), que passa a chamá-lo.
    """
    from processo_seletivo.divulgacao.models import PublicacaoResultado
    from processo_seletivo.recursos.application import selectors as recursos

    marco_id = str(marco["id"])
    publicacoes = list(
        PublicacaoResultado.objects.filter(edital=edital, marco_id=marco_id).values_list(
            "id", flat=True
        )
    )
    if not publicacoes:
        return False, False
    reavaliacao = bool(recursos.reavaliacoes_pendentes_do_marco(edital=edital, marco=marco))
    providencia = bool(
        recursos.providencias_pendentes_do_marco(
            edital=edital, marco_id=marco_id, marco=marco, publicacoes_do_marco=publicacoes
        )
    )
    return reavaliacao, providencia


def situacoes(edital, *, agora, ato="encerrar", com_advertencias=False):
    """As situações pendentes do Edital publicado, no instante `agora` (113).

    `ato="encerrar"` separa impedimento de advertência (FR-3528 a FR-3534); `ato="cancelar"`
    devolve as mesmas situações, todas como advertência, mais as inscrições em preenchimento
    (FR-3536). Sem `com_advertencias`, só os impedimentos — que é o que o comando confere, sob as
    travas, sem pagar a leitura do resto.

    As advertências da `099` (convocação, resultado, apuração) **não** saem daqui: são do relatório,
    e a confirmação as lê dele (FR-3535). Aqui ficam só as que a `113` acrescenta.
    """
    from processo_seletivo.publicacoes.application.selectors import effective_version

    conteudo = effective_version(edital_id=edital.id, at=agora).content
    marcos = _marcos_do_conteudo(conteudo)
    achadas = []
    from processo_seletivo.inscricoes.application.suspensao import suspensao_aberta

    suspensao = suspensao_aberta(edital.id)
    achadas.extend(
        _do_periodo(conteudo, agora, suspensao=suspensao, com_advertencias=com_advertencias)
    )
    etapas = {str(etapa["id"]): etapa for etapa in conteudo.get("stages") or []}
    achadas.extend(_dos_prazos_recursais(edital, marcos, agora))
    achadas.extend(_dos_prazos_das_etapas(edital, etapas, agora))
    achadas.extend(_dos_recursos(edital, marcos, etapas))
    achadas.extend(_das_correcoes(edital, marcos, etapas, agora))
    achadas.extend(_do_que_falta_divulgar(edital, conteudo, marcos, etapas))
    achadas.extend(_das_retificacoes(edital, com_advertencias=com_advertencias))
    if ato == "cancelar":
        if com_advertencias:
            achadas.extend(_dos_rascunhos(edital, conteudo, agora, suspensao=suspensao))
        return [_como_advertencia(situacao) for situacao in achadas]
    return achadas if com_advertencias else [s for s in achadas if s.especie == IMPEDIMENTO]


def impedimentos(edital, *, agora):
    """Só o que impede encerrar — a pergunta do comando (FR-3528)."""
    return situacoes(edital, agora=agora)


def impedimentos_do_processo(edital, *, agora):
    """O que este Edital encerrado deixa em aberto e o fim do Processo impediria de cumprir (256).

    **Só do encerrado.** No cancelado, o certame foi interrompido: o que ficou aberto continua dito
    como advertência, e não prende o Processo (FR-16004).
    """
    if edital.status != edital.Status.ENCERRADO:
        return []
    return [s for s in impedimentos(edital, agora=agora) if s.tipo in TIPOS_NO_PROCESSO]


def _como_advertencia(situacao):
    if situacao.especie == ADVERTENCIA:
        return situacao
    return Situacao(**{**situacao.__dict__, "especie": ADVERTENCIA})


def _marcos_do_conteudo(conteudo):
    """`{id do marco: marco}` do conteúdo vigente — o nome publicado e a declaração de recurso."""
    return {
        str(marco["id"]): marco
        for perfil in conteudo.get("profiles") or []
        for marco in perfil.get("classificationMilestones") or []
        if marco.get("id")
    }


def _do_periodo(conteudo, agora, *, suspensao, com_advertencias):
    """FR-3529. Por abrir e em curso com término impedem; sem término só adverte (D-008 da `113`).

    **Sem término declarado o período recebe para sempre** — a régua do recebimento não inventa
    prazo —, e impedir por ele tornaria o encerramento impossível. O Edital que não fixou o fim
    tem no encerramento o ato que põe fim ao recebimento, e a confirmação diz isso.
    """
    from processo_seletivo.inscricoes.domain import periodo as periodo_do_edital

    periodo = periodo_do_edital.periodo_de_inscricoes(conteudo, agora, suspensao=suspensao)
    if periodo.estado == periodo_do_edital.SUSPENSO:
        return [Situacao(IMPEDIMENTO, PERIODO_SUSPENSO, ate=periodo.suspensa_desde)]
    if periodo.estado == periodo_do_edital.FUTURO:
        return [Situacao(IMPEDIMENTO, PERIODO_POR_ABRIR, ate=periodo.inicio)]
    if periodo.estado != periodo_do_edital.ABERTO:
        return []
    if periodo.fim is not None:
        return [Situacao(IMPEDIMENTO, PERIODO_EM_CURSO, ate=periodo.fim)]
    return [Situacao(ADVERTENCIA, PERIODO_SEM_TERMINO)] if com_advertencias else []


def _dos_prazos_recursais(edital, marcos, agora):
    """FR-3530. A janela é a que a interposição aplica, e por isso a conta é a da publicabilidade.

    **Só o prazo em curso impede** (D-002 da `113`). A advertência do prazo não declarado —
    "recursos continuam podendo ser interpostos depois do encerramento" — saiu com a `209`
    (FR-11324): sem prazo que o sistema saiba contar, a interposição deixou de ser aceita, e não
    sobra recurso que possa chegar depois.

    Percorre os recortes que têm resultado divulgado, e não os marcos do conteúdo: o marco que uma
    Retificação tirou do conteúdo continua com a publicação dele, e a interposição continua lendo a
    norma que o ato citou.
    """
    from processo_seletivo.divulgacao.domain.publicabilidade import janela_aberta_ate
    from processo_seletivo.divulgacao.models import PublicacaoResultado

    recortes = (
        PublicacaoResultado.objects.filter(edital=edital)
        .values_list("marco_id", "lista_id")
        .distinct()
    )
    em_curso = {}
    for marco_id, lista_id in recortes:
        marco_id = str(marco_id)
        marco = marcos.get(marco_id)
        nome = (marco or {}).get("name") or ""
        fecha = janela_aberta_ate(
            edital=edital, marco_id=marco_id, marco=marco, at=agora, lista_id=lista_id
        )
        if fecha is None:
            continue
        # Duas listas do mesmo marco são um prazo só para quem lê: vale o que fecha por último.
        if marco_id not in em_curso or fecha > em_curso[marco_id][1]:
            em_curso[marco_id] = (nome, fecha)
    return [
        Situacao(IMPEDIMENTO, PRAZO_RECURSAL_EM_CURSO, marco=nome, marco_id=marco_id, ate=fecha)
        for marco_id, (nome, fecha) in em_curso.items()
    ]


def _dos_prazos_das_etapas(edital, etapas, agora):
    """O prazo aberto pela análise das inscrições (148) e pelo resultado próprio da Etapa (185).

    A `113` olhava só o dos marcos, e o Edital encerrava com a pessoa ainda no prazo (256,
    FR-16001). A conta da análise é a da interposição, `prazos_da_analise`.
    """
    from processo_seletivo.divulgacao.models import PublicacaoDaEtapa, PublicacaoDasInscricoes
    from processo_seletivo.recursos.application.interpor import prazos_da_analise
    from processo_seletivo.resultados.models import ResultadoEtapa

    fins = {}
    da_analise = PublicacaoDasInscricoes.objects.filter(edital=edital, natureza="PRELIMINAR")
    for etapa_id in set(da_analise.values_list("etapa_id", flat=True)):
        resultados = ResultadoEtapa.vigentes.filter(edital=edital, etapa_id=etapa_id)
        fins.setdefault(str(etapa_id), []).extend(
            prazos_da_analise(edital, etapa_id, list(resultados.values_list("id", flat=True)))
        )
    for etapa_id, ate in PublicacaoDaEtapa.objects.filter(
        edital=edital, natureza="PRELIMINAR"
    ).values_list("etapa_id", "recurso_ate"):
        fins.setdefault(str(etapa_id), []).append(ate)
    return [
        Situacao(
            IMPEDIMENTO, PRAZO_RECURSAL_EM_CURSO, marco=_nome(etapas, etapa_id), ate=max(correm)
        )
        for etapa_id, datas in sorted(fins.items())
        if (correm := [ate for ate in datas if ate is not None and agora <= ate])
    ]


def _nome(itens, identidade):
    return (itens.get(str(identidade)) or {}).get("name") or ""


def _das_correcoes(edital, marcos, etapas, agora):
    """O recurso deferido cuja correção ainda não está no que foi publicado (256, FR-16002).

    A correção direta e a reavaliação concluída terminam num Resultado sucessor, e ali o recurso
    parece resolvido. O publicado continua o de antes até a ordem ser refeita **e** divulgada.

    **Quem diz se a ordem precisa ser refeita é a classificação** (`estado_do_marco`), e não esta
    regra: aqui só se pergunta se houve correção depois da ordem publicada.
    """
    from processo_seletivo.classificacao.application.selectors import estado_do_marco
    from processo_seletivo.classificacao.domain.desempate import etapas_que_a_ordem_le
    from processo_seletivo.divulgacao.models import (
        PublicacaoDaEtapa,
        PublicacaoDasInscricoes,
        PublicacaoResultado,
    )
    from processo_seletivo.resultados.models import ResultadoEtapa

    corrigidos = ResultadoEtapa.vigentes.filter(edital=edital, decisao__isnull=False)
    if not corrigidos.exists():
        return []
    achadas = {}
    for publicacao in PublicacaoResultado.objects.filter(
        edital=edital, sucessoras__isnull=True
    ).select_related("ato"):
        marco_id = str(publicacao.marco_id)
        marco = marcos.get(marco_id)
        if marco is None or marco_id in achadas:
            continue
        if not corrigidos.filter(
            etapa_id__in=list(etapas_que_a_ordem_le(marco)),
            inscricao__profile_id=publicacao.perfil_id,
            consolidado_em__gt=publicacao.ato.emitido_em,
        ).exists():
            continue
        estado = estado_do_marco(
            edital=edital, marco_id=marco_id, at=agora, lista_id=publicacao.lista_id
        )
        if estado["obsoleto"] or estado["vigente"].pk != publicacao.ato_id:
            achadas[marco_id] = Situacao(
                IMPEDIMENTO, CORRECAO_POR_PUBLICAR, marco=marco.get("name") or "", marco_id=marco_id
            )

    # O que se publica por Etapa, sem marco: basta a linha publicada citar o Resultado superado.
    por_etapa = [
        (ato.etapa_id, ato.itens.exclude(resultado=None))
        for ato in PublicacaoDasInscricoes.objects.filter(edital=edital).order_by("-publicado_em")[
            :1
        ]
        if ato.etapa_id
    ]
    if edital.status == edital.Status.PUBLICADO:
        # O resultado próprio da Etapa só se republica com o Edital em andamento: depois dele, a
        # recusa não teria como ser resolvida.
        por_etapa += [
            (ato.etapa_id, ato.linhas)
            for ato in PublicacaoDaEtapa.objects.filter(edital=edital, sucessora__isnull=True)
        ]
    for etapa_id, linhas in por_etapa:
        if (
            corrigidos.filter(etapa_id=etapa_id, inscricao__in=linhas.values("inscricao_id"))
            .exclude(pk__in=linhas.values("resultado_id"))
            .exists()
        ):
            achadas[str(etapa_id)] = Situacao(
                IMPEDIMENTO, CORRECAO_POR_PUBLICAR, marco=_nome(etapas, etapa_id)
            )
    return list(achadas.values())


def _do_que_falta_divulgar(edital, conteudo, marcos, etapas):
    """O resultado pronto cuja divulgação ainda abriria prazo de recurso (256, FR-16003).

    **Cada um no encerramento em que ainda se resolve.** O do marco se divulga com o Edital já
    encerrado, e por isso só prende o Processo; o próprio da Etapa exige o Edital em andamento, e
    prende o Edital.
    """
    from processo_seletivo.classificacao.models import AtoDeOrdenacao
    from processo_seletivo.divulgacao.models import PublicacaoDaEtapa
    from processo_seletivo.editais.domain.recortes import EXCEDENTE, papel_do_recorte
    from processo_seletivo.recursos.domain.janela import janela_do_ato
    from processo_seletivo.resultados.models import ResultadoEtapa

    achadas = {}
    if edital.status == edital.Status.PUBLICADO:
        proprias = [i for i, etapa in etapas.items() if etapa.get("ownResultPublication") is True]
        if not proprias:
            return []
        publicadas = PublicacaoDaEtapa.objects.filter(edital=edital).values("etapa_id")
        for etapa_id in set(
            ResultadoEtapa.vigentes.filter(edital=edital, etapa_id__in=proprias)
            .exclude(etapa_id__in=publicadas)
            .values_list("etapa_id", flat=True)
        ):
            achadas[str(etapa_id)] = Situacao(
                IMPEDIMENTO, RESULTADO_POR_DIVULGAR, marco=_nome(etapas, etapa_id)
            )
        return list(achadas.values())
    if edital.status != edital.Status.ENCERRADO:
        return []
    for ato in AtoDeOrdenacao.objects.filter(
        edital=edital, sucessores__isnull=True, publicacoes_de_resultado__isnull=True
    ).select_related("versao", "edital"):
        marco_id = str(ato.marco_id)
        if marco_id not in marcos or janela_do_ato(ato, marco_id, vigente=conteudo) is None:
            continue
        # O recorte que saiu da operação não se divulga mais (122): esperar por ele não teria fim.
        if papel_do_recorte(conteudo, perfil_id=ato.perfil_id, lista_id=ato.lista_id) == EXCEDENTE:
            continue
        achadas[marco_id] = Situacao(
            IMPEDIMENTO,
            RESULTADO_POR_DIVULGAR,
            marco=marcos[marco_id].get("name") or "",
            marco_id=marco_id,
        )
    return list(achadas.values())


def _dos_recursos(edital, marcos, etapas):
    """FR-3531 e FR-3532 — as peças sem decisão e as decisões sem cumprimento."""
    from processo_seletivo.classificacao.domain.desempate import etapas_que_a_ordem_le
    from processo_seletivo.recursos.application.selectors import (
        aguardando_decisao,
        reavaliacoes_pendentes,
    )

    achadas = []
    aguardando = aguardando_decisao().filter(inscricao__edital=edital).count()
    if aguardando:
        achadas.append(Situacao(IMPEDIMENTO, RECURSO_AGUARDANDO, quantidade=aguardando))
    # A reavaliação da Etapa que nenhum marco publicado lê — a da análise das inscrições, ou a de
    # resultado próprio — também é obrigação, e entra pelo nome da Etapa (256, FR-16001).
    a_reavaliar = {str(decisao.etapa_id) for decisao in reavaliacoes_pendentes(edital).values()}
    for marco_id, marco in marcos.items():
        reavaliacao, providencia = recurso_pendente_do_marco(edital=edital, marco=marco)
        nome = marco.get("name") or ""
        if reavaliacao:
            a_reavaliar -= {str(etapa) for etapa in etapas_que_a_ordem_le(marco)}
            achadas.append(
                Situacao(IMPEDIMENTO, REAVALIACAO_PENDENTE, marco=nome, marco_id=marco_id)
            )
        if providencia:
            achadas.append(
                Situacao(IMPEDIMENTO, PROVIDENCIA_PENDENTE, marco=nome, marco_id=marco_id)
            )
    achadas.extend(
        Situacao(IMPEDIMENTO, REAVALIACAO_PENDENTE, marco=_nome(etapas, etapa_id))
        for etapa_id in sorted(a_reavaliar)
    )
    return achadas


def _das_retificacoes(edital, *, com_advertencias):
    """FR-3533 e FR-3534. A homologada impede; em elaboração e em revisão só se advertem (D-003)."""
    from processo_seletivo.publicacoes.models_retificacao import Retificacao

    em_curso = Retificacao.objects.filter(
        edital=edital,
        status__in=(
            Retificacao.Status.HOMOLOGADA,
            Retificacao.Status.EM_REVISAO,
            Retificacao.Status.EM_ELABORACAO,
        ),
    ).order_by("created_at", "id")
    achadas = []
    for retificacao in em_curso:
        if retificacao.status == Retificacao.Status.HOMOLOGADA:
            achadas.append(
                Situacao(
                    IMPEDIMENTO,
                    RETIFICACAO_HOMOLOGADA,
                    retificacao_id=retificacao.id,
                    criada_em=retificacao.created_at,
                )
            )
        elif com_advertencias:
            achadas.append(
                Situacao(
                    ADVERTENCIA,
                    RETIFICACAO_EM_CURSO,
                    retificacao_id=retificacao.id,
                    criada_em=retificacao.created_at,
                    situacao_da_retificacao=retificacao.status,
                )
            )
    return achadas


def _dos_rascunhos(edital, conteudo, agora, *, suspensao):
    """FR-3536 — as inscrições em preenchimento que o cancelamento impede de enviar.

    Também com as inscrições suspensas (194, T-012): a retomada as devolveria, e o cancelamento não.
    """
    from processo_seletivo.inscricoes.domain.periodo import ABERTO, SUSPENSO, periodo_de_inscricoes
    from processo_seletivo.inscricoes.models import Inscricao

    estado = periodo_de_inscricoes(conteudo, agora, suspensao=suspensao).estado
    if estado not in (ABERTO, SUSPENSO):
        return []
    quantos = Inscricao.objects.filter(edital=edital, status=Inscricao.Status.RASCUNHO).count()
    return [Situacao(ADVERTENCIA, RASCUNHOS_NAO_ENVIAVEIS, quantidade=quantos)] if quantos else []


# --- A redação ------------------------------------------------------------------------------------
#
# **A frase mora com a regra**, e não na tela: a recusa do comando e a confirmação dizem o mesmo
# texto (FR-3528, `contracts/encerramento.md`), e duas redações divergiriam. As advertências da
# `099` não estão aqui — a confirmação usa a frase do relatório para elas (FR-3535).


def _instante(momento):
    from processo_seletivo.shared.tempo import ZONA

    return momento.astimezone(ZONA).strftime("%d/%m/%Y às %H:%M")


def _dia(momento):
    from processo_seletivo.shared.tempo import ZONA

    return momento.astimezone(ZONA).strftime("%d/%m/%Y")


def _plural(n, singular, plural):
    return singular if n == 1 else plural


def frase(situacao, ato="encerrar"):
    """A frase da situação, sem pessoa nenhuma (FR-3540).

    **No cancelamento, o que é atingido, e não o que fazer antes.** "Altere o período ou cancele o
    Edital" na tela de cancelar mandaria fazer o próprio ato; ali a frase diz o efeito. As aspas são
    as da `099` (“ ”), que divide a mesma tela.
    """
    n = situacao.quantidade
    tipo = situacao.tipo
    if ato == "cancelar":
        no_cancelamento = _frase_no_cancelamento(situacao)
        if no_cancelamento:
            return no_cancelamento
    if tipo == PERIODO_EM_CURSO:
        return (
            f"O período de inscrições vai até {_instante(situacao.ate)}. Encerrar antes disso não "
            "é conclusão regular: altere o período por Retificação ou cancele o Edital"
        )
    if tipo == PERIODO_POR_ABRIR:
        return (
            f"O período de inscrições ainda não começou (abre em {_instante(situacao.ate)}). Para "
            "desistir do Edital, cancele-o"
        )
    if tipo == PERIODO_SUSPENSO:
        return (
            f"As inscrições estão suspensas desde {_dia(situacao.ate)}, e a suspensão pode ser "
            "retomada. Encerrar não é conclusão regular: retome as inscrições, espere o término "
            "publicado ou, se a interrupção for definitiva, cancele o Edital"
        )
    if tipo == PERIODO_SEM_TERMINO:
        return (
            "O Edital não declarou o término das inscrições: o encerramento põe fim ao recebimento"
        )
    if tipo == PRAZO_RECURSAL_EM_CURSO:
        return f"O prazo de recurso contra “{situacao.marco}” vai até {_instante(situacao.ate)}"
    if tipo == RECURSO_AGUARDANDO:
        return f"{n} {_plural(n, 'recurso aguarda', 'recursos aguardam')} decisão"
    if tipo == REAVALIACAO_PENDENTE:
        return f"Reavaliação determinada em recurso ainda não concluída em “{situacao.marco}”"
    if tipo == PROVIDENCIA_PENDENTE:
        return f"Providência determinada em recurso ainda não cumprida em “{situacao.marco}”"
    if tipo == CORRECAO_POR_PUBLICAR:
        return f"Correção determinada em recurso ainda não publicada em “{situacao.marco}”"
    if tipo == RESULTADO_POR_DIVULGAR:
        return (
            f"O resultado de “{situacao.marco}” ainda não foi divulgado, e a divulgação abre prazo "
            "de recurso"
        )
    if tipo == RETIFICACAO_HOMOLOGADA:
        return (
            f"A Retificação de {_dia(situacao.criada_em)} foi homologada e não publicada. "
            "Publique-a ou devolva-a"
        )
    if tipo == RETIFICACAO_EM_CURSO:
        from processo_seletivo.publicacoes.models_retificacao import Retificacao

        em_revisao = situacao.situacao_da_retificacao == Retificacao.Status.EM_REVISAO
        estado = "em revisão" if em_revisao else "em elaboração"
        return f"A Retificação de {_dia(situacao.criada_em)}, {estado}, não poderá mais prosseguir"
    if tipo == RASCUNHOS_NAO_ENVIAVEIS:
        return (
            f"{n} {_plural(n, 'inscrição em preenchimento', 'inscrições em preenchimento')} "
            f"{_plural(n, 'não poderá ser enviada', 'não poderão ser enviadas')}"
        )
    raise ValueError(tipo)


def _frase_no_cancelamento(situacao):
    tipo = situacao.tipo
    if tipo == PERIODO_EM_CURSO:
        return (
            f"O período de inscrições iria até {_instante(situacao.ate)}: o cancelamento põe fim "
            "ao recebimento agora"
        )
    if tipo == PERIODO_POR_ABRIR:
        return f"O período de inscrições abriria em {_instante(situacao.ate)}, e não abrirá"
    if tipo == PERIODO_SUSPENSO:
        return (
            f"As inscrições estão suspensas desde {_dia(situacao.ate)}: o cancelamento põe fim ao "
            "certame, e a suspensão não poderá mais ser retomada"
        )
    if tipo == RETIFICACAO_HOMOLOGADA:
        return (
            f"A Retificação de {_dia(situacao.criada_em)} foi homologada e não poderá ser publicada"
        )
    return ""
