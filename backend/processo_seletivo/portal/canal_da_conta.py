"""O canal das telas e mensagens da conta do candidato, que não são de um Edital (238, FR-14051).

Antes era um texto da instalação, que a instituição não via nem corrigia pela aplicação. Agora sai
do vínculo que a pessoa tem com o sistema, na ordem de `D-007`: o Edital da inscrição enviada mais
recente; a seleção a caminho da qual ela se identifica; o canal das unidades.

**Antes de provar quem é, só o destino vale** (FR-14052). O endereço digitado e a participação que
ele revelaria ficam de fora: o canal de um Edital, mostrado a quem só digitou o e-mail de outra
pessoa, diria em que seleção ela está.
"""

from urllib.parse import urlparse

from django.urls import Resolver404, resolve

from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.publicacoes.application import atendimento, selectors
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.unidades.application.identificacao import canal_das_unidades


def _do_edital_do_destino(destino):
    """O canal do Edital público para o qual a pessoa ia; `""` se o destino não é de um."""
    try:
        rota = resolve(urlparse(destino or "").path)
    except Resolver404:
        return ""
    edital_id = rota.kwargs.get("edital_id")
    if not edital_id:
        return ""
    try:
        versao = selectors.selecao_publica(edital_id=edital_id)
    except DomainError:
        return ""
    return atendimento.do_edital(versao.edital, conteudo=versao.content).canal()


def _da_inscricao_mais_recente(registro):
    ultima = (
        Inscricao.objects.filter(identity_subject=registro.subject, submitted_at__isnull=False)
        .select_related("edital")
        .order_by("-submitted_at")
        .first()
    )
    return atendimento.do_edital(ultima.edital).canal() if ultima else ""


def do_registro(registro):
    """O canal de quem já provou quem é: o do Edital da inscrição enviada mais recente."""
    return _da_inscricao_mais_recente(registro) or canal_das_unidades()


def da_requisicao(registro, destino):
    """O canal desta tela. `registro` é quem está autenticado, ou `None`; só o `subject` conta."""
    return (
        (_da_inscricao_mais_recente(registro) if registro is not None else "")
        or _do_edital_do_destino(destino)
        or canal_das_unidades()
    )


__all__ = ["da_requisicao", "do_registro"]
