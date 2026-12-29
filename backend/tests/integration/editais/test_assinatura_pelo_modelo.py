"""A exigência da assinatura do responsável viaja no modelo, sem pergunta nova (242, FR-14457).

Modelo de Edital, modelo do GPS e reaproveitamento copiam pelo mesmo caminho (`copiar_conteudo`).
"""

import pytest

from processo_seletivo.editais.domain.documentos import exige_a_assinatura
from processo_seletivo.publicacoes.application.publish_edital import edital_snapshot
from tests.fixtures import jornada_do_convocado as jornada
from tests.fixtures import responsavel as r
from tests.fixtures.modelos_de_edital import aplicar, disponibilizar

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


@pytest.mark.parametrize("exige", [True, False])
def test_o_edital_derivado_exige_o_que_o_modelo_exige(
    gestor,
    api_client,
    manager_headers,
    process_payload,
    raiz_de_arquivos,
    curadora,
    campus,
    exige,
):
    fx = jornada.Montagem(gestor, api_client, manager_headers, process_payload)
    base = r.montar(fx, f"modelo-{exige}", exige=exige).edital
    modelo = disponibilizar(curadora, base)
    alvo, ator = campus
    derivado = aplicar(modelo, alvo, ator)
    assert exige_a_assinatura(edital_snapshot(derivado)) is exige
