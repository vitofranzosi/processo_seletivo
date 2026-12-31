"""Dois atos ao mesmo tempo sobre a mesma conta: vale um, e quem chega depois lê (237, EC-9).

Todo ato trava a conta antes das credenciais e do pedido. Sem a mesma ordem em todos, a efetivação e
a remoção de um e-mail esperariam uma pela outra, e o banco derrubaria uma delas com impasse.
"""

import threading

import pytest
from django.db import connections
from django.utils import timezone

from processo_seletivo.identidade.application import associacao, credenciais, recuperacao
from processo_seletivo.identidade.models import RecuperacaoDeAcesso
from processo_seletivo.shared.api.problems import DomainError
from tests.conftest import encerrar_conexoes_da_thread
from tests.fixtures.recuperacao import (
    LUCIA,
    NOVO,
    PAULO,
    PERDIDO,
    aprovada,
    conta_com_inscricao,
    enderecos,
    pedir,
)

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


def ao_mesmo_tempo(**atos):
    """Cada ato num fio, largados juntos; devolve o que cada um deu, ou a recusa dele."""
    barreira = threading.Barrier(len(atos))
    desfechos = {}

    def praticar(nome, ato):
        try:
            barreira.wait()
            desfechos[nome] = ato()
        except DomainError as recusa:
            desfechos[nome] = recusa.code
        except credenciais.SessaoEncerrada:
            desfechos[nome] = "sessao_encerrada"
        finally:
            encerrar_conexoes_da_thread()

    fios = [threading.Thread(target=praticar, args=item) for item in atos.items()]
    for fio in fios:
        fio.start()
    for fio in fios:
        fio.join()
    connections.close_all()
    assert set(desfechos) == set(atos), "um dos atos terminou em erro que não é recusa"
    return desfechos


def entrar(conta):
    return lambda: recuperacao.efetivar(conta, email_canonico=NOVO, email_como_informado=NOVO)


def test_encerrar_com_entrar(selecao):
    conta, _ = conta_com_inscricao(selecao)
    feito = aprovada(conta)
    deram = ao_mesmo_tempo(
        entra=entrar(conta), encerra=lambda: recuperacao.encerrar(LUCIA, feito.pk, motivo="Não é.")
    )
    feito.refresh_from_db()
    entrou = deram["entra"] is not None
    assert entrou == (deram["encerra"] == "situacao_mudou")
    assert enderecos(conta) == [(NOVO if entrou else PERDIDO, True)]
    assert (feito.efetivado_em is not None) == entrou


def test_duas_entradas_fazem_uma(selecao):
    conta, _ = conta_com_inscricao(selecao)
    aprovada(conta)
    deram = ao_mesmo_tempo(uma=entrar(conta), outra=entrar(conta))
    assert sorted(d is None for d in deram.values()) == [False, True]
    assert enderecos(conta) == [(NOVO, True)]


def test_aprovar_com_encerrar(selecao):
    conta, _ = conta_com_inscricao(selecao)
    feito = pedir(conta)
    ao_mesmo_tempo(
        aprova=lambda: recuperacao.aprovar(PAULO, feito.pk),
        encerra=lambda: recuperacao.encerrar(LUCIA, feito.pk, motivo="Não é."),
    )
    feito.refresh_from_db()
    # Encerrar cabe antes e depois da aprovação: ao fim, a porta está fechada.
    assert feito.situacao(timezone.now()) == "ENCERRADA"
    assert not RecuperacaoDeAcesso.aprovadas(timezone.now()).exists()


def test_entrar_com_remover_e_com_acrescentar_nao_trava(selecao):
    conta, _ = conta_com_inscricao(selecao)
    segundo = associacao.associar_credencial(conta, "b@exemplo.test", "b@exemplo.test")
    aprovada(conta)
    antes = timezone.now()
    ao_mesmo_tempo(
        entra=entrar(conta),
        remove=lambda: credenciais.remover(conta, segundo.pk, sessao=antes),
        principal=lambda: credenciais.tornar_principal(conta, segundo.pk, sessao=antes),
        acrescenta=lambda: credenciais.adicionar(
            conta,
            email_canonico="c@exemplo.test",
            email_como_informado="c@exemplo.test",
            sessao=antes,
        ),
    )
    # Seja qual for a ordem, só o aprovado fica: o que a sessão antiga pediu ou é apagado pela
    # efetivação, ou é recusado depois dela.
    assert enderecos(conta) == [(NOVO, True)]


def test_dois_pedidos_para_o_mesmo_email(selecao):
    from tests.fixtures.recuperacao import inscricao_enviada

    uma, _ = conta_com_inscricao(selecao)
    outra = associacao.criar_identidade_com("joao@exemplo.test", "joao@exemplo.test")
    inscricao_enviada(selecao, subject=outra.subject, email="joao@exemplo.test")
    deram = ao_mesmo_tempo(a=lambda: pedir(uma), b=lambda: pedir(outra))
    assert "email_indisponivel" in deram.values()
    assert RecuperacaoDeAcesso.objects.count() == 1
