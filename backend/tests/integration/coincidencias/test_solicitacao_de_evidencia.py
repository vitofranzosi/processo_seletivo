from dataclasses import replace
from datetime import date

import pytest
from django.urls import reverse

from processo_seletivo.avisos.models import Aviso
from processo_seletivo.coincidencias.application.avisos import SOLICITACAO
from processo_seletivo.coincidencias.application.evidencias import (
    documentos_reaproveitaveis,
)
from processo_seletivo.coincidencias.models import (
    CasoDeCpfCoincidente,
    EvidenciaDeIdentificacao,
    SolicitacaoDeEvidencia,
)
from processo_seletivo.editais.domain.documentos import (
    COMPROVANTE_DE_CPF,
    DOCUMENTO_COM_FOTO,
    DOCUMENTO_COM_FOTO_E_CPF,
    finalidades_suficientes_para_identificacao,
)
from processo_seletivo.inscricoes.application import submissao
from processo_seletivo.inscricoes.application.rascunho import (
    abrir_inscricao,
    anexar_documento,
    gravar_dados,
)
from tests.fixtures.candidato import (
    JOAO,
    MARIA,
    MODALIDADE_AC,
    PERFIL_DOCENTE,
    PERFIL_TECNICO,
    TELEFONE,
    identificar,
    pdf,
)
from tests.fixtures.selecao import DOCUMENTO_DE_TODOS, DOCUMENTO_DO_PERFIL

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


def test_classificacao_aceita_documento_completo_ou_o_par_publicado():
    assert finalidades_suficientes_para_identificacao([DOCUMENTO_COM_FOTO_E_CPF])
    assert finalidades_suficientes_para_identificacao([DOCUMENTO_COM_FOTO, COMPROVANTE_DE_CPF])
    assert not finalidades_suficientes_para_identificacao([DOCUMENTO_COM_FOTO])


def _regra_e_classificacao(monkeypatch, selecao):
    versao = selecao.versoes_consolidadas.latest("materialized_at")
    evento = next(item for item in versao.content["schedule"] if item.get("id"))
    documentos = []
    for item in versao.content["documentRequirements"]:
        documentos.append(
            {
                **item,
                "identityEvidenceKind": (
                    DOCUMENTO_COM_FOTO_E_CPF if str(item["id"]) == DOCUMENTO_DO_PERFIL else None
                ),
            }
        )
    versao.content = {
        **versao.content,
        "documentRequirements": documentos,
        "coincidentCpfRule": {
            "evidenceEventId": evento["id"],
            "reviewEventId": evento["id"],
            "institutionalEmail": "selecao@exemplo.test",
            "instructions": "Envie documento oficial com foto.",
            "retentionDays": 90,
            "effectiveRegistrationRule": "LATEST_PER_PROFILE_THEN_TOTAL_LIMIT",
        },
    }
    monkeypatch.setattr(submissao, "_versao_vigente", lambda _edital_id: versao)
    return versao


def _enviar(edital, identidade, perfil, *, chave):
    inscricao = abrir_inscricao(identidade=identidade, edital_id=edital.id, profile_id=perfil)
    inscricao = gravar_dados(
        identidade=identidade,
        inscricao=inscricao,
        dados={"modality_id": MODALIDADE_AC, "telefone": TELEFONE},
    )
    requisitos = [DOCUMENTO_DE_TODOS]
    if perfil == PERFIL_DOCENTE:
        requisitos.append(DOCUMENTO_DO_PERFIL)
    for requisito in requisitos:
        anexar_documento(
            identidade=identidade,
            inscricao=inscricao,
            requirement_id=requisito,
            arquivo=pdf(f"{requisito}.pdf"),
        )
    inscricao.refresh_from_db()
    return submissao.enviar_inscricao(
        identidade=identidade,
        inscricao=inscricao,
        declaracoes={"veracidade": True, "ciencia": True},
        idempotency_key=chave,
    )


def test_documento_classificado_e_reaproveitado_sem_nova_copia(
    monkeypatch, selecao, candidatos_registrados
):
    versao = _regra_e_classificacao(monkeypatch, selecao)
    maria = replace(MARIA, data_nascimento=date(1990, 5, 20))
    joao = replace(
        JOAO,
        cpf=MARIA.cpf,
        data_nascimento=date(1991, 6, 21),
    )
    _enviar(selecao, maria, PERFIL_DOCENTE, chave="evidencia-maria")
    _enviar(selecao, joao, PERFIL_TECNICO, chave="evidencia-joao")

    caso = CasoDeCpfCoincidente.objects.get()
    assert not SolicitacaoDeEvidencia.objects.filter(
        caso=caso, identity_subject=maria.subject
    ).exists()
    assert SolicitacaoDeEvidencia.objects.filter(caso=caso, identity_subject=joao.subject).exists()
    aproveitados = documentos_reaproveitaveis(
        edital_id=selecao.id,
        cpf_normalizado="12345678909",
        identity_subject=maria.subject,
        versoes_conhecidas={versao.pk: versao},
    )
    assert len(aproveitados) == 1
    assert not EvidenciaDeIdentificacao.objects.exists(), "os bytes originais não são copiados"
    aviso = Aviso.objects.get(caso_de_cpf=caso, evento_da_coincidencia=SOLICITACAO)
    assert set(aviso.destinatarios.values_list("inscricao__identity_subject", flat=True)) == {
        maria.subject,
        joao.subject,
    }
    assert aviso.assunto == "Acompanhamento da sua inscrição"
    assert "consulte se há alguma ação" in aviso.corpo


def test_todas_as_identidades_com_documento_reaproveitado_nao_recebem_solicitacao(
    monkeypatch, selecao, candidatos_registrados, client
):
    _regra_e_classificacao(monkeypatch, selecao)
    maria = replace(MARIA, data_nascimento=date(1990, 5, 20))
    joao = replace(JOAO, cpf=MARIA.cpf, data_nascimento=date(1991, 6, 21))
    _enviar(selecao, maria, PERFIL_DOCENTE, chave="documento-maria")
    inscricao_joao = _enviar(selecao, joao, PERFIL_DOCENTE, chave="documento-joao")

    caso = CasoDeCpfCoincidente.objects.get()
    assert not caso.solicitacoes.exists()
    aviso = Aviso.objects.get(caso_de_cpf=caso, evento_da_coincidencia=SOLICITACAO)
    assert aviso.destinatarios.count() == 2
    assert aviso.assunto == "Acompanhamento da sua inscrição"
    assert "consulte se há alguma ação" in aviso.corpo
    identificar(client, joao)
    comprovante = client.get(
        reverse("portal:comprovante", args=[inscricao_joao.id])
    ).content.decode()
    assert "Há uma ação de identificação" not in comprovante
