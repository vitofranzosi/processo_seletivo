"""Prévia determinística e confirmação institucional do caso (182)."""

import hashlib
import hmac
import json
import secrets
from dataclasses import dataclass, replace

from django.conf import settings
from django.db import transaction
from django.db.models import F
from django.utils import timezone

from processo_seletivo.coincidencias.application.participacao import (
    assinatura_do_universo,
    exigir_caso_vigente,
)
from processo_seletivo.coincidencias.domain.autorizacao import pode_decidir
from processo_seletivo.coincidencias.models import (
    ConclusaoDaIdentidade,
    DecisaoDeCpfCoincidente,
    EfeitoDaInscricao,
    EvidenciaConsideradaNaDecisao,
)
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.processos.models import ProcessoSeletivo
from processo_seletivo.publicacoes.application.selectors import effective_version
from processo_seletivo.publicacoes.domain.elevacao import elevar
from processo_seletivo.shared.api.problems import DomainError


@dataclass(frozen=True)
class EfeitoPrevisto:
    inscricao: Inscricao
    efeito: str
    razao: str
    ordem: int
    substituida_por: Inscricao | None

    @property
    def rotulo_efeito(self):
        return dict(EfeitoDaInscricao.Efeito.choices)[self.efeito]

    @property
    def rotulo_razao(self):
        return dict(EfeitoDaInscricao.Razao.choices)[self.razao]


@dataclass(frozen=True)
class PreviaDaDecisao:
    caso_id: object
    revisao_do_caso: int
    assinatura: str
    assinatura_do_universo: str
    versao_id: object
    conclusoes: tuple
    efeitos: tuple[EfeitoPrevisto, ...]
    fundamentacao: str | None = None
    selecoes_de_evidencia: tuple[str, ...] = ()


def _universo(caso):
    return list(
        Inscricao.objects.filter(
            edital=caso.edital,
            cpf_normalizado=caso.cpf_normalizado,
            status=Inscricao.Status.SUBMETIDA,
        ).order_by("submitted_at", "protocolo", "id")
    )


def _validar_conclusoes(universo, conclusoes):
    sujeitos = {item.identity_subject for item in universo}
    if set(conclusoes) != sujeitos:
        raise DomainError(
            "incomplete_case_conclusion",
            "Informe grupo e situação do CPF para todas as identidades do caso.",
            422,
        )
    normalizadas = []
    for sujeito in sorted(sujeitos):
        item = conclusoes[sujeito]
        try:
            grupo = int(item["grupo_de_pessoa"])
        except (KeyError, TypeError, ValueError):
            grupo = 0
        situacao = item.get("situacao_do_cpf", "")
        compatibilidade = item.get("compatibilidade_da_identificacao", "")
        if (
            grupo <= 0
            or situacao not in ConclusaoDaIdentidade.SituacaoDoCpf.values
            or compatibilidade not in ConclusaoDaIdentidade.CompatibilidadeDaIdentificacao.values
        ):
            raise DomainError(
                "invalid_case_conclusion",
                (
                    "Grupo, situação do CPF e compatibilidade precisam ser válidos "
                    "para cada identidade."
                ),
                422,
            )
        if (
            situacao == ConclusaoDaIdentidade.SituacaoDoCpf.CONFIRMADO
            and compatibilidade != ConclusaoDaIdentidade.CompatibilidadeDaIdentificacao.COMPATIVEL
        ) or (
            situacao
            in {
                ConclusaoDaIdentidade.SituacaoDoCpf.INFORMADO_INCORRETAMENTE,
                ConclusaoDaIdentidade.SituacaoDoCpf.POSSIVEL_USO_INDEVIDO,
            }
            and compatibilidade != ConclusaoDaIdentidade.CompatibilidadeDaIdentificacao.INCOMPATIVEL
        ):
            raise DomainError(
                "contradictory_identification_conclusion",
                "A situação do CPF contradiz a compatibilidade informada para a identidade.",
                422,
            )
        normalizadas.append(
            {
                "identity_subject": sujeito,
                "grupo_de_pessoa": grupo,
                "situacao_do_cpf": situacao,
                "compatibilidade_da_identificacao": compatibilidade,
                "observacao": str(item.get("observacao", "")).strip(),
            }
        )
    compatibilidade_por_grupo = {}
    for item in normalizadas:
        grupo = item["grupo_de_pessoa"]
        compatibilidade = item["compatibilidade_da_identificacao"]
        anterior = compatibilidade_por_grupo.setdefault(grupo, compatibilidade)
        if anterior != compatibilidade:
            raise DomainError(
                "inconsistent_group_compatibility",
                "Identidades do mesmo grupo precisam ter a mesma compatibilidade com o CPF.",
                422,
            )
    grupos_compativeis = [
        grupo
        for grupo, compatibilidade in compatibilidade_por_grupo.items()
        if compatibilidade == ConclusaoDaIdentidade.CompatibilidadeDaIdentificacao.COMPATIVEL
    ]
    if len(grupos_compativeis) > 1:
        raise DomainError(
            "multiple_compatible_identity_groups",
            "Somente um grupo de pessoa pode ser compatível com o CPF consultado.",
            422,
        )
    return tuple(normalizadas)


def _efeitos(universo, conclusoes, teto):
    grupo_por_sujeito = {item["identity_subject"]: item["grupo_de_pessoa"] for item in conclusoes}
    compatibilidade_por_sujeito = {
        item["identity_subject"]: item["compatibilidade_da_identificacao"] for item in conclusoes
    }
    por_grupo = {}
    resultado = []
    ordem_total = {
        inscricao.id: posicao
        for posicao, inscricao in enumerate(
            sorted(
                universo,
                key=lambda item: (item.submitted_at, item.protocolo, str(item.id)),
                reverse=True,
            ),
            1,
        )
    }
    for inscricao in universo:
        if (
            compatibilidade_por_sujeito[inscricao.identity_subject]
            == ConclusaoDaIdentidade.CompatibilidadeDaIdentificacao.INCOMPATIVEL
        ):
            resultado.append(
                EfeitoPrevisto(
                    inscricao,
                    EfeitoDaInscricao.Efeito.SEM_EFEITO_IDENTIFICACAO_INCOMPATIVEL,
                    EfeitoDaInscricao.Razao.IDENTIFICACAO_INCOMPATIVEL,
                    ordem_total[inscricao.id],
                    None,
                )
            )
            continue
        por_grupo.setdefault(grupo_por_sujeito[inscricao.identity_subject], []).append(inscricao)
    for grupo in sorted(por_grupo):
        ordenadas = sorted(
            por_grupo[grupo],
            key=lambda item: (item.submitted_at, item.protocolo, str(item.id)),
            reverse=True,
        )
        vencedoras = []
        por_perfil = {}
        quantidade_por_perfil = {}
        for inscricao in ordenadas:
            quantidade_por_perfil[inscricao.profile_id] = (
                quantidade_por_perfil.get(inscricao.profile_id, 0) + 1
            )
        for posicao, inscricao in enumerate(ordenadas, 1):
            vencedora = por_perfil.get(inscricao.profile_id)
            if vencedora is None:
                por_perfil[inscricao.profile_id] = inscricao
                vencedoras.append(inscricao)
                continue
            resultado.append(
                EfeitoPrevisto(
                    inscricao,
                    EfeitoDaInscricao.Efeito.SUBSTITUIDA_POR_ENVIO_POSTERIOR,
                    EfeitoDaInscricao.Razao.MAIS_RECENTE_NO_PERFIL,
                    posicao,
                    vencedora,
                )
            )
        vencedoras.sort(
            key=lambda item: (item.submitted_at, item.protocolo, str(item.id)), reverse=True
        )
        efetivas = vencedoras if teto is None else vencedoras[: int(teto)]
        referencia = efetivas[-1] if efetivas else vencedoras[0]
        for posicao, inscricao in enumerate(vencedoras, 1):
            if inscricao in efetivas:
                razao = (
                    EfeitoDaInscricao.Razao.MAIS_RECENTE_NO_PERFIL
                    if quantidade_por_perfil[inscricao.profile_id] > 1
                    else EfeitoDaInscricao.Razao.UNICA_NO_PERFIL
                )
                resultado.append(
                    EfeitoPrevisto(
                        inscricao,
                        EfeitoDaInscricao.Efeito.EFETIVA,
                        razao,
                        posicao,
                        None,
                    )
                )
            else:
                resultado.append(
                    EfeitoPrevisto(
                        inscricao,
                        EfeitoDaInscricao.Efeito.SUBSTITUIDA_POR_ENVIO_POSTERIOR,
                        EfeitoDaInscricao.Razao.LIMITE_DO_EDITAL,
                        posicao,
                        referencia,
                    )
                )
    return tuple(sorted(resultado, key=lambda item: str(item.inscricao.id)))


def _assinar_previa(
    *,
    caso_id,
    revisao,
    assinatura_do_universo,
    versao_id,
    conclusoes,
    efeitos,
    fundamentacao,
    selecoes_de_evidencia,
):
    """Vincula a confirmação ao conteúdo que a comissão efetivamente conferiu."""
    conteudo = {
        "caso": str(caso_id),
        "revisao": revisao,
        "universo": assinatura_do_universo,
        "versao": str(versao_id),
        "conclusoes": list(conclusoes),
        "efeitos": [
            {
                "inscricao": str(item.inscricao.id),
                "efeito": item.efeito,
                "razao": item.razao,
                "ordem": item.ordem,
                "substituida_por": str(item.substituida_por.id) if item.substituida_por else None,
            }
            for item in efeitos
        ],
        "fundamentacao": fundamentacao,
        "evidencias": list(selecoes_de_evidencia),
    }
    serializado = json.dumps(conteudo, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hmac.new(settings.SECRET_KEY.encode(), serializado.encode(), hashlib.sha256).hexdigest()


def _assinatura_esperada(previa):
    return _assinar_previa(
        caso_id=previa.caso_id,
        revisao=previa.revisao_do_caso,
        assinatura_do_universo=previa.assinatura_do_universo,
        versao_id=previa.versao_id,
        conclusoes=previa.conclusoes,
        efeitos=previa.efeitos,
        fundamentacao=previa.fundamentacao,
        selecoes_de_evidencia=previa.selecoes_de_evidencia,
    )


def validar_integridade_da_previa(*, caso, previa, universo, fundamentacao):
    assinatura_do_recorte = assinatura_do_universo(universo)
    fundamento = (fundamentacao or "").strip()
    fundamento_confere = previa.fundamentacao is None or previa.fundamentacao == fundamento
    if (
        caso.revisao != previa.revisao_do_caso
        or not secrets.compare_digest(assinatura_do_recorte, previa.assinatura_do_universo)
        or not secrets.compare_digest(_assinatura_esperada(previa), previa.assinatura)
        or not fundamento_confere
    ):
        raise DomainError(
            "case_preview_outdated",
            "O caso ou a prévia mudou. Confira os dados e gere uma nova prévia.",
            412,
        )
    return assinatura_do_recorte


def _selecoes_de_evidencia(
    *, evidencia_ids=(), documento_ids=(), consulta_ids=(), manifestacao_ids=()
):
    return tuple(
        sorted(
            [*(f"evidencia:{item}" for item in evidencia_ids)]
            + [*(f"documento:{item}" for item in documento_ids)]
            + [*(f"consulta:{item}" for item in consulta_ids)]
            + [*(f"manifestacao:{item}" for item in manifestacao_ids)]
        )
    )


def preparar(
    *,
    ator,
    caso,
    conclusoes,
    agora=None,
    fundamentacao=None,
    evidencia_ids=(),
    documento_ids=(),
    consulta_ids=(),
    manifestacao_ids=(),
):
    if pode_decidir(ator, caso.edital) is None:
        raise DomainError("not_found", "Recurso não encontrado.", 404)
    agora = agora or timezone.now()
    universo = _universo(caso)
    exigir_caso_vigente(universo)
    normalizadas = _validar_conclusoes(universo, conclusoes)
    versao = effective_version(edital_id=caso.edital_id, at=agora)
    conteudo = elevar(versao.content)
    assinatura_do_recorte = assinatura_do_universo(universo)
    efeitos = _efeitos(universo, normalizadas, conteudo.get("maxInscricoesPorCandidato"))
    fundamento = None if fundamentacao is None else (fundamentacao or "").strip()
    previa = PreviaDaDecisao(
        caso_id=caso.id,
        revisao_do_caso=caso.revisao,
        assinatura="",
        assinatura_do_universo=assinatura_do_recorte,
        versao_id=versao.id,
        conclusoes=normalizadas,
        efeitos=efeitos,
        fundamentacao=fundamento,
        selecoes_de_evidencia=_selecoes_de_evidencia(
            evidencia_ids=evidencia_ids,
            documento_ids=documento_ids,
            consulta_ids=consulta_ids,
            manifestacao_ids=manifestacao_ids,
        ),
    )
    return replace(previa, assinatura=_assinatura_esperada(previa))


@transaction.atomic
def confirmar(
    *,
    ator,
    caso,
    previa,
    fundamentacao,
    evidencia_ids=(),
    documento_ids=(),
    consulta_ids=(),
    manifestacao_ids=(),
):
    ProcessoSeletivo.objects.select_for_update().get(pk=caso.edital.processo_id)
    caso = type(caso).objects.select_for_update().select_related("edital__processo").get(pk=caso.pk)
    if pode_decidir(ator, caso.edital) is None:
        raise DomainError("not_found", "Recurso não encontrado.", 404)
    fundamento = (fundamentacao or "").strip()
    if not fundamento:
        raise DomainError("decision_reason_required", "Informe a fundamentação da decisão.", 422)
    universo = _universo(caso)
    # Lido sob a trava do Processo: o cancelamento a toma em `FOR SHARE`, então a decisão e o
    # cancelamento que dissolveria o caso não se cruzam — um dos dois espera o outro.
    exigir_caso_vigente(universo)
    existente = DecisaoDeCpfCoincidente.objects.filter(
        caso=caso,
        sucessora__isnull=True,
        assinatura_do_universo=previa.assinatura_do_universo,
        revisao_do_caso=previa.revisao_do_caso,
    ).first()
    if existente is not None:
        return existente
    assinatura = validar_integridade_da_previa(
        caso=caso,
        previa=previa,
        universo=universo,
        fundamentacao=fundamento,
    )
    if {item.inscricao.id for item in previa.efeitos} != {item.id for item in universo}:
        raise DomainError("case_preview_outdated", "A prévia não cobre todas as inscrições.", 412)
    versao = effective_version(edital_id=caso.edital_id, at=timezone.now())
    if versao.id != previa.versao_id:
        raise DomainError("case_preview_outdated", "A regra publicada mudou desde a prévia.", 412)
    agora = timezone.now()
    decisao = DecisaoDeCpfCoincidente.objects.create(
        caso=caso,
        natureza=DecisaoDeCpfCoincidente.Natureza.ORIGINARIA,
        revisao_do_caso=caso.revisao,
        assinatura_do_universo=assinatura,
        versao_consolidada=versao,
        fundamentacao=fundamento,
        decidida_por=ator.subject,
        decidida_em=agora,
    )
    ConclusaoDaIdentidade.objects.bulk_create(
        [ConclusaoDaIdentidade(decisao=decisao, **item) for item in previa.conclusoes]
    )
    EfeitoDaInscricao.objects.bulk_create(
        [
            EfeitoDaInscricao(
                decisao=decisao,
                inscricao=item.inscricao,
                efeito=item.efeito,
                razao=item.razao,
                ordem=item.ordem,
                substituida_por=item.substituida_por,
            )
            for item in previa.efeitos
        ]
    )
    _gravar_evidencias(
        decisao,
        caso,
        evidencia_ids=evidencia_ids,
        documento_ids=documento_ids,
        consulta_ids=consulta_ids,
        manifestacao_ids=manifestacao_ids,
    )
    type(caso).objects.filter(pk=caso.pk).update(revisao=F("revisao") + 1, alterado_em=agora)
    from processo_seletivo.coincidencias.application.avisos import DECISAO, preparar

    preparar(
        caso=caso,
        evento=DECISAO,
        solicitado_por=ator.subject,
        solicitado_em=agora,
    )
    return decisao


def _gravar_evidencias(
    decisao,
    caso,
    *,
    evidencia_ids,
    documento_ids,
    consulta_ids,
    manifestacao_ids,
):
    from processo_seletivo.coincidencias.models import (
        ConsultaCadastral,
        EvidenciaDeIdentificacao,
        ManifestacaoDoCaso,
    )
    from processo_seletivo.inscricoes.models import DocumentoSubmetido

    linhas = []
    for item in EvidenciaDeIdentificacao.objects.filter(
        pk__in=evidencia_ids, solicitacao__caso=caso
    ):
        linhas.append(EvidenciaConsideradaNaDecisao(decisao=decisao, evidencia=item))
    for item in DocumentoSubmetido.objects.filter(
        pk__in=documento_ids,
        inscricao__edital=caso.edital,
        inscricao__cpf_normalizado=caso.cpf_normalizado,
    ):
        linhas.append(EvidenciaConsideradaNaDecisao(decisao=decisao, documento_submetido=item))
    for item in ConsultaCadastral.objects.filter(pk__in=consulta_ids, caso=caso):
        linhas.append(EvidenciaConsideradaNaDecisao(decisao=decisao, consulta=item))
    for item in ManifestacaoDoCaso.objects.filter(pk__in=manifestacao_ids, caso=caso):
        linhas.append(EvidenciaConsideradaNaDecisao(decisao=decisao, manifestacao=item))
    EvidenciaConsideradaNaDecisao.objects.bulk_create(linhas)
