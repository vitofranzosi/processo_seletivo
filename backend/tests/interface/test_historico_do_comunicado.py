"""Os comunicados no Relatório do Edital e no Histórico (192, FR-9469, FR-9475, T-013, T-022).

O relatório, na página e no PDF, lista os comunicados entre os documentos, com a situação; o
Histórico do Edital mostra a criação do rascunho, o descarte e cada publicação, com os rótulos, e
**sem o texto** (FR-9464).
"""

import re
import zlib

import pytest
from django.urls import reverse

from processo_seletivo.comunicados.application import publicar as publicacao
from tests.conftest import ator_institucional
from tests.fixtures.publicacao import publish_original
from tests.integration.comunicados.conftest import AUTORIDADE, chave, publicar_comunicado
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

SENTINELA = "frase-sentinela-do-historico-192"


@pytest.fixture
def com_comunicados(api_client, manager_headers, process_payload):
    edital = publish_original(api_client, manager_headers, process_payload)
    ambos = ator_institucional("carla.publicadora", "comunicado:elaborar", "comunicado:publicar")
    publicar_comunicado(ambos, edital, titulo="Manutenção dos sistemas", texto=SENTINELA)
    previa = publicacao.previa_do_sem_efeito(
        actor=ambos,
        edital_id=edital.id,
        numero=1,
        motivo="Os sistemas voltaram ao ar.",
        autoridade_id=AUTORIDADE,
    )
    publicacao.publicar_sem_efeito(
        actor=ambos,
        edital_id=edital.id,
        numero=1,
        motivo="Os sistemas voltaram ao ar.",
        assinatura_da_previa=previa.assinatura,
        declaracao_marcada=True,
        autoridade_id=AUTORIDADE,
        idempotency_key=chave(),
    )
    return edital


def test_o_relatorio_lista_os_comunicados_com_a_situacao(client, seletor_ligado, com_comunicados):
    identificar(client, "carlos", ["gestor"])

    html = client.get(
        reverse("interface:relatorio-do-edital", args=[com_comunicados.id])
    ).content.decode()

    assert "Comunicado nº 1 — Manutenção dos sistemas" in html
    assert "Sem efeito pelo Comunicado nº 2" in html
    assert "Comunicado nº 2 — Fica sem efeito o Comunicado nº 1" in html
    assert "SHA-256" in html


def test_o_pdf_do_relatorio_lista_os_comunicados(client, seletor_ligado, com_comunicados):
    identificar(client, "carlos", ["gestor"])

    resposta = client.post(
        reverse("interface:relatorio-do-edital-pdf", args=[com_comunicados.id])
    )

    assert resposta.status_code == 200
    texto = b""
    for fluxo in re.findall(rb"stream\n(.*?)\nendstream", resposta.content, re.S):
        try:
            texto += zlib.decompress(fluxo)
        except zlib.error:
            texto += fluxo
    assert b"Comunicado n" in texto
    assert b"Sem efeito pelo Comunicado n" in texto


def test_o_historico_mostra_os_atos_com_os_rotulos_e_sem_o_texto(
    client, seletor_ligado, com_comunicados
):
    identificar(client, "auditora", ["auditor"])

    html = client.get(reverse("interface:auditoria", args=[com_comunicados.id])).content.decode()

    assert "Publicação de comunicado" in html
    assert "Rascunho de comunicado criado" in html
    assert "Comunicado do Edital" in html
    assert "Torna sem efeito o Comunicado nº 1" in html
    assert SENTINELA not in html
