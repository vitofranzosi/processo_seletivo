"""O comunicado não viaja: reaproveitamento, modelo e importação (192, FR-9473, SC-3207, T-015).

A garantia é estrutural — os três caminhos copiam só o conteúdo da versão, e o comunicado não está
nele —, e a `187` não a teve escrita em teste. A partir de um Edital com comunicado publicado e
rascunho aberto, o Edital derivado tem zero de cada; e o arquivo de importação com a chave
`comunicados` é recusado pelo esquema (`additionalProperties: false`).
"""

import json

import pytest

from processo_seletivo.comunicados.models import Comunicado, RascunhoDeComunicado
from processo_seletivo.editais.application.reaproveitamento import reaproveitar_edital
from processo_seletivo.editais.importacao import RECURSOS, leitura
from tests.conftest import ator_institucional
from tests.fixtures.modelos_de_edital import (  # noqa: F401
    aplicar,
    base_rica,
    curadora,
    disponibilizar,
    vazio_do_cefor,
)

from .conftest import novo_rascunho, publicar_comunicado

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


@pytest.fixture
def com_comunicados(base_rica, ambos):  # noqa: F811
    publicar_comunicado(ambos, base_rica, titulo="Aula inaugural")
    novo_rascunho(ambos, base_rica, titulo="Rascunho que não viaja")
    return base_rica


def _zero(edital):
    return (
        Comunicado.objects.filter(edital=edital).count(),
        RascunhoDeComunicado.objects.filter(edital=edital).count(),
    )


def test_o_reaproveitamento_nao_copia_comunicado_nem_rascunho(
    com_comunicados,
    vazio_do_cefor,  # noqa: F811
):
    reaproveitar_edital(
        actor=ator_institucional("preparadora", "edital:elaborar"),
        edital_id=vazio_do_cefor.id,
        origem_id=com_comunicados.id,
        expected_revision=vazio_do_cefor.revision,
        idempotency_key="reaproveitar-192",
    )

    assert _zero(vazio_do_cefor) == (0, 0)
    # A origem guarda o rascunho publicado e o aberto: nada saiu dela.
    assert _zero(com_comunicados) == (1, 2)


def test_o_modelo_nao_leva_comunicado_nem_rascunho(
    com_comunicados,
    vazio_do_cefor,  # noqa: F811
    curadora,  # noqa: F811
):
    modelo = disponibilizar(curadora, com_comunicados)

    aplicar(modelo, vazio_do_cefor, ator_institucional("preparadora", "edital:elaborar"))

    assert _zero(vazio_do_cefor) == (0, 0)


def test_a_importacao_recusa_o_arquivo_com_comunicados():
    exemplo = sorted((RECURSOS / "exemplos" / "validos").glob("*.json"))[0]
    documento = json.loads(exemplo.read_text(encoding="utf-8"))
    documento["comunicados"] = [{"titulo": "Aula inaugural", "texto": "Dia 03/09."}]

    with pytest.raises(leitura.Recusa) as erro:
        leitura.ler(json.dumps(documento).encode("utf-8"), limite_bytes=1 << 20, profundidade=32)

    assert "comunicados" in " ".join(problema.mensagem for problema in erro.value.problemas)
