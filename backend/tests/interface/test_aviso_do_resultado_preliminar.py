"""O aviso do resultado preliminar nas telas em que se decide (291)."""

import re

import pytest
from django.urls import reverse

from processo_seletivo.convocacao.models import Convocacao
from processo_seletivo.interface import resultado_preliminar as rp
from processo_seletivo.ocupacao.models import ApuracaoDeOcupacao
from tests.fixtures.convocacao import (
    habilitar_na_etapa_governada,
    montar_cenario_da_convocacao,
)
from tests.fixtures.corte import MARCO
from tests.fixtures.ocupacao import montar_cenario_da_ocupacao
from tests.fixtures.ocupacao_da_tela import campos_da_conferencia
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

ABERTO = rp.Aviso(rp.TITULO, "O prazo para recursos termina em 06/01/2027, às 23h59.", True)
ENCERRADO = rp.Aviso(rp.TITULO, "O prazo para recursos terminou.", False)


@pytest.fixture
def com_aviso(monkeypatch):
    return lambda aviso: monkeypatch.setattr(rp, "da_lista", lambda *_, **__: aviso)


@pytest.fixture
def a_convocar(gestor, api_client, manager_headers, process_payload, seletor_ligado):
    return montar_cenario_da_convocacao(
        gestor, api_client, manager_headers, process_payload, prefixo="291-convocar"
    )[0]


def conferencia(client, edital, **extra):
    tela = client.get(reverse("interface:convocacao", args=[edital.id, MARCO])).content.decode()
    alcance = re.search(r'name="alcance" value="([^"]+)"', tela).group(1)
    dados = {"lista": "", "chave": "291-convocar-titulares", "alcance": alcance, **extra}
    resposta = client.post(reverse("interface:convocar-titulares", args=[edital.id, MARCO]), dados)
    return tela, resposta


def test_com_o_prazo_aberto_o_principal_e_voltar_e_convocar_continua(client, a_convocar, com_aviso):
    """FR-19700, FR-19702, FR-19703."""
    com_aviso(ABERTO)
    identificar(client, "maria", [])
    tela, resposta = conferencia(client, a_convocar)
    conferir = resposta.content.decode()
    for corpo in (tela, conferir):
        assert corpo.count("<strong>Resultado preliminar</strong>") == 1
        assert ABERTO.frase in corpo
    assert 'class="botao">Voltar sem convocar</a>' in conferir
    botao = r'<button type="submit" name="etapa" value="confirmar".*?</button>'
    confirmar = re.search(botao, conferir)
    assert 'class="acao"' in confirmar.group(0) and "mesmo assim" in confirmar.group(0)


def test_com_o_prazo_encerrado_avisa_e_o_botao_e_o_de_sempre(client, a_convocar, com_aviso):
    com_aviso(ENCERRADO)
    identificar(client, "maria", [])
    conferir = conferencia(client, a_convocar)[1].content.decode()
    assert ENCERRADO.frase in conferir and "mesmo assim" not in conferir
    assert 'name="etapa" value="confirmar" class="botao"' in conferir


def test_o_comando_aceita_com_o_prazo_aberto(client, a_convocar, com_aviso):
    """FR-19705: a recomendação não vira impedimento."""
    com_aviso(ABERTO)
    identificar(client, "maria", [])
    conferir = conferencia(client, a_convocar)[1].content.decode()
    escondidos = dict(re.findall(r'<input type="hidden" name="(\w+)" value="([^"]*)"', conferir))
    escondidos.pop("csrfmiddlewaretoken", None)
    autoridade = re.search(r'name="autoridade"[^>]*value="([^"]+)"', conferir)
    if autoridade:
        escondidos["autoridade"] = autoridade.group(1)
    client.post(
        reverse("interface:convocar-titulares", args=[a_convocar.id, MARCO]),
        {**escondidos, "etapa": "confirmar"},
    )
    assert Convocacao.objects.filter(edital=a_convocar).exists()


def test_sem_aviso_nada_muda(client, a_convocar, com_aviso):
    com_aviso(None)
    identificar(client, "maria", [])
    tela, resposta = conferencia(client, a_convocar)
    assert "Resultado preliminar" not in tela + resposta.content.decode()


def test_quem_so_consulta_nao_le_o_aviso_da_decisao(client, a_convocar, com_aviso):
    com_aviso(ABERTO)
    identificar(client, "ana", ["auditor"])
    tela = client.get(reverse("interface:convocacao", args=[a_convocar.id, MARCO]))
    assert tela.status_code == 200 and ABERTO.frase not in tela.content.decode()


def test_nas_vagas_avisa_antes_e_definir_continua_possivel(
    client, gestor, api_client, manager_headers, process_payload, seletor_ligado, com_aviso
):
    """FR-19700, FR-19702, FR-19703 e FR-19705, na conferência de uma lista e na de todas."""
    edital, _, inscricoes = montar_cenario_da_ocupacao(
        gestor, api_client, manager_headers, process_payload, prefixo="291-vagas"
    )
    com_aviso(ABERTO)
    identificar(client, "maria", [])
    tela = reverse("interface:ocupacao", args=[edital.id, MARCO])
    # Com a Etapa de quem avançou por fazer não há vaga a definir agora: nada a avisar.
    assert ABERTO.frase not in client.get(tela).content.decode()
    habilitar_na_etapa_governada(edital, inscricoes[:3])
    assert ABERTO.frase in client.get(tela).content.decode()
    de_todas = client.post(
        reverse("interface:gesto-do-marco", args=[edital.id, MARCO, "apurar"])
    ).content.decode()
    url = reverse("interface:emitir-apuracao", args=[edital.id, MARCO])
    de_uma = client.get(url).content.decode()
    for corpo in (de_todas, de_uma):
        assert ABERTO.frase in corpo and 'class="botao">Voltar sem definir</a>' in corpo
        assert re.search(r'<button type="submit" class="acao">Definir mesmo assim', corpo)
    client.post(url, campos_da_conferencia(de_uma))
    assert ApuracaoDeOcupacao.objects.filter(edital=edital).count() == 1
