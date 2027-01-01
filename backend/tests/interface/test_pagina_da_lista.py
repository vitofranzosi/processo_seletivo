"""A página da lista é a conferência dela (273): o que ela diz quando não dá, e o que não se perde.

Os casos vieram da revisão independente do PR: a página dizia "pronta" do que o comando recusa,
mandava pedir o que ninguém pode fazer e, ao refazer, calava que o ato não se apaga.
"""

import re
import uuid
from types import SimpleNamespace

import pytest
from django.urls import reverse

from processo_seletivo.classificacao.models import AtoDeOrdenacao
from processo_seletivo.publicacoes.models_retificacao import VersaoConsolidada
from processo_seletivo.resultados.models import ResultadoEtapa
from tests.fixtures.corte import MARCO, montar_cenario_do_corte, regra
from tests.fixtures.corte import emitir as definir_quem_avanca
from tests.fixtures.divulgacao import emitir
from tests.fixtures.recursos import deferir_corrigindo
from tests.integration.resultados.test_espera_pela_verificacao import (
    FAVORAVEL,
    PPI,
    _de_decisao,
    _de_nota,
    _verificacao,
    montar,  # noqa: F401 — fixture
)
from tests.integration.resultados.test_espera_pela_verificacao import MARCO as MARCO_DA_ESPERA
from tests.interface.conftest import identificar
from tests.interface.test_o_que_mudou import (  # noqa: F401 — fixtures
    _campos,
    _emitir_url,
    presidencia,
    trio,
)
from tests.interface.test_porque_da_ordem import abrir

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.usefixtures("seletor_ligado")]

NAO_SE_APAGA = "fica registrada em seu nome e não se apaga"


def lido(resposta):
    corpo = resposta.content.decode()
    texto = re.sub(r"<(script|style).*?</\1>", " ", corpo, flags=re.S)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", texto)).replace(" .", ".")


@pytest.mark.parametrize("papel", ["gestor", "auditor"])
def test_com_gente_a_espera_a_pagina_nao_promete_lista_vazia_nem_manda_pedir(client, montar, papel):  # noqa: F811
    certame = montar(
        [_de_nota("P", 1), _de_decisao("X", 2), _de_nota("G", 3)], le="G", alimenta=None
    )
    certame.avaliar("X", dict.fromkeys(certame.ampla, FAVORAVEL))
    certame.avaliar("G", dict.fromkeys(certame.ampla, "90"))
    identificar(client, "maria", [papel])

    texto = lido(abrir(client, certame.edital, MARCO_DA_ESPERA, PPI))

    assert "Esta lista ainda não pode ser classificada." in texto
    assert "será classificada vazia" not in texto
    assert "que a classifique" not in texto, "ninguém pode classificá-la agora"
    assert "Ao classificar" not in texto


def test_o_cotista_a_espera_da_verificacao_impede_antes_do_botao(client, montar):  # noqa: F811
    """A 225 recusa; "Pronta para classificar." seria o convite a uma recusa certa."""
    certame = montar([_de_nota("P", 1), _verificacao(2), _de_nota("X", 3)], le="PX", alimenta=None)
    certame.avaliar("X", dict.fromkeys(certame.ampla, "90"))
    identificar(client, "maria", ["gestor"])

    resposta = abrir(client, certame.edital, MARCO_DA_ESPERA)

    texto = lido(resposta)
    assert "Esta lista ainda não pode ser classificada." in texto
    assert "esperam a verificação" in texto
    assert (
        reverse("interface:emitir-ordenacao", args=[certame.edital.id, MARCO_DA_ESPERA])
        not in resposta.content.decode()
    )


@pytest.mark.parametrize("etapa", ["com", "sem"])
def test_refazer_diz_que_nao_se_apaga_e_o_que_a_definicao_sofre(
    client, gestor, api_client, manager_headers, process_payload, etapa
):
    """FR-17705: o que vale ao classificar vale ao refazer. E sem Etapa, nenhuma é prometida."""
    corte = regra() if etapa == "com" else regra(governedStage="NONE")
    edital, _, inscricoes = montar_cenario_do_corte(
        gestor, api_client, manager_headers, process_payload, cut=corte
    )
    definir_quem_avanca(edital, gestor)
    versao = VersaoConsolidada.objects.filter(edital=edital).latest("materialized_at")
    deferir_corrigindo(
        ResultadoEtapa.vigentes.get(inscricao=inscricoes[2]),
        versao=versao,
        pontuacao="85.0000",
        consequencia="HABILITADA",
    )
    identificar(client, "maria", ["gestor"])

    pagina = abrir(client, edital, MARCO)
    texto = lido(pagina)
    assert "Ao refazer" in texto and NAO_SE_APAGA in texto
    assert "O público só vê o resultado quando ele for publicado." in texto

    client.post(
        reverse("interface:emitir-ordenacao", args=[edital.id, MARCO]),
        {**_campos(pagina.content.decode()), "motivo": "Recurso deferido."},
    )
    texto = lido(abrir(client, edital, MARCO))
    assert AtoDeOrdenacao.objects.count() == 2
    assert "A lista foi classificada de novo." in texto
    assert ("a Etapa seguinte não recebe trabalho novo" in texto) is (etapa == "com")
    for antiga in ("geração", "corte leu", ".;"):
        assert antiga not in texto, antiga


def test_a_recusa_guarda_o_motivo_e_a_decisao_e_nao_dispensa_de_cumpri_la(
    presidencia,  # noqa: F811
    trio,  # noqa: F811
    gestor,
    monkeypatch,
):
    """FR-17702: refazer sem citar deixa a decisão pendente, e a página não diz "nada a fazer"."""
    from processo_seletivo.interface import views

    decisoes = [
        SimpleNamespace(
            id=uuid.uuid4(), recurso=SimpleNamespace(protocolo=f"REC-{n}"), motivacao="Refaça."
        )
        for n in (1, 2)
    ]
    monkeypatch.setattr(views, "_decisoes_a_citar", lambda *a, **k: decisoes)
    emitir(trio, gestor, chave="emitir-273-1")
    pagina = abrir(presidencia, trio["edital"], trio["marco"]).content.decode()
    emitir(trio, gestor, chave="emitir-273-2", motivo="Outra pessoa refez.")

    resposta = presidencia.post(
        _emitir_url(trio),
        {**_campos(pagina), "motivo": "Cumpre o recurso.", "decisao": [str(decisoes[0].id)]},
    )

    assert resposta.status_code == 409 and AtoDeOrdenacao.objects.count() == 2
    corpo, texto = resposta.content.decode(), lido(resposta)
    assert "não precisa fazer nada" not in texto
    assert "ainda há decisão de recurso a cumprir" in texto
    assert ">Cumpre o recurso.</textarea>" in corpo
    assert f'value="{decisoes[0].id}" checked' in corpo
    assert f'value="{decisoes[1].id}" checked' not in corpo
    assert '<details class="sucessao" open>' in corpo


def test_o_caminho_ate_o_limite_chega_a_linha_dele(
    client, gestor, api_client, manager_headers, process_payload, monkeypatch
):
    """FR-17708: o link só existe quando a lista rola, e aponta uma linha que está na tabela."""
    from processo_seletivo.interface import conteudo_da_conferencia

    edital, _, _ = montar_cenario_do_corte(
        gestor, api_client, manager_headers, process_payload, emitir_a_ordem=False
    )
    identificar(client, "maria", ["gestor"])
    assert "Ir até a linha do limite" not in lido(abrir(client, edital, MARCO))

    monkeypatch.setattr(conteudo_da_conferencia, "ROLA", 1)
    corpo = abrir(client, edital, MARCO).content.decode()

    destino = re.search(r'<a href="#([^"]+)">Ir até a linha do limite, no (\d+)º', corpo)
    marca = corpo.index(f'id="{destino.group(1)}"')
    # A marca vem logo depois da última posição que avançaria.
    assert re.findall(r"<td>(\d+)º", corpo[:marca])[-1] == destino.group(2)
