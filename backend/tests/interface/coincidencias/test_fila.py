import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.coincidencias.application import selectors
from processo_seletivo.coincidencias.models import CasoDeCpfCoincidente
from tests.conftest import ator_institucional
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


def test_fila_mostra_cpf_mascarado_e_nao_expoe_o_valor(client, settings, caso_de_cpf_da_maria):
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    identificar(client, "bruno.gestor", ["gestor"])
    caso = caso_de_cpf_da_maria.caso
    resposta = client.get(
        reverse("interface:coincidencias-fila", args=[caso.edital.processo_id, caso.edital_id])
    )
    corpo = resposta.content.decode()

    assert resposta.status_code == 200
    assert "***.456.789-**" in corpo
    assert caso.cpf_normalizado not in corpo
    assert "Analisar caso" in corpo
    assert f"Edital {caso.edital.number}/{caso.edital.year} — Edital" not in corpo


def test_busca_nao_devolve_cpf_completo_no_html_ou_na_paginacao(
    client, settings, caso_de_cpf_da_maria
):
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    identificar(client, "bruno.gestor", ["gestor"])
    caso = caso_de_cpf_da_maria.caso
    url = reverse(
        "interface:coincidencias-fila",
        args=[caso.edital.processo_id, caso.edital_id],
    )

    corpo = client.get(url, {"q": "123.456.789-09"}).content.decode()

    assert caso.cpf_normalizado not in corpo
    assert "123.456.789-09" not in corpo
    assert 'name="q" type="search" value=""' in corpo


def test_custo_da_fila_nao_cresce_com_a_quantidade_de_casos(caso_de_cpf_da_maria):
    original = caso_de_cpf_da_maria.caso
    agora = timezone.now()
    CasoDeCpfCoincidente.objects.bulk_create(
        [
            CasoDeCpfCoincidente(
                edital=original.edital,
                cpf_normalizado=f"{indice:011d}",
                detectado_em=agora,
                alterado_em=agora,
            )
            for indice in range(1, 11)
        ]
    )
    ator = ator_institucional("gestor", "comissao:gerir")

    with CaptureQueriesContext(connection) as consultas:
        pagina = selectors.fila(
            ator=ator,
            processo_id=original.edital.processo_id,
            edital_id=original.edital_id,
        )

    assert len(pagina.object_list) == 11
    # 193 (FR-9520): +2 para ler, uma vez por Edital, a versão vigente que dá o fim do período
    # de inscrições — o prazo do envio. O custo segue fixo, qualquer que seja o número de casos.
    assert len(consultas) <= 12, [item["sql"] for item in consultas]
