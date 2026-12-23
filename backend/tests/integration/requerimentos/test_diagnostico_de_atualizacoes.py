"""O diagnóstico das atualizações em rascunho mostra e não toca (189, FR-9123, decisão D-006)."""

import io

import pytest
from django.core.management import call_command

from processo_seletivo.convocacao.domain import nomes as nomes_da_convocacao
from processo_seletivo.requerimentos.application import exigencia
from processo_seletivo.requerimentos.models import RequerimentoDeMatricula
from tests.fixtures import jornada_do_convocado as jornada
from tests.fixtures.requerimento import campos_de_exemplo, sucessor_em_rascunho_legado

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


@pytest.fixture
def fx(gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    return jornada.Montagem(gestor, api_client, manager_headers, process_payload)


def rodar(*args):
    saida = io.StringIO()
    call_command("diagnosticar_atualizacoes_nao_enviadas", *args, stdout=saida)
    return saida.getvalue()


def test_sem_legado_diz_que_nao_ha_nada(fx):
    jornada.montar("B2", fx)

    assert "Nenhuma atualização do Requerimento em rascunho." in rodar()


def test_lista_o_legado_com_a_escrita_aberta_sem_dado_declarado_e_sem_gravar(fx):
    cenario = jornada.montar("B2", fx)
    rascunho = sucessor_em_rascunho_legado(
        exigencia.vigente_de(cenario.pessoa), cenario.convocacao, bairro="Bairro Muito Secreto"
    )
    antes = list(RequerimentoDeMatricula.objects.values())

    saida = rodar("--csv")

    assert str(cenario.pessoa.id) in saida
    assert ",aberta," in saida
    assert "Bairro Muito Secreto" not in saida, "nenhum dado declarado"
    assert campos_de_exemplo()["nome_da_mae"] not in saida
    assert list(RequerimentoDeMatricula.objects.values()) == antes, "somente leitura"
    assert RequerimentoDeMatricula.objects.get(pk=rascunho.pk).status == "RASCUNHO"


def test_com_a_chamada_desfechada_a_escrita_aparece_fechada(fx):
    cenario = jornada.montar("B2", fx)
    sucessor_em_rascunho_legado(
        exigencia.vigente_de(cenario.pessoa), cenario.convocacao, bairro="Outro"
    )
    jornada.cenarios.desfechar(
        cenario.edital,
        fx.gestor,
        cenario.convocacao,
        # O aceite deixou de caber com a atualização em rascunho (211, FR-11531); o que fecha a
        # escrita é haver desfecho, e não qual foi.
        nomes_da_convocacao.INDEFERIMENTO,
        chave="diag-189-desfecho",
        fundamento="Documentação não atendida.",
    )

    saida = rodar()

    assert "escrita fechada — sem convocação em aberto" in saida
    assert (
        "1 atualização(ões) em rascunho: 0 com a escrita aberta, 1 com a escrita fechada." in saida
    )
