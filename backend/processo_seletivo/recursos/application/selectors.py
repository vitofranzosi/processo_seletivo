"""A leitura dos recursos — e a situação de cada um, que é **derivada** e não coluna.

O `Recurso` não tem estado persistido (D-010). O que aconteceu com uma peça é a existência dos atos
que a alcançaram, e a situação exibida se lê deles:

```text
sem juízo de admissibilidade      →  aguardando admissibilidade
juízo negativo                    →  inadmitido (terminal)
admitido, sem decisão             →  aguardando julgamento
decisão existente                 →  decidido, e a espécie diz o efeito
```

Uma coluna seria estado a manter coerente onde a existência de linha já responde — o mesmo idioma
de `PENDENTE`/`CONSOLIDADO` na 013 e da vigência na 015 e na 017. E o primeiro lugar onde ela
apareceria é justamente aqui, por conveniência de uma tela de listagem.

**A espécie chega ao candidato em texto institucional**, nunca como enum: quem lê "Recurso deferido
— o resultado foi corrigido" entende; quem lê `CORRECAO_FIXADA`, não (FR-048, SC-021).
"""

from django.db.models import Exists, OuterRef

from processo_seletivo.classificacao.domain.desempate import etapas_que_a_ordem_le
from processo_seletivo.recursos.models import DecisaoRecurso, JuizoDeAdmissibilidade, Recurso
from processo_seletivo.shared.canonical import canonical_sha256
from processo_seletivo.shared.leitura_unica import uma_vez

AGUARDANDO_ADMISSIBILIDADE = "aguardando_admissibilidade"
INADMITIDO = "inadmitido"
AGUARDANDO_JULGAMENTO = "aguardando_julgamento"
DECIDIDO = "decidido"

SITUACOES = {
    AGUARDANDO_ADMISSIBILIDADE: "Aguardando análise de admissibilidade",
    INADMITIDO: "Recurso não admitido",
    AGUARDANDO_JULGAMENTO: "Admitido, aguardando julgamento",
    DECIDIDO: "Julgado",
}

# O que a decisão diz a **quem recorreu**. O enum descreve o efeito para o domínio; estas frases
# descrevem o que aconteceu com a pessoa, que é outra coisa e é a que a tela mostra.
ESPECIES = {
    DecisaoRecurso.Especie.INDEFERIDO: "Recurso indeferido",
    DecisaoRecurso.Especie.CORRECAO_FIXADA: "Recurso deferido — o resultado foi corrigido",
    DecisaoRecurso.Especie.REAVALIACAO_DETERMINADA: ("Recurso deferido — a etapa será reavaliada"),
    DecisaoRecurso.Especie.PROVIDENCIA_A_JUSANTE: (
        "Recurso deferido — a instituição praticará o ato corretivo"
    ),
}

# A mesma decisão, depois de a reavaliação terminar com o resultado mantido.
ETAPA_REAVALIADA = "Recurso deferido — a etapa foi reavaliada"


def recursos_do_titular(inscricao):
    """Os recursos da Inscrição, do mais recente para o mais antigo.

    Duas consultas e não uma por peça: `prefetch_related` traz juízos e decisões em bloco. Uma
    listagem que fizesse uma leitura por recurso pareceria rápida com uma peça e sumiria com dez —
    e é o defeito que a 010 já encontrou na listagem de inscrições.
    """
    peças = (
        Recurso.objects.filter(inscricao=inscricao)
        # `versao` entra no `select_related` porque `_objeto` lê o nome publicado do Marco ou da
        # Etapa: sem ele, nomear o objeto custaria uma leitura da Versão Consolidada por peça.
        .select_related("versao", "publicacao_atacada", "resultado_atacado")
        .prefetch_related("juizos", "decisoes")
        .order_by("-interposto_em")
    )
    return [resumo(peca) for peca in peças]


def resumo(peca):
    """A peça como o titular a lê: protocolo, objeto, situação e, havendo, a decisão."""
    juizo = next(iter(peca.juizos.all()), None)
    decisao = next(iter(peca.decisoes.all()), None)
    return {
        "recurso": peca,
        "protocolo": peca.protocolo,
        "interposto_em": peca.interposto_em,
        "fundamentacao": peca.fundamentacao,
        "objeto": _objeto(peca),
        "situacao": _situacao(juizo, decisao),
        "situacao_rotulo": SITUACOES[_situacao(juizo, decisao)],
        # Os dois instantes que a peça gravou, para que a tela do titular possa **exibi-los**
        # (FR-024) — e a tempestividade derivada deles, na mesma linha. Nulos quando o Edital não
        # declarou janela, e é assim que a tela sabe não escrever prazo nenhum (FR-028).
        "janela_abriu_em": peca.janela_abriu_em,
        "janela_fecha_em": peca.janela_fecha_em,
        "tempestividade_rotulo": TEMPESTIVIDADES[_tempestividade(peca)],
        "admissibilidade": (
            {"admitido": juizo.admitido, "motivo": juizo.motivo, "quando": juizo.decidido_em}
            if juizo is not None
            else None
        ),
        "decisao": (
            {
                "especie_rotulo": ESPECIES[decisao.especie],
                "motivacao": decisao.motivacao,
                # **Quem decidiu**, e não só o quê: uma decisão sem autor não é ato administrativo,
                # é um texto que apareceu. Quem julga não é quem avalia — o nome do avaliador
                # continua fora, e é essa a fronteira da FR-093.
                "quem": decisao.decidido_por,
                "quando": decisao.decidido_em,
            }
            if decisao is not None
            else None
        ),
    }


def mantido_em(peca):
    """Quando a reavaliação desta peça terminou com o resultado mantido, ou `None`.

    Fora de `resumo`, que a lista do titular chama por peça: só a página do recurso pergunta.
    """
    decisao = next(iter(peca.decisoes.all()), None)
    if decisao is None or decisao.especie != DecisaoRecurso.Especie.REAVALIACAO_DETERMINADA:
        return None
    return atos_que_mantiveram([decisao.pk]).get(decisao.pk)


def _situacao(juizo, decisao):
    if juizo is None:
        return AGUARDANDO_ADMISSIBILIDADE
    if not juizo.admitido:
        return INADMITIDO
    return DECIDIDO if decisao is not None else AGUARDANDO_JULGAMENTO


def _objeto(peca):
    """O objeto atacado, **nomeado pelo Marco ou pela Etapa** — e nunca por identificador.

    "O resultado divulgado" não identifica nada para quem tem dois marcos publicados, e "o meu
    resultado de etapa" não identifica nada para quem tem quatro Etapas. O candidato precisa
    reconhecer **o que** contestou, e o nome que ele reconhece é o que o Edital publicou: *"o
    resultado divulgado da Classificação final"*, *"o meu resultado da Prova didática"*.

    Cai no genérico quando o conteúdo não alcança o nome — marco removido por Retificação, por
    exemplo. É pior que o nome e melhor que o identificador, pela mesma razão que a 013 já
    registrou em `_nome_da_etapa`.
    """
    conteudo = peca.versao.content
    if peca.publicacao_atacada_id is not None:
        nome = _nome_do_marco(conteudo, peca.publicacao_atacada.marco_id)
        return f"o resultado divulgado da {nome}" if nome else "o resultado divulgado"
    nome = _nome_da_etapa(conteudo, peca.resultado_atacado.etapa_id)
    return f"o meu resultado da {nome}" if nome else "o meu resultado de etapa"


def _nome_do_marco(conteudo, marco_id):
    alvo = str(marco_id)
    for perfil in conteudo.get("profiles") or []:
        for marco in perfil.get("classificationMilestones") or []:
            if str(marco.get("id")) == alvo:
                return marco.get("name") or ""
    return ""


def _nome_da_etapa(conteudo, etapa_id):
    alvo = str(etapa_id)
    for etapa in conteudo.get("stages") or []:
        if str(etapa.get("id")) == alvo:
            return etapa.get("name") or ""
    return ""


# ---------------------------------------------------------------------------
# O canal da instituição
# ---------------------------------------------------------------------------

DENTRO = "dentro"
FORA = "fora"
SEM_JANELA = "sem_janela"
#: A peça que chegou antes de a janela abrir (185). A interposição a aceita — toda janela recusa só
#: o que chega depois do fim, a favor de quem recorre —, mas "dentro do prazo" diria o que não foi.
ANTES = "antes"

TEMPESTIVIDADES = {
    DENTRO: "Dentro do prazo",
    ANTES: "Antes da abertura do prazo",
    FORA: "Fora do prazo",
    # Não é omissão a corrigir: é o que o Edital declarou. Enquanto a norma não declara janela, a
    # tempestividade é juízo humano motivado, e a tela precisa dizer isso em vez de fingir um prazo
    # (D-004, FR-034).
    SEM_JANELA: "Sem prazo computável",
}


def assinatura_do_estado_da_peca(peca):
    """O resumo do que a tela leu — juízo e decisão, que é todo o estado que a peça tem.

    Não há coluna de estado a assinar (D-010): o que muda entre abrir a tela e confirmar é a
    **existência** desses dois atos, e é exatamente isso que o resumo cobre. Incluir o instante
    faria a confirmação nunca conferir.
    """
    juizo = next(iter(peca.juizos.all()), None)
    decisao = next(iter(peca.decisoes.all()), None)
    return canonical_sha256(
        {
            "recurso": str(peca.pk),
            "juizo": str(juizo.pk) if juizo is not None else None,
            "decisao": str(decisao.pk) if decisao is not None else None,
        }
    )


def recursos_do_edital(edital, *, situacao=""):
    """Os recursos recebidos, para quem julga — **sem uma consulta de impedimento sequer**.

    A listagem mostra recursos que o ator talvez não possa julgar, e é a tela da peça que nomeia o
    impedimento. Perguntar aqui custaria cinco leituras por linha, que é o custo por linha que a
    012 já recusou uma vez (T-006, FR-031).

    A fundamentação também não vem: ela é conteúdo do juízo, e a lista existe para escolher o que
    abrir.
    """
    peças = (
        Recurso.objects.filter(inscricao__edital=edital)
        .select_related("inscricao", "versao", "resultado_atacado", "publicacao_atacada")
        .prefetch_related("juizos", "decisoes")
        .order_by("interposto_em")
    )
    linhas = [_linha(peca) for peca in peças]
    return [linha for linha in linhas if not situacao or linha["situacao"] == situacao]


def recursos_a_instruir(edital):
    """Os recursos **em curso** deste Edital, para quem instrui escolher qual abrir (197, FR-9963).

    Em curso é o que a instrução ainda alcança: sem decisão e sem juízo negativo — o predicado
    `encerrado` da `036`, dito em consulta. Os dois desfechos ficam fora, porque não se instrui
    mais.

    **Não reaproveita `_linha`**, e a diferença é o ponto: a lista de quem julga mostra quem
    recorreu e o protocolo da inscrição; esta existe para escolher o que instruir, e nenhuma
    escolha dela depende disso. A fundamentação também não vem.

    Uma consulta para as peças (com a contagem de atos de instrução anotada) e uma para os juízos,
    qualquer que seja o número de recursos.
    """
    from django.db.models import Count

    pecas = (
        Recurso.objects.filter(inscricao__edital=edital)
        .exclude(Exists(DecisaoRecurso.objects.filter(recurso_id=OuterRef("pk"))))
        .exclude(
            Exists(JuizoDeAdmissibilidade.objects.filter(recurso_id=OuterRef("pk"), admitido=False))
        )
        .select_related("versao", "resultado_atacado", "publicacao_atacada")
        .prefetch_related("juizos")
        .annotate(atos_de_instrucao=Count("instrucoes"))
        .order_by("interposto_em", "id")
    )
    linhas = []
    for peca in pecas:
        situacao = _situacao(next(iter(peca.juizos.all()), None), None)
        linhas.append(
            {
                "recurso": peca,
                "protocolo": peca.protocolo,
                "objeto": _objeto(peca),
                "situacao_rotulo": SITUACOES[situacao],
                "atos_de_instrucao": peca.atos_de_instrucao,
            }
        )
    return linhas


def _linha(peca):
    juizo = next(iter(peca.juizos.all()), None)
    decisao = next(iter(peca.decisoes.all()), None)
    return {
        "recurso": peca,
        "protocolo": peca.protocolo,
        "interposto_em": peca.interposto_em,
        "candidato": peca.inscricao.nome,
        "inscricao": peca.inscricao.protocolo,
        "objeto": _objeto(peca),
        "situacao": _situacao(juizo, decisao),
        "situacao_rotulo": SITUACOES[_situacao(juizo, decisao)],
        "tempestividade": _tempestividade(peca),
        "tempestividade_rotulo": TEMPESTIVIDADES[_tempestividade(peca)],
    }


def _tempestividade(peca):
    """Derivada da janela **gravada na peça**, e não recalculada agora (FR-024).

    Recalcular responderia com a norma de hoje sobre um ato de ontem. Enquanto o degrau 8 não
    existe, nenhuma peça tem janela, e a resposta honesta é dizer que não há prazo computável.
    """
    if peca.janela_fecha_em is None:
        return SEM_JANELA
    if peca.interposto_em > peca.janela_fecha_em:
        return FORA
    if peca.janela_abriu_em and peca.interposto_em < peca.janela_abriu_em:
        return ANTES
    return DENTRO


def proveniencia(peca):
    """A lista inteira da FR-092, **numa jornada só** — sem banco e sem shell (SC-020).

    A pergunta que ela responde é a da auditoria e a do julgador: *como este recurso chegou aqui, e
    o que ele alcançou?* Responder isso hoje exigiria abrir cinco telas e cruzar identificadores à
    mão, e é exatamente o que a FR-092 recusa.

    ```text
    quem interpôs · qual Inscrição · qual objeto · qual era o ato vigente naquele instante
    sob qual versão · quando · se dentro da janela
    quem admitiu e por quê · quem decidiu e por quê
    qual efeito · qual ato superado · qual sucessor nasceu
    ```

    **É a FR-092, e não a FR-093.** Aqui aparecem identificadores técnicos e autoria de ato, porque
    quem lê é a administração; o que chega ao candidato está em `resumo`, e é outra coisa.
    """
    juizo = next(iter(peca.juizos.all()), None)
    decisao = next(iter(peca.decisoes.all()), None)
    superado = peca.resultado_atacado
    mantido = mantido_em(peca)
    return {
        "interposto_por": peca.interposto_por,
        "interposto_em": peca.interposto_em,
        "inscricao": peca.inscricao,
        "objeto": _objeto(peca),
        "objeto_identidade": str(peca.publicacao_atacada_id or peca.resultado_atacado_id or ""),
        "ato_vigente": _ato_vigente(peca),
        "versao": peca.versao,
        "janela_abriu_em": peca.janela_abriu_em,
        "janela_fecha_em": peca.janela_fecha_em,
        "tempestividade_rotulo": TEMPESTIVIDADES[_tempestividade(peca)],
        "admissibilidade": juizo,
        "decisao": decisao,
        "especie_rotulo": (
            ETAPA_REAVALIADA
            if mantido is not None
            else ESPECIES[decisao.especie]
            if decisao is not None
            else ""
        ),
        "resultado_superado": superado,
        "sucessor": _sucessor(superado),
        "mantido_em": mantido,
    }


def _ato_vigente(peca):
    """Qual era o ato de ordenação vigente quando a peça nasceu.

    No ramo da publicação ele é o ato que ela divulgou; no ramo do Resultado não há ato de
    ordenação a nomear, e afirmar um seria inventar proveniência.
    """
    if peca.publicacao_atacada_id is None:
        return None
    return peca.publicacao_atacada.ato


def _sucessor(superado):
    if superado is None:
        return None
    return next(iter(superado.sucessor.all()), None)


# ---------------------------------------------------------------------------
# A reavaliação determinada, e a pendência que dela nasce
# ---------------------------------------------------------------------------


def reavaliacoes_pendentes(edital, etapa_id=None):
    """`{(inscricao_id, etapa_id): decisao}` das reavaliações determinadas e **não cumpridas**.

    **A chave é o par, e não a inscrição.** Chaveando por inscrição, uma segunda reavaliação
    determinada para a mesma pessoa em outra Etapa sobrescrevia a primeira — e a pendência
    desaparecida liberava indevidamente a publicação definitiva do marco que a enumerava. É o tipo
    de perda que não produz erro nenhum: o dicionário simplesmente fica menor.

    Pendente é **derivado**, e não coluna (D-010): a decisão determinou reavaliar, e o cumprimento
    é a existência de um sucessor do Resultado protegido — ou do ato que o manteve, quando a nova
    avaliação saiu pior (`atos_que_mantiveram`). Uma coluna `cumprida` seria estado a manter
    coerente onde a existência de linha já responde — e o primeiro lugar onde ela apareceria é
    justamente aqui, por conveniência de uma tela de organização da Etapa (FR-066).

    Três consultas, e não uma por inscrição: as decisões da espécie, os sucessores dos Resultados
    que elas protegem e os atos que os mantiveram vêm em bloco. Perguntar por linha seria o custo
    que a 012 recusou.
    """
    decisoes = (
        DecisaoRecurso.objects.filter(
            especie=DecisaoRecurso.Especie.REAVALIACAO_DETERMINADA,
            recurso__inscricao__edital=edital,
        )
        .select_related("recurso", "resultado_protegido")
        .order_by("decidido_em")
    )
    if etapa_id is not None:
        decisoes = decisoes.filter(etapa_id=etapa_id)
    decisoes = list(decisoes)
    if not decisoes:
        return {}

    from processo_seletivo.resultados.models import ResultadoEtapa

    cumpridas = set(
        ResultadoEtapa.objects.filter(
            resultado_anterior_id__in=[item.resultado_protegido_id for item in decisoes]
        ).values_list("resultado_anterior_id", flat=True)
    )
    mantidas = atos_que_mantiveram(item.pk for item in decisoes)
    pendentes = {}
    for decisao in decisoes:
        if decisao.resultado_protegido_id not in cumpridas and decisao.pk not in mantidas:
            pendentes[(decisao.recurso.inscricao_id, decisao.etapa_id)] = decisao
    return pendentes


# O ato que encerra a reavaliação sem Resultado novo (018, FR-073).
REAVALIACAO_MANTIDA = "recurso:reavaliacao-mantida"


def atos_que_mantiveram(decisoes_ids):
    """`{decisao_id: instante}` das reavaliações concluídas com o Resultado protegido mantido.

    A nova avaliação saiu pior, e a vedação de piora impede o sucessor. Sem este ato a decisão
    ficava pendente para sempre: segurava o resultado definitivo, o encerramento do Edital e a vaga
    de cota, e a única saída era o avaliador mudar o que concluiu.
    """
    from processo_seletivo.processos.models import AtoAdministrativo

    return dict(
        AtoAdministrativo.objects.filter(
            aggregate_type=DecisaoRecurso.__name__,
            aggregate_id__in=list(decisoes_ids),
            operation=REAVALIACAO_MANTIDA,
        ).values_list("aggregate_id", "occurred_at")
    )


def encerrou_uma_reavaliacao(avaliacao):
    """Se foi esta a avaliação que a comissão leu ao encerrar com o resultado mantido.

    A concluída depois da decisão e antes do ato: a consolidação só o pratica com uma, e só uma.
    """
    if avaliacao.concluida_em is None:
        return False
    decisoes = DecisaoRecurso.objects.filter(
        especie=DecisaoRecurso.Especie.REAVALIACAO_DETERMINADA,
        recurso__inscricao_id=avaliacao.inscricao_id,
        etapa_id=avaliacao.etapa_id,
        decidido_em__lt=avaliacao.concluida_em,
    ).values_list("pk", flat=True)
    return any(quando > avaliacao.concluida_em for quando in atos_que_mantiveram(decisoes).values())


def reavaliacao_pendente_do_par(inscricao_id, etapa_id):
    """A decisão que determinou reavaliar este par e ainda não foi cumprida, ou `None`.

    A pergunta pontual que a consolidação faz antes de gravar. Ela existe separada da consulta em
    bloco porque o comando decide sobre **um** par de cada vez, e carregar o Edital inteiro para
    responder sobre uma inscrição seria ler o que não se usa.
    """
    from processo_seletivo.resultados.models import ResultadoEtapa

    decisao = (
        DecisaoRecurso.objects.filter(
            especie=DecisaoRecurso.Especie.REAVALIACAO_DETERMINADA,
            recurso__inscricao_id=inscricao_id,
            etapa_id=etapa_id,
        )
        .select_related("resultado_protegido", "recurso")
        .order_by("-decidido_em")
        .first()
    )
    if decisao is None:
        return None
    cumprida = ResultadoEtapa.objects.filter(
        resultado_anterior_id=decisao.resultado_protegido_id
    ).exists()
    return None if cumprida or atos_que_mantiveram([decisao.pk]) else decisao


# ---------------------------------------------------------------------------
# A pertinência ao marco, e as três pendências que impedem a definitiva
# ---------------------------------------------------------------------------


def _etapas_do_marco(marco):
    """As Etapas cuja nota decide a ordem do marco — as enumeradas **e as do desempate** (114).

    Até a `114` eram só as enumeradas, e o recurso contra a nota da Entrevista que desempata uma
    ordem pela Prova não alcançava aquela ordem: a definitiva saía com a nota em disputa dentro
    dela, a reavaliação determinada não a segurava, e a providência a jusante não tinha marco a
    cumprir.
    A resposta é a do cálculo, e vem de lá — uma lista daqui divergiria em silêncio (114, D-005).
    """
    return set(etapas_que_a_ordem_le(marco or {}))


def recursos_pertinentes(*, edital, marco_id, marco, publicacoes_do_marco):
    """Os recursos que dizem respeito a este marco — **dois conjuntos, e não um** (FR-084).

    ```text
    recurso contra a PublicacaoResultado daquele marco
    recurso contra ResultadoEtapa de Etapa que a ordem do marco lê
    ```

    "Que a ordem lê" é a enumerada e a que um critério de desempate compara (114, D-005): a nota da
    Entrevista que desempata uma ordem pela Prova também é um número que entra nela.

    **Sem a segunda metade, o recurso individual seria a porta por onde uma definitiva nasceria com
    um Resultado em disputa dentro dela.** É a metade fácil de esquecer, porque a primeira parece a
    natural: o recurso "do marco". Mas quem contesta a própria nota contesta um número que entra na
    ordem daquele marco, e publicá-la como definitiva enquanto isso é dizer que acabou o que não
    acabou.
    """
    etapas = _etapas_do_marco(marco)
    consulta = Recurso.objects.filter(inscricao__edital=edital).select_related("resultado_atacado")
    pertinentes = []
    identidades = {str(item) for item in publicacoes_do_marco}
    for peca in consulta:
        if peca.publicacao_atacada_id is not None:
            if str(peca.publicacao_atacada_id) in identidades:
                pertinentes.append(peca)
        elif peca.resultado_atacado is not None and str(peca.resultado_atacado.etapa_id) in etapas:
            pertinentes.append(peca)
    return pertinentes


def recursos_pendentes_do_marco(*, edital, marco_id, marco, publicacoes_do_marco):
    """Os pertinentes que **ainda não foram decididos**.

    Pendente é a ausência de decisão, e não a ausência de juízo de admissibilidade: um recurso
    inadmitido está resolvido — a instituição disse que não o conhece, e isso é resposta. O que
    impede a definitiva é a disputa em aberto (FR-082).
    """
    pertinentes = recursos_pertinentes(
        edital=edital,
        marco_id=marco_id,
        marco=marco,
        publicacoes_do_marco=publicacoes_do_marco,
    )
    if not pertinentes:
        return []
    decididos = set(
        DecisaoRecurso.objects.filter(recurso_id__in=[peca.pk for peca in pertinentes]).values_list(
            "recurso_id", flat=True
        )
    )
    inadmitidos = set(
        JuizoDeAdmissibilidade.objects.filter(
            recurso_id__in=[peca.pk for peca in pertinentes], admitido=False
        ).values_list("recurso_id", flat=True)
    )
    return [peca for peca in pertinentes if peca.pk not in decididos and peca.pk not in inadmitidos]


def recursos_pendentes_da_etapa(*, edital, etapa_id):
    """Os recursos contra resultado **desta** Etapa ainda sem decisão e não inadmitidos (148).

    A pergunta da homologação das inscrições, que não tem marco: é a segunda metade de
    `recursos_pertinentes` — o recurso contra o `ResultadoEtapa` —, com a mesma régua de pendência
    de `recursos_pendentes_do_marco`. Inadmitido está resolvido; sem decisão, não (D-004 da 148).
    """
    pecas = list(
        Recurso.objects.filter(
            inscricao__edital=edital, resultado_atacado__etapa_id=etapa_id
        ).values_list("pk", flat=True)
    )
    if not pecas:
        return []
    decididos = set(
        DecisaoRecurso.objects.filter(recurso_id__in=pecas).values_list("recurso_id", flat=True)
    )
    inadmitidos = set(
        JuizoDeAdmissibilidade.objects.filter(recurso_id__in=pecas, admitido=False).values_list(
            "recurso_id", flat=True
        )
    )
    return [peca for peca in pecas if peca not in decididos and peca not in inadmitidos]


def _sem_decisao(edital):
    """Os recursos ainda sem resposta. A régua é a de `recursos_pendentes_do_marco`: inadmitido está
    resolvido."""
    return (
        Recurso.objects.filter(inscricao__edital=edital)
        .exclude(pk__in=DecisaoRecurso.objects.values("recurso_id"))
        .exclude(pk__in=JuizoDeAdmissibilidade.objects.filter(admitido=False).values("recurso_id"))
    )


def inscricoes_sem_resposta(edital):
    """De quem são os recursos ainda sem decisão, e as reavaliações ainda não cumpridas (265).

    **De qualquer Etapa e de qualquer resultado do Edital**: a conta das vagas tira a pessoa por
    resultado de qualquer uma, e o recurso contra a banca que verifica depois da classificação é o
    caso típico.
    """
    pendentes = set(_sem_decisao(edital).values_list("inscricao_id", flat=True))
    return pendentes | {inscricao for inscricao, _ in reavaliacoes_pendentes(edital)}


def etapas_em_disputa(edital):
    """`{inscrição: Etapas}` que os recursos ainda sem decisão podem corrigir (265)."""
    disputas, versoes = {}, {}
    for peca in _sem_decisao(edital).select_related("resultado_atacado", "publicacao_atacada"):
        if peca.publicacao_atacada_id is not None:
            # A versão é o Edital inteiro: lida uma vez, e só no recurso que precisa dela.
            if peca.versao_id not in versoes:
                versoes[peca.versao_id] = peca.versao
            peca.versao = versoes[peca.versao_id]
        etapas = {str(etapa) for etapa in etapas_alcancaveis(peca)}
        disputas.setdefault(peca.inscricao_id, set()).update(etapas)
    return disputas


def etapas_alcancaveis(peca):
    """As identidades de Etapa que o remédio pode alcançar, na versão que a peça cita.

    Contra o Resultado, a Etapa dele. Contra a publicação, as que o **marco daquela publicação**
    enumera: o ato divulgado ordena aquelas, e alcançar outras seria a decisão saindo do que se
    contestou.
    """
    if peca.resultado_atacado_id is not None:
        return [peca.resultado_atacado.etapa_id]
    publicacao = peca.publicacao_atacada
    if publicacao is None:
        return []
    for perfil in peca.versao.content.get("profiles") or []:
        for marco in perfil.get("classificationMilestones") or []:
            if str(marco.get("id")) == str(publicacao.marco_id):
                return [item for item in marco.get("stages") or []]
    return []


def reavaliacoes_pendentes_do_marco(*, edital, marco):
    """As reavaliações determinadas e não cumpridas que alcançam Etapa deste marco (FR-082)."""
    etapas = _etapas_do_marco(marco)
    if not etapas:
        return {}
    return {
        par: decisao
        for par, decisao in reavaliacoes_pendentes(edital).items()
        if str(decisao.etapa_id) in etapas
    }


def providencias_pendentes_do_marco(*, edital, marco_id, marco, publicacoes_do_marco, ato=None):
    """As providências a jusante que este marco ainda não cumpriu.

    ```text
    cumprida_para(decisao, ato_candidato) =
          o ato_candidato cita a decisão
       OU existe, no MESMO marco, ato citante que já foi publicado
    ```

    **Citar não é cumprir.** Um ato pode citar a decisão e nunca ser publicado — por ficar obsoleto
    antes disso. Enquanto isso não acontecer a providência continua pendente, e **qualquer sucessor
    do marco pode recitá-la**. É essa recitação que impede o único beco possível: um `UNIQUE` sobre
    a decisão tornaria a definitiva do marco impedida para sempre no dia em que o primeiro ato
    citante ficasse obsoleto (FR-112).

    **A apuração é por marco.** Uma decisão cuja providência é normativa alcança todos os marcos que
    a regra retificada governa, e o trabalho feito num deles não libera a definitiva de outro.
    """
    from processo_seletivo.classificacao.models import CitacaoDeDecisao

    pertinentes = [
        peca
        for peca in recursos_pertinentes(
            edital=edital,
            marco_id=marco_id,
            marco=marco,
            publicacoes_do_marco=publicacoes_do_marco,
        )
    ]
    if not pertinentes:
        return []
    decisoes = list(
        DecisaoRecurso.objects.filter(
            recurso_id__in=[peca.pk for peca in pertinentes],
            especie=DecisaoRecurso.Especie.PROVIDENCIA_A_JUSANTE,
        ).select_related("recurso")
    )
    if not decisoes:
        return []

    citadas_pelo_candidato = (
        set(CitacaoDeDecisao.objects.filter(ato=ato).values_list("decisao_id", flat=True))
        if ato is not None
        else set()
    )
    # A citação **publicada**: o ato citante precisa ter divulgação, e ela precisa ser deste marco.
    cumpridas = set(
        CitacaoDeDecisao.objects.filter(
            decisao_id__in=[item.pk for item in decisoes],
            ato__marco_id=marco_id,
            ato__publicacoes_de_resultado__isnull=False,
        ).values_list("decisao_id", flat=True)
    )
    return [
        decisao
        for decisao in decisoes
        if decisao.pk not in citadas_pelo_candidato and decisao.pk not in cumpridas
    ]


def decisoes_a_citar(*, edital, marco_id, marco, publicacoes_do_marco):
    """O que a tela de emissão oferece: as providências pendentes deste marco (FR-089)."""
    return providencias_pendentes_do_marco(
        edital=edital,
        marco_id=marco_id,
        marco=marco,
        publicacoes_do_marco=publicacoes_do_marco,
    )


def causas_da_correcao(ato):
    """As decisões de recurso que motivaram este ato sucessor — **todas**, em ordem estável.

    **Duas derivações, porque há duas maneiras de um recurso corrigir um ato**, e ler só a primeira
    deixava metade das retificações anônimas:

    ```text
    citação     a providência a jusante nomeia a decisão no próprio ato — é o caminho da FR-089
    cadeia      a correção fixada e a reavaliação determinada não citam nada: elas superam o
                Resultado, e o ato sucessor passa a enumerar o sucessor no lugar do superado
    ```

    A segunda é a que a caminhada da T125 encontrou faltando: recurso deferido com correção fixada,
    ato sucessor emitido, definitiva publicada — e a página dizia só "Resultado definitivo", sem
    dizer que retificava nada nem por quê.

    **Lista, e não a primeira.** Um mesmo ato pode citar mais de uma decisão (FR-112), e é o caso
    normal quando dois deferimentos alcançam o mesmo marco: resolvem-se numa emissão só. Tomar
    `.first()` nomeava um recurso e omitia o outro — e quem recorreu e teve razão não se via na
    causa da retificação.

    **A ordem é `(decidido_em, protocolo)`**, e é ela que torna o congelamento reproduzível: o
    conteúdo publicado entra no resumo canônico, e uma ordem que dependesse do plano de consulta
    faria o mesmo ato produzir bytes diferentes a cada publicação.

    A comparação da cadeia é entre os universos do ato e do seu antecessor: o que **entrou** e
    carrega decisão de recurso é o que este ato corrigiu. Olhar só o universo de agora nomearia de
    novo, em cada ato seguinte, uma correção que já foi divulgada.
    """
    from processo_seletivo.classificacao.models import CitacaoDeDecisao
    from processo_seletivo.resultados.models import ResultadoEtapa

    decisoes = {
        citacao.decisao_id: citacao.decisao
        for citacao in CitacaoDeDecisao.objects.filter(ato_id=ato.pk).select_related(
            "decisao", "decisao__recurso"
        )
    }

    entraram = _resultados_do_universo(ato) - _resultados_do_universo(ato.ato_anterior)
    if entraram:
        for superador in ResultadoEtapa.objects.filter(
            pk__in=entraram, decisao__isnull=False
        ).select_related("decisao", "decisao__recurso"):
            decisoes.setdefault(superador.decisao_id, superador.decisao)

    return [
        {"recurso": decisao.recurso.protocolo, "quando": decisao.decidido_em}
        for decisao in sorted(
            decisoes.values(), key=lambda item: (item.decidido_em, item.recurso.protocolo)
        )
    ]


def _resultados_do_universo(ato):
    if ato is None:
        return set()
    return {
        str(item.get("id"))
        for item in (ato.universo or {}).get("stageResults") or []
        if item.get("id")
    }


# --- O parecer que o titular lê, e quando (036) --------------------------------------------------
#
# **O sistema exigia o texto pela razão de servir ao candidato, guardava o texto, e não o entregava
# a ele.** Não era omissão de quem escreveu a regra da `012` — era a regra cumprida pela metade, e é
# esta seção que fecha a outra metade (FR-522 a FR-525a).
#
# A leitura mora aqui, e não em `resultados`, porque a **condição** é do recurso: prazo recursal
# aberto, ou peça daquele titular contra aquele resultado ainda não decidida. Quem sabe responder as
# duas é este módulo; `resultados` sabe qual foi a consequência, e não até quando cabe contestá-la.

VISIVEL = "visivel"
ENCERRADO = "encerrado"
AUSENTE = "ausente"

# **Sumir em silêncio é a diferença entre a feature e um defeito** (FR-524). Encerradas as duas
# condições, a pessoa perde acesso à razão da própria eliminação — e ela continua sendo a titular
# daquele dado. O custo está dito por escrito na `D-001`; esta frase é o que impede o custo de virar
# defeito, porque a alternativa é a pessoa pensar que perdeu algo que nunca teve, ou que a tela
# falhou.
POR_QUE_SAIU = (
    "O parecer da avaliação não é mais exibido aqui: o prazo de recurso contra este resultado "
    "encerrou e não há recurso seu pendente contra ele. O texto continua registrado — nada foi "
    "apagado."
)
# **E "o prazo fechou" não é a mesma frase que "não cabe recurso por esta via."** Dizer a primeira
# sobre um marco que o Edital declarou não recorrível seria a tela mentindo com precisão, e a
# `FR-524` pede a razão verdadeira — não uma razão qualquer.
POR_QUE_NAO_APARECE = (
    "O Edital não prevê recurso contra este resultado por esta via, e por isso o parecer da "
    "avaliação não é exibido aqui. O texto continua registrado."
)
# A ausência é real, e calar sobre ela é pior do que declará-la (FR-525). A obrigatoriedade do
# parecer depende do caráter da Etapa e da forma da avaliação: na Etapa que elimina por nota abaixo
# da mínima ele é obrigatório, e fora dali pode legitimamente não existir.
NAO_HOUVE_PARECER = (
    "A avaliação deste resultado não registrou parecer. A exigência do parecer depende do caráter "
    "da Etapa e da forma da avaliação, e aqui ela não se aplicou."
)


def pareceres_do_titular(inscricao, resultados, *, agora=None):
    """`{resultado_id: {"estado", "texto"}}` para os resultados **desfavoráveis** desta Inscrição.

    Só o desfavorável entra, e é o recorte que a regra do parecer já descreve: é ele o caso em que o
    parecer é obrigatório, e é contra ele que um recurso se escreve. Resultado favorável não recebe
    linha nenhuma, e a tela dele não muda (cenário 1 do quickstart).

    **As duas condições da `FR-522`, e a segunda pende do resultado atacado** (`D-001`):

    ```text
    prazo recursal aberto para aquele resultado            → aparece
    peça dele contra AQUELE resultado, ainda em curso      → aparece, mesmo com o prazo fechado
    as duas encerradas                                     → some, E a tela diz por quê
    ```

    Peça contra **outro** resultado, e peça contra a **publicação**, não abrem este parecer:
    "recurso dele" sem recorte diria *qualquer peça em curso*, e uma peça sobre a Etapa seguinte
    reabriria o parecer de um resultado cujo prazo terminou há semanas — minimização perdida sem que
    ninguém decidisse perdê-la.

    **E "em curso" exclui a peça inadmitida**, que é terminal e nunca receberá decisão: contá-la
    manteria o parecer visível para sempre.

    **Três consultas, e o número não cresce com a quantidade de Etapas**: os Resultados com a
    Avaliação, as peças pendentes daquele titular, e as conclusões preservadas. A janela é computada
    por Resultado, com a mesma função que a interposição usa — ler o prazo por outra conta faria a
    tela prometer uma data e o comando aceitar outra.
    """
    from django.utils import timezone

    from processo_seletivo.avaliacoes.models import ConclusaoAvaliacao
    from processo_seletivo.recursos.application.interpor import (
        PRAZO_ABERTO,
        PRAZO_NAO_ADMITIDO,
        situacao_do_prazo,
    )
    from processo_seletivo.resultados.models import ResultadoEtapa

    desfavoraveis = [item["id"] for item in resultados if not item["habilitada"]]
    if not desfavoraveis:
        return {}

    agora = agora or timezone.now()
    linhas = list(
        ResultadoEtapa.objects.filter(pk__in=desfavoraveis, inscricao=inscricao).select_related(
            "avaliacao"
        )
    )
    # **Pendente é a peça que ainda pode mudar de desfecho**, e não a que só não tem decisão de
    # mérito. Juízo negativo é terminal — o banco recusa decisão sobre recurso não admitido —, de
    # modo que `decisoes__isnull=True` sozinho classificaria a peça inadmitida como pendente **para
    # sempre**, e o parecer nunca sairia da tela. A `FR-524` deixaria de ter quando acontecer.
    pendentes = set(
        Recurso.objects.filter(
            inscricao=inscricao, resultado_atacado_id__in=desfavoraveis, decisoes__isnull=True
        )
        .exclude(juizos__admitido=False)
        .values_list("resultado_atacado_id", flat=True)
    )
    conclusoes = _conclusoes_por_avaliacao(
        ConclusaoAvaliacao, [linha.avaliacao_id for linha in linhas if linha.avaliacao_id]
    )

    deliberacoes = textos_das_deliberacoes(linhas)
    lido = {}
    for linha in linhas:
        textos = []
        if linha.origem == ResultadoEtapa.Origem.DELIBERACAO:
            # **Os pareceres desfavoráveis da deliberação, sem autoria** (165, FR-7077, D-009): é
            # contra eles que se recorre. Os favoráveis ficam na contagem do motivo, e o nome de
            # quem escreveu não vai a lugar nenhum desta leitura.
            textos = [
                texto
                for avaliacao, texto in deliberacoes.get(linha.pk, [])
                if avaliacao.sentido == "DESFAVORAVEL" and texto
            ]
            texto = "\n\n".join(textos)
        else:
            texto = parecer_que_fundamenta(linha, conclusoes.get(linha.avaliacao_id, ()))
        if not texto:
            lido[linha.pk] = {"estado": AUSENTE, "texto": "", "aviso": NAO_HOUVE_PARECER}
            continue
        prazo = situacao_do_prazo(inscricao, resultado=linha, agora=agora)
        # **A segunda condição pende do resultado atacado** (`D-001`), e é por isso que `pendentes`
        # foi lido com `resultado_atacado_id__in`: peça contra outro resultado, e peça contra a
        # publicação, não entram no conjunto e não reabrem este parecer.
        if prazo == PRAZO_ABERTO or linha.pk in pendentes:
            lido[linha.pk] = {"estado": VISIVEL, "texto": texto, "textos": textos, "aviso": ""}
            continue
        aviso = POR_QUE_NAO_APARECE if prazo == PRAZO_NAO_ADMITIDO else POR_QUE_SAIU
        lido[linha.pk] = {"estado": ENCERRADO, "texto": "", "aviso": aviso}
    return lido


def parecer_que_fundamenta(resultado, conclusoes=()):
    """O parecer que fundamenta **aquele** Resultado — e não o estado de hoje da Avaliação (FR-523).

    *Vale o que o ato citou*, que é a doutrina que o projeto já aplica a ato histórico. A conclusão
    preservada é a fonte: entre as conclusões daquela Avaliação, a última que existia **quando o
    Resultado foi consolidado**. Só na ausência de conclusão preservada — dado anterior à `012` — a
    leitura cai para o campo corrente.

    **A reabertura que isto protege está hoje fechada por outra porta**, e a medição está no
    `antes-da-instrucao.md`: a `013` recusa reabrir avaliação que fundamenta Resultado, de modo que
    o campo corrente e a última conclusão coincidem sempre. Ler a conclusão de todo jeito é o que
    torna a `FR-523` verdadeira por construção, em vez de verdadeira **porque** aquela guarda
    existe — e é a guarda de outra feature, que esta não governa.

    Resultado sem Avaliação devolve vazio, e a ausência é real: o sucessor nascido de decisão
    recursal e o Resultado por Ocorrência não têm avaliador nenhum a citar.
    """
    for conclusao in conclusoes:
        if conclusao.concluida_em <= resultado.consolidado_em:
            return (conclusao.parecer or "").strip()
    avaliacao = resultado.avaliacao
    return (avaliacao.parecer or "").strip() if avaliacao is not None else ""


def textos_das_deliberacoes(resultados):
    """`{resultado_id: [(avaliação, texto)]}` dos Resultados deliberados, em duas consultas (165).

    **O texto é o da conclusão que fundamentou o Resultado**, pela regra de `parecer_que_fundamenta`
    aplicada a cada parecer: uma reabertura posterior não troca o que o titular lê. A autoria viaja
    na Avaliação, e é quem chama que decide se a mostra — a autoridade recursal, sim; o titular,
    nunca (FR-7081). Duas consultas para o lote, e não duas por Resultado: o acompanhamento tem
    orçamento, e um titular pode ter Resultado deliberado em mais de uma Etapa.
    """
    from processo_seletivo.avaliacoes.models import Avaliacao, ConclusaoAvaliacao
    from processo_seletivo.resultados.models import ResultadoEtapa

    deliberados = {
        resultado.pk: resultado
        for resultado in resultados
        if resultado.origem == ResultadoEtapa.Origem.DELIBERACAO
    }
    if not deliberados:
        return {}
    pareceres = list(
        Avaliacao.objects.filter(deliberacao__resultado_id__in=deliberados)
        .select_related("deliberacao")
        .order_by("concluida_em", "id")
    )
    conclusoes = _conclusoes_por_avaliacao(ConclusaoAvaliacao, [item.id for item in pareceres])
    textos = {identidade: [] for identidade in deliberados}
    for avaliacao in pareceres:
        resultado = deliberados[avaliacao.deliberacao.resultado_id]
        texto = (avaliacao.parecer or "").strip()
        for conclusao in conclusoes.get(avaliacao.id, ()):
            if conclusao.concluida_em <= resultado.consolidado_em:
                texto = (conclusao.parecer or "").strip()
                break
        textos[resultado.pk].append((avaliacao, texto))
    return textos


def textos_da_deliberacao(resultado):
    """`[(avaliação, texto)]` de um Resultado deliberado — o lote de um só."""
    return textos_das_deliberacoes([resultado]).get(resultado.pk, [])


def _conclusoes_por_avaliacao(modelo, avaliacao_ids):
    """As conclusões preservadas de cada Avaliação, **da mais recente para a mais antiga**.

    A ordem é o que permite a `parecer_que_fundamenta` parar no primeiro casamento: a primeira
    conclusão cuja data não é posterior ao Resultado é, por construção, a que o fundamentou.
    """
    if not avaliacao_ids:
        return {}
    agrupadas = {}
    for conclusao in modelo.objects.filter(avaliacao_id__in=avaliacao_ids).order_by(
        "avaliacao_id", "-ordem"
    ):
        agrupadas.setdefault(conclusao.avaliacao_id, []).append(conclusao)
    return agrupadas


def conteudos_citados(publicacoes):
    """`{ato_id: conteúdo}` da versão que cada ato divulgado citou — uma consulta (RC-121).

    A página do Edital lê o prazo de vários resultados de uma vez, e cada um cita a sua versão: uma
    leitura por resultado seria a consulta por linha que os orçamentos recusam. As versões distintas
    são poucas, e o conteúdo de cada uma vem uma vez por ato.
    """
    from processo_seletivo.classificacao.models import AtoDeOrdenacao

    identidades = {publicacao.ato_id for publicacao in publicacoes}
    if not identidades:
        return {}
    return dict(
        AtoDeOrdenacao.objects.filter(pk__in=identidades).values_list("id", "versao__content")
    )


@uma_vez
def conteudo_citado(publicacao):
    """O conteúdo da versão que o ato divulgado por esta publicação citou (RC-121)."""
    return conteudos_citados([publicacao]).get(publicacao.ato_id) or {}


def janela_da_publicacao_divulgada(publicacao, *, conteudo=None, vigente=None):
    """`(abre, fecha)` do prazo de recurso contra uma publicação de resultado, ou `None` (047).

    **É a conta da interposição, e não uma cópia dela.** A interposição, o acompanhamento do
    candidato, a página pública do resultado e a conferência da definitiva leem esta função, e por
    isso não têm como dizer datas diferentes para o mesmo prazo (`FR-769`, `SC-284`).

    **A norma é a da versão que o ato citou, salvo o que a vigente concede** — decisão do usuário
    de 28/09 sobre o RC-121 (`recursos/domain/janela.py`, `declaracao_aplicavel`). Até então era só
    a vigente, e a `047` registrou que, se a regra mudasse, mudaria aqui e as superfícies
    acompanhariam juntas (`D-005`): é o que aconteceu. Encurtar ou retirar a janela por Retificação
    não alcança o ato já divulgado; fazê-la nascer ou alongá-la, alcança.

    `conteudo` é o conteúdo **citado pelo ato desta publicação**, e `vigente` o do Edital agora,
    quando quem chama já os tem na mão — a página do Edital, que lê vários resultados de uma vez.
    Sem eles, a função os lê.

    `None` quando não há janela declarada, quando ela não é computável, ou quando o Edital declarou
    que não cabe recurso: nos três casos o sistema **não inventa prazo** (`FR-771`).
    """
    from processo_seletivo.recursos.domain.janela import janela_da_publicacao

    return janela_da_publicacao(
        publicacao,
        _declaracao_da_publicacao(publicacao, conteudo=conteudo, vigente=vigente),
    )


def edital_nega_recurso(publicacao, *, conteudo=None, vigente=None):
    """O Edital declarou que não cabe recurso contra este resultado? (225, FR-12754)

    **O silêncio não é negativa.** `admite_recurso` responde `False` também para o marco que não
    disse nada, e ali é defesa (209, D-003). Dizer ao público que não cabe afirma norma, e só a
    resposta declarada a sustenta.
    """
    declaracao = _declaracao_da_publicacao(publicacao, conteudo=conteudo, vigente=vigente)
    return isinstance(declaracao, dict) and declaracao.get("admits") is False


#: O que acontece com o prazo de recurso se o ato for publicado agora.
PRAZO_NOVO, DIVULGADO_ANTES, NAO_CABE = "novo", "divulgado_antes", "nao_cabe"


def prazo_ao_publicar(ato, *, sucede, vigente, agora):
    """`(espécie, fecha)` do prazo de recurso que publicar este ato agora produz, ou `None` (270).

    A conta é a da publicação já feita (`janela_da_publicacao_divulgada`), dita antes dela: a mesma
    declaração, e a mesma âncora. Republicar o mesmo ato não abre prazo novo, e quem confirma lê o
    que já corria. `None` quando o Edital nada declarou: o silêncio não é negativa.
    """
    from processo_seletivo.recursos.domain.janela import (
        computavel,
        contar,
        declaracao_aplicavel,
        declaracao_do_marco,
        janela_da_publicacao,
    )

    declaracao = declaracao_aplicavel(
        declaracao_do_marco(ato.versao.content, ato.marco_id),
        declaracao_do_marco(vigente, ato.marco_id),
    )
    computada = computavel(declaracao)
    if computada is None:
        nega = isinstance(declaracao, dict) and declaracao.get("admits") is False
        return (NAO_CABE, None) if nega else None
    if sucede is not None and sucede.ato_id == ato.id:
        return DIVULGADO_ANTES, janela_da_publicacao(sucede, declaracao)[1]
    return PRAZO_NOVO, contar(abertura=agora, dias=computada["dias"])[1]


def _declaracao_da_publicacao(publicacao, *, conteudo=None, vigente=None):
    """A declaração que governa esta publicação: a citada, salvo o que a vigente concede."""
    from processo_seletivo.comissoes.domain.etapas import conteudo_vigente
    from processo_seletivo.recursos.domain.janela import (
        declaracao_aplicavel,
        declaracao_do_marco,
    )

    if conteudo is None:
        conteudo = conteudo_citado(publicacao)
    if vigente is None:
        vigente = conteudo_vigente(publicacao.edital)
    return declaracao_aplicavel(
        declaracao_do_marco(conteudo, publicacao.marco_id),
        declaracao_do_marco(vigente, publicacao.marco_id),
    )


def aguardando_decisao():
    """As peças que esperam decisão — sem juízo, ou admitidas e sem decisão.

    As duas condições são as mesmas que a situação da peça usa (`_situacao`, neste módulo): sem
    juízo, aguarda admissibilidade; admitida e sem decisão, aguarda julgamento; o resto está
    decidido. Uma definição só para a contagem de um Edital, para a da página inteira e para o
    impedimento de encerrar (113, FR-3531). Morava em `interface/acoes.py`, e o encerramento, que é
    comando, não alcança a interface.
    """
    juizo = JuizoDeAdmissibilidade.objects.filter(recurso_id=OuterRef("pk"))
    decisao = DecisaoRecurso.objects.filter(recurso_id=OuterRef("pk"))
    return Recurso.objects.filter(
        ~Exists(juizo) | (Exists(juizo.filter(admitido=True)) & ~Exists(decisao))
    )
