"""O texto do aviso da convocação publicada (214, FR-11837 a FR-11840).

**Função pura, e o texto sai congelado**, como o da pendência (`134`): cada pessoa tem o seu link,
e o registro diz o que saiu. Não há modelo editável: o texto é do sistema, e a orientação de
atendimento, da comissão, entra como ela a escreveu.

**Não é a convocação, e o diz** (FR-11839). A mensagem individual da `019` convoca, e o prazo corre
dela; aqui, quem convoca é a publicação. O aviso diz a data do prazo e não de onde ele se conta:
há Edital que o diz de outro modo.

**O que não entra** (FR-11838): modalidade, lista, posição, nome, CPF, protocolo, nome de documento
e motivo da correção. O e-mail vai a uma caixa que outra pessoa pode ler.
"""

from dataclasses import dataclass

from processo_seletivo.avisos.domain.mensagem import linha_do_atendimento
from processo_seletivo.avisos.domain.variaveis import escapar

#: As linhas que a moldura comum põe em destaque (`shared/correio.py`).
PRAZO = "Prazo para atender:"
PRAZO_VALIDO = "Prazo válido para atender:"

COMO_ENTRAR = (
    "Como entrar: informe o seu e-mail na tela de acesso e digite o código de seis dígitos que "
    "enviaremos numa mensagem separada."
)
NAO_A_SUBSTITUI = (
    "Este aviso não a substitui. O prazo é o da convocação, conforme o Edital, e não muda com o "
    "recebimento deste e-mail."
)
#: Sem prazo a cumprir, falar dele assustaria quem não precisa fazer nada (FR-11881).
NAO_A_SUBSTITUI_SEM_PRAZO = "Este aviso não a substitui."
O_JA_ENVIADO_VALE = "O que você já enviou continua valendo."
#: Com documento recusado, sem o nome dele: ele pode revelar a modalidade (134).
MENOS_O_DEVOLVIDO = (
    "O que você já enviou continua valendo, menos o que a comissão devolveu: esse precisa ser "
    "apresentado de novo. Veja qual na sua convocação."
)


@dataclass(frozen=True)
class Passo:
    """O próximo passo da pessoa: o título, o mesmo da página, e o que o explica."""

    titulo: str
    paragrafos: tuple = ()
    #: A comissão disse que não há nada a fazer: o aviso não fala de prazo.
    nada: bool = False


@dataclass(frozen=True)
class Correcao:
    """O que esta convocação corrige, só quando a anterior chegou a ser comunicada (FR-11840)."""

    #: *"A informação publicada em ‹referência›"* ou *"A mensagem enviada em ‹data›"*.
    anterior: str
    #: O prazo anterior, quando mudou; senão, `None`.
    prazo_anterior: object = None
    ja_enviou: bool = False
    #: Um dos enviados foi recusado pela comissão.
    devolvido: bool = False


def compor(
    *,
    instituicao,
    assinatura,
    edital,
    curso,
    processo,
    passo,
    prazo,
    link,
    oficial,
    atendimento,
    correcao=None,
):
    """O assunto e o corpo finais, com as chaves escapadas para o despacho (`066`).

    `prazo` é o `PrazoApresentado` da `121`, ou `None`; `oficial`, a frase que aponta a publicação.
    """
    onde = f"no {edital}" + (f", para {curso}" if curso else "")
    if correcao is None:
        assunto = f"{instituicao} · Convocação no {edital}"
        abertura = f"Você tem uma convocação {onde}."
        do_prazo, no_assunto = PRAZO, "prazo até"
    else:
        assunto = f"{instituicao} · Convocação corrigida no {edital}"
        abertura = f"Sua convocação {onde}, foi corrigida. Vale o que está nesta mensagem."
        do_prazo, no_assunto = PRAZO_VALIDO, "prazo válido até"
    if prazo is not None and not passo.nada:
        assunto += f": {no_assunto} {prazo.data_curta}"
    partes = [f"{abertura}\n{processo}".strip()]
    if correcao is not None:
        frases = [f"{correcao.anterior} não vale mais."]
        if correcao.prazo_anterior is not None and not passo.nada:
            frases.append(f"O prazo anterior era {correcao.prazo_anterior.ate}.")
        if correcao.ja_enviou:
            frases.append(MENOS_O_DEVOLVIDO if correcao.devolvido else O_JA_ENVIADO_VALE)
        partes.append(" ".join(frases))
    partes.append(f"Seu próximo passo: {passo.titulo.rstrip('.')}.")
    partes += passo.paragrafos
    if not passo.nada:
        partes.append(
            f"{do_prazo} até {prazo.por_extenso}."
            if prazo is not None
            else "O prazo para atender é o que o Edital publica."
        )
    partes += [
        f"Veja a sua convocação e como atender: {link}"
        if not passo.nada
        else f"Veja a sua convocação: {link}",
        COMO_ENTRAR,
        "—\n"
        f"{oficial}\n"
        f"{NAO_A_SUBSTITUI_SEM_PRAZO if passo.nada else NAO_A_SUBSTITUI}\n"
        f"{linha_do_atendimento(atendimento)}"
        "\n"
        f"{assinatura} — Seleções\n"
        "Esta mensagem é automática; não responda.",
    ]
    return escapar(assunto), escapar("\n\n".join(partes))


__all__ = ["Correcao", "PRAZO", "PRAZO_VALIDO", "Passo", "compor"]
