"""O contato do Edital: o e-mail das dúvidas, e o telefone que pode acompanhá-lo (238).

**É norma, e não configuração** (238, D-001): sai no texto do Edital e muda por Retificação, e é
dele que saem o canal citado nas mensagens e o endereço que recebe as respostas a elas. Por isso a
regra mora aqui, uma vez: quem cria, quem compõe, quem confere o ato e quem escreve o documento
leem as mesmas funções, e o texto da prévia não pode ser outro que o do papel.

Três chaves planas na raiz do conteúdo: `contactEmail` (`null` é "não declarado"), `contactPhone`
(`""` é "não informado") e `contactPhoneIsWhatsapp`.
"""

from dataclasses import dataclass

from processo_seletivo.identidade.domain.enderecos import canonizar, endereco_aceitavel
from processo_seletivo.inscricoes.domain.pessoais import formatar_telefone, telefone_valido
from processo_seletivo.shared.api.problems import DomainError

EMAIL, TELEFONE, WHATSAPP = "contactEmail", "contactPhone", "contactPhoneIsWhatsapp"
CHAVES = (EMAIL, TELEFONE, WHATSAPP)

AJUDA_DO_EMAIL = (
    "E-mail responsável pelo atendimento aos candidatos, esclarecimento de dúvidas e suporte "
    "relacionado a este Edital. Ele sai no texto do Edital, e as respostas às mensagens do sistema "
    "serão direcionadas a ele. Use uma caixa institucional, e não o e-mail de uma pessoa."
)

EMAIL_AUSENTE = "contact_email_required"
EMAIL_INVALIDO = "contact_email_invalid"
TELEFONE_INVALIDO = "contact_phone_invalid"
#: A que campo cada recusa pertence.
CHAVE_DA_RECUSA = {
    EMAIL_AUSENTE: EMAIL,
    EMAIL_INVALIDO: EMAIL,
    TELEFONE_INVALIDO: TELEFONE,
}

FRASE_DO_EMAIL_INVALIDO = (
    "O e-mail de contato não é um endereço válido. Informe um só, como selecao@instituicao.edu.br."
)
FRASE_DO_TELEFONE_INVALIDO = (
    "O telefone de contato não é válido. Informe o DDD e o número, como (27) 3333-4444 ou "
    "(27) 99999-0000."
)


@dataclass(frozen=True)
class Contato:
    """O contato lido do conteúdo. Sem e-mail, é o do acervo: não declarado."""

    email: str = ""
    telefone: str = ""
    whatsapp: bool = False

    @property
    def declarado(self):
        return bool(self.email)

    @property
    def rotulo_do_telefone(self):
        return "WhatsApp" if self.whatsapp else "Telefone"


def problemas(email, telefone=""):
    """`[(código, frase)]` do que foi informado — todas de uma vez, para a tela dizer juntas."""
    achados = []
    if not str(email or "").strip():
        achados.append((EMAIL_AUSENTE, "O e-mail de contato do Edital é obrigatório."))
    elif not endereco_aceitavel(str(email)):
        achados.append((EMAIL_INVALIDO, FRASE_DO_EMAIL_INVALIDO))
    if not telefone_valido(str(telefone or "")):
        achados.append((TELEFONE_INVALIDO, FRASE_DO_TELEFONE_INVALIDO))
    return achados


def conferir(email, telefone="", whatsapp=False):
    """O contato na forma em que se guarda, ou a recusa do domínio (238, FR-14001 a FR-14004).

    A marca de WhatsApp sem telefone não tem o que marcar, e cai em silêncio: é a caixa que ficou
    marcada depois de apagado o número.
    """
    for codigo, frase in problemas(email, telefone):
        raise DomainError(codigo, frase, 422, campo=CHAVE_DA_RECUSA[codigo])
    numero = formatar_telefone(str(telefone or "").strip())
    return Contato(canonizar(str(email)), numero, bool(whatsapp) and bool(numero))


def colunas(contato):
    """O contato como as colunas do `Edital` o guardam."""
    return {
        "contato_email": contato.email,
        "contato_telefone": contato.telefone,
        "contato_whatsapp": contato.whatsapp,
    }


def do_edital_em_elaboracao(edital):
    return Contato(edital.contato_email, edital.contato_telefone, edital.contato_whatsapp)


def do_conteudo(conteudo):
    """O contato de um conteúdo publicado, inclusive o anterior ao degrau 33."""
    conteudo = conteudo or {}
    telefone = str(conteudo.get(TELEFONE) or "").strip()
    return Contato(
        str(conteudo.get(EMAIL) or "").strip(),
        telefone,
        conteudo.get(WHATSAPP) is True and bool(telefone),
    )


def _meios(contato, do_email, do_telefone, do_whatsapp):
    texto = f"{do_email}{contato.email}"
    if contato.telefone:
        texto += f" ou {do_whatsapp if contato.whatsapp else do_telefone}{contato.telefone}"
    return texto


def clausula(contato):
    """O item "Dúvidas e contato" do documento, ou `None` sem contato (238, FR-14011)."""
    if not contato.declarado:
        return None
    meios = _meios(contato, "pelo e-mail: ", "pelo telefone: ", "pelo WhatsApp: ")
    return (
        "Quaisquer dúvidas sobre o Processo Seletivo e sobre este Edital deverão ser esclarecidas "
        f"exclusivamente {meios}."
    )


def no_resumo(contato):
    """O valor da linha "Dúvidas" do resumo, sem a remissão e sem o ponto (238, FR-14014)."""
    return _meios(contato, "", "telefone ", "WhatsApp ") if contato.declarado else ""


__all__ = [
    "AJUDA_DO_EMAIL",
    "CHAVES",
    "CHAVE_DA_RECUSA",
    "Contato",
    "EMAIL",
    "EMAIL_AUSENTE",
    "EMAIL_INVALIDO",
    "TELEFONE",
    "TELEFONE_INVALIDO",
    "WHATSAPP",
    "clausula",
    "colunas",
    "conferir",
    "do_conteudo",
    "do_edital_em_elaboracao",
    "no_resumo",
    "problemas",
]
