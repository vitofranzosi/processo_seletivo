"""*Como a pessoa atende*, na conferência de convocar e na correção (214, UX-3407).

**Uma pergunta só, em dois lugares.** Os titulares, a chamada da fila e a regularização passam pela
mesma conferência desde a `215`; a correção tem o formulário do cartão. Nos quatro, nada é exigido
(FR-11871), e o que se confirma é o que se leu (FR-11877).
"""

from django.utils import timezone
from django.utils.dateparse import parse_datetime

from processo_seletivo.convocacao.application import orientacao as aplicacao
from processo_seletivo.convocacao.domain import o_que_fazer
from processo_seletivo.convocacao.domain import orientacao as dominio
from processo_seletivo.shared.api.problems import DomainError

PREFIXO = "orientacao_"
#: Diz que a página perguntou. Sem ele, o pedido vem de um formulário que não tem a pergunta, e o
#: silêncio não pode ser lido como "sem orientação".
PERGUNTADA = "orientacao_perguntada"
CAMPOS = (PERGUNTADA, *(PREFIXO + c for c in ("tipo", "inicio", "evento", *dominio.LIMITES)))


def do_formulario(dados):
    """A orientação que o formulário trouxe, ou `None` quando a página não perguntou."""
    if not dados.get(PERGUNTADA):
        return None
    tipo = (dados.get(PREFIXO + "tipo") or "").strip()
    textos = {campo: dados.get(PREFIXO + campo) or "" for campo in dominio.LIMITES}
    if not tipo and not any(texto.strip() for campo, texto in textos.items() if campo != "local"):
        # O local e o início chegam preenchidos do Cronograma: sem tipo marcado, ninguém os disse.
        return dominio.Orientacao(evento_id=dados.get(PREFIXO + "evento") or "")
    try:
        inicio = parse_datetime((dados.get(PREFIXO + "inicio") or "").strip())
    except ValueError:  # bem escrita e impossível, como 31 de fevereiro
        inicio = None
    if inicio is not None and timezone.is_naive(inicio):
        inicio = timezone.make_aware(inicio)
    return dominio.Orientacao(
        tipo=tipo, inicio=inicio, evento_id=dados.get(PREFIXO + "evento") or "", **textos
    )


def compor(
    dados, *, edital, versao, perfil_id, inscricoes, regulariza, vencimento, evento_id, fuso
):
    """O que a conferência mostra, e a recusa que se corrige nela.

    A primeira vez parte da última convocação do Perfil e do Evento do prazo; depois, do que a
    página trouxe. **`assinado` entra no resumo do que se conferiu**, e vazio não o muda.
    """
    partida, anterior, evento = aplicacao.de_partida(
        edital=edital, versao=versao, perfil_id=perfil_id, evento_id=evento_id
    )
    pede = aplicacao.pede_por_aqui(versao, inscricoes)
    digitada = do_formulario(dados)
    if digitada is None:
        valores = partida
        if valores.tipo == dominio.NADA_A_FAZER and (pede or regulariza):
            # A resposta da outra vez não cabe nesta: a página não a oferece, e não a recusa.
            valores, anterior = aplicacao.com_o_evento(dominio.Orientacao(), evento), None
    else:
        valores = digitada
        if digitada.evento_id != str(evento_id or "") or not digitada.tipo:
            valores = aplicacao.com_o_evento(
                digitada, evento, antes=aplicacao.do_evento(versao, digitada.evento_id)
            )
        # **Com o mesmo Evento, o campo apagado fica apagado**: preenchê-lo de novo faria a página
        # assinar um texto, e o ato, que lê o formulário, gravar outro (FR-11877).
        anterior = None
    recusa, conferida = None, None
    try:
        conferida = dominio.conferir(
            valores if valores.tipo or digitada is not None and digitada.tem_campo else None,
            vencimento=vencimento,
            pede_por_aqui=pede,
            regulariza=regulariza,
        )
    except DomainError as erro:
        recusa = erro
    return {
        "valores": valores,
        "evento_id": evento_id or "",
        "opcoes": opcoes(admite_nada=not pede and not regulariza),
        "pede": pede,
        "anterior": anterior,
        "evento": evento if valores.tipo != dominio.NADA_A_FAZER else None,
        "difere": aplicacao.difere_do_evento(conferida, evento),
        "recusa": recusa,
        "conferida": conferida,
        "assinado": dominio.texto_assinado(conferida),
        "leitura": leitura(conferida, vencimento=vencimento, fuso=fuso, pede=pede),
    }


def opcoes(*, admite_nada):
    ajuda = {
        dominio.PRESENCIAL: "A pessoa vai a um lugar.",
        dominio.OUTRO_CANAL: "Por e-mail, noutro sistema ou por telefone.",
        dominio.NADA_A_FAZER: "Ninguém poderá registrar que ela não atendeu.",
    }
    return [
        {"valor": tipo, "rotulo": dominio.ROTULO_DO_TIPO[tipo], "ajuda": ajuda[tipo]}
        for tipo in dominio.TIPOS
        if tipo != dominio.NADA_A_FAZER or admite_nada
    ]


def leitura(orientacao, *, vencimento, fuso, pede):
    """O que o candidato lerá, com e sem orientação (FR-11877, FR-11878)."""
    if orientacao is None:
        return {
            "titulo": "" if pede else o_que_fazer.VER_NO_EDITAL,
            "linhas": (),
            "sem_resposta": not pede,
        }
    return {
        "titulo": dominio.titulo(orientacao),
        "linhas": dominio.linhas(orientacao, vencimento=vencimento, fuso=fuso),
        "sem_resposta": False,
    }


def da_correcao(convocacao, recusa, *, pede):
    """A pergunta no cartão: a orientação vigente preenchida, ou o digitado depois de uma recusa."""
    digitada = do_formulario(recusa["campos"]) if recusa else None
    return {
        "valores": digitada or dominio.de_registro(convocacao.orientacao) or dominio.Orientacao(),
        "opcoes": opcoes(admite_nada=not pede and convocacao.especie != "PARA_REGULARIZAR"),
        "evento_id": str(getattr(convocacao.orientacao, "evento_id", None) or ""),
        "pede": pede,
        "corrige": True,
        "leitura": {"linhas": (), "titulo": "", "sem_resposta": False},
    }


__all__ = ["CAMPOS", "compor", "da_correcao", "do_formulario", "leitura", "opcoes"]
