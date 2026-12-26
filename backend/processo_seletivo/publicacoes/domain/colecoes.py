"""Quais coleções normativas têm chave estável — declarado, e não descoberto.

Detectar em tempo de execução ("o elemento é dict e tem `id`") acerta hoje e falha em silêncio
no dia em que uma coleção nova nascer sem identificador: o pressuposto de que `requirements` é a
única coleção atômica passaria a ser falso sem que nada acusasse. A declaração abaixo é
verificada por teste contra um snapshot real, de modo que esse dia vire falha de suíte (FR-012).

**Forma de coleção**: o caminho da coleção com `*` no lugar de cada segmento de lista já
atravessado. `/profiles/*/competitionModalities` vale para as Modalidades de qualquer Perfil,
porque a regra não depende de qual Perfil é.
"""

from processo_seletivo.editais.domain import mutabilidade

CAMPO_CHAVE = "id"
CURINGA = "*"

# Coleções cujos elementos carregam identificador estável: endereçadas por `id=<uuid>`, nunca
# por posição (FR-001, FR-007).
COLECOES_COM_CHAVE = frozenset(
    {
        "/profiles",
        "/schedule",
        "/stages",
        # O barema da Etapa (146, FR-5210). Declarado **antes** de o snapshot o emitir, pela lição
        # do quadro de vagas: sem esta linha o seletor `id=` seria recusado, e o primeiro Edital
        # publicado com barema nasceria irretificável nele.
        "/stages/*/criteria",
        "/sections",
        "/profiles/*/competitionModalities",
        # As duas da leva da `015`. Aninhadas no Perfil pela mesma razão que a Modalidade: a regra
        # não depende de qual Perfil é. Declará-las **antes** de o snapshot as emitir não é ordem
        # arbitrária — sem isto, `changes.py` recusaria endereçá-las por `id=` e o caminho só
        # resolveria por posição, que é o que o sistema proíbe (015, T-007).
        "/profiles/*/declaredFacts",
        "/profiles/*/classificationMilestones",
        # Os critérios são endereçados por identidade como tudo o mais, **apesar** de a ordem deles
        # ser normativa: a ordem é campo publicado de cada um, e não a posição na lista. Sem esta
        # declaração, reordenar por Retificação só resolveria por índice — que é o que o sistema
        # proíbe, e o que faria a reordenação perder os identificadores (015, FR-015).
        "/profiles/*/classificationMilestones/*/tiebreakers",
        # O quadro de vagas da `025`. Declarado **antes** de o snapshot o emitir, pela razão que a
        # `015` já registrou acima e que aqui é literal: sem esta linha o seletor `id=` seria
        # recusado, sobraria o endereçamento por posição — que o sistema proíbe —, e o primeiro
        # Edital publicado com quadro nasceria irretificável. Endereço de retificação não se
        # conserta depois, porque publicação é ato imutável (025, FR-170).
        "/profiles/*/vacancyTable",
        # O Documento Exigido nasce com identidade estável e é endereçado por ela como as demais
        # (FR-009 da 009): nenhuma regra nova, nenhuma gramática nova — só mais uma coleção na
        # declaração que já existe.
        "/documentRequirements",
        # O Anexo da `020`. A declaração é o que habilita as cinco operações que a Retificação
        # precisa fazer sobre ele — acrescentar, substituir o artefato, alterar o rótulo, alterar a
        # ordem editorial e remover da versão futura —, porque a gramática de `changes.py` é
        # genérica e só pergunta se a coleção tem chave. Sem esta linha o seletor `id=` seria
        # recusado, sobraria o endereçamento por posição, e coleção inendereçável é coleção
        # irretificável (020, FR-003 e FR-032).
        "/attachments",
        # Os grupos de prioridade (204): cada um com identidade, que a inscrição guarda.
        "/priorityGroups",
    }
)

# Coleção sem identificador: valor normativo atômico, substituído inteiro e nunca endereçado
# item a item (FR-011).
COLECOES_ATOMICAS = frozenset(
    {
        "/profiles/*/requirements",
        # A enumeração de Etapas de um marco é lista de **identidades**, e não de entidades: não há
        # o que endereçar item a item, e mudar quais Etapas entram é substituir a enumeração
        # inteira. Foi o guarda de endereçamento sobre snapshot publicado que a encontrou — sem
        # esta declaração ela seria coleção sem chave, que é o que o sistema recusa (015, T-007).
        "/profiles/*/classificationMilestones/*/stages",
    }
)

# Controle interno da Versão Consolidada. Não é conteúdo normativo e nenhuma Alteração o
# endereça, em forma alguma (FR-013).
LISTAS_DE_CONTROLE = frozenset({"applied_publications"})

# Campos que **identificam** o conteúdo publicado. Nenhuma Retificação os endereça (FR-004).
#
# A exposição é anterior à `007` — `/editalId`, `/processoId` e `/schemaVersion` já eram
# endereçáveis, e só `applied_publications` era recusado. Mas é a `007` que a **ativa**: até aqui o
# UUID do Processo não identificava nada para quem lê o documento; a partir de `processoTitle`, ele
# é o nome que o Edital dá ao Processo a que pertence. Sem esta recusa, uma Retificação faria o
# documento publicado nomear outro Processo. Herdar uma exposição é aceitável; ativá-la e deixá-la
# aberta, não.
#
# **Fora daqui, de propósito**: `title` e `description`, retificáveis por desenho e oferecidos pela
# tela; e `number` e `year`, que são identidade mas já eram impressos no cabeçalho antes desta
# feature e não são ativados por ela. Ficam como questão aberta, registrada em `research.md` D-003.1
# — não como omissão.
CAMPOS_DE_IDENTIDADE = frozenset(
    {"editalId", "processoId", "processoCode", "processoTitle", "schemaVersion"}
)


# Campos que existem no conteúdo publicado e que **nenhuma Retificação altera no lugar**, declarados
# por **forma de caminho** — e não por nome de token, como `CAMPOS_DE_IDENTIDADE`. A diferença é o
# que torna isto correto: `type` também é campo do Evento do Cronograma, e proibi-lo por nome
# quebraria Retificação legítima de tipo de evento.
#
# Hoje há um só, e ele está aqui porque mudar o tipo de um fato declarado **não é editar o fato**:
# um fato declarado como data que virasse número não é o mesmo fato, e reinterpretar o valor já
# congelado sob ele seria o sistema decidindo o que a pessoa quis dizer. A Retificação remove um e
# acrescenta outro, com identidade nova, e o que foi congelado sob o primeiro permanece legível sob
# a norma que o governou (015, FR-058).
#
# **A lista não se generaliza sozinha.** `operation` e `normalization` do marco continuam
# retificáveis de propósito: a spec exige que a regra seja retificável, e cita a Retificação da
# operação como causa de obsolescência do ato já emitido. Um campo entra aqui quando mudá-lo
# significaria reinterpretar algo já gravado — não quando ele é apenas importante.
def escapar(token):
    """Devolve o token à grafia do RFC 6901, para que a forma seja comparável ao declarado."""
    return token.replace("~", "~0").replace("/", "~1")


# A forma do caminho de cada coleção, para traduzir a chave do contrato — `(coleção, caminho
# relativo)` — no seletor que `_parent_of` produz. Explícita, e não derivada: o seletor é
# gramática de endereçamento, e a chave do contrato é vocabulário de domínio.
FORMA_DA_COLECAO = {
    mutabilidade.RAIZ: "",
    "profiles": "/profiles/*",
    "competitionModalities": "/profiles/*/competitionModalities/*",
    "vacancyTable": "/profiles/*/vacancyTable/*",
    "declaredFacts": "/profiles/*/declaredFacts/*",
    "classificationMilestones": "/profiles/*/classificationMilestones/*",
    "tiebreakers": "/profiles/*/classificationMilestones/*/tiebreakers/*",
    "schedule": "/schedule/*",
    "stages": "/stages/*",
    "criteria": "/stages/*/criteria/*",
    "sections": "/sections/*",
    "attachments": "/attachments/*",
    "priorityGroups": "/priorityGroups/*",
    "documentRequirements": "/documentRequirements/*",
}


#: Exclusões do contrato que **já têm recusa mais específica** em outro ponto do sistema.
#:
#: A topologia das seções é recusada por `validation._topologia_das_secoes`, com uma mensagem que
#: nomeia a regra — "diverge do catálogo" — e que alcança mais casos do que a gramática de
#: endereçamento alcançaria. Duplicar a recusa aqui trocaria essa mensagem por uma genérica, e
#: seria a segunda regra a envelhecer.
#:
#: **Não é exceção ao contrato**: os três continuam não retificáveis, e um teste confere que a
#: recusa existe. O que se escolhe aqui é **onde** ela acontece.
RECUSADOS_EM_OUTRO_LUGAR = frozenset(
    {
        ("sections", "title"),
        ("sections", "order"),
        ("sections", "type"),
        # `source` é a quarta face da mesma topologia: a seção gerada declara a coleção que a
        # origina, e trocá-la é divergir do catálogo como trocar o título é.
        ("sections", "source"),
        # O vínculo Etapa ↔ Evento é recusado por `_coerencia_das_etapas`, que confere se o Evento
        # existe e nomeia qual não existe. A recusa genérica diria menos.
        ("stages", "scheduleEventId"),
        # A marca da publicação própria no Evento (185, D-013) é o mesmo caso visto do outro lado:
        # derivada no contrato — quem a escreve é o ato sobre a Etapa —, e conferida pela coerência
        # da publicação (`_coerencia_da_publicacao_propria`) e pela guarda dos atos dependentes, que
        # nomeiam a Etapa e o papel. Adotar e desligar a escrevem sem tirar o Evento do Cronograma.
        ("schedule", "stageResult"),
    }
)


#: O campo **derivado** muda como consequência de outro, e por isso não se endereça sozinho — mas
#: também não se bloqueia sozinho: quem o escreve é o ato que altera a fonte dele.
#:
#: `artifactHash` é o caso que obriga a distinção. Ele é derivado dos bytes do artefato, e a própria
#: tela de Retificação emite um `REPLACE` nele **junto** com o `artifactId` que o originou —
#: recusá-lo aqui quebraria o caminho que o torna derivado. A recusa, portanto, é do endereçamento
#: **sozinho**, e vive em `apply_changes`, que enxerga o ato inteiro.
FONTE_DO_DERIVADO = {
    "/attachments/*/artifactHash": "/attachments/*/artifactId",
}


def _fora_do_alcance_direto():
    """As formas que **nenhuma** Alteração endereça diretamente (026, FR-297).

    Derivado e estrutural entram junto com o não retificável, e a razão é a mesma do contrato:
    retificável é a **única** natureza que admite alteração direta. As outras três a recusam por
    motivos diferentes — falta de decisão normativa, consequência de outro campo, ou substrato do
    endereçamento —, e a recusa diz qual é.

    Ficou de fora na primeira integração: só `NAO_RETIFICAVEL` bloqueava, e `profiles/code`,
    `schedule/order` e `schedule/status` continuavam alteráveis apesar de o contrato dizer que não
    pertencem ao objeto de Retificação. Encontrado na segunda revisão do PR #114.
    """
    return {
        f"{FORMA_DA_COLECAO[colecao]}/{'/'.join(escapar(p) for p in caminho.split('/'))}": decisao
        for (colecao, caminho), decisao in mutabilidade.CONTRATO.items()
        if decisao.natureza is not mutabilidade.Natureza.RETIFICAVEL
        and colecao in FORMA_DA_COLECAO
        and (colecao, caminho) not in RECUSADOS_EM_OUTRO_LUGAR
    }


FORA_DO_ALCANCE_DIRETO = _fora_do_alcance_direto()

RECUSA_POR_NATUREZA = {
    mutabilidade.Natureza.DERIVADO: (
        "Ele é derivado de outro campo, e muda como consequência dele: quem o escreve é o ato que "
        "altera a fonte, e não uma Alteração própria."
    ),
    mutabilidade.Natureza.ESTRUTURAL: (
        "Ele é identidade ou estrutura, e não conteúdo normativo: é o substrato pelo qual a "
        "Retificação endereça o que ela corrige."
    ),
}


def recusa_do_alcance_direto(forma):
    """Por que esta forma não se endereça diretamente, ou `None` se ela se endereça.

    A razão do não retificável vem do contrato, escrita campo a campo; a do derivado e a do
    estrutural vêm da natureza, porque é a natureza que as explica — e é por isso que o contrato
    não pede razão para as duas.
    """
    decisao = FORA_DO_ALCANCE_DIRETO.get(forma)
    if decisao is None:
        return None
    return decisao.razao or RECUSA_POR_NATUREZA[decisao.natureza]


def _nao_retificaveis():
    """Os campos que a Retificação não altera no lugar — **lidos do contrato** (026, FR-298).

    Esta lista era um literal de um item só — o tipo do fato declarado —, e a `026` classificou 25
    campos como não retificáveis sem que nenhum deles chegasse aqui: o contrato governava a tela e
    **não** governava o ato. `REPLACE /number` continuava sendo aceito pela API apesar de o
    contrato dizer que o número do Edital não se corrige.

    Encontrado na revisão do PR #114. Derivar daqui é o que faz a fonte ser única de verdade — e
    foi o que expôs a contradição sobre `operation`, que a `015` decidira retificável e a primeira
    redação da matriz classificara ao contrário.

    **Só o último segmento vira seletor.** Campo dentro de objeto aninhado — `cutRule/targetKind`,
    `drawMethod/source` — endereça-se pelo caminho inteiro, e a gramática compara forma a forma:
    o seletor do pai já nomeia o objeto.
    """
    return frozenset(
        f"{FORMA_DA_COLECAO[colecao]}/{'/'.join(escapar(p) for p in caminho.split('/'))}"
        for (colecao, caminho), decisao in mutabilidade.CONTRATO.items()
        if decisao.natureza is mutabilidade.Natureza.NAO_RETIFICAVEL
        and colecao in FORMA_DA_COLECAO
        and (colecao, caminho) not in RECUSADOS_EM_OUTRO_LUGAR
    )


CAMPOS_NAO_RETIFICAVEIS = _nao_retificaveis()


def tem_chave(forma):
    return forma in COLECOES_COM_CHAVE


def e_atomica(forma):
    return forma in COLECOES_ATOMICAS


def e_controle_interno(token):
    return token in LISTAS_DE_CONTROLE


def e_campo_de_identidade(token):
    return token in CAMPOS_DE_IDENTIDADE


#: Os objetos que o contrato proíbe de **nascer** por Retificação (FR-313), pela forma do caminho.
#:
#: `None` publicado é declaração que não foi feita, e substituí-lo por um objeto é acrescentar
#: declaração — não corrigir valor. Para dois deles isso muda a espécie do que o Edital afirma, e
#: o contrato registra a recusa com a razão.
OBJETOS_QUE_NAO_NASCEM = frozenset(
    f"{FORMA_DA_COLECAO[colecao]}/{objeto}"
    for (colecao, objeto), (pode, _) in mutabilidade.PODE_PASSAR_A_EXISTIR.items()
    if not pode and colecao in FORMA_DA_COLECAO
)


def razao_do_que_nao_nasce(caminho_concreto):
    """A razão do objeto, a partir do caminho concreto — para a recusa que acontece no ato.

    Ali não há a forma calculada pela travessia: o que se tem é o caminho, e o sufixo basta porque
    cada objeto proibido tem nome próprio no conteúdo.
    """
    sufixo = caminho_concreto.rsplit("/", 1)[-1]
    for forma, razao in RAZAO_DO_QUE_NAO_NASCE.items():
        if forma.rsplit("/", 1)[-1] == sufixo:
            return razao
    return ""


def objetos_ausentes_que_nao_nascem(conteudo):
    """Os caminhos concretos, hoje nulos, de objetos que o contrato proíbe de nascer.

    Comparar o conjunto antes e depois do ato é o que fecha a sequência `REMOVE` + `ADD`: cada
    Alteração dela é legítima sozinha, e o acréscimo só aparece no resultado.
    """
    ausentes = set()
    for indice_perfil, perfil in enumerate(conteudo.get("profiles") or []):
        if not isinstance(perfil, dict):
            continue
        base = f"/profiles/id={perfil.get('id', indice_perfil)}"
        for modalidade in perfil.get("competitionModalities") or []:
            if isinstance(modalidade, dict) and modalidade.get("normativeRule") is None:
                ausentes.add(
                    f"{base}/competitionModalities/id={modalidade.get('id', '')}/normativeRule"
                )
    return ausentes


#: A razão de cada objeto que não nasce, pela forma do caminho.
RAZAO_DO_QUE_NAO_NASCE = {
    f"{FORMA_DA_COLECAO[colecao]}/{objeto}": razao
    for (colecao, objeto), (pode, razao) in mutabilidade.PODE_PASSAR_A_EXISTIR.items()
    if not pode and colecao in FORMA_DA_COLECAO
}


def objeto_que_nao_pode_nascer(forma, valor_atual):
    """A Retificação está criando uma declaração que o Edital publicado não fez?

    Substituir `null` por objeto é acréscimo de declaração; substituir um objeto por outro é
    correção de valor, e essa continua admitida. A distinção é o valor **vigente**, e não a
    operação: a gramática da `004` grafa as duas como `REPLACE`.
    """
    return valor_atual is None and forma in OBJETOS_QUE_NAO_NASCEM


#: A razão escrita de cada exclusão, pela forma do caminho — para que a recusa diga **por quê**.
RAZAO_POR_FORMA = {
    f"{FORMA_DA_COLECAO[colecao]}/{'/'.join(escapar(p) for p in caminho.split('/'))}": decisao.razao
    for (colecao, caminho), decisao in mutabilidade.CONTRATO.items()
    if decisao.natureza is mutabilidade.Natureza.NAO_RETIFICAVEL
    and colecao in FORMA_DA_COLECAO
    and (colecao, caminho) not in RECUSADOS_EM_OUTRO_LUGAR
}


def razao_da_recusa(forma):
    """A razão normativa de o campo não se corrigir, ou `None` se ele se corrige."""
    return RAZAO_POR_FORMA.get(forma)


def _nao_retificaveis_por_elemento():
    """Os campos que a troca do objeto inteiro não alcança, por espécie de elemento, com a razão.

    O não retificável e o **estrutural** (225, FR-12732): o código do Perfil ou do marco é como o
    restante do sistema o reconhece, e trocá-lo pelo objeto inteiro é a mesma troca que o
    endereçamento direto recusa. O **derivado** fica fora: ele tem caminho legítimo de mudança, com
    a fonte no mesmo ato (`FONTE_DO_DERIVADO`), e quem o confere é `apply_changes`.

    A chave é a forma do **elemento** que os contém (`""` para a raiz), e o caminho é relativo a
    ele, em segmentos: é a pergunta que a troca por objeto inteiro faz. Quem substitui a regra de
    corte substitui um pedaço do marco, e o que se confere é, marco a marco, se algum desses campos
    ficou diferente (RC-130; DP-13).

    As exclusões que já têm recusa própria ficam fora pela mesma razão que ficam fora de
    `CAMPOS_NAO_RETIFICAVEIS`: a topologia das seções recusa com mensagem que nomeia a regra.
    """
    por_elemento = {}
    for (colecao, caminho), decisao in mutabilidade.CONTRATO.items():
        if (
            decisao.natureza
            not in (mutabilidade.Natureza.NAO_RETIFICAVEL, mutabilidade.Natureza.ESTRUTURAL)
            or colecao not in FORMA_DA_COLECAO
            or (colecao, caminho) in RECUSADOS_EM_OUTRO_LUGAR
        ):
            continue
        por_elemento.setdefault(FORMA_DA_COLECAO[colecao], []).append(
            (tuple(caminho.split("/")), decisao.razao or RECUSA_POR_NATUREZA[decisao.natureza])
        )
    return {forma: tuple(campos) for forma, campos in por_elemento.items()}


NAO_RETIFICAVEIS_POR_ELEMENTO = _nao_retificaveis_por_elemento()


def elementos(conteudo):
    """Cada elemento endereçável do conteúdo, pelo caminho concreto: `(forma, elemento)`.

    A raiz entra com o caminho `""`. É `identidades` com o elemento junto, porque a pergunta aqui
    não é só se a entidade continua existindo, mas o que ela passou a dizer.
    """
    achados = {"": ("", conteudo)}
    _percorrer_elementos(conteudo, "", "", achados)
    return achados


def _percorrer_elementos(valor, forma, caminho, achados):
    if isinstance(valor, dict):
        for chave, sub in valor.items():
            escapada = escapar(chave)
            _percorrer_elementos(sub, f"{forma}/{escapada}", f"{caminho}/{escapada}", achados)
    elif isinstance(valor, list) and tem_chave(forma):
        for elemento in valor:
            chave = elemento.get(CAMPO_CHAVE) if isinstance(elemento, dict) else None
            if not isinstance(chave, str):
                continue
            concreto = f"{caminho}/{CAMPO_CHAVE}={chave}"
            achados[concreto] = (f"{forma}/{CURINGA}", elemento)
            _percorrer_elementos(elemento, f"{forma}/{CURINGA}", concreto, achados)


def e_campo_nao_retificavel(forma):
    """A forma designa um campo que nenhuma Retificação altera no lugar?

    Recebe a forma **calculada durante a travessia** — com `*` no lugar de cada segmento de lista
    já atravessado —, e não o caminho concreto. Comparar por expressão regular sobre o caminho
    aceitaria `/profiles/id=…/declaredFacts/id=…/type` e recusaria a mesma coisa escrita de outro
    jeito, que é o modo de falha que este módulo recusa em toda parte.
    """
    return forma in CAMPOS_NAO_RETIFICAVEIS


def e_elemento_de_colecao_com_chave(forma):
    """A forma designa o **elemento** de uma coleção com chave, e não a coleção?

    `/profiles/*` sim; `/profiles` é a coleção. Já `normativeRule` é um objeto que por acaso tem
    `id`, e esse `id` não endereça nada — continua sendo conteúdo comum.
    """
    return forma.endswith(f"/{CURINGA}") and tem_chave(forma[: -len(CURINGA) - 1])


def colecoes_com_chave(conteudo):
    """Cada coleção com chave presente em `conteudo`, como pares (forma, lista).

    A mesma forma aparece uma vez por contêiner: três Perfis com Modalidades produzem três
    pares `/profiles/*/competitionModalities`, porque a unicidade da chave é exigida dentro de
    cada coleção e não entre coleções distintas.
    """
    achadas = []
    _percorrer(conteudo, "", achadas)
    return achadas


def identidades(conteudo):
    """Caminho concreto de cada entidade endereçável do conteúdo.

    `/profiles/id=…0501` e `/profiles/id=…0501/competitionModalities/id=…0541` — a topologia das
    identidades, e não só o conjunto de chaves: é ela que precisa mudar apenas quando o ato
    **endereça** a coleção em que a mudança acontece.

    Coleção sem chave não é percorrida: nenhuma coleção declarada mora dentro de uma, e sem
    identificador não haveria caminho concreto a registrar.
    """
    achadas = set()
    _percorrer_identidades(conteudo, "", "", achadas)
    return achadas


def _percorrer_identidades(valor, forma, caminho, achadas):
    if isinstance(valor, dict):
        for chave, sub in valor.items():
            escapada = escapar(chave)
            _percorrer_identidades(sub, f"{forma}/{escapada}", f"{caminho}/{escapada}", achadas)
    elif isinstance(valor, list) and tem_chave(forma):
        for elemento in valor:
            chave = elemento.get(CAMPO_CHAVE) if isinstance(elemento, dict) else None
            if not isinstance(chave, str):
                continue
            concreto = f"{caminho}/{CAMPO_CHAVE}={chave}"
            achadas.add(concreto)
            _percorrer_identidades(elemento, f"{forma}/{CURINGA}", concreto, achadas)


def declaradas_que_nao_sao_lista(conteudo):
    """Coleções declaradas que, no conteúdo dado, deixaram de ser lista.

    A declaração de `colecoes.py` é a premissa de FR-012 e da gramática inteira. Uma alteração que
    trocasse `/profiles` por um objeto tornaria a declaração falsa em silêncio: nada percorreria a
    coleção, nenhum elemento seria verificado, e o caminho por chave deixaria de resolver sem que
    ninguém fosse avisado.
    """
    fora = []
    _percorrer_declaradas(conteudo, "", fora)
    return sorted(set(fora))


def _percorrer_declaradas(valor, forma, fora):
    if (tem_chave(forma) or e_atomica(forma)) and not isinstance(valor, list):
        fora.append(forma)
        return
    if isinstance(valor, dict):
        for chave, sub in valor.items():
            _percorrer_declaradas(sub, f"{forma}/{escapar(chave)}", fora)
    elif isinstance(valor, list):
        for item in valor:
            _percorrer_declaradas(item, f"{forma}/{CURINGA}", fora)


def _percorrer(valor, forma, achadas):
    if isinstance(valor, dict):
        for chave, sub in valor.items():
            _percorrer(sub, f"{forma}/{escapar(chave)}", achadas)
    elif isinstance(valor, list):
        if tem_chave(forma):
            achadas.append((forma, valor))
        for item in valor:
            _percorrer(item, f"{forma}/{CURINGA}", achadas)
