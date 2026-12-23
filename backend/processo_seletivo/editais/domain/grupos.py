"""Os grupos de prioridade de um Edital, lidos do conteúdo publicado (204).

**O grupo não é Modalidade** (FR-10804): não reserva vaga, não tem Regra Normativa e não forma lista
de concorrência. É uma categoria ordenada, do Edital inteiro, que o candidato escolhe na inscrição e
que vem **antes da nota** na ordem dos marcos que declaram a prioridade.

**Uma leitura só, para todo mundo que precisa dela**: a inscrição, que oferece; o cálculo, que
ordena; a publicação, que divide; o documento, que descreve. Cada um lendo `priorityGroups` do seu
jeito, a primeira divergência ordenaria por uma ordem e publicaria outra.

Puro: recebe o conteúdo e responde.
"""

import unicodedata

CHAVE_DA_RAIZ = "priorityGroups"
CHAVE_DO_MARCO = "groupPriority"
CHAVE_DA_ETAPA = "provesPriorityGroup"

#: O menor número de grupos que diz alguma coisa: com um só, não há quem venha antes de quem.
MINIMO = 2

#: O tamanho do nome, um só para a composição, a cópia e a Retificação: um nome que esta publicasse
#: acima do que a coluna do rascunho guarda faria falhar a cópia do Edital.
MAXIMO_DO_NOME = 120


def normalizar_nome(nome) -> str:
    """O nome para comparação: sem caixa, sem acento e sem espaço repetido (FR-10802).

    "Grupo 1" e "grupo  1" são o mesmo nome para quem lê a lista de inscritos, e dois grupos que o
    candidato não distingue são um grupo declarado duas vezes.
    """
    decomposto = unicodedata.normalize("NFKD", str(nome or ""))
    sem_acento = "".join(letra for letra in decomposto if not unicodedata.combining(letra))
    return " ".join(sem_acento.casefold().split())


def do_edital(conteudo) -> list[dict]:
    """Os grupos na ordem de prioridade — sempre por `position`, e nunca pela posição no array.

    O conteúdo sai da publicação já ordenado; quem o lê depois de uma Retificação que trocou as
    posições, não. Quem ordena é a posição publicada.
    """
    declarados = (conteudo or {}).get(CHAVE_DA_RAIZ)
    if not isinstance(declarados, list):
        return []
    return sorted(
        (grupo for grupo in declarados if isinstance(grupo, dict)),
        key=lambda grupo: (
            grupo.get("position") if isinstance(grupo.get("position"), int) else 0,
            str(grupo.get("id") or ""),
        ),
    )


def tem_grupos(conteudo) -> bool:
    return bool(do_edital(conteudo))


def por_id(conteudo) -> dict[str, dict]:
    return {str(grupo.get("id")): grupo for grupo in do_edital(conteudo)}


def precedencia(conteudo) -> dict[str, int]:
    """`id do grupo → 1, 2, 3…`, na ordem de prioridade."""
    return {str(grupo.get("id")): ordem for ordem, grupo in enumerate(do_edital(conteudo), start=1)}


def nome(conteudo, grupo_id) -> str:
    """O nome publicado do grupo, ou vazio quando não há grupo a nomear."""
    if grupo_id is None:
        return ""
    return str((por_id(conteudo).get(str(grupo_id)) or {}).get("name") or "")


def prioriza(marco) -> bool:
    """O marco ordena pelo grupo antes da nota? Só `True` diz que sim (FR-10811)."""
    return isinstance(marco, dict) and marco.get(CHAVE_DO_MARCO) is True


def escolha_valida(conteudo, grupo_id) -> bool:
    """A inscrição escolheu um dos grupos que **este** conteúdo declara? (FR-10807)

    Num Edital sem grupos não há escolha a fazer, e a resposta é sim. O grupo que a Retificação
    retirou antes da primeira inscrição enviada deixa de valer, e o rascunho escolhe de novo.
    """
    declarados = por_id(conteudo)
    return not declarados or str(grupo_id or "") in declarados


def etapa_da_comprovacao(conteudo) -> dict | None:
    """A Etapa em que o grupo se comprova, ou `None` quando o Edital não indicou (FR-10830)."""
    return next(
        (
            etapa
            for etapa in (conteudo or {}).get("stages") or []
            if isinstance(etapa, dict) and etapa.get(CHAVE_DA_ETAPA) is True
        ),
        None,
    )


def inferiores(conteudo, grupo_id) -> list[dict]:
    """Os grupos de prioridade **menor** que a do informado — os que a comprovação admite.

    O ato só rebaixa (FR-10824): quem declarou um grupo de prioridade menor que o seu fica no
    declarado, porque a escolha do grupo é do candidato.
    """
    ordem = precedencia(conteudo)
    declarada = ordem.get(str(grupo_id))
    if declarada is None:
        return []
    return [grupo for grupo in do_edital(conteudo) if ordem[str(grupo.get("id"))] > declarada]


def descrever_ordem(conteudo) -> str:
    """`Grupo 1, Grupo 2 e Grupo 3` — a ordem dos grupos numa frase."""
    return _enumerar(grupo.get("name") or "" for grupo in do_edital(conteudo))


# ---- a precedência da reserva de vagas (Q-GP-4, FR-10820)
#
# **Leitura jurídica pendente de confirmação pela procuradoria** (FR-10829). A leitura aprovada é: a
# reserva primeiro, o grupo depois. Ela se cumpre num lugar só do cálculo — a ordem é calculada
# **por lista** (`classificacao/application/calculo.py`), e a partição por grupo acontece dentro
# dela (`classificacao/domain/desempate.py`). Quem decide de que lista é a vaga — a sequência, a
# ocupação, a reversão — não conhece grupo nenhum. O que o GPS **diz** sobre a precedência sai das
# duas funções abaixo, e de mais lugar nenhum: se a confirmação vier contrária, são elas e a
# partição que mudam.


def tem_reserva(conteudo) -> bool:
    """Algum Perfil ordena lista reservada, além da ampla? Pela derivação única dos recortes."""
    from processo_seletivo.editais.domain.recortes import recortes_do_perfil

    return any(
        len(recortes_do_perfil(conteudo, perfil_id=perfil.get("id"))) > 1
        for perfil in (conteudo or {}).get("profiles") or []
        if isinstance(perfil, dict)
    )


def frase_da_precedencia() -> str:
    """O que o documento do Edital diz quando há reserva e grupos (FR-10820)."""
    return (
        "A reserva de vagas se aplica antes da prioridade por grupo: primeiro se define a lista de "
        "concorrência a que a vaga pertence e, dentro de cada lista, as pessoas são chamadas na "
        "ordem dos grupos."
    )


# ---- a cláusula que o documento imprime (FR-10803)


def _quantos(perfil, marco, conteudo) -> str:
    """Quantas pessoas o corte do marco convoca no Perfil, em palavras — vazio sem corte."""
    from processo_seletivo.editais.domain.recortes import recortes_do_perfil

    regra = marco.get("cutRule")
    if not isinstance(regra, dict):
        return ""
    por_lista = len(recortes_do_perfil(conteudo, perfil_id=perfil.get("id"))) > 1
    de_cada = " de cada lista de concorrência" if por_lista else ""
    if regra.get("targetKind") == "FROM_VACANCY_TABLE":
        texto = f"tantas pessoas{de_cada} quantas forem as vagas"
    elif isinstance(regra.get("targetCount"), int):
        alvo = regra["targetCount"]
        texto = f"{alvo} {'pessoa' if alvo == 1 else 'pessoas'}{de_cada}"
    else:
        return ""
    suplentes = regra.get("surplusCount")
    if isinstance(suplentes, int) and suplentes > 0:
        texto += f", mais {suplentes} {'suplente' if suplentes == 1 else 'suplentes'}"
    return texto


def _convocacoes_para_etapa(conteudo) -> list[str]:
    """Uma frase por Etapa a que um marco com prioridade convoca, com o número de cada código."""
    from processo_seletivo.classificacao.domain.faixa import etapa_governada

    nomes = {
        str(etapa.get("id")): str(etapa.get("name") or "")
        for etapa in (conteudo or {}).get("stages") or []
        if isinstance(etapa, dict)
    }
    por_etapa: dict[str, dict[str, list[str]]] = {}
    perfis = [p for p in (conteudo or {}).get("profiles") or [] if isinstance(p, dict)]
    for perfil in perfis:
        for marco in perfil.get("classificationMilestones") or []:
            governada = etapa_governada(marco.get("cutRule")) if prioriza(marco) else None
            if governada is None or not (quantos := _quantos(perfil, marco, conteudo)):
                continue
            por_etapa.setdefault(str(governada), {}).setdefault(quantos, []).append(
                str(perfil.get("code") or perfil.get("name") or "")
            )
    frases = []
    for etapa, quantidades in por_etapa.items():
        abertura = f"Para a Etapa “{nomes.get(etapa, '')}”, "
        if len(quantidades) == 1:
            ((quantos, codigos),) = quantidades.items()
            onde = (
                "em cada Perfil"
                if len(codigos) == len(perfis) and len(perfis) > 1
                else f"no Perfil {codigos[0]}"
                if len(codigos) == 1
                else f"nos Perfis {_enumerar(codigos)}"
            )
            numero = f"são convocadas, {onde}, {quantos}"
        else:
            numero = "são convocadas: " + "; ".join(
                f"{'no Perfil' if len(codigos) == 1 else 'nos Perfis'} {_enumerar(codigos)}, "
                f"{quantos}"
                for quantos, codigos in quantidades.items()
            )
        frases.append(
            f"{abertura}{numero}. Se um grupo não completar esse número, a convocação continua, no "
            "mesmo ato, com as pessoas do grupo seguinte."
        )
    return frases


def _onde(codigos) -> str:
    return f"{'no Perfil' if len(codigos) == 1 else 'nos Perfis'} {_enumerar(codigos)}"


def decide_a_vaga(perfil, marco) -> bool:
    """A vaga sai da ordem deste marco? Sim, salvo quando outro marco lê a Etapa que ele governa.

    Governar Etapa não basta para dizer que não: a habilitação e a matrícula costumam ser governadas
    pelo próprio marco da vaga, e marco nenhum as lê depois.
    """
    from processo_seletivo.classificacao.domain.marco_intermediario import marco_que_le

    return marco_que_le(perfil, marco.get("id")) is None


PARA_A_VAGA = "para a vaga"


def _alcance_da_prioridade(conteudo) -> dict[str, dict[bool, list[str]]]:
    """`para onde se convoca → {prioriza: [códigos dos Perfis]}`, com a vaga por último.

    A prioridade do marco que governa Etapa é escolha do Edital (FR-10811), e pode variar de um
    Perfil para outro: é daqui que a cláusula sabe onde a regra vale e onde não vale.
    """
    from processo_seletivo.classificacao.domain.faixa import etapa_governada

    nomes = {
        str(etapa.get("id")): str(etapa.get("name") or "")
        for etapa in (conteudo or {}).get("stages") or []
        if isinstance(etapa, dict)
    }
    etapas: dict[str, dict[bool, list[str]]] = {}
    vaga: dict[bool, list[str]] = {True: [], False: []}
    for perfil in (conteudo or {}).get("profiles") or []:
        if not isinstance(perfil, dict):
            continue
        codigo = str(perfil.get("code") or perfil.get("name") or "")
        for marco in perfil.get("classificationMilestones") or []:
            if not isinstance(marco, dict):
                continue
            destinos = [vaga] if decide_a_vaga(perfil, marco) else []
            governada = etapa_governada(marco.get("cutRule"))
            if governada is not None:
                lugar = f"para a Etapa “{nomes.get(governada, '')}”"
                destinos.append(etapas.setdefault(lugar, {True: [], False: []}))
            for destino in destinos:
                codigos = destino[prioriza(marco)]
                if codigo not in codigos:
                    codigos.append(codigo)
    return {**etapas, PARA_A_VAGA: vaga}


def _regra_geral(alcance) -> str:
    """A ordem dos grupos, com a exceção nomeada — sem exceção, a frase é a de sempre."""
    excecoes = [
        # O Perfil só se nomeia quando outro convoca para o mesmo lugar observando os grupos.
        f"{lugar} {_onde(codigos[False])}" if codigos[True] else lugar
        for lugar, codigos in alcance.items()
        if codigos[False]
    ]
    salvo = (
        f", salvo na convocação {_enumerar(excecoes)}, que não observa os grupos"
        if excecoes
        else ""
    )
    return (
        "Quem é de um grupo vem antes de quem é dos grupos seguintes, seja qual for a "
        f"pontuação{salvo}. Dentro do mesmo grupo, vale a pontuação, com os critérios de desempate."
    )


def _regra_da_vaga(alcance) -> str:
    """O esgotamento do grupo na convocação para a vaga; vazia onde nenhum Perfil o observa."""
    vaga = alcance[PARA_A_VAGA]
    if vaga[False] and not vaga[True]:
        return ""
    onde = f" {_onde(vaga[True])}" if vaga[False] else ""
    return (
        f"Na convocação para a vaga{onde}, só se chama alguém de um grupo quando não há mais "
        "pessoa classificada a chamar nos grupos anteriores."
    )


def _enumerar(itens) -> str:
    itens = [str(item) for item in itens]
    if len(itens) < 2:
        return "".join(itens)
    return f"{', '.join(itens[:-1])} e {itens[-1]}"


ABERTURA_DA_CLAUSULA = (
    "A classificação deste Edital observa grupos de prioridade. Cada pessoa concorre em um só "
    "grupo, o que declarar na inscrição. Os grupos são, na ordem de prioridade:"
)


def clausula(conteudo) -> list[tuple[str, str]]:
    """O que o documento do Edital diz dos grupos: pares `(marcador, texto)` (FR-10803, FR-10820).

    O marcador é vazio no parágrafo e o ordinal no item do grupo. Vazia sem grupos: o documento do
    Edital que não os declara sai idêntico ao de antes (FR-10823).

    A redação mora no domínio, como a cláusula da validade (`validade.clausula`): o documento, a
    Revisão e o assistente de dúvidas leem a mesma função, e nenhum deles escreve a sua versão.
    """
    declarados = do_edital(conteudo)
    if not declarados:
        return []
    linhas = [("", ABERTURA_DA_CLAUSULA)]
    linhas.extend(
        (f"{ordem}º", f"{grupo.get('name') or ''}: {_com_ponto(grupo.get('definition'))}")
        for ordem, grupo in enumerate(declarados, start=1)
    )
    alcance = _alcance_da_prioridade(conteudo)
    linhas.append(("", _regra_geral(alcance)))
    linhas.extend(("", frase) for frase in _convocacoes_para_etapa(conteudo))
    if da_vaga := _regra_da_vaga(alcance):
        linhas.append(("", da_vaga))
    if etapa := etapa_da_comprovacao(conteudo):
        linhas.append(
            (
                "",
                f"O grupo declarado é conferido na Etapa “{etapa.get('name') or ''}”. Quem não o "
                "comprovar passa a concorrer no grupo que a documentação comprova e continua no "
                "processo seletivo.",
            )
        )
    if tem_reserva(conteudo):
        linhas.append(("", frase_da_precedencia()))
    return linhas


def _com_ponto(texto) -> str:
    texto = " ".join(str(texto or "").split())
    return texto if not texto or texto[-1] in ".!?;:" else f"{texto}."


def frase_da_ordem(marco) -> str:
    """O que o marco diz da sua ordem, entre as regras da classificação — vazio sem prioridade."""
    if not prioriza(marco):
        return ""
    return "Antes da pontuação, a ordem observa os grupos de prioridade deste Edital."
