"""As passagens entre as telas da gestão, desenhadas (290)."""

import re

import pytest
from django.urls import reverse

from tests.fixtures.convocacao import montar_cenario_da_convocacao
from tests.fixtures.corte import MARCO, emitir, montar_cenario_do_corte
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

PROXIMO = '<p class="proximo-nesta-lista">'


@pytest.fixture
def com_quem_avanca(gestor, api_client, manager_headers, process_payload, seletor_ligado):
    """Quem avança definido, e ninguém acabou de praticar nada: é quem volta na segunda-feira."""
    edital, _, _ = montar_cenario_do_corte(
        gestor, api_client, manager_headers, process_payload, prefixo="290-avanca"
    )
    emitir(edital, gestor, chave="290-avanca")
    return edital


def pagina(client, nome, edital, **consulta):
    resposta = client.get(reverse(f"interface:{nome}", args=[edital.id, MARCO]), consulta)
    assert resposta.status_code == 200
    return resposta.content.decode()


def test_quem_volta_a_pagina_de_quem_avanca_le_o_proximo_passo(client, com_quem_avanca):
    """FR-19607: sem ato recém-praticado, o passo seguinte continua lá."""
    identificar(client, "maria", [])
    corpo = pagina(client, "corte", com_quem_avanca)
    proximo = corpo.split(PROXIMO, 1)[1].split("</p>", 1)[0]
    assert "Designar avaliadores" in proximo and "/equipe" in proximo


def test_quem_volta_a_lista_classificada_le_o_proximo_passo_sem_publicar_dali(
    client, com_quem_avanca
):
    """FR-19607 e a `017`, SC-002: a página tem estado, e publicar é do registro do ato."""
    identificar(client, "paula", ["gestor", "publicador"])
    corpo = pagina(client, "ordenacao", com_quem_avanca)
    assert PROXIMO in corpo and "/publicar" not in corpo


def test_a_classificacao_leva_a_avaliacao_de_quem_avancou(client, com_quem_avanca):
    """FR-19604: a tela dizia o que faltava, e não levava até lá."""
    identificar(client, "maria", [])
    corpo = pagina(client, "marco", com_quem_avanca)
    assert re.search(
        r'<strong>Próximo:</strong> <a href="[^"]*/equipe[^"]*">Designar avaliadores</a>, em ',
        corpo,
    )


def test_com_quem_esta_a_publicacao_diz_o_vinculo_que_falta(client, com_quem_avanca):
    """FR-19606: na demonstração ninguém tem vínculo, e a tela diz isso a quem vê os nomes."""
    identificar(client, "maria", [])
    corpo = pagina(client, "marco", com_quem_avanca)
    assert "Publicar o resultado: nenhum vínculo de Publicador registrado na unidade." in corpo
    assert "está com quem publica" not in corpo


def test_convocar_sem_data_avisa_e_nao_impede(
    client, gestor, api_client, manager_headers, process_payload, seletor_ligado
):
    """FR-19610: a conferência diz o que o GPS deixa de fazer, e o botão continua."""
    edital, _, _ = montar_cenario_da_convocacao(
        gestor, api_client, manager_headers, process_payload, prefixo="290-sem-data"
    )
    identificar(client, "maria", [])
    tela = pagina(client, "convocacao", edital)
    campos = dict(re.findall(r'<input type="hidden" name="(\w+)" value="([^"]*)"', tela))
    conferir = client.post(
        reverse("interface:convocar-titulares", args=[edital.id, MARCO]),
        {"lista": "", "chave": "290-sem-data-titulares", "alcance": campos["alcance"]},
    ).content.decode()
    assert "<strong>Sem data de vencimento.</strong>" in conferir
    assert 'name="etapa" value="confirmar"' in conferir


def test_com_o_processo_encerrado_quem_volta_nao_le_um_ato_que_seria_recusado(
    client, com_quem_avanca
):
    """FR-19607: o bloco permanente só fala enquanto a comissão pode agir."""
    from processo_seletivo.processos.models import ProcessoSeletivo

    ProcessoSeletivo.objects.filter(pk=com_quem_avanca.processo_id).update(status="ENCERRADO")
    identificar(client, "maria", ["gestor"])
    assert PROXIMO not in pagina(client, "corte", com_quem_avanca)


def test_um_erro_ao_ler_o_proximo_nao_derruba_a_pagina(client, com_quem_avanca, monkeypatch):
    from processo_seletivo.interface import views

    def falha(*_, **__):
        raise RuntimeError("leitura")

    monkeypatch.setattr(views, "_o_proximo", falha)
    identificar(client, "maria", [])
    assert PROXIMO not in pagina(client, "corte", com_quem_avanca)
