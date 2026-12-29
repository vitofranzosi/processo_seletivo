"""A confirmação de um ato irreversível da própria pessoa: código, declaração e botão (190; 208).

**Nasceu no cancelamento da inscrição** (190, D-002): a sessão sozinha nunca basta, porque uma
sessão esquecida aberta num computador compartilhado não pode custar a inscrição de ninguém. A
renúncia à vaga (208) pede exatamente a mesma prova, e uma segunda cópia da regra divergiria na
primeira correção de segurança — a que se esquecesse de fazer nos dois lugares.

**O código é conferido dentro da transação do ato, e a recusa dele não a desfaz.** A tentativa
precisa contar mesmo quando o código está errado — é o teto de tentativas que impede adivinhar —, e
uma exceção desfaria a reserva da tentativa junto com a transação. Por isso a recusa é um valor
devolvido, e não uma exceção: quem chama confirma a transação e mostra a tela de novo.
"""

from dataclasses import dataclass

from processo_seletivo.identidade.application import desafio
from processo_seletivo.identidade.application.mensagem import enviar_codigo
from processo_seletivo.identidade.models import DesafioDeAcesso
from processo_seletivo.shared.api.problems import DomainError

# Por que a confirmação não teve efeito, sem ser erro do servidor.
SEM_CODIGO = "sem_codigo"
SEM_CIENCIA = "sem_ciencia"
CODIGO_RECUSADO = "codigo_recusado"


@dataclass(frozen=True)
class Conferencia:
    """O desafio consumido, ou a recusa que não é erro — nunca os dois."""

    autorizado: DesafioDeAcesso | None = None
    recusa: str = ""


def principal_da_conta(conta):
    """A credencial principal: é para ela que o código vai (190, D-010)."""
    return conta.credenciais.filter(principal=True).first()


def pedir_codigo(*, conta, finalidade, alvo, origem="", contato="") -> desafio.Recibo:
    """Gera e envia o código deste ato, sobre este alvo, para a credencial principal.

    Quem chama confere antes se o ato é admitido: não se manda código para o que não pode ser feito.
    Os limites são os do desafio de acesso — espera entre envios, teto por endereço e por origem —,
    e o recibo diz qual vale quando nenhum código saiu.

    `contato` é o do Edital do ato: a resposta a este código é dúvida sobre ele (238, FR-14035).
    """
    principal = principal_da_conta(conta)
    if principal is None:
        raise DomainError("not_found", "Recurso não encontrado.", 404)
    recibo, codigo = desafio.solicitar(
        email_canonico=principal.email_canonico,
        finalidade=finalidade,
        origem=origem,
        alvo=alvo,
    )
    desafio.registrar_envio(
        recibo,
        enviar_codigo(
            para=principal.email_como_informado,
            codigo=codigo,
            finalidade=finalidade,
            pedido_id=recibo.desafio_id,
            contato=contato,
        ),
    )
    return recibo


def conferir(*, conta, finalidade, alvo, codigo, ciente) -> Conferencia:
    """A declaração, o código preenchido e o código certo, nesta ordem.

    **As faltas que não gastam tentativa vêm antes do código**: quem esqueceu a caixa não perde uma
    das cinco chances.
    """
    if not ciente:
        return Conferencia(recusa=SEM_CIENCIA)
    if not (codigo or "").strip():
        return Conferencia(recusa=SEM_CODIGO)
    principal = principal_da_conta(conta)
    autorizado = (
        desafio.validar(
            email_canonico=principal.email_canonico,
            finalidade=finalidade,
            codigo=codigo,
            alvo=alvo,
        )
        if principal is not None
        else None
    )
    if autorizado is None:
        return Conferencia(recusa=CODIGO_RECUSADO)
    return Conferencia(autorizado=autorizado)
