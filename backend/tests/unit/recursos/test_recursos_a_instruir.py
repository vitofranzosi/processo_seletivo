"""A lista dos recursos a instruir: só os em curso, e sem quem recorreu (197, FR-9963, R-008).

A lista de quem julga mostra o nome de quem recorreu e o protocolo da inscrição, porque escolhe o
que julgar. Esta escolhe o que instruir, e nenhuma escolha dela depende disso.
"""

import pytest

from processo_seletivo.recursos.application.selectors import recursos_a_instruir
from processo_seletivo.recursos.models import AtoDeInstrucao
from tests.fixtures.instrucao import (
    INSTRUTORA,
    cenario_instruivel,
    decidir_a_peca,
    outra_peca,
)

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


@pytest.fixture
def instruivel(raiz_de_arquivos, gestor, api_client, manager_headers, process_payload):
    return cenario_instruivel(
        gestor, api_client, manager_headers, process_payload, seed=197, codigo="1970"
    )


def test_so_os_recursos_em_curso_e_sem_dado_de_quem_recorreu(instruivel):
    edital = instruivel["inscricao"].edital
    segunda = outra_peca(instruivel)

    linhas = recursos_a_instruir(edital)

    assert [linha["recurso"].pk for linha in linhas] == [instruivel["recurso"].pk, segunda.pk]
    linha = linhas[0]
    assert set(linha) == {"recurso", "protocolo", "objeto", "situacao_rotulo", "atos_de_instrucao"}
    assert linha["situacao_rotulo"] == "Admitido, aguardando julgamento"
    assert linha["atos_de_instrucao"] == 0

    decidir_a_peca(instruivel)
    assert [linha["recurso"].pk for linha in recursos_a_instruir(edital)] == [segunda.pk]


def test_a_contagem_de_atos_e_a_das_linhas_do_ato(instruivel):
    from django.utils import timezone

    AtoDeInstrucao.objects.create(
        recurso=instruivel["recurso"],
        especie=AtoDeInstrucao.Especie.PARECER,
        instruido_por=INSTRUTORA,
        instruido_em=timezone.now(),
    )

    [linha] = recursos_a_instruir(instruivel["inscricao"].edital)

    assert linha["atos_de_instrucao"] == 1


def test_o_custo_nao_cresce_com_o_numero_de_recursos(instruivel, django_assert_max_num_queries):
    edital = instruivel["inscricao"].edital
    with django_assert_max_num_queries(2):
        recursos_a_instruir(edital)
    outra_peca(instruivel)
    with django_assert_max_num_queries(2):
        recursos_a_instruir(edital)
