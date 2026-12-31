"""Ler e regravar o contexto dos modelos de etapa (199, FR-10141).

**Regravar é substituir.** O passo Etapas envia todas as Etapas, e o contexto que ele grava é o
delas: a Etapa removida sai do JSON sem exclusão de linha nenhuma. As gravações dos outros passos
não passam por aqui, e o contexto fica como estava — a identidade das Etapas sobrevive a elas.

**As mesmas condições de `replace_draft`**, porque é a mesma gravação: quem compõe, Edital em
elaboração, Processo aceitando mudança. Chamado depois dele, na mesma transação.
"""

from processo_seletivo.editais.domain import modelos_de_etapa as dominio
from processo_seletivo.editais.models import ContextoDosModelosDeEtapa
from processo_seletivo.processos.domain.finalizacao import ensure_processo_accepts_changes
from processo_seletivo.processos.models import Edital
from processo_seletivo.seguranca.application.authorization import require_permission
from processo_seletivo.shared.api.problems import DomainError


def ler(edital):
    """`{id da Etapa: {"modelo", "confirmadas"}}`; vazio quando nenhuma Etapa veio de modelo."""
    registro = ContextoDosModelosDeEtapa.objects.filter(edital_id=edital.pk).first()
    return dict(registro.etapas) if registro else {}


def achados(edital, etapas):
    """As decisões pendentes do Edital como achados impeditivos (FR-10143)."""
    registros = ler(edital)
    return dominio.achados(etapas, registros) if registros else []


def regravar(*, actor, edital_id, registros):
    """Substitui o contexto do Edital por `registros` (`{id: {"modelo", "confirmadas"}}`)."""
    require_permission(actor, "edital:elaborar", edital_id=edital_id)
    edital = (
        Edital.objects.select_for_update()
        .select_related("processo")
        .filter(pk=edital_id, institution_scope=actor.institution_scope)
        .first()
    )
    if edital is None:
        raise DomainError("not_found", "Recurso não encontrado.", 404)
    ensure_processo_accepts_changes(edital.processo)
    if edital.status != Edital.Status.EM_ELABORACAO:
        raise DomainError("invalid_state", "Somente Edital em elaboração pode ser editado.", 409)
    limpos = {
        str(etapa): {
            "modelo": registro["modelo"],
            "confirmadas": {
                campo: str(valor)
                for campo, valor in (registro.get("confirmadas") or {}).items()
                if campo in dominio.DECISOES_CRITICAS
            },
        }
        for etapa, registro in (registros or {}).items()
        # Só chave do catálogo: o oculto do formulário não é fronteira, e um modelo inventado não
        # pode virar marca de origem.
        if dominio.modelo_da_chave(registro.get("modelo"))
    }
    existente = ContextoDosModelosDeEtapa.objects.filter(edital=edital).first()
    if existente is None:
        if limpos:
            ContextoDosModelosDeEtapa.objects.create(edital=edital, etapas=limpos)
        return limpos
    if existente.etapas != limpos:
        existente.etapas = limpos
        existente.save(update_fields=["etapas", "atualizado_em"])
    return limpos
