from unittest.mock import patch

import pytest
from django.utils import timezone

from processo_seletivo.coincidencias.application import decisao, revisao
from processo_seletivo.coincidencias.application.instrucao import registrar_manifestacao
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


def test_revisao_tempestiva_cria_sucessora_e_preserva_a_decisao(caso_de_cpf_da_maria):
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
    with patch.object(revisao, "tempestiva", return_value=True):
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


def test_pedido_fora_do_prazo_fica_registrado_sem_efeito_suspensivo(caso_de_cpf_da_maria):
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
        resumo_do_contato="Pedido tardio registrado.",
        recebida_em=timezone.now(),
    )
    previa = decisao.preparar(ator=ator, caso=cenario.caso, conclusoes=_conclusoes(cenario))
    with (
        patch.object(revisao, "tempestiva", return_value=False),
        pytest.raises(Exception, match="não suspende automaticamente"),
    ):
        revisao.confirmar(
            ator=ator,
            caso=cenario.caso,
            manifestacao=pedido,
            previa=previa,
            fundamentacao="Tentativa tardia.",
        )
    assert ManifestacaoDoCaso.objects.filter(pk=pedido.pk).exists()
