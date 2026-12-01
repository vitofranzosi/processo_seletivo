import re
import uuid

import pytest
from django.urls import reverse

from processo_seletivo.coincidencias.models import EvidenciaDeIdentificacao
from tests.fixtures.candidato import JOAO, MARIA, identificar, pdf

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.authorization]


def _sem_csrf(corpo):
    return re.sub(rb'value="[A-Za-z0-9]{32,}"', b'value="TOKEN"', corpo)


def test_outra_identidade_nao_ve_pagina_nem_arquivo(client, caso_de_cpf_da_maria):
    identificar(client, MARIA)
    client.post(
        reverse("portal:identificacao", args=[caso_de_cpf_da_maria.inscricao.id]),
        {"tipo": EvidenciaDeIdentificacao.Tipo.DOCUMENTO_COM_FOTO, "arquivo": pdf()},
    )
    evidencia = EvidenciaDeIdentificacao.objects.get()

    identificar(client, JOAO)
    pagina = client.get(reverse("portal:identificacao", args=[caso_de_cpf_da_maria.inscricao.id]))
    arquivo = client.get(
        reverse(
            "portal:evidencia-de-identificacao",
            args=[caso_de_cpf_da_maria.inscricao.id, evidencia.id],
        )
    )
    inexistente = client.get(
        reverse(
            "portal:evidencia-de-identificacao",
            args=[caso_de_cpf_da_maria.inscricao.id, uuid.uuid4()],
        )
    )

    assert pagina.status_code == 404
    assert arquivo.status_code == inexistente.status_code == 404
    assert _sem_csrf(arquivo.content) == _sem_csrf(inexistente.content)


def test_arquivo_privado_nao_tem_url_direta(client, caso_de_cpf_da_maria):
    identificar(client, MARIA)
    client.post(
        reverse("portal:identificacao", args=[caso_de_cpf_da_maria.inscricao.id]),
        {"tipo": EvidenciaDeIdentificacao.Tipo.DOCUMENTO_COM_FOTO, "arquivo": pdf()},
    )
    evidencia = EvidenciaDeIdentificacao.objects.get()

    with pytest.raises(ValueError):
        _ = evidencia.arquivo.url
