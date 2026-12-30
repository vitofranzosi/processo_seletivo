"""A resposta sugerida: fatos registrados, para quem atende conferir (236, 247, FR-14926).

**A situação é a do portal, com as palavras dele.** O modelo tinha frases próprias para a
convocação, e foram elas que disseram "aceite" a quem tinha renunciado. Agora só a
saudação, o protocolo e o caminho são daqui; o resto é o texto que a pessoa lê em "Sua situação".

**O GPS não a envia nem a guarda** (FR-13852). Ela não leva CPF, telefone nem nota, e fala com a
pessoa sem dizer o gênero dela, que o GPS não sabe.
"""

import re

from processo_seletivo.apoio.application.cartao import PENDENTES
from processo_seletivo.apoio.application.possibilidades import instante
from processo_seletivo.inscricoes.models import Inscricao

ONDE_LER = "Tudo isso está na página da inscrição, em “Minhas inscrições”, com o e-mail cadastrado."
O_COMPROVANTE = "O comprovante também se baixa lá."


def primeiro_nome(nome):
    return (nome or "").split(" ")[0]


def _saudacao(nome):
    chamado = primeiro_nome(nome)
    return f"Olá, {chamado}." if chamado else "Olá."


def da_inscricao(cartao, *, confirmacao_nao_saiu=False):
    """O texto para uma inscrição, em parágrafos; vazio quando não há o que afirmar."""
    inscricao = cartao.inscricao
    onde = f"Edital {inscricao.edital.number}/{inscricao.edital.year}"
    paragrafos = [_saudacao(inscricao.nome)]
    if cartao.falhou:
        return ""
    if inscricao.status == Inscricao.Status.RASCUNHO:
        return "\n\n".join(paragrafos + _do_rascunho(cartao, onde))
    if inscricao.status == Inscricao.Status.CANCELADA:
        paragrafos.append(
            f"Sua inscrição no {onde}, protocolo {inscricao.protocolo}, foi cancelada."
        )
        if recomeca := dict(cartao.informacoes).get("Pode recomeçar"):
            paragrafos.append(recomeca.replace("a pessoa pode", "você pode"))
        return "\n\n".join(paragrafos)
    paragrafos.append(
        f"Sua inscrição no {onde} foi enviada em {instante(inscricao.submitted_at)}. "
        f"O protocolo é {inscricao.protocolo}."
    )
    if confirmacao_nao_saiu:
        paragrafos.append(
            "O e-mail de confirmação não saiu. Isso não muda a inscrição, que está registrada."
        )
    paragrafos += _da_situacao(cartao)
    sem_efeito = cartao.lida["situacao"].codigo == "INSCRICAO_SEM_EFEITO"
    paragrafos.append(ONDE_LER if sem_efeito else f"{ONDE_LER} {O_COMPROVANTE}")
    return "\n\n".join(paragrafos)


def _da_situacao(cartao):
    """O texto de "Sua situação", na ordem do portal."""
    from processo_seletivo.portal.templatetags.prazo_da_convocacao import ate_o_prazo

    situacao, trocar = cartao.lida["situacao"], cartao.lida["trocar"]
    acao = situacao.o_que_fazer
    porque = " ".join(linha.texto for linha in situacao.porque)
    paragrafos = [f"No portal, ela aparece como “{situacao.rotulo}”. {porque}"]
    fazer = [_com_ponto(acao.principal), acao.conclusao, acao.opcional, acao.informativo]
    fazer += [acao.aceite, acao.secundaria]
    if situacao.prazo_do_passo:
        fazer.append(f"Prazo: {situacao.prazo_do_passo}")
    if acao.prazo:
        fazer.append(f"Prazo desta convocação: {ate_o_prazo(acao.prazo)}.")
    fazer += [acao.aviso_de_prazo, acao.consequencia]
    paragrafos.append("O que fazer: " + " ".join(frase for frase in fazer if frase))
    if faltam := [d for d in cartao.documentos if d.marca in PENDENTES]:
        paragrafos.append("\n".join(f"- {_do_documento(d)}" for d in faltam))
    recursos = [
        f"Se você discordar de {alvo['rotulo']}, pode recorrer até {instante(alvo['fecha_em'])}."
        for alvo in acao.recurso
    ]
    if recursos:
        paragrafos.append(" ".join(recursos))
    return [_fora_da_pagina(trocar(paragrafo)) for paragrafo in paragrafos]


#: "5,0000 < 6,0000": a nota não vai no e-mail (FR-13851), e o portal a mostra a ela.
_NOTA = re.compile(r" \([\d.,]+ [<>≤≥=]+ [\d.,]+\)")


def _fora_da_pagina(texto):
    """O que na página aponta para outro lugar dela, dito para quem lê um e-mail."""
    for na_pagina, no_email in (
        ("está no fundamento, abaixo", "está na página da inscrição"),
        ("está na fundamentação da etapa, logo abaixo", "está na página da inscrição"),
        ("aparece neste acompanhamento", "aparece na página da inscrição"),
    ):
        texto = texto.replace(na_pagina, no_email)
    return _NOTA.sub("", texto)


def _do_documento(documento):
    motivo = f" Motivo: {documento.motivo.rstrip('.')}." if documento.motivo else ""
    return f"{documento.nome}: {documento.estado[:1].lower()}{documento.estado[1:]}.{motivo}"


def _com_ponto(frase):
    return frase if frase.endswith((".", "!", "?")) else f"{frase}."


def _do_rascunho(cartao, onde):
    enviar = next(item for item in cartao.situacao.itens if item.ato == "enviar")
    paragrafos = [f"Sua inscrição no {onde} foi começada, e ainda não foi enviada."]
    if not enviar.pode:
        return [
            *paragrafos,
            "Não é mais possível enviá-la: " + enviar.frase.removeprefix("Não pode enviar: "),
        ]
    ate = (
        f"até {instante(enviar.prazo)}"
        if enviar.prazo
        else "enquanto as inscrições estiverem abertas"
    )
    return [
        *paragrafos,
        f"Para concorrer, entre no portal, abra “Minhas inscrições” e envie {ate}. A página mostra "
        "o que ainda falta.",
    ]


__all__ = ["da_inscricao", "primeiro_nome"]
