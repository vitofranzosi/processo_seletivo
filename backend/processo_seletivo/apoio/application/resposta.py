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
        convocacao = pode.get("convocacao")
        if convocacao and convocacao.pode and convocacao.prazo:
            paragrafos.append(
                f"Há uma convocação para você, e o prazo para atender vai até "
                f"{instante(convocacao.prazo)}. As instruções estão na página da inscrição."
            )
        recurso = pode.get("recorrer")
        if recurso and recurso.pode:
            paragrafos.append(
                f"O recurso pode ser apresentado na página da inscrição até "
                f"{instante(recurso.prazo)}."
            )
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


def do_endereco():
    """A quem pediu código e nunca entrou: conferir o endereço e a caixa, sem afirmar entrega."""
    return "\n\n".join(
        (
            "Olá.",
            "Para entrar no portal, o GPS envia um código ao e-mail informado, e ele vale por "
            "10 minutos.",
            "Confira se o endereço foi digitado corretamente e olhe também a pasta de spam. Se o "
            "endereço estava errado, peça um novo código com o certo.",
        )
    )


__all__ = ["da_inscricao", "do_endereco", "primeiro_nome"]
