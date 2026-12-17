"""Atos de instrução registrados pela comissão (182)."""

from django.conf import settings
from django.db.models import F

from processo_seletivo.coincidencias.application.participacao import exigir_caso_vigente
from processo_seletivo.coincidencias.domain.autorizacao import pode_analisar
from processo_seletivo.coincidencias.models import (
    ConsultaCadastral,
    ManifestacaoDoCaso,
    SolicitacaoDeEvidencia,
)
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.inscricoes.storage import ArmazenamentoPrivado
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.application.commands import command_context
from processo_seletivo.shared.arquivos import aceitar, resumo


def exigir_analise(ator, caso):
    perfis = set(_universo(caso).values_list("profile_id", flat=True))
    if pode_analisar(ator, caso.edital, perfis) is None:
        raise DomainError("not_found", "Recurso não encontrado.", 404)


def _universo(caso):
    return Inscricao.objects.filter(
        edital=caso.edital,
        cpf_normalizado=caso.cpf_normalizado,
        status=Inscricao.Status.SUBMETIDA,
    )


def registrar_consulta(*, ator, caso, resultado, referencia_de_autenticidade="", comprovante=None):
    exigir_analise(ator, caso)
    exigir_caso_vigente(_universo(caso))
    if resultado not in ConsultaCadastral.Resultado.values:
        raise DomainError("invalid_registry_result", "Escolha o resultado da consulta.", 422)
    if comprovante is not None:
        aceitar(
            comprovante,
            nome_original=comprovante.name,
            limite_em_bytes=settings.ARQUIVOS_CANDIDATOS_LIMITE_BYTES,
        )
        sha256 = resumo(comprovante)
    else:
        sha256 = ""
    with command_context() as agora:
        consulta = ConsultaCadastral(
            caso=caso,
            resultado=resultado,
            referencia_de_autenticidade=(referencia_de_autenticidade or "").strip()[:255],
            nome_original=comprovante.name[:255] if comprovante else "",
            tamanho=comprovante.size if comprovante else None,
            sha256=sha256,
            consultada_por=ator.subject,
            consultada_em=agora,
        )
        caminho = ""
        if comprovante:
            consulta.comprovante.save(comprovante.name, comprovante, save=False)
            caminho = consulta.comprovante.name
        try:
            consulta.save()
            _alterar(caso, agora)
        except Exception:
            if caminho:
                ArmazenamentoPrivado().delete(caminho)
            raise
        return consulta


def registrar_manifestacao(
    *, ator, caso, identity_subject, natureza, resumo_do_contato, recebida_em
):
    exigir_analise(ator, caso)
    exigir_caso_vigente(_universo(caso))
    sujeitos = set(_universo(caso).values_list("identity_subject", flat=True))
    if identity_subject not in sujeitos:
        raise DomainError("invalid_case_identity", "Escolha uma identidade deste caso.", 422)
    if natureza not in ManifestacaoDoCaso.Natureza.values:
        raise DomainError("invalid_manifestation_kind", "Escolha a natureza da manifestação.", 422)
    resumo_do_contato = (resumo_do_contato or "").strip()
    if not resumo_do_contato:
        raise DomainError(
            "manifestation_summary_required", "Informe um resumo da manifestação.", 422
        )
    with command_context() as agora:
        manifestacao = ManifestacaoDoCaso.objects.create(
            caso=caso,
            identity_subject=identity_subject,
            natureza=natureza,
            resumo=resumo_do_contato,
            recebida_em=recebida_em,
            registrada_por=ator.subject,
            registrada_em=agora,
        )
        _alterar(caso, agora)
        return manifestacao


def solicitar_complementacao(*, ator, caso, identity_subject):
    exigir_analise(ator, caso)
    exigir_caso_vigente(_universo(caso))
    anterior = (
        SolicitacaoDeEvidencia.objects.filter(caso=caso, identity_subject=identity_subject)
        .select_related("versao_consolidada")
        .order_by("-solicitada_em", "-id")
        .first()
    )
    if anterior is None:
        raise DomainError("request_not_found", "A identidade não possui solicitação anterior.", 409)
    if hasattr(anterior, "sucessora"):
        return anterior.sucessora
    with command_context() as agora:
        # **Só com as inscrições abertas** (193, FR-9524). A complementação pede outro arquivo, e
        # depois do período o candidato não pode mais enviá-lo: o pedido seria uma ação sem saída.
        from processo_seletivo.coincidencias.application.evidencias import periodo_do_envio

        if not periodo_do_envio(caso.edital_id, agora).aberto:
            raise DomainError(
                "evidence_period_closed",
                "O período de inscrições terminou, e com ele o envio de documentos. A comissão "
                "decide com o que já recebeu.",
                409,
            )
        nova = SolicitacaoDeEvidencia.objects.create(
            caso=caso,
            identity_subject=identity_subject,
            evento_id_publicado=anterior.evento_id_publicado,
            versao_consolidada=anterior.versao_consolidada,
            motivo=SolicitacaoDeEvidencia.Motivo.COMPLEMENTACAO,
            antecessora=anterior,
            solicitada_por=ator.subject,
            solicitada_em=agora,
        )
        _alterar(caso, agora)
        return nova


def _alterar(caso, agora):
    type(caso).objects.filter(pk=caso.pk).update(revisao=F("revisao") + 1, alterado_em=agora)
    caso.refresh_from_db(fields=["revisao", "alterado_em"])
