"""O painel "Da importação" na composição (183; FR-8547, FR-8550, FR-8551; UX-1056)."""

import pytest
from django.urls import reverse

from processo_seletivo.processos.models import Edital
from tests.conftest import ator_institucional
from tests.importacao.conftest import conteudo, importar, novo_edital
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("seletor_ligado")]


@pytest.fixture
def importado():
    criador = ator_institucional("ana.gestora", "processo:criar", "edital:criar")
    elaborador = ator_institucional("bruno", "edital:elaborar", "edital:submeter")
    edital, _ = importar(novo_edital(criador), elaborador, conteudo("e77"), nome="e77.json")
    return edital


def composicao(edital, etapa):
    return reverse("interface:compor-etapa", args=[edital.id, etapa])


@pytest.mark.parametrize("etapa", ["identificacao", "perfis", "cronograma", "revisao"])
def test_o_painel_esta_em_todas_as_etapas_recolhido(client, importado, etapa):
    identificar(client, "bruno", ["elaborador"])
    corpo = client.get(composicao(importado, etapa)).content.decode()
    assert 'id="da-importacao"' in corpo and 'id="da-importacao" open' not in corpo
    assert "e77.json" in corpo and "itens a conferir" in corpo
    assert "Marcar como conferido" in corpo


def test_quem_so_le_ve_o_painel_sem_marcar(client, importado):
    identificar(client, "hugo", ["homologador"])
    corpo = client.get(composicao(importado, "perfis")).content.decode()
    assert 'id="da-importacao"' in corpo and "Marcar como conferido" not in corpo


def test_edital_publicado_nao_tem_painel(client, importado):
    Edital.objects.filter(pk=importado.pk).update(status=Edital.Status.PUBLICADO)
    identificar(client, "bruno", ["elaborador"])
    corpo = client.get(composicao(importado, "perfis")).content.decode()
    assert 'id="da-importacao"' not in corpo


def test_edital_nao_importado_nao_tem_painel(client):
    criador = ator_institucional("ana.gestora", "processo:criar", "edital:criar")
    edital = novo_edital(criador)
    identificar(client, "bruno", ["elaborador"])
    assert 'id="da-importacao"' not in client.get(composicao(edital, "perfis")).content.decode()


def test_marcar_volta_a_etapa_com_o_grupo_aberto(client, importado):
    identificar(client, "bruno", ["elaborador"])
    resposta = client.post(
        reverse("interface:importacao-conferir-item", args=[importado.id]),
        {"item": "pendencia:0", "volta": "cronograma"},
    )
    assert resposta.status_code == 302
    assert resposta["Location"].startswith(composicao(importado, "cronograma"))
    corpo = client.get(resposta["Location"]).content.decode()
    assert 'id="da-importacao" open' in corpo
    assert 'class="grupo-da-importacao" open' in corpo
    assert "conferido por" in corpo


def test_outra_pessoa_ve_a_marca_e_registra_a_propria(client, importado):
    """FR-8550: o item conferido por uma pessoa continua oferecendo a conferência às outras."""
    marcar = reverse("interface:importacao-conferir-item", args=[importado.id])
    identificar(client, "bruno", ["elaborador"])
    client.post(marcar, {"item": "pendencia:0", "volta": "perfis"})

    identificar(client, "carla", ["elaborador"])
    corpo = client.get(composicao(importado, "perfis")).content.decode()
    assert corpo.count("✓ conferido por") == 1
    assert "Marcar que também conferi" in corpo

    client.post(marcar, {"item": "pendencia:0", "volta": "perfis"})
    corpo = client.get(composicao(importado, "perfis")).content.decode()
    assert corpo.count("✓ conferido por") == 2
    assert "Marcar que também conferi" not in corpo


def test_marcar_sem_permissao_404(client, importado):
    identificar(client, "hugo", ["homologador"])
    resposta = client.post(
        reverse("interface:importacao-conferir-item", args=[importado.id]),
        {"item": "pendencia:0", "volta": "perfis"},
    )
    assert resposta.status_code == 404
