"""Cada combinação de permissões vê exatamente as suas ações, na tela e no servidor (192, SC-3210).

Nenhuma, só elaborar, só publicar, as duas, e fora do escopo (FR-9410 a FR-9414, UX-1203); o Gestor,
que conduz o Processo e não publica (FR-9411, D-006); a presidência, pelo vínculo; e a chave
desligada, com que nada aparece e as rotas da gestão respondem como inexistentes (FR-9481).
"""

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.comissoes.models import Funcao, MembroComissao
from processo_seletivo.comunicados.models import Comunicado, RascunhoDeComunicado
from tests.fixtures.autoridades import AUTORIDADE_DA_SUITE
from tests.fixtures.publicacao import publish_original
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

AUTORIDADE = str(AUTORIDADE_DA_SUITE)


@pytest.fixture
def publicado(api_client, manager_headers, process_payload):
    return publish_original(api_client, manager_headers, process_payload)


@pytest.fixture
def rascunho(publicado):
    agora = timezone.now()
    return RascunhoDeComunicado.objects.create(
        edital=publicado,
        titulo="Aula inaugural",
        texto="Será no dia 03/09/2026.",
        autoridade_id=AUTORIDADE,
        criado_por="ana.elaboradora",
        criado_em=agora,
        alterado_por="ana.elaboradora",
        alterado_em=agora,
    )


def _centro(client, edital):
    return client.get(reverse("interface:detalhe", args=[edital.id])).content.decode()


def _rascunho(client, edital, rascunho):
    return client.get(reverse("interface:comunicado-rascunho", args=[edital.id, rascunho.pk]))


def test_so_elabora(client, seletor_ligado, publicado, rascunho):
    identificar(client, "ana.elaboradora", ["elaborador"])

    assert "Novo comunicado" in _centro(client, publicado)
    html = _rascunho(client, publicado, rascunho).content.decode()
    assert "Guardar e ver a prévia" in html
    assert "Publicar o comunicado" not in html
    assert "A publicação é feita por quem tem a permissão de publicar" in html
    resposta = client.post(
        reverse("interface:comunicado-rascunho", args=[publicado.id, rascunho.pk]),
        {"acao": "publicar", "assinatura": "x", "declaracao": "1", "chave": "k"},
    )
    assert resposta.status_code == 403
    assert not Comunicado.objects.exists()


def test_so_publica(client, seletor_ligado, publicado, rascunho):
    identificar(client, "paulo.publicador", ["publicador"])

    assert "Novo comunicado" not in _centro(client, publicado)
    html = _rascunho(client, publicado, rascunho).content.decode()
    assert 'name="titulo"' not in html
    assert "Só quem elabora comunicados altera o texto." in html
    # A prévia vem já montada ao abrir, e o bloco de publicar também (UX-1203).
    assert "Comunicado nº 1 — Edital" in html
    assert "Publicar o comunicado" in html
    resposta = client.post(
        reverse("interface:comunicado-novo", args=[publicado.id]), {"chave": "k"}
    )
    assert resposta.status_code == 403
    assert RascunhoDeComunicado.objects.count() == 1


def test_as_duas(client, seletor_ligado, publicado, rascunho):
    identificar(client, "carla.publicadora", ["elaborador", "publicador"])

    assert "Novo comunicado" in _centro(client, publicado)
    html = (
        _rascunho(client, publicado, rascunho).content.decode()
        + _rascunho(client, publicado, rascunho).content.decode()
    )
    assert "Guardar e ver a prévia" in html


def test_nenhuma_das_duas(client, seletor_ligado, publicado, rascunho):
    identificar(client, "joana.homologadora", ["homologador"])

    centro = _centro(client, publicado)
    assert "Novo comunicado" not in centro
    assert "rascunho de comunicado" not in centro
    assert _rascunho(client, publicado, rascunho).status_code == 403
    assert client.get(reverse("interface:comunicados", args=[publicado.id])).status_code == 403


def test_o_gestor_nao_elabora_nem_publica(client, seletor_ligado, publicado, rascunho):
    """`comissao:gerir` não concede comunicado (FR-9411): a recusa explicada, e nada gravado."""
    identificar(client, "carlos", ["gestor"])

    centro = _centro(client, publicado)
    assert "Novo comunicado" not in centro
    assert "Comunicados do Edital</a> <span" not in centro
    assert _rascunho(client, publicado, rascunho).status_code == 403
    resposta = client.post(
        reverse("interface:comunicado-novo", args=[publicado.id]), {"chave": "k"}
    )
    assert resposta.status_code == 403
    assert RascunhoDeComunicado.objects.count() == 1


def test_a_presidencia_tem_as_duas_pelo_vinculo(client, seletor_ligado, publicado, rascunho):
    MembroComissao.objects.create(
        processo_id=publicado.processo_id,
        identity_subject="bruno.presidente",
        funcao=Funcao.PRESIDENTE,
        criado_em=timezone.now(),
        criado_por="carlos",
    )
    identificar(client, "bruno.presidente", ["homologador"])

    assert "Novo comunicado" in _centro(client, publicado)
    html = _rascunho(client, publicado, rascunho).content.decode()
    assert "Guardar e ver a prévia" in html


def test_fora_do_escopo_tudo_e_404(client, seletor_ligado, publicado, rascunho):
    identificar(client, "outra.unidade", ["elaborador", "publicador"], escopo="serra")

    for rota, argumentos in (
        ("interface:comunicados", [publicado.id]),
        ("interface:comunicado-rascunho", [publicado.id, rascunho.pk]),
        ("interface:comunicado-previa-pdf", [publicado.id, rascunho.pk]),
        ("interface:comunicado", [publicado.id, 1]),
    ):
        assert client.get(reverse(rota, args=argumentos)).status_code == 404, rota
    resposta = client.post(
        reverse("interface:comunicado-novo", args=[publicado.id]), {"chave": "k"}
    )
    assert resposta.status_code == 404


def test_com_a_chave_desligada_nada_aparece_e_as_rotas_recusam(
    client, seletor_ligado, settings, publicado, rascunho
):
    """FR-9481: a gestão não oferece nada, e as rotas respondem como inexistentes."""
    settings.COMUNICADOS_DO_EDITAL = False
    identificar(client, "carla.publicadora", ["elaborador", "publicador"])

    centro = _centro(client, publicado)
    assert "Novo comunicado" not in centro
    assert "Comunicados do Edital" not in centro
    assert client.get(reverse("interface:comunicados", args=[publicado.id])).status_code == 404
    assert _rascunho(client, publicado, rascunho).status_code == 404
    resposta = client.post(
        reverse("interface:comunicado-novo", args=[publicado.id]), {"chave": "k"}
    )
    assert resposta.status_code == 404
