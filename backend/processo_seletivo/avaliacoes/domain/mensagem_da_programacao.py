"""O aviso da programação a quem avalia: assunto e texto, como saem (179, FR-8223).

**O e-mail avisa; a Mesa informa** (`D-008`). Ele diz quantas entrevistas, em que dias e em que
bancas, e leva à programação. Nome, protocolo ou contato de candidato, Modalidade e endereço da sala
não entram, e a função nem os recebe: a lista completa numa caixa de e-mail seria uma cópia que
envelhece na primeira remarcação.

**A prévia e o envio são uma função só**, como no aviso da agenda: a confirmação mostra o texto que
esta função devolve, e o gesto grava o mesmo.
"""

from processo_seletivo.avisos.domain.nomes import ASSUNTO_MAXIMO


def _data(dia):
    return f"{dia:%d/%m/%Y}"


def _periodo(primeiro, ultimo):
    if primeiro == ultimo:
        return f"em {_data(primeiro)}"
    return f"de {_data(primeiro)} a {_data(ultimo)}"


def compor(
    *,
    nome,
    etapa,
    edital,
    entrevistas,
    primeiro_dia,
    ultimo_dia,
    bancas,
    link,
    assinatura,
    avisada_em=None,
):
    """`(assunto, corpo)`. `avisada_em` é o dia do aviso anterior, quando este diz que mudou."""
    quantas = "1 entrevista" if entrevistas == 1 else f"{entrevistas} entrevistas"
    resumo = f"{quantas}, {_periodo(primeiro_dia, ultimo_dia)} ({', '.join(bancas)})"
    if avisada_em is None:
        titulo = "Sua programação de entrevistas"
        abertura = (
            f"Sua programação de entrevistas na etapa {etapa}, do {edital}, está no GPS: {resumo}."
        )
    else:
        titulo = "Sua programação de entrevistas mudou"
        abertura = (
            f"Sua programação de entrevistas na etapa {etapa}, do {edital}, mudou depois do aviso "
            f"de {_data(avisada_em)}. Agora: {resumo}."
        )
    corpo = "\n\n".join(
        [
            f"Olá, {nome}.",
            abertura,
            f"Veja os horários, as pessoas e onde cada entrevista acontece: {link}",
            "A programação que vale é a do GPS: se algo mudar, ela já estará atualizada lá.",
            *_fecho(edital, assinatura),
        ]
    )
    return f"{titulo}: {etapa} — {edital}"[:ASSUNTO_MAXIMO], corpo


def compor_sem_entrevista(*, nome, etapa, edital, assinatura, avisada_em):
    """`(assunto, corpo)` de quem foi avisado e não tem mais entrevista nenhuma (227, FR-12920).

    Sem link: quem saiu da Etapa não abre mais a programação dela.
    """
    corpo = "\n\n".join(
        [
            f"Olá, {nome}.",
            f"Você não tem mais entrevistas na etapa {etapa}, do {edital}. Desconsidere a "
            f"programação do aviso de {_data(avisada_em)}.",
            *_fecho(edital, assinatura),
        ]
    )
    return f"Você não tem mais entrevistas: {etapa} — {edital}"[:ASSUNTO_MAXIMO], corpo


def _fecho(edital, assinatura):
    return (
        f"—\nQuem organiza as entrevistas é a comissão do {edital}.",
        f"{assinatura} — Seleções\nEsta mensagem é automática; não responda.",
    )


__all__ = ["compor", "compor_sem_entrevista"]
