"""Entrega privada da evidência, depois de titularidade e integridade (182, FR-8427)."""

from processo_seletivo.auditoria.application import record_event
from processo_seletivo.coincidencias.application import evidencias as servico
from processo_seletivo.coincidencias.application import selectors
from processo_seletivo.coincidencias.domain.autorizacao import BASE_ANALISE
from processo_seletivo.coincidencias.models import ConsultaCadastral, EvidenciaDeIdentificacao
from processo_seletivo.inscricoes.application.rascunho import ator_do_candidato
from processo_seletivo.inscricoes.models import DocumentoSubmetido
from processo_seletivo.portal.arquivos import (
    copia_verificada,
    entregar_e_registrar_ao_fim,
)
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.application.commands import command_context


def entregar_ao_titular(request, *, identidade, inscricao_id, evidencia_id):
    inscricao, evidencia = servico.evidencia_do_titular(
        inscricao_id=inscricao_id,
        evidencia_id=evidencia_id,
        identity_subject=identidade.subject,
    )
    copia, calculado = copia_verificada(evidencia)
    if calculado != evidencia.sha256:
        copia.close()
        raise DomainError(
            "evidence_integrity_mismatch",
            "O arquivo não corresponde ao resumo registrado e não foi entregue.",
            409,
        )

    def registrar_entrega():
        with command_context() as agora:
            record_event(
                actor=ator_do_candidato(identidade, inscricao.edital),
                permission="",
                operation="EVIDENCIA_IDENTIFICACAO_LER",
                aggregate=evidencia,
                now=agora,
                correlation_id=getattr(request, "correlation_id", "portal-identificacao"),
                reason=(
                    f"Evidência {evidencia.id} entregue ao titular da inscrição {inscricao.id}."
                ),
                new_state="",
                new_revision=None,
            )

    return entregar_e_registrar_ao_fim(
        evidencia,
        anexo=bool(request.GET.get("baixar")),
        verificado=copia,
        ao_fim=registrar_entrega,
    )


def entregar_a_comissao(request, *, ator, processo_id, edital_id, caso_id, origem, arquivo_id):
    """Entrega uma origem alcançada pelo caso; o identificador sozinho nunca autoriza."""
    caso = selectors.caso_para_ator(
        ator=ator,
        processo_id=processo_id,
        edital_id=edital_id,
        caso_id=caso_id,
    )
    if origem == "evidencia":
        documento = EvidenciaDeIdentificacao.objects.filter(
            pk=arquivo_id, solicitacao__caso=caso
        ).first()
        esperado = documento.sha256 if documento else ""
    elif origem == "consulta":
        documento = ConsultaCadastral.objects.filter(
            pk=arquivo_id, caso=caso, comprovante__isnull=False
        ).first()
        esperado = documento.sha256 if documento else ""
        if documento is not None:
            documento.arquivo = documento.comprovante
    elif origem == "inscricao":
        documento = DocumentoSubmetido.objects.filter(
            pk=arquivo_id,
            inscricao__edital=caso.edital,
            inscricao__cpf_normalizado=caso.cpf_normalizado,
        ).first()
        esperado = documento.content_hash if documento else ""
    else:
        documento = None
        esperado = ""
    if documento is None:
        raise DomainError("not_found", "Recurso não encontrado.", 404)
    copia, calculado = copia_verificada(documento)
    if calculado != esperado:
        copia.close()
        raise DomainError(
            "evidence_integrity_mismatch",
            "O arquivo não corresponde ao resumo registrado e não foi entregue.",
            409,
        )

    def registrar_entrega():
        with command_context() as agora:
            record_event(
                actor=ator,
                permission=BASE_ANALISE,
                operation="EVIDENCIA_CPF_CONSULTAR",
                aggregate=documento,
                now=agora,
                correlation_id=getattr(request, "correlation_id", "gestao-coincidencia"),
                reason=f"Arquivo {documento.id} consultado na instrução do caso {caso.id}.",
                new_state="",
                new_revision=None,
            )

    return entregar_e_registrar_ao_fim(
        documento,
        anexo=bool(request.GET.get("baixar")),
        verificado=copia,
        ao_fim=registrar_entrega,
    )
