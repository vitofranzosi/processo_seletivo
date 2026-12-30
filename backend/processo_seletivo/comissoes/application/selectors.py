"""As leituras da 011: a organização do trabalho e a área pessoal de quem trabalha.

Toda Etapa vem de `etapas_vigentes()`, e a alocação órfã é **derivada na leitura** — comparação da
alocação com o conteúdo vigente, sem campo, sem sincronizador e sem cópia da Etapa (FR-047).
"""

from uuid import UUID

from processo_seletivo.avaliacoes.domain.previsao import avaliacoes_previstas
from processo_seletivo.comissoes.domain import funcoes
from processo_seletivo.comissoes.domain.etapas import conteudo_vigente, etapas_vigentes
from processo_seletivo.comissoes.models import AlocacaoEtapa, Funcao, MembroComissao
from processo_seletivo.editais.domain.cronograma import periodo_da_etapa
from processo_seletivo.editais.domain.documentos import NA_CONVOCACAO, do_momento
from processo_seletivo.processos.models import Edital
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.texto import dobrar


def _etapas_ou_nada(edital):
    """As Etapas vigentes, ou `None` quando o Edital ainda não foi publicado."""
    try:
        return etapas_vigentes(edital)
    except DomainError:
        return None


def comissoes_da_pessoa(ator):
    """Os vínculos ativos desta identidade, com o Processo de cada um.

    É o que faltava para as telas herdadas: elas decidiam por `ator.permissions`, e a base
    contextual da 011 não existia para elas. Quem preside uma comissão sem papel sistêmico lia
    "sua conta não possui nenhum papel de responsabilidade" — verdade sobre a capacidade
    sistêmica, e falsa sobre o que a pessoa pode fazer.
    """
    if ator is None or not getattr(ator, "subject", ""):
        return []
    return list(
        MembroComissao.objects.filter(
            ativo=True,
            identity_subject=ator.subject,
            processo__institution_scope=ator.institution_scope,
        )
        .select_related("processo")
        .order_by("processo__institutional_code")
    )


def pessoas_da_trilha(processo):
    """Quem já integrou a comissão, para o filtro da auditoria — inclusive quem saiu.

    A trilha existe para responder sobre atos passados, então excluir quem foi removido
    esconderia justamente o caso que se investiga. A lista é única por identificador: quem saiu
    e voltou tem duas linhas de vínculo e uma entrada só aqui.
    """
    vistos = {}
    # Em ordem de criação, deixando o vínculo mais novo sobrescrever: quem saiu e voltou com
    # outro rótulo é procurado pelo nome de agora, não pelo de antes. Rótulo vazio não apaga um
    # que existia — a ausência não é informação mais recente, é ausência.
    for membro in MembroComissao.objects.filter(processo=processo).order_by("criado_em"):
        anterior = vistos.get(membro.identity_subject, {}).get("rotulo", "")
        vistos[membro.identity_subject] = {
            "subject": membro.identity_subject,
            "rotulo": membro.display_label or anterior,
        }
    return sorted(vistos.values(), key=lambda p: chave_de_leitura(p["rotulo"] or p["subject"]))


def preside(ator, processo):
    """Se esta identidade preside **este** Processo. Usado pelas telas herdadas."""
    return any(
        v.processo_id == processo.id and v.funcao == Funcao.PRESIDENTE
        for v in comissoes_da_pessoa(ator)
    )


def membros(processo):
    """A comissão, na ordem em que a tela é lida: presidência primeiro, depois pelo nome.

    Ordenar por `identity_subject` mostrava “Maria Silva” e ordenava por “maria.presidente”.
    Com cinco pessoas ninguém nota; com quarenta, a lista parece embaralhada. A ordenação é em
    memória porque a chave é a que se exibe, e ela mistura dois campos.
    """
    ativos = list(MembroComissao.objects.filter(processo=processo, ativo=True))
    ativos.sort(
        key=lambda m: (
            m.funcao != Funcao.PRESIDENTE,
            chave_de_leitura(m.display_label or m.identity_subject),
        )
    )
    return ativos


def chave_de_leitura(nome):
    """A chave de ordenação de qualquer nome exibido nesta feature.

    Ignora acento: ordenar por codepoint joga todo nome acentuado para o fim da lista, e numa
    comissão brasileira isso não parece uma escolha de ordenação, parece defeito.

    **Recebe o texto, e não o membro**, de propósito. A versão anterior recebia `MembroComissao`,
    e por isso o filtro da trilha — que trabalha com dicionários — não pôde reusá-la e ordenou
    com `casefold()` puro, reintroduzindo o mesmo defeito nove linhas abaixo da correção. Duas
    ordenações por nome no mesmo arquivo é que era o problema; agora é uma.
    """
    # A dobra mora em `shared/texto.py` desde a `024`, que precisou dela na busca da vitrine: uma
    # terceira cópia da mesma operação era o risco que o parágrafo acima já nomeia.
    return dobrar(nome)


def tem_presidente(processo):
    return MembroComissao.objects.filter(
        processo=processo, ativo=True, funcao=Funcao.PRESIDENTE
    ).exists()


def situacao_da_presidencia(processo):
    """`(tem presidente, toda a presidência suspensa)`, numa consulta, para a tela da comissão.

    A primeira é a composição, que lê o vínculo; a segunda, por que ninguém dela conduz (227).
    """
    suspensas = list(
        funcoes.presidencias().filter(processo=processo).values_list("acesso_suspenso", flat=True)
    )
    return bool(suspensas), bool(suspensas) and all(suspensas)


def editais_alocaveis(processo):
    """Os Editais do Processo que já têm conteúdo vigente, na ordem da tela."""
    return list(Edital.objects.filter(processo=processo).order_by("year", "number"))


def organizacao(processo):
    """Por Edital, e depois por Etapa — porque a Etapa pertence ao Edital (D-001).

    Dois Editais do mesmo Processo podem ter Etapas homônimas; sem o Edital antes, a tela
    apresentaria dois objetos distintos com o mesmo nome (EC-012).
    """
    alocacoes = list(
        AlocacaoEtapa.objects.filter(membro__processo=processo, ativo=True).select_related(
            "membro", "edital"
        )
    )
    por_etapa = {}
    for alocacao in alocacoes:
        por_etapa.setdefault((alocacao.edital_id, alocacao.etapa_id), []).append(alocacao)

    resultado = []
    for edital in editais_alocaveis(processo):
        try:
            conteudo = conteudo_vigente(edital)
        except DomainError:
            # Estado vazio de "não há Edital publicado" — distinto do de "o Edital publicado não
            # tem Etapas" (EC-008, EC-014).
            resultado.append({"edital": edital, "publicado": False, "etapas": []})
            continue
        vigentes = {UUID(etapa["id"]): etapa for etapa in conteudo.get("stages") or []}
        ativos = membros(processo)
        etapas = []
        for etapa_id, dados in vigentes.items():
            do_grupo = por_etapa.get((edital.id, etapa_id), [])
            ja_alocados = {a.membro_id for a in do_grupo}
            etapas.append(
                {
                    "id": etapa_id,
                    "nome": dados.get("name", ""),
                    "ordem": dados.get("order", 0),
                    # Quantas avaliações o Edital pede por inscrição: o mínimo de gente apta que a
                    # Etapa precisa, sem meta inventada (250, FR-15308; FR-042 da `011`).
                    "previstas": avaliacoes_previstas(dados),
                    "alocacoes": do_grupo,
                    "total": len(do_grupo),
                    "sem_membros": not do_grupo,
                    # Oferecer quem já está alocado é a tela produzindo o próprio 409.
                    "alocaveis": [m for m in ativos if m.id not in ja_alocados],
                }
            )
        etapas.sort(key=lambda e: (e["ordem"], e["nome"]))
        resultado.append(
            {
                "edital": edital,
                "publicado": True,
                "etapas": etapas,
                # Do conteúdo vigente, e não da linha do Edital: o documento que uma Retificação
                # acrescenta não tem linha, e a conferência dele não teria a quem se designar.
                "pede_documento": bool(
                    do_momento(conteudo.get("documentRequirements"), NA_CONVOCACAO)
                ),
            }
        )
    return resultado


def orfas(processo):
    """Alocações ativas cuja Etapa não está mais no conteúdo vigente (EC-011).

    Derivadas aqui, e não persistidas: o que torna a alocação órfã é a identidade sair do
    conteúdo vigente, e não o conteúdo da Etapa mudar.
    """
    vigentes_por_edital = {}
    encontradas = []
    for alocacao in AlocacaoEtapa.objects.filter(
        membro__processo=processo, ativo=True
    ).select_related("membro", "edital"):
        if alocacao.edital_id not in vigentes_por_edital:
            vigentes_por_edital[alocacao.edital_id] = _etapas_ou_nada(alocacao.edital)
        vigentes = vigentes_por_edital[alocacao.edital_id]
        if vigentes is None or alocacao.etapa_id not in vigentes:
            encontradas.append(alocacao)
    return encontradas


def etapas_do_membro(membro):
    """As Etapas de uma pessoa, com o Edital de cada uma (FR-040)."""
    return _atribuicoes(
        AlocacaoEtapa.objects.filter(membro=membro, ativo=True).select_related("edital")
    )


def etapas_por_membro(processo):
    """O mesmo que `etapas_do_membro`, para a comissão inteira — em consulta única.

    Chamar a versão por pessoa dentro do laço da tela custava cinco consultas por membro: uma
    das alocações e as da Versão Consolidada, que não se aproveitavam entre iterações. Numa
    comissão de quarenta — o tamanho que mil candidatos pedem — eram mais de duzentas consultas
    para desenhar uma lista. Aqui a leitura é uma, e o conteúdo vigente de cada Edital é aberto
    uma vez só.
    """
    alocacoes = AlocacaoEtapa.objects.filter(membro__processo=processo, ativo=True).select_related(
        "edital", "edital__processo", "membro"
    )
    por_membro = {}
    for item in _atribuicoes(alocacoes):
        por_membro.setdefault(item["alocacao"].membro_id, []).append(item)
    return por_membro


def minhas_etapas(ator, *, processo=None):
    """Todos e somente os objetos com alocação ativa desta identidade, no escopo dela (FR-043).

    Sem exceção por papel: privilégio administrativo não injeta Etapa aqui (FR-044, D-006).

    `processo` recorta às alocações daquele Processo **na consulta** (147, FR-5309): cada Edital
    alocado custa a leitura das Etapas vigentes dele, e a página do Processo pagava pelas de todos.
    """
    if ator is None or not getattr(ator, "subject", ""):
        return []
    alocacoes = AlocacaoEtapa.objects.filter(
        ativo=True,
        membro__ativo=True,
        membro__identity_subject=ator.subject,
        membro__processo__institution_scope=ator.institution_scope,
    ).select_related("edital", "edital__processo", "membro")
    if processo is not None:
        alocacoes = alocacoes.filter(membro__processo=processo)
    return _atribuicoes(alocacoes)


def _conteudo_ou_nada(edital):
    """O conteúdo vigente, ou `{}` quando o Edital ainda não foi publicado."""
    try:
        return conteudo_vigente(edital) or {}
    except DomainError:
        return {}


def _atribuicoes(alocacoes):
    conteudo_por_edital = {}
    itens = []
    for alocacao in alocacoes:
        if alocacao.edital_id not in conteudo_por_edital:
            # O conteúdo, e não só as Etapas: o fim do período sai do mesmo documento, sem uma
            # leitura a mais (171, T-008).
            conteudo_por_edital[alocacao.edital_id] = _conteudo_ou_nada(alocacao.edital)
        conteudo = conteudo_por_edital[alocacao.edital_id]
        vigentes = {UUID(str(e["id"])): e for e in conteudo.get("stages") or []}
        dados = vigentes.get(alocacao.etapa_id)
        if dados is None:
            # A órfã não aparece para quem foi alocado: ela não concede acesso (FR-047).
            continue
        itens.append(
            {
                "alocacao": alocacao,
                "edital": alocacao.edital,
                "processo": alocacao.edital.processo,
                "etapa_id": alocacao.etapa_id,
                "nome": dados.get("name", ""),
                "ordem": dados.get("order", 0),
                # O fim do período da Etapa, para "até dd/mm" na linha de avaliar (171, FR-7326).
                "fim": periodo_da_etapa(conteudo, dados)[1],
            }
        )
    itens.sort(key=lambda i: (i["edital"].year, _numero(i["edital"].number), i["ordem"]))
    return itens


def _numero(valor):
    """`number` é texto, então "11" viria antes de "2" numa ordenação lexicográfica."""
    bruto = (valor or "").strip()
    return (0, int(bruto), "") if bruto.isdigit() else (1, 0, bruto)


def resumo_da_organizacao(organizacao, membros_ativos):
    """As três contagens que a tela existe para dar, antes do detalhe.

    O responsável abre a Alocação para saber onde falta gente. Fazê-lo contar cartões numa banca
    de quarenta é entregar o dado e esconder a resposta.
    """
    etapas = [e for grupo in organizacao if grupo["publicado"] for e in grupo["etapas"]]
    alocados = {alocacao.membro_id for etapa in etapas for alocacao in etapa["alocacoes"]}
    return {
        "etapas": len(etapas),
        "com_equipe": sum(1 for e in etapas if not e["sem_membros"]),
        "sem_equipe": sum(1 for e in etapas if e["sem_membros"]),
        "membros": len(membros_ativos),
        "sem_atribuicao": sum(1 for m in membros_ativos if m.id not in alocados),
        "editais_sem_publicacao": sum(1 for g in organizacao if not g["publicado"]),
    }


def matriz(processo, *, busca="", edital_id=None, organizada=None):
    """A distribuição inteira: pessoas nas linhas, Etapas nas colunas, alocação no cruzamento.

    A organização por Etapa repetia a lista de avaliadores dentro de cada uma — com cinquenta
    pessoas e quatro Etapas eram duzentos rótulos para cinquenta nomes, e o presidente procurava
    os mesmos doze quatro vezes. A matriz inverte o índice: a tela passa a ser indexada por
    pessoa, que é como o trabalho é pensado, e o estado inteiro fica visível de uma vez — coisa
    que nenhuma tela mostrava.

    `busca` filtra **linhas**. Quem some da tela não pode ser afetado pelo envio, e é por isso
    que o comando recebe o escopo do que foi desenhado em vez de deduzir a distribuição inteira.
    """
    # `edital_id` mostra um Edital por vez (250), e `organizada` evita ler a organização de novo.
    colunas = []
    for grupo in organizada if organizada is not None else organizacao(processo):
        if edital_id is not None and str(grupo["edital"].id) != str(edital_id):
            continue
        for etapa in grupo["etapas"]:
            colunas.append(
                {
                    "edital": grupo["edital"],
                    "etapa_id": etapa["id"],
                    "nome": etapa["nome"],
                    "chave": f"{grupo['edital'].id}:{etapa['id']}",
                    "total": etapa["total"],
                    "sem_membros": etapa["sem_membros"],
                }
            )
    alocadas = {
        (a.edital_id, a.etapa_id, a.membro_id)
        for a in AlocacaoEtapa.objects.filter(membro__processo=processo, ativo=True)
    }
    alvo = chave_de_leitura(busca) if busca else ""
    linhas = []
    for membro in membros(processo):
        if alvo and alvo not in chave_de_leitura(
            f"{membro.display_label} {membro.identity_subject}"
        ):
            continue
        celulas = [
            {
                "coluna": coluna,
                "chave": f"{coluna['chave']}:{membro.id}",
                "marcada": (coluna["edital"].id, coluna["etapa_id"], membro.id) in alocadas,
            }
            for coluna in colunas
        ]
        linhas.append(
            {
                "membro": membro,
                "celulas": celulas,
                "total": sum(1 for c in celulas if c["marcada"]),
            }
        )
    return {
        "colunas": colunas,
        "linhas": linhas,
        "editais": {c["edital"].id: c["edital"] for c in colunas}.values(),
        "busca": busca,
    }


def identidades_com_trabalho(escopo, *, limite=12):
    """Quem, neste ambiente, tem trabalho de comissão — para o seletor de identidade oferecer.

    **Existe pelo mesmo motivo que o seletor existe**: enquanto o diretório institucional não é
    integrado (FR-058 da 012), a identidade vem de um campo de texto livre, e presidir ou avaliar
    **não é papel** — vem do vínculo com a comissão. Quem digita o próprio nome entra sem vínculo
    nenhum e vê uma página vazia, sem nada dizendo que os nomes com trabalho são outros. O campo
    em branco é uma parede antes de qualquer percurso.

    Some quando o diretório chegar, junto com o seletor inteiro.
    """
    from processo_seletivo.avaliacoes.models import Atribuicao

    membros = list(
        MembroComissao.objects.filter(ativo=True, processo__institution_scope=escopo)
        .select_related("processo")
        .order_by("identity_subject")
    )
    if not membros:
        return []
    alocacoes = {}
    for membro_id, edital_id, etapa_id in AlocacaoEtapa.objects.filter(
        ativo=True, membro__in=membros
    ).values_list("membro_id", "edital_id", "etapa_id"):
        alocacoes.setdefault(membro_id, set()).add((edital_id, etapa_id))
    pendentes = {}
    for membro_id in (
        Atribuicao.objects.filter(membro__in=membros, ativo=True)
        .exclude(avaliacao__estado="CONCLUIDA")
        .values_list("membro_id", flat=True)
    ):
        pendentes[membro_id] = pendentes.get(membro_id, 0) + 1

    por_pessoa = {}
    for membro in membros:
        pessoa = por_pessoa.setdefault(
            membro.identity_subject,
            {
                "subject": membro.identity_subject,
                "rotulo": membro.display_label or "",
                "preside": [],
                "integra": [],
                "etapas": set(),
                "pendentes": 0,
            },
        )
        pessoa["rotulo"] = pessoa["rotulo"] or (membro.display_label or "")
        alvo = "preside" if membro.funcao == Funcao.PRESIDENTE else "integra"
        pessoa[alvo].append(membro.processo.institutional_code)
        pessoa["etapas"].update(alocacoes.get(membro.id, ()))
        pessoa["pendentes"] += pendentes.get(membro.id, 0)

    pessoas = [{**p, "etapas": len(p["etapas"])} for p in por_pessoa.values()]
    for pessoa in pessoas:
        pessoa["resumo"] = _resumo_do_trabalho(pessoa)
    # Quem preside primeiro, depois quem tem mais trabalho pendente: é a ordem em que a lista
    # responde “por onde eu entro para ver alguma coisa”.
    pessoas.sort(key=lambda p: (not p["preside"], -p["pendentes"], -p["etapas"], p["subject"]))
    return pessoas[:limite]


def _resumo_do_trabalho(pessoa):
    """Uma linha dizendo o que aquela identidade alcança — e não só que ela existe."""
    partes = []
    if pessoa["preside"]:
        partes.append("preside " + ", ".join(sorted(set(pessoa["preside"]))))
    if pessoa["integra"]:
        partes.append("integra " + ", ".join(sorted(set(pessoa["integra"]))))
    if pessoa["etapas"]:
        partes.append(
            f"{pessoa['etapas']} Etapa{'s' if pessoa['etapas'] > 1 else ''} alocada"
            f"{'s' if pessoa['etapas'] > 1 else ''}"
        )
    if pessoa["pendentes"]:
        partes.append(
            f"{pessoa['pendentes']} avaliação pendente"
            if pessoa["pendentes"] == 1
            else f"{pessoa['pendentes']} avaliações pendentes"
        )
    return " · ".join(partes)
