"""O texto do aviso da convocação publicada (214, FR-11837 a FR-11840).

**Função pura, e o texto sai congelado**, como o da pendência (`134`): cada pessoa tem o seu link,
e o registro diz o que saiu. Não há modelo editável: o texto é do sistema, e a orientação de
atendimento, da comissão, entra como ela a escreveu.

**Não é a convocação, e o diz** (FR-11839). A mensagem individual da `019` convoca, e o prazo corre
dela; aqui, quem convoca é a publicação. O aviso diz a data do prazo e não de onde ele se conta:
há Edital que o diz de outro modo.

**O que não entra** (FR-11838): modalidade, lista, posição, sobrenome, CPF, protocolo, nome de
documento e motivo da correção. O e-mail vai a uma caixa que outra pessoa pode ler.

**Duas formas** (231). Para vaga inicial e para vaga que ficou livre, uma carta: o primeiro nome, a
boa notícia, o próximo passo e quem assina. Para regularizar e para corrigir, o aviso de sempre —
"parabéns" a quem teve resultado indeferido se leria como aprovação.
"""

from dataclasses import dataclass

from processo_seletivo.avisos.domain.mensagem import linha_do_atendimento
from processo_seletivo.avisos.domain.variaveis import escapar
from processo_seletivo.shared import correio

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


# --- A carta (231) -------------------------------------------------------------------------------
# **As frases comuns estão também em `convocacao/mensagem/carta.txt`**, porque o resumo gravado na
# mensagem individual só cobre o que está no arquivo dela. `test_carta_da_convocacao.py` as compara.
# Nenhuma afirma aprovação, matrícula ou direito à vaga, elogia desempenho ou supõe gênero
# (FR-13305): a mesma carta vai a quem veio por sorteio, por títulos ou por entrevista.
SOBRE_O_IFES = (
    "O Ifes é uma instituição pública de educação, e é por momentos como este que trabalhamos."
)
RESSALVA = (
    "Esta convocação é o chamado para a vaga, e ainda não é o resultado: a comissão o registra "
    "depois, e ele aparece na sua área do candidato."
)
RESSALVA_DA_MATRICULA = (
    "Esta convocação é o chamado para a vaga, e ainda não é a matrícula: a comissão registra o "
    "resultado depois, e ele aparece na sua área do candidato."
)
LEMA = "O caminho até a sua vaga."


@dataclass(frozen=True)
class Carta:
    """O que muda de uma carta para outra: a chamada, a pessoa e quem assina."""

    #: Para vaga que ficou livre, e não para vaga inicial.
    seguinte: bool = False
    primeiro_nome: str = ""
    #: `(nome, cargo)` de quem assina a publicação que convoca; `None`, assina a unidade.
    assina: tuple | None = None
    #: O Edital exige o Requerimento de Matrícula: a ressalva fala dela.
    requerimento: bool = False

    @property
    def titulo(self):
        return correio.CHEGOU_A_SUA_VEZ if self.seguinte else correio.PARABENS

    @property
    def historia(self):
        caminho = (
            "Você se inscreveu, acompanhou a seleção e esperou a sua chamada."
            if self.seguinte
            else "Você se inscreveu, acompanhou a seleção e chegou até aqui."
        )
        return f"{caminho} {SOBRE_O_IFES}"

    @property
    def despedida(self):
        return "Parabéns por este momento." if self.seguinte else "Mais uma vez, parabéns."

    def abertura(self, *, instituicao, edital):
        if self.seguinte:
            return (
                f"Uma vaga ficou livre no {edital}, e o {instituicao} tem a alegria de chamar você "
                "para ela:"
            )
        return f"É com alegria que o {instituicao} chama você para uma vaga do {edital}:"


def primeiro_nome(nome):
    """*"Ana"*, ou vazio: a saudação da carta (FR-13302)."""
    return next(iter((nome or "").split()), "")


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
    carta=None,
):
    """O assunto e o corpo finais, com as chaves escapadas para o despacho (`066`).

    `prazo` é o `PrazoApresentado` da `121`, ou `None`; `oficial`, a frase que aponta a publicação.
    Com `carta`, a forma da 231; a correção não a tem.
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
    if carta is not None and correcao is None:
        return escapar(assunto), escapar(
            _carta(
                carta,
                abertura=carta.abertura(instituicao=instituicao, edital=edital),
                assinatura=assinatura,
                curso=curso,
                processo=processo,
                passo=passo,
                prazo=prazo,
                link=link,
                rodape=_rodape(passo, oficial=oficial, atendimento=atendimento),
            )
        )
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
        partes.append(_frase_do_prazo(do_prazo, prazo))
    partes += [
        f"Veja a sua convocação e como atender: {link}"
        if not passo.nada
        else f"Veja a sua convocação: {link}",
        COMO_ENTRAR,
        f"{_rodape(passo, oficial=oficial, atendimento=atendimento)}"
        f"{assinatura} — Seleções\n"
        "Esta mensagem é automática; não responda.",
    ]
    return escapar(assunto), escapar("\n\n".join(partes))


def _frase_do_prazo(rotulo, prazo):
    if prazo is None:
        return "O prazo para atender é o que o Edital publica."
    return f"{rotulo} até {prazo.por_extenso}."


def _rodape(passo, *, oficial, atendimento):
    return (
        "—\n"
        f"{oficial}\n"
        f"{NAO_A_SUBSTITUI_SEM_PRAZO if passo.nada else NAO_A_SUBSTITUI}\n"
        f"{linha_do_atendimento(atendimento)}"
        "\n"
    )


def _carta(carta, *, abertura, assinatura, curso, processo, passo, prazo, link, rodape):
    """O corpo da carta (FR-13301). `shared/correio.py` a lê de volta para desenhar o HTML: cada
    parágrafo daqui é um lugar de lá, e o teste da galeria confere que nenhum se perde."""
    partes = [f"{carta.primeiro_nome},"] if carta.primeiro_nome else []
    partes += [
        carta.titulo,
        "\n".join(linha for linha in (abertura, curso or processo, curso and processo) if linha),
        carta.historia,
        f"{correio.SEU_PROXIMO_PASSO} {passo.titulo.rstrip('.')}.",
    ]
    if not passo.nada:
        # Logo abaixo da ação, e antes do que a explica: é o que a pessoa não pode perder.
        partes.append(_frase_do_prazo(PRAZO, prazo))
    partes += passo.paragrafos
    partes += [
        f"Abra a sua convocação: {link}",
        RESSALVA_DA_MATRICULA if carta.requerimento else RESSALVA,
        carta.despedida,
        "\n".join(carta.assina or (f"{assinatura} — Seleções",)),
        COMO_ENTRAR,
        f"{rodape}{LEMA}\n{assinatura} — Seleções\nEsta mensagem é automática; não responda.",
    ]
    return "\n\n".join(partes)


__all__ = ["Carta", "Correcao", "PRAZO", "PRAZO_VALIDO", "Passo", "compor", "primeiro_nome"]
