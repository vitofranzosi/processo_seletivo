"""A revisão sem prazo (193, FR-9530, FR-9531, D-001).

A `182` só aplicava a decisão depois do fim do Evento de revisão, e o pedido de revisão posterior a
ele precisava de admissão excepcional motivada. Desde a `193` a decisão vale na confirmação, e todo
pedido de revisão registrado depois dela devolve o caso à pendência, qualquer que seja a data.
"""

from datetime import timedelta

import pytest
from django.utils import timezone

from processo_seletivo.coincidencias.application import decisao, revisao
from processo_seletivo.coincidencias.application.instrucao import registrar_manifestacao
from processo_seletivo.coincidencias.application.participacao import (
    CASO_PENDENTE,
    aferir,
    exigir_estavel,
)
from processo_seletivo.coincidencias.models import ConclusaoDaIdentidade, ManifestacaoDoCaso
from processo_seletivo.shared.api.problems import DomainError
from tests.builders.coincidencias import (
    acrescentar_inscricao,
    conclusao_da_outra,
    encerrar_inscricoes,
)
from tests.conftest import ator_institucional

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]
Compatibilidade = ConclusaoDaIdentidade.CompatibilidadeDaIdentificacao


def _conclusoes(cenario, segunda, *, mesma_pessoa):
    return {
        **conclusao_da_outra(cenario),
        cenario.inscricao.identity_subject: {
            "grupo_de_pessoa": 1,
            "situacao_do_cpf": ConclusaoDaIdentidade.SituacaoDoCpf.CONFIRMADO,
            "compatibilidade_da_identificacao": Compatibilidade.COMPATIVEL,
        },
        segunda.identity_subject: {
            "grupo_de_pessoa": 1 if mesma_pessoa else 2,
            "situacao_do_cpf": (
                ConclusaoDaIdentidade.SituacaoDoCpf.CONFIRMADO
                if mesma_pessoa
                else ConclusaoDaIdentidade.SituacaoDoCpf.CONTESTADO
            ),
            "compatibilidade_da_identificacao": (
                Compatibilidade.COMPATIVEL if mesma_pessoa else Compatibilidade.INCOMPATIVEL
            ),
        },
    }


def _pendentes(cenario):
    return aferir(edital_id=cenario.inscricao.edital_id, instante=timezone.now()).casos_pendentes


def test_a_decisao_vale_na_hora_e_o_pedido_de_revisao_reabre_o_caso(caso_de_cpf_da_maria):
    cenario = caso_de_cpf_da_maria
    segunda = acrescentar_inscricao(cenario)
    encerrar_inscricoes(cenario)
    ator = ator_institucional("presidente", "comissao:gerir")
    assert _pendentes(cenario) == (cenario.caso.id,)

    decisao.confirmar(
        ator=ator,
        caso=cenario.caso,
        previa=decisao.preparar(
            ator=ator,
            caso=cenario.caso,
            conclusoes=_conclusoes(cenario, segunda, mesma_pessoa=False),
        ),
        fundamentacao="Consulta cadastral concluída.",
    )
    assert _pendentes(cenario) == (), "a decisão vale na confirmação, sem prazo de revisão"

    cenario.caso.refresh_from_db()
    pedido = registrar_manifestacao(
        ator=ator,
        caso=cenario.caso,
        identity_subject=cenario.inscricao.identity_subject,
        natureza=ManifestacaoDoCaso.Natureza.REVISAO,
        resumo_do_contato="Pedido recebido pelo atendimento do Edital.",
        recebida_em=timezone.now(),
    )
    # Aferido um mês depois: sem prazo de revisão, nada faz o pedido caducar.
    agora = timezone.now() + timedelta(days=30)
    afericao = aferir(edital_id=cenario.inscricao.edital_id, instante=agora)
    assert afericao.casos_pendentes == (cenario.caso.id,)
    with pytest.raises(DomainError) as recusa:
        exigir_estavel(afericao, operacao="publicar")
    assert recusa.value.code == CASO_PENDENTE

    cenario.caso.refresh_from_db()
    sucessora = revisao.confirmar(
        ator=ator,
        caso=cenario.caso,
        manifestacao=pedido,
        previa=decisao.preparar(
            ator=ator,
            caso=cenario.caso,
            conclusoes=_conclusoes(cenario, segunda, mesma_pessoa=True),
        ),
        fundamentacao="A prova recebida mostra que as duas inscrições são da mesma pessoa.",
    )

    assert sucessora.antecessora_id is not None
    assert sucessora.evidencias_consideradas.get().manifestacao_id == pedido.id
    assert aferir(edital_id=cenario.inscricao.edital_id, instante=agora).casos_pendentes == ()


def test_a_manifestacao_que_nao_e_revisao_nao_reabre_o_caso(caso_de_cpf_da_maria):
    """FR-9532: só o pedido de revisão reabre."""
    cenario = caso_de_cpf_da_maria
    segunda = acrescentar_inscricao(cenario)
    encerrar_inscricoes(cenario)
    ator = ator_institucional("presidente", "comissao:gerir")
    decisao.confirmar(
        ator=ator,
        caso=cenario.caso,
        previa=decisao.preparar(
            ator=ator,
            caso=cenario.caso,
            conclusoes=_conclusoes(cenario, segunda, mesma_pessoa=False),
        ),
        fundamentacao="Consulta cadastral concluída.",
    )
    cenario.caso.refresh_from_db()

    registrar_manifestacao(
        ator=ator,
        caso=cenario.caso,
        identity_subject=cenario.inscricao.identity_subject,
        natureza=ManifestacaoDoCaso.Natureza.INSTRUCAO,
        resumo_do_contato="Agradece a análise.",
        recebida_em=timezone.now() + timedelta(minutes=1),
    )

    assert _pendentes(cenario) == ()
