"""Quem lê, quem aplica e o que o curador não pode nos modelos do GPS (201, FR-10434 a 10436).

O mesmo acesso da biblioteca da `188` (FR-10434): `edital:elaborar` ou `modelo:curar`, em qualquer
escopo, para ler; `edital:elaborar` no escopo do destino, e nada mais, para aplicar (FR-10420). O
curador não tem ação nenhuma sobre um modelo do GPS: retirá-lo é entrega de código (FR-10436).
"""

import re

import pytest
from django.urls import reverse

from processo_seletivo.editais.application import modelos_de_referencia as servico
from processo_seletivo.seguranca.acessos import ADMINISTRADOR_INSTITUCIONAL, ESCOPO_INSTITUCIONAL
from processo_seletivo.shared.api.problems import DomainError
from tests import referencia_sintetica as sintetico
from tests.conftest import ator_institucional
from tests.fixtures import provedor_simulado
from tests.fixtures.modelos_de_edital import ELABORADORA, aplicar_referencia
from tests.fixtures.papel_de_producao import como_producao  # noqa: F401
from tests.interface.conftest import identificar
from tests.seguranca.apoio import entrar, pessoa, vincular

pytestmark = [pytest.mark.django_db, pytest.mark.authorization]


@pytest.fixture
def curadoria(client, settings):
    """A Administradora institucional, pela entrada do provedor simulado, como na `188`."""
    provedor_simulado.limpar()
    settings.GESTAO_PROVEDOR_INSTITUCIONAL = provedor_simulado.CAMINHO
    vincular(
        pessoa("ines", nome="Inês Institucional"), ESCOPO_INSTITUCIONAL, ADMINISTRADOR_INSTITUCIONAL
    )
    assert entrar(client, "ines", nome="Inês Institucional").status_code == 302
    yield client
    provedor_simulado.limpar()


def detalhe(chave=sintetico.CHAVE):
    return reverse("interface:modelo-de-referencia", args=[chave])


def aplicar_pela_tela(client, edital, chave=sintetico.CHAVE):
    return client.post(
        reverse("interface:modelo-de-referencia-aplicar", args=[chave]),
        {"edital": edital.id, "ancora": "2027-06-01", "chave_idempotencia": "ui-aut-0001"},
    )


def test_ler_exige_elaborar_ou_curar(catalogo_sintetico):
    with pytest.raises(DomainError) as recusa:
        servico.biblioteca(ator_institucional("auditora", "auditoria:consultar"))
    assert recusa.value.status == 403
    assert len(servico.biblioteca(ator_institucional("e", "edital:elaborar"))) == 1
    curadora = ator_institucional("c", "modelo:curar", escopo="institucional")
    assert len(servico.biblioteca(curadora)) == 1
    assert servico.obter(curadora, sintetico.CHAVE).modelo.chave == sintetico.CHAVE


def test_sem_elaborar_nem_curar_as_telas_recusam(client, seletor_ligado, catalogo_sintetico):
    identificar(client, "auditora", ["auditor"])
    assert client.get(reverse("interface:modelos-de-edital")).status_code == 403
    assert client.get(detalhe()).status_code == 403


def test_chave_inexistente_ou_retirada_e_404_indistinguivel(
    client, seletor_ligado, catalogo_sintetico, monkeypatch
):
    from dataclasses import replace

    from processo_seletivo.editais.referencia import catalogo

    identificar(client, "elaboradora", ["elaborador"])
    inexistente = client.get(detalhe("nao-existe"))
    retirado = sintetico.catalogo_sintetico(replace(sintetico.MODELO, atual=None))
    monkeypatch.setattr(catalogo, "atual", lambda: retirado)
    sem_oferta = client.get(detalhe())

    assert inexistente.status_code == sem_oferta.status_code == 404


def test_destino_de_outra_unidade_e_404_na_tela_e_no_comando(
    client, seletor_ligado, catalogo_sintetico, vazio_sem_publicado
):
    identificar(client, "elaboradora-a", ["elaborador"], escopo="campus-a")
    assert client.get(f"{detalhe()}?edital={vazio_sem_publicado.id}").status_code == 404
    assert aplicar_pela_tela(client, vazio_sem_publicado).status_code == 404
    with pytest.raises(DomainError) as recusa:
        aplicar_referencia(
            vazio_sem_publicado, ator_institucional("de-fora", "edital:elaborar", escopo="campus-a")
        )
    assert recusa.value.status == 404
    assert not vazio_sem_publicado.perfis.exists()


def test_aplicar_sem_destino_e_404(client, seletor_ligado, catalogo_sintetico):
    identificar(client, "elaboradora", ["elaborador"])
    resposta = client.post(
        reverse("interface:modelo-de-referencia-aplicar", args=[sintetico.CHAVE]),
        {"ancora": "2027-06-01"},
    )
    assert resposta.status_code == 404


def test_a_curadora_nao_aplica(catalogo_sintetico, vazio_sem_publicado):
    """FR-10420: curar não dá poder de composição sobre Edital nenhum."""
    curadora = ator_institucional("curadora", "modelo:curar", escopo="institucional")
    with pytest.raises(DomainError) as recusa:
        aplicar_referencia(vazio_sem_publicado, curadora)
    assert recusa.value.status == 403


def test_a_curadora_nao_tem_acao_sobre_o_modelo_do_gps(
    client, seletor_ligado, catalogo_sintetico, curadoria
):
    """FR-10436: nem editar, nem atualizar, nem descontinuar, nem reativar."""
    pagina = curadoria.get(detalhe()).content.decode()
    assert "Modelo do GPS" in pagina
    # Nenhum formulário que grave sobre o modelo: a única ação de escrita da página é a da sessão.
    assert re.findall(r'<form method="post" action="([^"]+)"', pagina) == ["/gestao/sair"]
    for acao in ("Editar", "Atualizar a versão", "Descontinuar", "Reativar", "Curadoria"):
        assert acao not in pagina


def test_aplicar_cabe_nos_privilegios_de_producao(
    catalogo_sintetico,
    vazio_sem_publicado,
    como_producao,  # noqa: F811
):
    with como_producao():
        aplicado = aplicar_referencia(vazio_sem_publicado, ator_institucional(*ELABORADORA))
    assert aplicado.perfis.count() == 2
