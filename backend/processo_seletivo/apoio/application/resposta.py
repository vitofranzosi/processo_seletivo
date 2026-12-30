"""A resposta sugerida: modelo fixo, com fatos registrados, para quem atende conferir (FR-13850).

**O GPS não a envia nem a guarda** (FR-13852). Ela não leva CPF, telefone nem nota, e fala com a
pessoa sem dizer o gênero dela, que o GPS não sabe.
"""

from processo_seletivo.apoio.application.possibilidades import instante
from processo_seletivo.inscricoes.models import Inscricao


def primeiro_nome(nome):
    return (nome or "").split(" ")[0]


def _saudacao(nome):
    chamado = primeiro_nome(nome)
    return f"Olá, {chamado}." if chamado else "Olá."


def da_inscricao(situacao, *, confirmacao_nao_saiu=False):
    """O texto para uma inscrição, em parágrafos; vazio quando não há o que afirmar."""
    inscricao = situacao.inscricao
    onde = f"Edital {inscricao.edital.number}/{inscricao.edital.year}"
    pode = {item.ato: item for item in situacao.itens}
    paragrafos = [_saudacao(inscricao.nome)]
    if inscricao.status == Inscricao.Status.SUBMETIDA:
        paragrafos.append(
            f"Sua inscrição no {onde} foi enviada em {instante(inscricao.submitted_at)}. "
            f"O protocolo é {inscricao.protocolo}."
        )
        if situacao.efeito:
            # O que o portal diz a ela; o motivo e a revisão são da comissão, e não deste modelo.
            paragrafos.append(f"{situacao.efeito}, por decisão da comissão.")
            return "\n\n".join(paragrafos)
        if confirmacao_nao_saiu:
            paragrafos.append(
                "O e-mail de confirmação não saiu. Isso não muda a inscrição, que está registrada."
            )
        paragrafos.append(
            "O comprovante pode ser baixado no portal, em “Minhas inscrições”, com o e-mail "
            "cadastrado."
        )
        if "edital" in pode:
            paragrafos.append(pode["edital"].frase)
        paragrafos += _da_convocacao(situacao, pode.get("convocacao"))
        recurso = pode.get("recorrer")
        if recurso and recurso.pode:
            texto = f"Cabe recurso, pela página da inscrição, {recurso.recursos}."
            if situacao.resultado:
                texto += " Ele não é contra o resultado da convocação."
            paragrafos.append(texto)
    elif inscricao.status == Inscricao.Status.CANCELADA:
        paragrafos.append(
            f"Sua inscrição no {onde}, protocolo {inscricao.protocolo}, foi cancelada."
        )
    else:
        enviar = pode.get("enviar")
        if enviar is None:
            return ""
        paragrafos.append(f"Sua inscrição no {onde} foi começada, e ainda não foi enviada.")
        if enviar.pode:
            ate = (
                f"até {instante(enviar.prazo)}"
                if enviar.prazo
                else "enquanto as inscrições estiverem abertas"
            )
            paragrafos.append(
                f"Para concorrer, entre no portal, abra “Minhas inscrições” e envie {ate}. "
                "A página mostra o que ainda falta."
            )
        else:
            paragrafos.append(
                "Não é mais possível enviá-la: " + enviar.frase.removeprefix("Não pode enviar: ")
            )
    return "\n\n".join(paragrafos)


def _da_convocacao(situacao, convocacao):
    """O mesmo que o portal diz a ela: a renúncia, o resultado, aguardar ou o próximo passo."""
    if situacao.renunciou:
        return [
            "Consta a sua renúncia à vaga, feita pelo portal com o código enviado ao seu e-mail. "
            "O comprovante está na página da inscrição."
        ]
    if situacao.resultado:
        return [
            "A comissão registrou o resultado da sua convocação. Na página da inscrição ele "
            f"aparece como “{situacao.resultado}”, com a explicação."
        ]
    passo = situacao.passo
    if passo is not None and passo.encerrada:
        return [
            "O processo seletivo terminou, e a sua convocação ficou sem resultado registrado. Se "
            "tiver dúvida, responda a esta mensagem."
        ]
    if passo is None:
        if situacao.venceu_em is None:
            return []
        return [
            f"O prazo da sua convocação terminou em {instante(situacao.venceu_em)}. O fim do prazo "
            "não decide nada sozinho: quem registra o resultado é a comissão. Se você não "
            "conseguiu atender, responda a esta mensagem."
        ]
    if passo.aguarda_a_comissao:
        return [
            "Há uma convocação para você, e nada depende de você agora. Aguarde a análise da "
            "comissão: o resultado aparece na página da inscrição."
        ]
    if convocacao is None or not convocacao.pode:
        return []
    prazo = (
        f", e o prazo para atender vai até {instante(convocacao.prazo)}" if convocacao.prazo else ""
    )
    proximo = passo.proximo[:1].lower() + passo.proximo[1:]
    passos = [
        f"Há uma convocação para você{prazo}. O próximo passo é {proximo}. As instruções estão na "
        "página da inscrição."
    ]
    if passo.devolvidos:
        passos.append(f"A comissão pediu correção: {'; '.join(passo.devolvidos)}.")
    return passos


__all__ = ["da_inscricao", "primeiro_nome"]
