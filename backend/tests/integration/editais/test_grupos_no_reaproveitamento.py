"""Os grupos viajam com a cópia, com identidade nova, e a cópia diz o que se perde (204, T013)."""

import pytest
from django.urls import reverse

from processo_seletivo.editais.application.grupos import gravar_grupos, grupos_declarados
from processo_seletivo.editais.application.reaproveitamento import (
    o_que_sera_descartado,
    rascunho_vazio,
)
from processo_seletivo.editais.models import EtapaAvaliacao, GrupoDePrioridade
from processo_seletivo.editais.models.perfis import MarcoClassificatorio
from processo_seletivo.shared.api.problems import DomainError
from tests.fixtures.grupos import GRUPOS, publicar_com_grupos, rascunho_com_prioridade
from tests.integration.editais.test_reaproveitamento_da_inscricao import (  # noqa: F401
    copiar,
    destino,
    elaborador,
)
from tests.interface.conftest import identificar, seletor_ligado  # noqa: F401

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


@pytest.fixture
def origem(api_client, manager_headers, process_payload):
    return publicar_com_grupos(
        api_client, manager_headers, process_payload, draft=rascunho_com_prioridade()[0]
    )


def test_a_copia_leva_grupos_prioridade_e_comprovacao(origem, destino, elaborador):  # noqa: F811
    copiar(destino, origem, elaborador)
    copiados = list(destino.grupos_de_prioridade.all())

    assert [(g.nome, g.definicao) for g in copiados] == [
        (g["name"], g["definition"]) for g in GRUPOS
    ]
    # A identidade é do grupo daquele Edital: a inscrição de um não pode apontar o do outro.
    assert not {str(g.pk) for g in copiados} & {g["id"] for g in GRUPOS}
    marcos = MarcoClassificatorio.objects.filter(perfil__edital=destino)
    assert marcos and all(marco.prioridade_por_grupo for marco in marcos)
    assert EtapaAvaliacao.objects.filter(edital=destino, comprova_o_grupo=True).count() == 1


def test_o_destino_so_com_grupos_nao_e_vazio(origem, destino, elaborador):  # noqa: F811
    assert rascunho_vazio(destino)
    gravar_grupos(destino, grupos_declarados([{**g, "id": None} for g in GRUPOS[:2]]))

    assert not rascunho_vazio(destino)
    assert o_que_sera_descartado(destino)["grupos"] == 2
    with pytest.raises(DomainError):
        copiar(destino, origem, elaborador)
    copiar(destino, origem, elaborador, chave="204-troca", substituindo=True)
    assert GrupoDePrioridade.objects.filter(edital=destino).count() == len(GRUPOS)


def test_a_tela_diz_os_grupos_que_se_perdem(client, seletor_ligado, origem, destino):  # noqa: F811
    gravar_grupos(destino, grupos_declarados([{**g, "id": None} for g in GRUPOS[:2]]))
    identificar(client, "ana.elaboradora", ["elaborador"])
    lista = client.get(reverse("interface:reaproveitar", args=[destino.id])).content.decode()
    assert "2 grupos de prioridade" in lista
