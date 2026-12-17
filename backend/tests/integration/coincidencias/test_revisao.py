from datetime import timedelta

import pytest
from django.utils import timezone

from processo_seletivo.coincidencias.application import decisao, revisao
from processo_seletivo.coincidencias.application.instrucao import registrar_manifestacao
from processo_seletivo.coincidencias.application.participacao import aferir
from processo_seletivo.coincidencias.models import (
    ConclusaoDaIdentidade,
    DecisaoDeCpfCoincidente,
    ManifestacaoDoCaso,
)
from tests.builders.coincidencias import conclusao_da_outra
from tests.conftest import ator_institucional

Compatibilidade = ConclusaoDaIdentidade.CompatibilidadeDaIdentificacao

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


def _conclusoes(cenario):
    return {
        **conclusao_da_outra(cenario),
        cenario.inscricao.identity_subject: {
            "grupo_de_pessoa": 1,
            "situacao_do_cpf": ConclusaoDaIdentidade.SituacaoDoCpf.CONFIRMADO,
            "compatibilidade_da_identificacao": Compatibilidade.COMPATIVEL,
        },
    }


def test_revisao_cria_sucessora_e_preserva_a_decisao(caso_de_cpf_da_maria):
    cenario = caso_de_cpf_da_maria
    ator = ator_institucional("presidente", "comissao:gerir")
    original = decisao.confirmar(
        ator=ator,
        caso=cenario.caso,
        previa=decisao.preparar(ator=ator, caso=cenario.caso, conclusoes=_conclusoes(cenario)),
        fundamentacao="Fundamentação originária.",
    )
    cenario.caso.refresh_from_db()
    pedido = registrar_manifestacao(
        ator=ator,
        caso=cenario.caso,
        identity_subject=cenario.inscricao.identity_subject,
        natureza=ManifestacaoDoCaso.Natureza.REVISAO,
        resumo_do_contato="Pedido recebido no canal institucional.",
        recebida_em=timezone.now(),
    )
    previa = decisao.preparar(ator=ator, caso=cenario.caso, conclusoes=_conclusoes(cenario))
    sucessora = revisao.confirmar(
        ator=ator,
        caso=cenario.caso,
        manifestacao=pedido,
        previa=previa,
        fundamentacao="Revisão motivada.",
    )

    assert sucessora.antecessora_id == original.id
    assert sucessora.natureza == DecisaoDeCpfCoincidente.Natureza.REVISAO
    assert DecisaoDeCpfCoincidente.objects.filter(pk=original.pk).exists()


def test_pedido_muito_depois_da_decisao_ainda_e_processado(caso_de_cpf_da_maria):
    """193 (FR-9531): não há prazo de revisão; o pedido tardio não é recusado por tempo."""
    cenario = caso_de_cpf_da_maria
    ator = ator_institucional("presidente", "comissao:gerir")
    decisao.confirmar(
        ator=ator,
        caso=cenario.caso,
        previa=decisao.preparar(ator=ator, caso=cenario.caso, conclusoes=_conclusoes(cenario)),
        fundamentacao="Fundamentação originária.",
    )
    cenario.caso.refresh_from_db()
    pedido = registrar_manifestacao(
        ator=ator,
        caso=cenario.caso,
        identity_subject=cenario.inscricao.identity_subject,
        natureza=ManifestacaoDoCaso.Natureza.REVISAO,
        resumo_do_contato="Pedido recebido meses depois.",
        recebida_em=timezone.now(),
    )
    pendente = aferir(
        edital_id=cenario.caso.edital_id, instante=timezone.now() + timedelta(days=180)
    )
    assert cenario.caso.id in pendente.casos_pendentes

    previa = decisao.preparar(ator=ator, caso=cenario.caso, conclusoes=_conclusoes(cenario))
    revisao.confirmar(
        ator=ator,
        caso=cenario.caso,
        manifestacao=pedido,
        previa=previa,
        fundamentacao="Revisão motivada.",
    )

    resolvida = aferir(
        edital_id=cenario.caso.edital_id, instante=timezone.now() + timedelta(days=180)
    )
    assert cenario.caso.id not in resolvida.casos_pendentes
