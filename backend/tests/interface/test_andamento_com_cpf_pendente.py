"""O Centro do Edital com caso de CPF coincidente em aberto (182 sobre 127 e 138).

**A trava da 182 é das operações, e não da leitura.** O panorama da Etapa pergunta a participação
pela mesma porta que distribuir e consolidar usam (`aferir_e_exigir`), e a porta recusa enquanto há
caso pendente. Na derivação do andamento essa recusa derrubava o andamento inteiro: a página caía
no detalhe de antes da 127, que não tem caminho para a fila de coincidências — justamente o
Edital em que a comissão mais precisa dele. Foi o Edital 101/2026 da homologação, em 16/12/2026.
"""

import json
from copy import deepcopy
from datetime import timedelta
from uuid import uuid4

import pytest
from django.db import connection, transaction
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.coincidencias.models import CasoDeCpfCoincidente
from processo_seletivo.interface import andamento
from processo_seletivo.publicacoes.application.selectors import effective_version
from tests.conftest import ator_institucional
from tests.fixtures.andamento import certame_p1
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


def _com_regra_de_cpf(edital):
    """A regra de CPF coincidente na versão vigente, como o Edital 101 a publicou.

    Escrita depois da distribuição do `p1`, e não antes: a distribuição é operação, e com a regra
    e o caso já postos ela seria recusada pela mesma trava que este teste exercita.
    """
    versao = effective_version(edital_id=edital.id)
    conteudo = deepcopy(versao.content)
    evento = str(uuid4())
    conteudo["schedule"] = [
        *conteudo.get("schedule", []),
        {
            "id": evento,
            "type": "CPF_REVIEW",
            "description": "Revisão da coincidência",
            "startAt": (timezone.now() + timedelta(days=1)).isoformat(),
            "endAt": (timezone.now() + timedelta(days=3)).isoformat(),
        },
    ]
    conteudo["coincidentCpfRule"] = {
        "evidenceEventId": evento,
        "reviewEventId": evento,
        "institutionalEmail": "selecao@example.test",
        "instructions": "Envie documento oficial.",
        "retentionDays": 90,
        "effectiveRegistrationRule": "LATEST_PER_PROFILE_THEN_TOTAL_LIMIT",
    }
    with transaction.atomic(), connection.cursor() as cursor:
        cursor.execute("SET LOCAL session_replication_role = replica")
        cursor.execute(
            f"UPDATE {versao._meta.db_table} SET content = %s::jsonb WHERE id = %s",
            [json.dumps(conteudo), versao.id],
        )


@pytest.fixture
def p1_com_cpf_pendente(gestor, api_client, manager_headers, process_payload, seletor_ligado):
    cenario = certame_p1(gestor, api_client, manager_headers, process_payload)
    edital = cenario["edital"]
    _com_regra_de_cpf(edital)
    # `inscrever` dá o mesmo CPF a todas as inscrições do `p1`: um caso só as alcança todas.
    agora = timezone.now()
    CasoDeCpfCoincidente.objects.create(
        edital=edital,
        cpf_normalizado=cenario["inscricoes"][0].cpf_normalizado,
        detectado_em=agora,
        alterado_em=agora,
    )
    return cenario


def test_o_andamento_sobrevive_ao_caso_pendente(p1_com_cpf_pendente):
    """A recusa vira a situação da Etapa, e não a ausência do andamento."""
    resultado = andamento.do_edital(p1_com_cpf_pendente["edital"], ator_institucional("maria"))

    assert resultado is not None
    celulas = [
        celula
        for perfil in resultado.perfis
        for ponto in perfil.pontos
        if ponto.tipo == andamento.ETAPA
        for celula in [ponto.celula(None)]
        if celula is not None and celula.situacao == andamento.AGUARDA
    ]
    assert any("CPF coincidente" in celula.razao for celula in celulas), celulas


def test_a_pagina_do_edital_e_o_centro_com_o_caminho_da_fila(client, p1_com_cpf_pendente):
    """O que a pessoa lê: o Centro, e não o detalhe de antes — com o caminho até a fila."""
    edital = p1_com_cpf_pendente["edital"]
    identificar(client, "maria", ["avaliador"])

    resposta = client.get(reverse("interface:detalhe", args=[edital.id]))

    assert resposta.status_code == 200
    assert resposta.context["andamento"] is not None
    corpo = resposta.content.decode()
    fila = reverse("interface:coincidencias-fila", args=[edital.processo_id, edital.id])
    assert fila in corpo
    assert "Coincidências de CPF (1 em aberto)" in corpo
    # A razão sai com a inicial maiúscula no "Por quê" do Centro.
    assert "a conclusão dos casos de CPF coincidente" in corpo
