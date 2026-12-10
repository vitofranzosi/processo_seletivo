"""A sequência de convocação na etapa Perfis, e dela ao conteúdo publicado (184, US6).

O que a tela promete: códigos na caixa de texto, identidades no rascunho e no snapshot, e a volta
da sequência gravada ao cartão — sem ela, a gravação de qualquer etapa seguinte a apagaria.
"""

import pytest

from processo_seletivo.editais.models.perfis import PerfilVaga
from processo_seletivo.publicacoes.application.publish_edital import edital_snapshot
from tests.interface.conftest import identificar
from tests.interface.test_compor_quadro import PERFIL, _id, compor, perfil, tela

pytestmark = [pytest.mark.django_db]

PCD, PPI = _id("2510", sub=2), _id("2510", sub=3)


@pytest.fixture
def com_sequencia(client, seletor_ligado, api_client, manager_headers, process_payload):
    from processo_seletivo.processos.models import Edital

    api_client.post("/api/v1/admin/processos", process_payload, format="json", **manager_headers)
    edital = Edital.objects.get()
    identificar(client, "ana.elaboradora", ["elaborador"])
    resposta = compor(
        client,
        edital,
        perfil(
            **{
                "perfil-0-reserveType": "UNLIMITED",
                "perfil-0-convocationSequence": "1ª AMPLA\n2ª PCD\nPPI",
                "perfil-0-convocationSequenceEnd": "RESTART",
            }
        ),
    )
    assert resposta.status_code == 302, resposta.content
    return edital


def test_a_sequencia_digitada_em_codigos_e_gravada_em_identidades(com_sequencia):
    assert PerfilVaga.objects.get(pk=PERFIL).sequencia_de_convocacao == {
        "positions": [None, PCD, PPI],
        "endRule": "RESTART",
    }


def test_a_sequencia_gravada_volta_ao_cartao_em_codigos(client, com_sequencia):
    corpo = tela(client, com_sequencia)

    assert "Sequência de convocação das vagas que surgirem depois da publicação" in corpo
    assert "AMPLA\nPCD\nPPI" in corpo
    assert 'value="RESTART" selected' in corpo


def test_o_snapshot_publica_a_sequencia(com_sequencia):
    [perfil_] = edital_snapshot(com_sequencia)["profiles"]

    assert perfil_["convocationSequence"] == {"positions": [None, PCD, PPI], "endRule": "RESTART"}


def test_gravar_de_novo_sem_mexer_nao_apaga(client, com_sequencia):
    """Travessia 2: a etapa relida e regravada continua com a sequência."""
    compor(
        client,
        com_sequencia,
        perfil(
            **{
                "perfil-0-reserveType": "UNLIMITED",
                "perfil-0-convocationSequence": "AMPLA\nPCD\nPPI",
                "perfil-0-convocationSequenceEnd": "RESTART",
            }
        ),
    )

    assert PerfilVaga.objects.get(pk=PERFIL).sequencia_de_convocacao["positions"] == [
        None,
        PCD,
        PPI,
    ]


def test_sem_lista_reservada_a_sequencia_nao_viaja_oculta(client, com_sequencia):
    """Achado da revisão: o cartão escondia o campo, reenviava o valor, e a publicação recusava."""
    from tests.interface.test_compor_quadro import perfil_sem_modalidade

    compor(
        client,
        com_sequencia,
        {**perfil_sem_modalidade(), "perfil-0-reserveType": "UNLIMITED"},
    )

    assert PerfilVaga.objects.get(pk=PERFIL).sequencia_de_convocacao is None
    assert "convocationSequence" not in tela(client, com_sequencia)
