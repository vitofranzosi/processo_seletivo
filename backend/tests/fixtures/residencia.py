"""Seleções que perguntam o município e pessoas que respondem (205)."""

import uuid

from processo_seletivo.inscricoes.application.rascunho import (
    abrir_inscricao,
    anexar_documento,
    gravar_dados,
)
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.processos.models import Edital
from tests.fixtures import requerimento
from tests.fixtures.candidato import MARIA, MODALIDADE_AC, PERFIL_DOCENTE, TELEFONE, pdf
from tests.fixtures.selecao import (
    DOCUMENTO_DE_TODOS,
    DOCUMENTO_DO_PERFIL,
    publicar_selecao,
    rascunho_aberto_com_documentos,
)

SERRA = {"estado": "ES", "municipio": "Serra"}
VITORIA = {"estado": "ES", "municipio": "Vitória"}


def perguntar(momento=""):
    """O gancho que liga a pergunta — e, se vier o momento, o Requerimento — antes de publicar."""

    def antes_de_submeter(edital):
        campos = {"solicita_municipio": True}
        if momento:
            campos |= {
                "requerimento_momento": momento,
                "requerimento_declaracao": requerimento.DECLARACAO,
            }
        Edital.objects.filter(pk=edital.pk).update(**campos)

    return antes_de_submeter


def publicar_perguntando(api_client, manager_headers, process_payload, momento="", *, outro=False):
    """`outro=True` para o segundo Edital do mesmo teste: identidades, número e chave próprios."""
    from datetime import timedelta

    from django.utils import timezone

    rascunho = rascunho_aberto_com_documentos(timezone.now() - timedelta(seconds=1))
    if outro:
        rascunho = requerimento.com_identificadores_novos(rascunho)
        marca = uuid.uuid4().hex[:8]
        manager_headers = {**manager_headers, "HTTP_IDEMPOTENCY_KEY": f"205-outro-{marca}"}
        process_payload = {
            **process_payload,
            "institutionalCode": f"PS-205-{marca}",
            "firstEdital": {
                **process_payload["firstEdital"],
                "number": str(next(requerimento.NUMERO)),
            },
        }
    return publicar_selecao(
        api_client,
        manager_headers,
        process_payload,
        rascunho=rascunho,
        antes_de_submeter=perguntar(momento),
    )


def abrir(edital, identidade=MARIA, perfil=PERFIL_DOCENTE):
    return abrir_inscricao(identidade=identidade, edital_id=edital.id, profile_id=perfil)


def responder(inscricao, onde, identidade=MARIA):
    return gravar_dados(
        identidade=identidade,
        inscricao=inscricao,
        dados={"modality_id": inscricao.modality_id or MODALIDADE_AC, "residencia": onde},
    )


def com_documentos(inscricao, identidade=MARIA):
    """Modalidade e os dois documentos: tudo o que o envio pede, menos o município."""
    # Com telefone: o envio o exige desde a `206`, e o que estes casos medem é a pergunta do
    # município. Sem ele, a recusa que chegaria primeiro seria a do telefone.
    inscricao = gravar_dados(
        identidade=identidade,
        inscricao=inscricao,
        dados={"modality_id": MODALIDADE_AC, "telefone": TELEFONE},
    )
    for requisito in (DOCUMENTO_DE_TODOS, DOCUMENTO_DO_PERFIL):
        anexar_documento(
            identidade=identidade, inscricao=inscricao, requirement_id=requisito, arquivo=pdf()
        )
    return Inscricao.objects.get(pk=inscricao.pk)


def lugar(inscricao):
    return (
        inscricao.residencia_especie,
        inscricao.residencia_municipio,
        inscricao.residencia_uf,
        inscricao.residencia_codigo_ibge,
    )
