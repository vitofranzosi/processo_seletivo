"""A regra classificatória publicada, dita em português — e num lugar só.

O conteúdo publicado guarda a regra como o sistema a grava: `MAIOR_VALOR_DE_FATO`, e o `factId`
que ela compara. Duas leituras precisam da mesma frase e chegavam a ela por caminhos diferentes:
o documento oficial do Edital, que a 017 corrigiu (E2E15-004), e a tabela de desempate do ato de
ordenação, que continuava imprimindo o enum (E2E15-006). Ter a grafia em dois lugares faria as
duas divergirem no primeiro critério novo — e são exatamente as duas peças que a instituição põe
lado a lado para responder a um recurso.

Mora em `publicacoes` porque a regra é do **conteúdo publicado**, e é a direção que já existe:
`classificacao` lê `publicacoes`, nunca o contrário.

**A frase é sobre a regra, não sobre quem a lê.** O que muda entre os dois destinos é o que
acompanha a frase — o documento nunca imprime identificador (FR-017), e a página do ato o mantém
como âncora de auditoria —, e por isso essa decisão fica com cada chamador, e não aqui.

**As frases têm versão** (069, R-004, FR-1397). A redação 1 é a de antes da `069`, congelada; a 2 é
a da `069`, na voz do candidato. O documento publicado guarda os bytes da sua, mas a página do ato
de ordenação **reconstrói** a frase na hora de exibir — e um ato publicado antes da `069` não pode
passar a dizer, na tela, uma frase que nunca publicou. Por isso cada função recebe a redação, e a
`Publicacao` registra com qual o documento foi composto (`redacao_do_documento`). O padrão é a
vigente: a Revisão, o portal e a proposta de ordenação descrevem a regra da versão aplicável, e
podem dizê-la na redação nova (FR-1397).
"""

from processo_seletivo.editais.domain.fatos import NASCIMENTO

# As redações das frases geradas. A 1 nunca muda: é a que os atos publicados antes da `069` dizem.
REDACAO_1 = 1
REDACAO_2 = 2
# **A 3 (2026-11-13) nomeia a pessoa sem presumir o gênero** (decisão do usuário, achado 9 da
# auditoria dos e-mails): "na convocação", e não "quando o candidato for convocado"; "Cada pessoa",
# "as pessoas classificadas", "de quem se inscreve". O inventário está no contrato de redação da
# `069`. O Edital publicado com a 1 ou a 2 grava o número em `redacao_do_documento`, e continua se
# recompondo como foi.
REDACAO_3 = 3
# **A 4 (2026-12-26) diz em que posição o empate do corte é conferido** (227, FR-12915): a última do
# alvo com os suplentes. É a 3 em todo o resto.
REDACAO_4 = 4
REDACAO_VIGENTE = REDACAO_4

# `{alvo}` já vem com o substantivo que o antecede — "Etapa Prova didática", "Meses de
# experiência" —, porque é o que permite à mesma frase servir ao alvo resolvido e ao ausente sem
# que uma das duas leituras fique torta.
CRITERIO_DE_DESEMPATE = {
    "MAIOR_PONTUACAO_NA_ETAPA": "maior pontuação na {alvo}",
    "MAIOR_VALOR_DE_FATO": "maior valor declarado em {alvo}",
    "MENOR_VALOR_DE_FATO": "menor valor declarado em {alvo}",
}
QUANDO_AUSENTE = {
    "ULTIMO_NO_CRITERIO": "sem o valor, fica por último neste critério",
    "CRITERIO_NAO_SE_APLICA": "sem o valor, o critério não se aplica",
}

# **A redação 2 do desempate** (069, T1 a T7 do contrato de redação). O fato é dito pelo próprio
# nome e pelo tipo declarado — a data "mais antiga" ou "mais recente", o número "maior" ou
# "menor" —, e nunca pelo valor abstrato ("valor declarado em"). **Forma genérica sempre** (D-006):
# o sistema não deduz "maior idade" comparando o rótulo com "Data de nascimento". O rótulo é texto
# de quem elabora, e a dedução trocaria a regra declarada por outra que o sistema supõe
# equivalente.
_SENTIDO_DA_DATA = {"MENOR_VALOR_DE_FATO": "mais antiga", "MAIOR_VALOR_DE_FATO": "mais recente"}
_SENTIDO_DO_NUMERO = {"MENOR_VALOR_DE_FATO": "menor", "MAIOR_VALOR_DE_FATO": "maior"}
# A ausência concorda com o que falta: "a" data, "o" número, "a" pontuação.
QUANDO_AUSENTE_2 = {
    "ULTIMO_NO_CRITERIO": "quem não {artigo} {verbo} fica em último lugar neste critério",
    "CRITERIO_NAO_SE_APLICA": "para quem não {artigo} tiver, o critério não se aplica",
}

ETAPA_NAO_IDENTIFICADA = "Etapa não identificada neste Edital"
FATO_NAO_IDENTIFICADO = "dado não identificado neste Edital"

# --- A forma de comunicar a convocação (019, R-007) ---------------------------------------------
# **Vocabulário do conteúdo publicado, e é por isso que mora aqui e não em `convocacao`.** A `019`
# lê estes valores do Perfil publicado; escrevê-los também lá seriam duas grafias do mesmo valor em
# módulos diferentes — e é assim que uma delas fica para trás numa renomeação. Aqui a renomeação
# seria uma Retificação, e o outro lado nem saberia.
#
# **As duas são normais, e a amostra tem as duas.** O 69/2026 (7.2) convoca por publicação; o
# 77/2026, o 58 e o 59 (8.3) por mensagem individual, com o prazo contado do recebimento. Inferir
# qual pelo texto do Edital é o erro que a `R-006` da `025` recusou por escrito para a ampla
# concorrência: quem declara é o Edital.
#
# **A ausência não é padrão.** Perfil que não declarou `callForm` não convoca por publicação "por
# omissão" — ele simplesmente não declarou, e a `019` recusa emitir com
# `forma_de_comunicacao_nao_declarada`.
FORMA_POR_PUBLICACAO = "PUBLICATION"
FORMA_POR_MENSAGEM_INDIVIDUAL = "INDIVIDUAL_MESSAGE"
FORMAS_DE_CONVOCACAO = (FORMA_POR_PUBLICACAO, FORMA_POR_MENSAGEM_INDIVIDUAL)

# **Na redação 2, "por publicação", sem "no endereço eletrônico do certame"** (V4). O lugar da
# publicação é texto de quem elabora, e o sistema não tem o endereço — o domínio congelado e a rota
# legível são outra feature.
FORMA_DE_CONVOCACAO_POR_REDACAO = {
    REDACAO_1: {
        FORMA_POR_PUBLICACAO: "por publicação no endereço eletrônico do certame",
        FORMA_POR_MENSAGEM_INDIVIDUAL: "por mensagem individual à pessoa convocada",
    },
    REDACAO_2: {
        FORMA_POR_PUBLICACAO: "por publicação",
        FORMA_POR_MENSAGEM_INDIVIDUAL: "por mensagem individual à pessoa convocada",
    },
}
# A 3 e a 4 não mudam a forma de convocação: é a da 2.
FORMA_DE_CONVOCACAO_POR_REDACAO[REDACAO_3] = FORMA_DE_CONVOCACAO_POR_REDACAO[REDACAO_2]
FORMA_DE_CONVOCACAO_POR_REDACAO[REDACAO_4] = FORMA_DE_CONVOCACAO_POR_REDACAO[REDACAO_2]
# A forma na redação vigente — a que o documento, o portal e a Revisão dizem agora.
FORMA_DE_CONVOCACAO_POR_EXTENSO = FORMA_DE_CONVOCACAO_POR_REDACAO[REDACAO_VIGENTE]
FORMA_DE_CONVOCACAO_NAO_DECLARADA = "forma de convocação não declarada neste Edital"
# A frase inteira da redação 2 (V4, V5). As duas têm sujeitos diferentes — "dos classificados" sai
# da individual, que é sempre a uma pessoa —, e por isso não são a forma encaixada numa moldura
# comum.
FRASE_DA_CONVOCACAO_2 = {
    FORMA_POR_PUBLICACAO: "A convocação dos classificados será feita por publicação.",
    FORMA_POR_MENSAGEM_INDIVIDUAL: (
        "A convocação será feita por mensagem individual à pessoa convocada."
    ),
}
# A 3 diz de quem é a convocação por publicação sem o masculino genérico; a individual já dizia
# "à pessoa convocada" (2026-11-13).
FRASE_DA_CONVOCACAO_3 = {
    **FRASE_DA_CONVOCACAO_2,
    FORMA_POR_PUBLICACAO: "A convocação das pessoas classificadas será feita por publicação.",
}


def forma_de_convocacao_por_extenso(forma, *, redacao=REDACAO_VIGENTE):
    """A frase da forma declarada, ou a que nomeia a ausência — nunca o enum, nunca um padrão.

    Imprimir `INDIVIDUAL_MESSAGE` no documento oficial repetiria o defeito `E2E15-006`, em que a
    tabela de desempate saía com o nome interno. E devolver a frase da publicação para um Perfil
    que não declarou nada afirmaria norma que o Edital não tem.
    """
    return FORMA_DE_CONVOCACAO_POR_REDACAO[redacao].get(forma) or FORMA_DE_CONVOCACAO_NAO_DECLARADA


def frase_da_convocacao(forma, *, redacao=REDACAO_VIGENTE, lugar="", endereco=""):
    """A frase que o documento imprime para a forma declarada, ou `""` sem declaração (V4, V5).

    Sem declaração, nada — nem "não declarou": é a disciplina da `025` e da `016` (019, D-009).

    `lugar` e `endereco` são os da `217`: só existem em conteúdo que os declara, e sem eles a frase
    é a de sempre, letra por letra (FR-12022).
    """
    if forma == FORMA_POR_PUBLICACAO and lugar == LUGAR_GPS:
        return (
            "A convocação das pessoas classificadas será feita por publicação, na página deste "
            "processo seletivo."
        )
    if forma == FORMA_POR_PUBLICACAO and lugar == LUGAR_OUTRO and endereco:
        return (
            "A convocação das pessoas classificadas será feita por publicação em "
            f"{endereco.strip().rstrip('.')}."
        )
    if redacao == REDACAO_1:
        extenso = FORMA_DE_CONVOCACAO_POR_REDACAO[REDACAO_1].get(forma)
        return f"A convocação dos classificados será feita {extenso}." if extenso else ""
    if redacao == REDACAO_2:
        return FRASE_DA_CONVOCACAO_2.get(forma, "")
    return FRASE_DA_CONVOCACAO_3.get(forma, "")


# --- Onde a convocação é publicada, e como a pessoa convocada atende (217) -----------------------
# **Três declarações, e nenhuma se deduz de outra** (FR-12000): como se comunica, onde se publica e
# como se atende. O sistema supunha a terceira: documento pedido na convocação virava envio pelo
# portal, e o Edital que mandava entregar no balcão era contrariado por ele.
#
# **Nulo é "não declarado"**, e não uma das respostas (FR-12024): é o que todo Edital anterior diz.
LUGAR_GPS = "GPS"
LUGAR_OUTRO = "OTHER"
LUGARES_DA_CONVOCACAO = (LUGAR_GPS, LUGAR_OUTRO)
ROTULO_DO_LUGAR = {
    LUGAR_GPS: "Na página desta seleção, no GPS",
    LUGAR_OUTRO: "Em outro endereço oficial",
}

ATENDE_PELO_GPS = "VIA_GPS"
ATENDE_PESSOALMENTE = "IN_PERSON"
ATENDE_POR_OUTRO_CANAL = "OTHER_CHANNEL"
NADA_A_FAZER = "NOTHING"
A_COMISSAO_DIZ = "STATED_IN_CALL"
FORMAS_DE_ATENDER = (
    ATENDE_PELO_GPS,
    ATENDE_PESSOALMENTE,
    ATENDE_POR_OUTRO_CANAL,
    NADA_A_FAZER,
    A_COMISSAO_DIZ,
)
#: As respostas em que os documentos não vão pelo portal (FR-12051), e que podem apontar o Evento do
#: Cronograma em que se atende (FR-12004). São as mesmas duas: o que se faz fora daqui tem lugar.
ATENDEM_FORA_DO_PORTAL = (ATENDE_PESSOALMENTE, ATENDE_POR_OUTRO_CANAL)
ROTULO_DA_FORMA_DE_ATENDER = {
    ATENDE_PELO_GPS: "Pelo GPS",
    ATENDE_PESSOALMENTE: "Pessoalmente",
    ATENDE_POR_OUTRO_CANAL: "Por outro canal",
    NADA_A_FAZER: "Nada a fazer",
    A_COMISSAO_DIZ: "A comissão diz em cada convocação",
}
FORMA_DE_ATENDER_NAO_DECLARADA = "não declarado neste Edital"


def forma_de_atender_por_extenso(forma):
    return ROTULO_DA_FORMA_DE_ATENDER.get(forma or "") or FORMA_DE_ATENDER_NAO_DECLARADA


def evento_do_atendimento(perfil, eventos):
    """O Evento em que se atende, ou `None`: sem apontamento, sem o Evento, ou com ele cancelado.

    Só nas duas respostas que atendem fora do portal: mudada a resposta, o apontamento que ficou
    não diz nada.
    """
    if (perfil or {}).get("callAttendance") not in ATENDEM_FORA_DO_PORTAL:
        return None
    apontado = str(perfil.get("callAttendanceEventId") or "")
    for evento in eventos or []:
        if isinstance(evento, dict) and apontado and str(evento.get("id")) == apontado:
            return evento if evento.get("status") != "CANCELADO" else None
    return None


def frase_do_atendimento(perfil, eventos):
    """O que o documento oficial diz de como se atende, ou `""` sem declaração (217, FR-12020).

    O local e o período não se copiam: a frase nomeia o Evento, e o Cronograma os diz.
    """
    forma = (perfil or {}).get("callAttendance")
    evento = evento_do_atendimento(perfil, eventos)
    nome = (evento or {}).get("description") or (evento or {}).get("type") or ""
    if forma == ATENDE_PELO_GPS:
        return "A pessoa convocada atende pela área do candidato, dentro do prazo da convocação."
    if forma == ATENDE_PESSOALMENTE:
        if nome:
            return (
                f"A pessoa convocada atende pessoalmente, no local indicado no Cronograma para "
                f"“{nome}”, dentro do prazo da convocação."
            )
        return (
            "A pessoa convocada atende pessoalmente, no local e no prazo indicados na convocação."
        )
    if forma == ATENDE_POR_OUTRO_CANAL:
        onde = f"no Cronograma para “{nome}”" if nome else "na convocação"
        return f"A pessoa convocada atende pelo canal indicado {onde}, dentro do prazo dela."
    if forma == NADA_A_FAZER:
        return (
            "A pessoa convocada não precisa tomar nenhuma providência: valem os documentos "
            "apresentados na inscrição."
        )
    if forma == A_COMISSAO_DIZ:
        return "O que a pessoa convocada deve fazer será dito em cada convocação."
    return ""


def por_identificador(itens):
    return {str(item.get("id")): item for item in itens or [] if isinstance(item, dict)}


def inicial_minuscula(texto):
    """O texto com a primeira letra em minúscula, salvo quando a primeira palavra é sigla (069).

    "Data de nascimento" entra numa frase como "data de nascimento"; "CPF do responsável" e "EaD"
    continuam como foram escritos — a caixa de uma sigla é parte dela (FR-1377).
    """
    texto = str(texto or "")
    primeira = texto.split(" ", 1)[0]
    letras = [caractere for caractere in primeira if caractere.isalpha()]
    if not letras or sum(caractere.isupper() for caractere in letras) > 1:
        return texto
    return texto[:1].lower() + texto[1:]


def alvo_do_criterio(criterio, etapas, fatos):
    """O que o critério compara, resolvido para o **nome publicado** (E2E15-004).

    `parameters` carrega `stageId` ou `factId` conforme o tipo, e era descartado: o documento
    imprimia "2º maior valor declarado" sem dizer *de quê*. O desempate aplicado pelo sistema não
    era o que o Edital deixava reconstituir — e um candidato, ou um juiz, lendo só o documento
    oficial não chegava à mesma ordem.

    **O identificador não sai daqui em nenhuma hipótese.** Alvo que o conteúdo não resolve é dito
    como ausente, não como UUID: quem quiser exibir o identificador o tem em mãos e decide isso no
    seu próprio lugar.
    """
    parametros = criterio.get("parameters") or {}
    if criterio.get("type") == "MAIOR_PONTUACAO_NA_ETAPA":
        etapa = etapas.get(str(parametros.get("stageId"))) or {}
        return f"Etapa {etapa['name']}" if etapa.get("name") else ETAPA_NAO_IDENTIFICADA
    fato = fatos.get(str(parametros.get("factId"))) or {}
    return fato.get("label") or FATO_NAO_IDENTIFICADO


def _fato_do_criterio(criterio, fatos):
    return fatos.get(str((criterio.get("parameters") or {}).get("factId"))) or {}


def _criterio_na_redacao_2(criterio, etapas, fatos):
    """T1 a T5: a Etapa entre aspas, a data pelo sentido, o número pelo tamanho — e "informado na
    inscrição", que é de onde o valor vem e o que diz ao candidato que o dado é dele."""
    tipo = criterio.get("type") or ""
    parametros = criterio.get("parameters") or {}
    if tipo == "MAIOR_PONTUACAO_NA_ETAPA":
        etapa = etapas.get(str(parametros.get("stageId"))) or {}
        if not etapa.get("name"):
            return f"maior pontuação na {ETAPA_NAO_IDENTIFICADA}"
        return f"maior pontuação na Etapa “{etapa['name']}”"
    fato = _fato_do_criterio(criterio, fatos)
    rotulo = inicial_minuscula(fato.get("label")) or FATO_NAO_IDENTIFICADO
    if tipo not in _SENTIDO_DO_NUMERO:
        return rotulo
    if fato.get("type") == "DATA":
        return f"{rotulo} {_SENTIDO_DA_DATA[tipo]}, informada na inscrição"
    if fato.get("type") == NASCIMENTO:
        return f"{rotulo} {_SENTIDO_DA_DATA[tipo]}, registrada no cadastro do candidato"
    if fato.get("type") == "INTEIRO":
        return f"{_SENTIDO_DO_NUMERO[tipo]} número de {rotulo}, informado na inscrição"
    # Fato sem tipo, ou sem fato: o sentido e o alvo, e nada que o dado não diga.
    return f"{_SENTIDO_DO_NUMERO[tipo]} valor de {rotulo}, informado na inscrição"


def criterio_por_extenso(criterio, etapas, fatos, *, redacao=REDACAO_VIGENTE):
    """A frase do critério: o que ele faz e sobre o que — "maior pontuação na Etapa Prova didática".

    Tipo que não está no mapa não vira grafia impressa: sobra o alvo, que é a metade legível.
    Só existem três, e escrever `MAIOR_VALOR_DE_FATO` seria trocar a frase que falta pelo nome
    interno que ninguém de fora lê.

    `redacao` é a do documento em que o critério foi publicado (069, R-004): a página de um ato de
    ordenação já publicado passa a do ato, e o resto do sistema usa a vigente.
    """
    if redacao != REDACAO_1:
        return _criterio_na_redacao_2(criterio, etapas, fatos)
    alvo = alvo_do_criterio(criterio, etapas, fatos)
    tipo = criterio.get("type") or ""
    return CRITERIO_DE_DESEMPATE[tipo].format(alvo=alvo) if tipo in CRITERIO_DE_DESEMPATE else alvo


def criterio_com_a_ausencia(criterio, etapas, fatos, *, redacao=REDACAO_VIGENTE):
    """A frase acrescida do que fazer quando o valor não existe.

    Sem ela, dois candidatos em que um não tem o dado continuariam inseparáveis no papel: a regra
    de ausência é parte da regra, e não nota de rodapé (E2E15-004).
    """
    frase = criterio_por_extenso(criterio, etapas, fatos, redacao=redacao)
    quando = criterio.get("whenMissing")
    if redacao == REDACAO_1:
        ausencia = QUANDO_AUSENTE.get(quando)
        return f"{frase}; {ausencia}" if ausencia else frase
    if quando not in QUANDO_AUSENTE_2:
        return frase
    if criterio.get("type") == "MAIOR_PONTUACAO_NA_ETAPA":
        # A pontuação na Etapa não se informa: tem-se ou não se tem.
        artigo, verbo = "a", "tiver"
    else:
        do_fato = _fato_do_criterio(criterio, fatos).get("type")
        artigo = "o" if do_fato == "INTEIRO" else "a"
        # A do cadastro ninguém informa na inscrição: tem-se registrada, ou não (281).
        verbo = "tiver no cadastro" if do_fato == NASCIMENTO else "informar"
    return f"{frase}; {QUANDO_AUSENTE_2[quando].format(artigo=artigo, verbo=verbo)}"


__all__ = [
    "ATENDEM_FORA_DO_PORTAL",
    "ATENDE_PELO_GPS",
    "ATENDE_PESSOALMENTE",
    "ATENDE_POR_OUTRO_CANAL",
    "A_COMISSAO_DIZ",
    "CRITERIO_DE_DESEMPATE",
    "ETAPA_NAO_IDENTIFICADA",
    "FATO_NAO_IDENTIFICADO",
    "FORMAS_DE_ATENDER",
    "FORMAS_DE_CONVOCACAO",
    "FORMA_DE_ATENDER_NAO_DECLARADA",
    "FORMA_DE_CONVOCACAO_NAO_DECLARADA",
    "FORMA_DE_CONVOCACAO_POR_EXTENSO",
    "FORMA_DE_CONVOCACAO_POR_REDACAO",
    "FORMA_POR_MENSAGEM_INDIVIDUAL",
    "FORMA_POR_PUBLICACAO",
    "LUGARES_DA_CONVOCACAO",
    "LUGAR_GPS",
    "LUGAR_OUTRO",
    "NADA_A_FAZER",
    "QUANDO_AUSENTE",
    "REDACAO_1",
    "REDACAO_2",
    "REDACAO_VIGENTE",
    "ROTULO_DA_FORMA_DE_ATENDER",
    "ROTULO_DO_LUGAR",
    "alvo_do_criterio",
    "criterio_com_a_ausencia",
    "criterio_por_extenso",
    "evento_do_atendimento",
    "forma_de_atender_por_extenso",
    "forma_de_convocacao_por_extenso",
    "frase_da_convocacao",
    "frase_do_atendimento",
    "inicial_minuscula",
    "por_identificador",
]
