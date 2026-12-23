"""As publicações divididas por grupo de prioridade (204, T031; FR-10821 a FR-10823, UX-2502)."""

import json

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.divulgacao.application.inscricoes import aferir
from processo_seletivo.divulgacao.domain.conteudo import compor, partes_por_grupo
from processo_seletivo.divulgacao.domain.inscricoes import grupos_publicados
from processo_seletivo.divulgacao.models import PublicacaoResultado
from tests.fixtures.grupos import (
    GRUPO_1,
    GRUPO_2,
    GRUPO_3,
    GRUPOS,
    MODALIDADE_PPI,
    montar,
    ordenar,
)
from tests.fixtures.inscricoes_publicadas import publicar
from tests.fixtures.marco_intermediario import MARCO_1, _publicar
from tests.fixtures.marco_intermediario import montar as montar_sem_grupos
from tests.unit.publicacoes.test_pdf import texto_de

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

NOMES = [grupo["name"] for grupo in GRUPOS]


@pytest.fixture
def cenario(gestor, api_client, manager_headers, process_payload):
    """A maior nota é do Grupo 3; o Grupo 1 tem duas pessoas, uma delas PPI; o 2, uma, PPI."""
    return montar(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        pontuacoes=["95.0000", "60.0000", "70.0000", "80.0000"],
        grupos={0: GRUPO_3, 1: GRUPO_1, 2: GRUPO_1, 3: GRUPO_2, 4: GRUPO_3},
        modalidades={1: MODALIDADE_PPI, 3: MODALIDADE_PPI},
    )


def _protocolos(cenario, *indices):
    return [cenario["inscricoes"][indice].protocolo for indice in indices]


def test_a_relacao_de_inscritos_sai_por_lista_e_por_grupo(cenario):
    projecao = aferir(
        edital=cenario["edital"], natureza="RECEBIDAS", etapa_id=None, at=timezone.now()
    ).projecao
    (perfil,) = grupos_publicados({"perfis": projecao.perfis})
    ampla, ppi = perfil["listas"]

    assert [parte["grupo"] for parte in ampla["partes"]] == NOMES
    assert [len(parte["constam"]) for parte in ampla["partes"]] == [2, 1, 2]
    assert [[linha["protocolo"] for linha in parte["constam"]] for parte in ppi["partes"]] == [
        _protocolos(cenario, 1),
        _protocolos(cenario, 3),
        [],
    ], "a lista antes do grupo"
    # O total é de inscrições, e o grupo não as multiplica.
    assert projecao.total == 5
    assert len(ampla["constam"]) == 5


def test_a_pagina_e_o_documento_da_relacao_dizem_os_grupos(cenario, client):
    ato = publicar(cenario, "RECEBIDAS", chave="204-recebidas")
    corpo = client.get(reverse("portal:publicacao-das-inscricoes", args=[ato.id])).content.decode()
    documento = texto_de(bytes(ato.documento))

    for texto in (corpo, documento):
        lugares = [texto.index(f"{nome} (") for nome in NOMES]
        assert lugares == sorted(lugares)
    assert "Nenhuma inscrição deste grupo está nesta lista." in corpo


def test_o_resultado_sai_por_grupo_com_a_posicao_do_ato(cenario):
    composicao = compor(ordenar(cenario))
    partes = partes_por_grupo(composicao["posicoes"])

    assert [parte["grupo"] for parte in partes] == NOMES
    assert [
        [(item["posicao"], item["protocolo"]) for item in parte["posicoes"]] for parte in partes
    ] == [
        list(zip((1, 2), _protocolos(cenario, 2, 1), strict=True)),
        list(zip((3,), _protocolos(cenario, 3), strict=True)),
        list(zip((4,), _protocolos(cenario, 0), strict=True)),
    ], "a posição não recomeça a cada grupo"


def test_o_ato_so_leva_o_nome_do_grupo(cenario):
    """Nenhum identificador de grupo atravessa a fronteira pública, como o da Modalidade."""
    bytes_do_ato = json.dumps(compor(ordenar(cenario))["posicoes"])

    assert not any(grupo["id"] in bytes_do_ato for grupo in GRUPOS)


def test_a_pagina_do_resultado_titula_cada_grupo(cenario, client):
    for lista in (None, MODALIDADE_PPI):
        ordenar(cenario, lista=lista)
    _publicar(cenario, MARCO_1, "PRELIMINAR")
    publicada = PublicacaoResultado.objects.get(lista_id=None)
    corpo = client.get(reverse("portal:resultado", args=[publicada.id])).content.decode()

    assert corpo.count('class="linha-do-grupo"') == 3
    documento = texto_de(bytes(publicada.documento.bytes))
    assert all(nome in documento for nome in NOMES)


def test_sem_grupos_nada_muda(gestor, api_client, manager_headers, process_payload):
    """FR-10823: as chaves dos bytes são as de antes, e nenhum título aparece."""
    cenario = montar_sem_grupos(gestor, api_client, manager_headers, process_payload)
    projecao = aferir(
        edital=cenario["edital"], natureza="RECEBIDAS", etapa_id=None, at=timezone.now()
    ).projecao
    for lista in projecao.perfis[0]["listas"]:
        assert set(lista) == {"lista", "constam", "nao_constam"}
    posicoes = compor(ordenar(cenario))["posicoes"]
    assert posicoes and not any("grupo" in item for item in posicoes)
    assert len(partes_por_grupo(posicoes)) == 1
