"""A página Guia do GPS e a entrada na barra (203, FR-10720 a FR-10726, UX-2400 a UX-2402)."""

import dataclasses

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from processo_seletivo.guia import catalogo
from processo_seletivo.interface import guia_do_gps
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.integration, pytest.mark.django_db]

GUIA = reverse("interface:guia")
ID = "decidir-recurso-demonstrativo"


@pytest.fixture
def presidencia(client, settings):
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    identificar(client, "treino.presidencia", [])
    return client


def _rotulos_da_barra(corpo):
    return [trecho.split("<", 1)[0] for trecho in corpo.split('class="rotulo-da-secao">')[1:]]


def test_sem_tutorial_a_barra_nao_tem_a_entrada_e_a_pagina_diz_por_que(presidencia):
    """FR-10720, SC-4502, `D-005`: entrada para página vazia seria oferecer o que não existe."""
    corpo = presidencia.get(reverse("interface:lista")).content.decode()
    assert "Guia do GPS" not in _rotulos_da_barra(corpo)
    resposta = presidencia.get(GUIA)
    assert resposta.status_code == 200
    assert "O Guia ainda não tem tutoriais neste ambiente." in resposta.content.decode()


def test_com_tutorial_a_entrada_fica_antes_das_novidades(presidencia, catalogo_de_teste):
    rotulos = _rotulos_da_barra(presidencia.get(reverse("interface:lista")).content.decode())
    assert rotulos.index("Guia do GPS") + 1 == rotulos.index("Novidades")
    assert rotulos.index("Arquivo de configuração") + 1 == rotulos.index("Guia do GPS")


def test_o_tutorial_mostra_as_partes_na_ordem(presidencia, catalogo_de_teste):
    """FR-10723, UX-2402: as « » como estão no texto."""
    corpo = presidencia.get(GUIA).content.decode()
    partes = [
        "Decidir um recurso e acompanhar a decisão",
        "Quem faz:</strong> Julgador de recursos, Presidência",
        "Antes de começar:",
        "Em «Minhas atividades», no grupo «Requerem sua ação»",
        "Depois:",
        "Pratique no cenário</strong> C08 — Resultado preliminar e recursos",
        "Para entender:",
    ]
    posicoes = [corpo.index(parte) for parte in partes]
    assert posicoes == sorted(posicoes)
    assert f'id="tutorial-{ID}"' in corpo
    assert "1 tutorial<" in corpo


def test_abrir_a_tela_so_para_secao_da_barra_que_a_pessoa_alcanca(presidencia, catalogo_de_teste):
    """FR-10724: Minhas atividades é seção da barra; o Centro e os recursos são de um Edital."""
    corpo = presidencia.get(GUIA).content.decode()
    assert corpo.count("Abrir a tela") == 1
    assert f'href="{reverse("interface:minhas-etapas")}">Abrir a tela' in corpo
    assert corpo.count("Tela: ") == 1


@pytest.mark.parametrize("busca", ["recurso", "RECURSO", "contestacao", "julgar   recurso"])
def test_a_busca_ignora_acento_e_maiuscula_e_le_as_palavras_de_busca(
    presidencia, catalogo_de_teste, busca
):
    """FR-10721: "contestacao" acha "contestação", que só está nas palavras de busca."""
    assert f'id="tutorial-{ID}"' in presidencia.get(GUIA, {"q": busca}).content.decode()


def test_todas_as_palavras_precisam_estar(presidencia, catalogo_de_teste):
    corpo = presidencia.get(GUIA, {"q": "recurso agenda"}).content.decode()
    assert f'id="tutorial-{ID}"' not in corpo
    assert "Nenhum tutorial encontrado para “recurso agenda”" in corpo
    assert "Limpar a busca e o filtro" in corpo


def test_o_filtro_oferece_os_papeis_declarados_com_a_contagem(presidencia, catalogo_de_teste):
    corpo = presidencia.get(GUIA).content.decode()
    assert '<option value="julgador">Julgador de recursos (1)</option>' in corpo
    assert '<option value="presidencia">Presidência (1)</option>' in corpo
    assert (
        presidencia.get(GUIA, {"papel": "julgador"}).content.decode().count('class="tutorial"') == 1
    )
    # Papel que nenhum tutorial declara: sem filtro, e sem 404.
    resposta = presidencia.get(GUIA, {"papel": "elaborador"})
    assert resposta.status_code == 200
    assert 'class="tutorial"' in resposta.content.decode()


def test_quem_nao_pratica_ve_o_mesmo_guia(client, settings, catalogo_de_teste):
    """FR-10722, `Q-GUIA-2`: a página não lê os papéis da pessoa para escolher o que mostrar."""
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    identificar(client, "pessoa.elaboradora", ["elaborador"])
    corpo = client.get(GUIA).content.decode()
    assert f'id="tutorial-{ID}"' in corpo
    # O link segue a barra: Minhas atividades é de toda identidade.
    assert "Abrir a tela" in corpo


def test_o_endereco_do_tutorial_o_abre(presidencia, catalogo_de_teste):
    """FR-10725: `?abrir=` põe `open`; id desconhecido abre a página no topo, sem erro."""
    corpo = presidencia.get(GUIA, {"abrir": ID}).content.decode()
    assert f'id="tutorial-{ID}" open' in corpo
    resposta = presidencia.get(GUIA, {"abrir": "tutorial-que-saiu"})
    assert resposta.status_code == 200
    assert " open>" not in resposta.content.decode()
    assert guia_do_gps.endereco(ID) == f"{GUIA}?abrir={ID}#tutorial-{ID}"


def test_a_configuracao_desligada_tira_o_tutorial_de_tudo(
    presidencia, catalogo_de_teste, monkeypatch
):
    """FR-10714: some da lista, da busca, do filtro e da barra."""
    (tutorial,) = catalogo_de_teste
    preso = dataclasses.replace(tutorial, requer_configuracao=("CONFIGURACAO_QUE_NAO_EXISTE",))
    monkeypatch.setattr(catalogo, "tutoriais", lambda: (preso,))
    corpo = presidencia.get(GUIA, {"q": "recurso"}).content.decode()
    assert "O Guia ainda não tem tutoriais neste ambiente." in corpo
    assert "Guia do GPS" not in _rotulos_da_barra(corpo)


def test_o_guia_nao_consulta_alem_da_moldura_nem_grava(presidencia, catalogo_de_teste):
    """SC-4503, FR-10726: as consultas são as de uma página da ajuda sem dado, e nenhuma escreve."""
    presidencia.get(GUIA)
    with CaptureQueriesContext(connection) as moldura:
        presidencia.get(reverse("interface:arquivo-de-configuracao"))
    with CaptureQueriesContext(connection) as guia:
        presidencia.get(GUIA, {"q": "recurso", "papel": "julgador"})
    assert len(guia) <= len(moldura)
    escritas = [
        q["sql"]
        for q in guia.captured_queries
        if q["sql"].lstrip().upper().startswith(("INSERT", "UPDATE", "DELETE"))
        and "django_session" not in q["sql"]
    ]
    assert escritas == []
