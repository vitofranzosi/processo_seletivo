"""Quem elabora escolhe a data de nascimento do cadastro, e a Revisão diz o que escolheu (281)."""

import pytest
from django.urls import reverse

from tests.interface.conftest import compor_rascunho, identificar
from tests.interface.test_compor import eventos, perfis

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("seletor_ligado")]


def test_a_escolha_sobrevive_ao_rascunho_e_aparece_na_revisao(client, edital):
    identificar(client, "ana.elaboradora", ["elaborador"])
    compor_rascunho(
        client,
        edital,
        perfis=perfis(
            **{
                "fato-0-0-id": "00000000-0000-0000-0000-00000000f281",
                "fato-0-0-code": "NASCIMENTO",
                "fato-0-0-label": "Data de nascimento",
                "fato-0-0-type": "NASCIMENTO",
            }
        ),
        eventos=eventos(),
    )

    composicao = client.get(reverse("interface:compor-etapa", args=[edital.id, "perfis"]))
    revisao = client.get(reverse("interface:compor-etapa", args=[edital.id, "revisao"]))

    assert '<option value="NASCIMENTO" selected>' in composicao.content.decode()
    assert "data de nascimento do cadastro" in revisao.content.decode()
