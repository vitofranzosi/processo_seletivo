"""Quem lê a lista de documentos da convocação, quando ela não se envia por aqui (217, FR-12057).

O mesmo Edital presencial em cada leitor: nenhum pode dizer *"não apresentado"* nem esperar arquivo.
"""

from types import SimpleNamespace

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext

from processo_seletivo.convocacao.application.forma_de_atender import das_convocacoes
from processo_seletivo.convocacao.application.resposta import respostas_das
from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.convocacao.models import Convocacao
from processo_seletivo.formalizacao.application import conjunto, definir
from processo_seletivo.formalizacao.domain import nomes as da_formalizacao
from tests.fixtures import documentos_da_convocacao as d
from tests.fixtures import forma_de_atender as a
from tests.fixtures.formalizacao import definir_documentos

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def fx(gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    return SimpleNamespace(
        gestor=gestor,
        api_client=api_client,
        manager_headers=manager_headers,
        process_payload=process_payload,
    )


def ao_setor(fx, cenario):
    """`{nome: situação}` do que a formalização recebe da pessoa aceita."""
    d.desfechar(cenario.edital, fx.gestor, cenario.convocacao, nomes.ACEITE, chave="ac")
    definir_documentos(cenario.edital, fx.gestor, requisitos=[d.HISTORICO, d.CERTIDAO])
    (pessoa,) = conjunto.aptos(
        cenario.edital, definicao=definir.vigente(cenario.edital), com_exportacoes=False
    )
    return {documento.situacao for documento in pessoa.documentos}


@pytest.mark.parametrize("com_registro", [False, True])
def test_o_setor_da_formalizacao_le_que_foi_apresentado_fora(fx, com_registro):
    from processo_seletivo.convocacao.application.recebimento import registrar_recebimento

    cenario = a.montar(
        fx, a.do_balcao(), prefixo=f"217-lf{com_registro:d}", documentos=d.documentos_do_aluno()
    )
    if com_registro:
        registrar_recebimento(
            actor=fx.gestor,
            convocacao_id=cenario.convocacao.id,
            idempotency_key="rec",
            correlation_id="teste-217",
        )
    assert ao_setor(fx, cenario) == {da_formalizacao.FORA_DO_PORTAL}


def test_a_leitura_nao_cresce_com_o_numero_de_convocados(fx):
    """SC-5811."""
    c = a.certame(fx, a.do_balcao(), prefixo="217-n", documentos=d.documentos_do_aluno())
    a.convocar(c, fx, prefixo="217-n1", comunicar=False)
    um = _consultas()
    a.convocar(c, fx, prefixo="217-n2", comunicar=False)
    assert Convocacao.objects.count() == 2
    assert _consultas() == um


def _consultas():
    convocacoes = list(Convocacao.objects.select_related("inscricao"))
    with CaptureQueriesContext(connection) as lidas:
        respostas_das(convocacoes)
        das_convocacoes(convocacoes)
    return len(lidas)
