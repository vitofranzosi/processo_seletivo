"""Onde o Edital pergunta em que município o candidato mora, e o que ele publica disso (205).

**Uma regra só, para todo mundo que precisa dela** (R-010): a inscrição, que pergunta; o envio, que
exige; o Requerimento de Matrícula, que diz a segunda finalidade do endereço; o relatório, que
escolhe a fonte; e o documento, que publica a frase. Repetida em cada um, a primeira divergência
faria o candidato responder duas vezes — ou nenhuma.

Lê o **conteúdo publicado**, e nunca a coluna: a inscrição responde à norma que ela viu.
"""

from processo_seletivo.requerimentos.domain import nomes as nomes_do_requerimento

CHAVE = "requestsResidenceMunicipality"

NA_INSCRICAO = "INSCRICAO"
NO_REQUERIMENTO = "REQUERIMENTO"
EM_LUGAR_NENHUM = ""


def solicita(conteudo) -> bool:
    """O Edital pede o município? Só `True` diz que sim: outro tipo não é "sim" por acaso."""
    return (conteudo or {}).get(CHAVE) is True


def onde_se_pergunta(conteudo) -> str:
    """`NA_INSCRICAO`, `NO_REQUERIMENTO` ou `EM_LUGAR_NENHUM` (FR-10911, FR-10919).

    Com o Requerimento na inscrição, o endereço dele já traz o município: perguntar também em "Sua
    inscrição" seria pedir a mesma coisa duas vezes na mesma tarde (D-002).
    """
    if not solicita(conteudo):
        return EM_LUGAR_NENHUM
    requerimento = conteudo.get("matriculationRequest")
    momento = requerimento.get("moment") if isinstance(requerimento, dict) else None
    return NO_REQUERIMENTO if momento == nomes_do_requerimento.NA_INSCRICAO else NA_INSCRICAO


#: O que o documento diz, conforme o lugar da pergunta (FR-10906).
FRASES = {
    NA_INSCRICAO: (
        "No ato da inscrição, a pessoa informa o município e o estado em que reside, ou declara "
        "que prefere não informar. A informação destina-se a conhecer a distribuição geográfica "
        "dos inscritos e não interfere na classificação."
    ),
    NO_REQUERIMENTO: (
        "O município e o estado informados no Requerimento de Matrícula destinam-se também a "
        "conhecer a distribuição geográfica dos inscritos e não interferem na classificação."
    ),
}


def frase_publicada(conteudo) -> str | None:
    return FRASES.get(onde_se_pergunta(conteudo))


#: O que a Revisão mostra a quem vai publicar (FR-10908).
RESUMOS = {
    NA_INSCRICAO: "Solicitados na inscrição",
    NO_REQUERIMENTO: "Solicitados no Requerimento de Matrícula",
    EM_LUGAR_NENHUM: "Não solicitados",
}


def resumo(conteudo) -> str:
    return RESUMOS[onde_se_pergunta(conteudo)]
