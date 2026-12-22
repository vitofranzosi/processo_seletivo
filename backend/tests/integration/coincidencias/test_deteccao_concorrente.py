"""A coincidência nasce depois do protocolo, inclusive sob duas conexões concorrentes."""

import threading
from dataclasses import replace
from datetime import date

import pytest
from django.db import connection, connections

from processo_seletivo.coincidencias.models import (
    CasoDeCpfCoincidente,
    SolicitacaoDeEvidencia,
)
from processo_seletivo.inscricoes.application import submissao
from processo_seletivo.inscricoes.application.rascunho import (
    abrir_inscricao,
    anexar_documento,
    gravar_dados,
)
from processo_seletivo.inscricoes.models import Inscricao
from tests.fixtures.candidato import (
    JOAO,
    MARIA,
    MODALIDADE_AC,
    PERFIL_DOCENTE,
    TELEFONE,
    pdf,
)
from tests.fixtures.selecao import DOCUMENTO_DE_TODOS, DOCUMENTO_DO_PERFIL

pytestmark = [
    pytest.mark.integration,
    pytest.mark.django_db(transaction=True),
    pytest.mark.skipif(connection.vendor != "postgresql", reason="corrida só em PostgreSQL"),
]

DECLARACOES = {"veracidade": True, "ciencia": True}
NASCIMENTO = date(1990, 5, 20)


def _identidades_com_o_mesmo_cpf():
    return (
        replace(MARIA, data_nascimento=NASCIMENTO),
        replace(JOAO, cpf=MARIA.cpf, data_nascimento=NASCIMENTO),
    )


def _ativar_regra(monkeypatch, selecao):
    versao = selecao.versoes_consolidadas.latest("materialized_at")
    evento = next(item for item in versao.content["schedule"] if item.get("id"))
    versao.content = {
        **versao.content,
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


def _pronta(edital, identidade):
    inscricao = abrir_inscricao(
        identidade=identidade,
        edital_id=edital.id,
        profile_id=PERFIL_DOCENTE,
    )
    inscricao = gravar_dados(
        identidade=identidade,
        inscricao=inscricao,
        dados={"modality_id": MODALIDADE_AC, "telefone": TELEFONE},
    )
    for requisito in (DOCUMENTO_DE_TODOS, DOCUMENTO_DO_PERFIL):
        anexar_documento(
            identidade=identidade,
            inscricao=inscricao,
            requirement_id=requisito,
            arquivo=pdf(f"{identidade.subject[-2:]}.pdf"),
        )
    inscricao.refresh_from_db()
    return inscricao


def test_rascunhos_coincidentes_nao_abrem_caso(monkeypatch, selecao, candidatos_registrados):
    _ativar_regra(monkeypatch, selecao)
    for identidade in _identidades_com_o_mesmo_cpf():
        _pronta(selecao, identidade)

    assert not CasoDeCpfCoincidente.objects.exists()


def test_duas_submissoes_simultaneas_geram_protocolos_e_um_caso(
    monkeypatch, selecao, candidatos_registrados
):
    from processo_seletivo.coincidencias.application import notificacoes

    _ativar_regra(monkeypatch, selecao)
    avisos_operacionais = []
    monkeypatch.setattr(
        notificacoes,
        "programar_abertura",
        lambda **kwargs: avisos_operacionais.append(kwargs["caso"].id),
    )
    prontas = [_pronta(selecao, identidade) for identidade in _identidades_com_o_mesmo_cpf()]
    identidades = _identidades_com_o_mesmo_cpf()
    barreira = threading.Barrier(2, timeout=10)
    desfechos = {}

    def enviar(indice):
        try:
            barreira.wait()
            enviada = submissao.enviar_inscricao(
                identidade=identidades[indice],
                inscricao=prontas[indice],
                declaracoes=DECLARACOES,
                idempotency_key=f"cpf-coincidente-{indice}",
            )
            desfechos[indice] = enviada.protocolo
        finally:
            connections.close_all()

    fios = [threading.Thread(target=enviar, args=(indice,)) for indice in range(2)]
    for fio in fios:
        fio.start()
    for fio in fios:
        fio.join(timeout=30)

    assert len(desfechos) == 2, desfechos
    assert all(protocolo.startswith("INS-") for protocolo in desfechos.values())
    assert Inscricao.objects.filter(status=Inscricao.Status.SUBMETIDA).count() == 2
    caso = CasoDeCpfCoincidente.objects.get()
    assert caso.cpf_normalizado == "12345678909"
    assert SolicitacaoDeEvidencia.objects.filter(caso=caso).count() == 2
    assert set(
        SolicitacaoDeEvidencia.objects.filter(caso=caso).values_list("identity_subject", flat=True)
    ) == {identidade.subject for identidade in identidades}
    assert avisos_operacionais == [caso.id]
