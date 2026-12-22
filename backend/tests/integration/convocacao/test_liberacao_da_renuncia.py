"""A chave da feature: com ela desligada, nada muda em Edital real (208, FR-11280 a FR-11283).

**Produção a herda desligada**, e `tests/test_configuracao_producao.py` prende isso. Aqui se prova o
que a chave desligada significa: a desistência vale como antes, só na lista, e o que já foi gravado
com ela ligada continua valendo.
"""

import pytest

from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.convocacao.models import DesfechoDaConvocacao
from processo_seletivo.ocupacao.domain import nomes as nomes_da_ocupacao
from processo_seletivo.shared.api.problems import DomainError
from tests.fixtures.duas_listas import montar_duas_listas
from tests.fixtures.sorteio import LISTA_PPI

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def curso(db, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    return montar_duas_listas(gestor, api_client, manager_headers, process_payload)


def test_desligada_a_desistencia_vale_so_na_lista_em_que_foi_registrada(curso, settings):
    na_ampla, na_ppi = curso.chamar_nas_duas()
    settings.RENUNCIA_A_VAGA = False

    declarado = curso.desfechar(na_ampla["id"], nomes.DESISTENCIA_EXPRESSA, chave="208-d")

    [desfecho] = DesfechoDaConvocacao.objects.filter(convocacao__inscricao_id=curso.pessoa)
    assert str(desfecho.convocacao_id) == na_ampla["id"]
    assert desfecho.efeito.alcance == nomes_da_ocupacao.ALCANCE_RECORTE
    assert "encerradasJunto" not in declarado
    assert curso.pessoa in curso.ocupando(LISTA_PPI)
    curso.desfechar(na_ppi["id"], nomes.ACEITE, chave="208-aceite")


def test_desligar_depois_nao_desfaz_o_que_ja_foi_gravado(curso, settings):
    chamada = curso.chamar(LISTA_PPI, curso.pessoa, chave="208-ppi")
    curso.desfechar(chamada["id"], nomes.DESISTENCIA_EXPRESSA, chave="208-d")

    settings.RENUNCIA_A_VAGA = False

    assert curso.pessoa not in curso.fila(None)
    with pytest.raises(DomainError) as recusa:
        curso.chamar(None, curso.pessoa, chave="208-n", justifica_precedencia=True)
    assert recusa.value.code == nomes.DESISTENCIA_NO_PERFIL
