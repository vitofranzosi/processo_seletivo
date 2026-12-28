"""Quem vê a central de captação: a pessoa pela permissão, a televisão pela chave (232, D-004)."""

import logging

import pytest
from django.urls import reverse

from processo_seletivo.captacao import acesso
from processo_seletivo.interface.identidade import DESCRICOES, PAPEIS, permissoes_de
from tests.fixtures.captacao import CHAVE, entrar_como_televisao, gravar_a_chave, oferta, publicar
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

CENTRAL = reverse("interface:central-de-captacao")
DADOS = reverse("interface:central-de-captacao-dados")


@pytest.fixture(autouse=True)
def _seletor(seletor_ligado):
    """Sem o seletor de identidade, a gestão devolve 503 antes de qualquer autorização."""


# --- A permissão ----------------------------------------------------------------------------------


def test_so_o_gestor_e_o_papel_captacao_tem_a_permissao():
    """FR-13441. A grafia é escrita nos dois lados, e nada no código os liga."""
    com_ela = {papel for papel, (_, lista) in PAPEIS.items() if acesso.PERMISSAO in lista}
    assert com_ela == {"gestor", "captacao"}
    assert permissoes_de(["captacao"]) == {acesso.PERMISSAO}
    assert DESCRICOES["captacao"]


@pytest.mark.parametrize("papel", ["captacao", "gestor"])
def test_quem_tem_a_permissao_entra_e_tem_o_caminho_de_volta(client, papel):
    identificar(client, "diretora", [papel])

    pagina = client.get(CENTRAL)

    assert pagina.status_code == 200
    assert f'<a href="{reverse("interface:lista")}">Voltar à gestão</a>' in pagina.content.decode()
    assert pagina["Cache-Control"] == "no-store"
    assert client.get(DADOS).status_code == 200


def test_sem_a_permissao_a_recusa_diz_o_que_falta_e_o_menu_nao_oferece(client):
    identificar(client, "elias", ["elaborador"])

    pagina = client.get(CENTRAL)

    assert pagina.status_code == 403
    assert "acompanhar a central de captação" in pagina.content.decode()
    assert client.get(DADOS).status_code == 403
    assert CENTRAL not in client.get(reverse("interface:lista")).content.decode()


def test_sem_login_a_pagina_leva_a_entrada_e_volta(client):
    """FR-13440: qualquer que seja o proxy, ninguém sem permissão nem chave passa."""
    resposta = client.get(CENTRAL + "?rodizio")

    assert resposta.status_code == 302
    assert resposta["Location"].startswith(reverse("interface:identificar"))
    assert "central-de-captacao" in resposta["Location"]
    dados = client.get(DADOS)
    assert (dados.status_code, dados.json()) == (403, {"erro": "sem_acesso"})


def test_a_pessoa_so_ve_a_unidade_dela(client, api_client, manager_headers):
    """FR-13442: nem pedindo outra no endereço."""
    edital = publicar(api_client, manager_headers, "28", [oferta("A")])
    identificar(client, "diretora", ["captacao"])
    assert [s["id"] for s in client.get(DADOS).json()["selecoes"]] == [str(edital.pk)]

    identificar(client, "de-fora", ["captacao"], escopo="outra-unidade")
    assert client.get(DADOS).json()["selecoes"] == []
    assert client.get(DADOS, {"unidade": "cefor"}).json()["selecoes"] == []


def test_o_menu_oferece_a_central_so_com_ela_ligada(client, settings):
    """FR-13443."""
    identificar(client, "diretora", ["captacao"])
    lista = reverse("interface:lista")
    assert f'<a href="{CENTRAL}"' in client.get(lista).content.decode()

    settings.CENTRAL_DE_CAPTACAO = False
    assert CENTRAL not in client.get(lista).content.decode()


# --- A televisão ----------------------------------------------------------------------------------


def test_a_chave_abre_a_central_e_some_do_endereco(client, settings, tmp_path):
    """FR-13445."""
    gravar_a_chave(settings, tmp_path)

    entrada = client.get(CENTRAL, {"chave": CHAVE, "rodizio": "", "editais": "28/2026"})

    assert entrada.status_code == 302
    assert entrada["Location"] == f"{CENTRAL}?rodizio=&editais=28%2F2026"
    cookie = entrada.cookies[acesso.COOKIE]
    assert CHAVE not in cookie.value
    assert (cookie["path"], cookie["httponly"], cookie["samesite"]) == (CENTRAL, True, "Lax")
    pagina = client.get(entrada["Location"])
    assert pagina.status_code == 200
    assert "Voltar à gestão" not in pagina.content.decode()
    assert client.get(DADOS).status_code == 200


def test_a_televisao_nao_entra_na_gestao(client, settings, tmp_path):
    """FR-13445: a chave abre só a central."""
    entrar_como_televisao(client, settings, tmp_path)

    assert client.get(reverse("interface:visao-geral")).status_code == 302
    assert client.get(reverse("interface:lista")).status_code == 302


def test_trocar_a_chave_tira_a_televisao(client, settings, tmp_path):
    """FR-13444, sem reinício."""
    entrar_como_televisao(client, settings, tmp_path)
    assert client.get(DADOS).status_code == 200

    gravar_a_chave(settings, tmp_path, "outra-chave-da-televisao-0123456789abc")

    assert client.get(DADOS).status_code == 403


@pytest.mark.parametrize("informada", ["", "errada", CHAVE[:-1], "ã" * 40])
def test_a_chave_errada_e_recusada(client, settings, tmp_path, informada):
    gravar_a_chave(settings, tmp_path)

    resposta = client.get(CENTRAL, {"chave": informada})

    assert resposta.status_code == 403
    assert "não vale" in resposta.content.decode()
    assert acesso.COOKIE not in resposta.cookies


@pytest.mark.parametrize("situacao", ["sem-arquivo", "ausente", "curta", "vazia"])
def test_sem_chave_que_valha_nenhuma_televisao_entra(client, settings, tmp_path, caplog, situacao):
    """FR-13444: negar por padrão, inclusive a quem manda a chave vazia ou curta."""
    chave = {"curta": "curta", "vazia": ""}.get(situacao, CHAVE)
    if situacao == "sem-arquivo":
        settings.CENTRAL_DE_CAPTACAO_CHAVE_ARQUIVO = ""
    elif situacao == "ausente":
        settings.CENTRAL_DE_CAPTACAO_CHAVE_ARQUIVO = str(tmp_path / "nao-existe")
    else:
        gravar_a_chave(settings, tmp_path, chave)

    with caplog.at_level(logging.DEBUG):
        assert client.get(CENTRAL, {"chave": chave}).status_code == 403
    if chave:
        assert chave not in caplog.text.replace("central_de_captacao_chave_curta", "")


def test_o_cookie_forjado_nao_vale(client, settings, tmp_path):
    gravar_a_chave(settings, tmp_path)
    client.cookies[acesso.COOKIE] = acesso._resumo(CHAVE)

    assert client.get(DADOS).status_code == 403
