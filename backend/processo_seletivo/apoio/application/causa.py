"""Por que o código não serviu a um endereço sem conta, pelo que está registrado (236, FR-13850).

**Uma causa, a do último pedido**, com o que dizer a quem atende e a quem escreveu. Com uma
resposta só, a tela mandava olhar o spam inclusive quando a mensagem nem tinha saído.
"""

from dataclasses import dataclass

from processo_seletivo.apoio.application import mensagens
from processo_seletivo.apoio.domain import nomes
from processo_seletivo.apoio.models import TentativaNaoConcluida
from processo_seletivo.identidade.models import DesafioDeAcesso


@dataclass(frozen=True)
class Causa:
    #: Para quem atende: o que se sabe, e o que é só possibilidade.
    explicacao: str
    #: Os parágrafos da resposta sugerida, sem afirmar o que o registro não prova.
    resposta: tuple


RECUSADO = Causa(
    "O servidor de correio recusou este endereço, e o código não saiu. Ele pode estar escrito "
    "errado, não existir mais ou estar com a caixa cheia.",
    (
        "O código não chegou a sair: o servidor de correio recusou o e-mail informado.",
        "Confira se ele está escrito corretamente e se a caixa está funcionando. Se não estiver, "
        "peça o código com outro e-mail.",
    ),
)
ADIADO = Causa(
    "O servidor de correio não aceitou, naquele momento, mensagem para este endereço, e o código "
    "não saiu. Pode ser caixa cheia ou uma recusa passageira. O GPS não tenta de novo sozinho.",
    (
        "O código não chegou a sair: o servidor de correio não aceitou, naquele momento, mensagem "
        "para o e-mail informado.",
        "Veja se a caixa está cheia e peça um novo código mais tarde. Se não puder esperar, peça o "
        "código com outro e-mail.",
    ),
)
NAO_SAIU = Causa(
    "O código não saiu, por problema no serviço de correio. Não foi erro da pessoa.",
    (
        "O código não chegou a sair, por um problema no nosso envio de e-mails.",
        "Peça um novo código. Se ele não chegar em alguns minutos, responda a esta mensagem.",
    ),
)
INCERTO = Causa(
    "Não se sabe se o código saiu: a conexão com o servidor de correio caiu no meio.",
    (
        "Não sabemos se o código chegou a sair.",
        "Olhe a pasta de spam e, se não estiver lá, peça um novo código.",
    ),
)
LIMITE_DA_REDE = Causa(
    "O código não foi enviado: a rede de onde a pessoa pediu já tinha feito 30 pedidos em uma "
    "hora. É comum em polo, laboratório e telecentro, e não é erro dela.",
    (
        "O código não foi enviado porque muitos pedidos saíram da mesma rede em uma hora. Isso "
        "acontece em polos, laboratórios e telecentros.",
        "Peça de novo usando outra conexão, como os dados móveis do celular, ou espere uma hora.",
    ),
)
LIMITE_DO_ENDERECO = Causa(
    "O último pedido não foi enviado: este endereço já tinha feito 5 pedidos em uma hora.",
    (
        "O último código não foi enviado porque este e-mail já tinha feito 5 pedidos em uma hora.",
        "Use o código mais recente que recebeu, se ainda não passaram 10 minutos, ou espere uma "
        "hora e peça outro. Olhe também a pasta de spam.",
    ),
)
ERROU = Causa(
    "O servidor aceitou a mensagem, e o código foi digitado errado. Depois de 5 erros ele é "
    "cancelado, e mesmo o código certo deixa de valer.",
    (
        "O código digitado não era o que foi enviado. Depois de 5 erros ele é cancelado.",
        "Peça um novo código e use o mais recente: ele vale por 10 minutos.",
    ),
)
SEM_USO = Causa(
    "O servidor de correio aceitou o código, e ele não foi usado. A mensagem pode estar no spam, o "
    "endereço pode ser de outra pessoa, ou o código venceu antes de ser digitado: ele vale 10 "
    "minutos.",
    (
        "Para entrar no portal, o GPS envia um código ao e-mail informado, e ele vale por 10 "
        "minutos.",
        "Confira se o endereço foi digitado corretamente e olhe também a pasta de spam. Se o "
        "endereço estava errado, peça um novo código com o certo.",
    ),
)

_PELO_LIMITE = {
    "limite_por_origem": LIMITE_DA_REDE,
    "limite_por_endereco": LIMITE_DO_ENDERECO,
}
_PELO_ENVIO = {
    mensagens.RECUSADA: RECUSADO,
    mensagens.ADIADA: ADIADO,
    mensagens.NAO_SAIU: NAO_SAIU,
    mensagens.INCERTA: INCERTO,
}
_PELO_PEDIDO = {
    DesafioDeAcesso.Envio.NAO_ENVIADO: NAO_SAIU,
    DesafioDeAcesso.Envio.DESCONHECIDO: INCERTO,
}


def do_endereco(endereco, recebidas):
    """A `Causa` do último pedido deste endereço. `recebidas` são as mensagens, da mais recente."""
    barrado = (
        TentativaNaoConcluida.objects.filter(
            ato=nomes.PEDIR_CODIGO, pessoa="", endereco=endereco, motivo__in=_PELO_LIMITE
        )
        .order_by("-ocorrida_em")
        .first()
    )
    pedido = DesafioDeAcesso.objects.filter(email_canonico=endereco).order_by("-criado_em").first()
    if barrado is not None and (pedido is None or barrado.ocorrida_em > pedido.criado_em):
        return _PELO_LIMITE[barrado.motivo]
    if pedido is not None and pedido.tentativas_codigo:
        return ERROU
    if recebidas:
        return _PELO_ENVIO.get(recebidas[0].desfecho, SEM_USO)
    return _PELO_PEDIDO.get(pedido.envio, SEM_USO) if pedido is not None else SEM_USO


def resposta(causa):
    return "\n\n".join(("Olá.", *causa.resposta))


__all__ = ["Causa", "do_endereco", "resposta"]
