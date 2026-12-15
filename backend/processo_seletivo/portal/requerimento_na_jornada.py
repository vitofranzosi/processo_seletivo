"""Para onde volta quem está no Requerimento de Matrícula (189, FR-9101, decisão D-007).

**O Requerimento é tarefa de uma atividade, e é a atividade que diz para onde se volta.** A
auditoria de 15/12/2026 achou a tela feita como ilha: todo ato redirecionava para ela mesma, e só a
convocação tinha caminho de volta. Quem enviava o Requerimento *na inscrição* ficava numa página
que dizia "Enviado", sem botão nem link — e precisava do Voltar do navegador para concluir a
inscrição.

**O destino sai do estado, e nunca da URL.** A pessoa que chega pela convocação tem convocação
vigente; a que chega pela inscrição em rascunho, não. Aceitar `?next=` seria redirecionamento
aberto para dizer algo que o sistema já sabe.

**Este módulo responde *para onde*, e não *o que fazer depois de cada ato*.** Enviar *na
inscrição* volta à inscrição; enviar *na convocação* fica no enviado, como a `118` decidiu;
guardar volta ao destino; a recusa fica. Quem decide isso é a view, ato a ato.
"""

from dataclasses import dataclass

from django.urls import reverse

from processo_seletivo.inscricoes.models import Inscricao

CONVOCACAO = "convocacao"
INSCRICAO = "inscricao"
INSCRICAO_ENVIADA = "inscricao_enviada"

# A âncora do cartão do Requerimento na *Sua inscrição*. É para ela que o envio leva: a mensagem do
# ato mora dentro do cartão, e o cartão é seguido de *Revisar inscrição* — mensagem e próximo passo
# caem juntos na tela (UX-1142), e nenhuma âncora esconde o que acabou de acontecer (UX-1143).
ANCORA_DO_CARTAO = "requerimento"

# A mensagem do ato, guardada para o cartão — e não para o topo da página (decisão D-003).
CHAVE_DO_CARTAO = "portal_aviso_do_requerimento"


@dataclass(frozen=True)
class Destino:
    contexto: str
    url: str
    voltar: str
    guardar: str

    @property
    def na_inscricao(self) -> bool:
        return self.contexto == INSCRICAO

    @property
    def url_do_cartao(self) -> str:
        return f"{self.url}#{ANCORA_DO_CARTAO}"


def destino(inscricao, chamada_vigente) -> Destino:
    """O destino de volta, pela Inscrição e pela convocação vigente — aberta ou concluída.

    **Convocação vigente vence**: enquanto ela existe, é lá que a pessoa vê o que falta e o que
    já entregou (FR-3752 da `118`). Sem ela, a inscrição: em rascunho, para concluí-la; enviada, a
    conferência do que foi recebido.
    """
    if chamada_vigente is not None:
        return Destino(
            CONVOCACAO,
            reverse("portal:convocacao", args=[inscricao.id]),
            "Voltar à convocação",
            "Guardar e voltar à convocação",
        )
    url = reverse("portal:inscricao", args=[inscricao.id])
    if inscricao.status == Inscricao.Status.RASCUNHO:
        return Destino(INSCRICAO, url, "Voltar à sua inscrição", "Guardar e voltar à inscrição")
    return Destino(INSCRICAO_ENVIADA, url, "Voltar à sua inscrição", "Guardar e voltar à inscrição")


def avisar_no_cartao(request, texto: str) -> None:
    """Guarda a mensagem do ato para o cartão do Requerimento na *Sua inscrição*."""
    request.session[CHAVE_DO_CARTAO] = texto


def aviso_do_cartao(request) -> str:
    """Lida uma vez, por quem desenha o cartão."""
    return request.session.pop(CHAVE_DO_CARTAO, "")
