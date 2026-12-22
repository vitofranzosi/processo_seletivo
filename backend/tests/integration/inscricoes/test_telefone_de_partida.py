"""A inscrição nova nasce com o telefone da última (206, história 3).

FR-11011 (de qual inscrição vem), FR-11012 (pela identidade, nunca pelo CPF) e FR-11013 (trocar na
nova não alcança a anterior). As linhas de origem são gravadas direto: o que se mede é a escolha
entre elas, e montá-las pelo comando faria cada caso depender do período, do teto e dos documentos.
"""

import pytest

from processo_seletivo.inscricoes.application.rascunho import (
    abrir_inscricao,
    gravar_dados,
    telefone_de_partida,
)
from processo_seletivo.inscricoes.models import Inscricao
from tests.fixtures.cancelamento import cancelar, enviar
from tests.fixtures.candidato import (
    JOAO,
    MARIA,
    MODALIDADE_AC,
    PERFIL_DOCENTE,
    PERFIL_TECNICO,
    TELEFONE,
    enviada_em_outra_vaga,
)

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

OUTRO = "(27) 98888-7766"
FIXO = "(27) 3333-4444"


def test_sem_inscricao_anterior_nao_ha_ponto_de_partida(selecao):
    assert telefone_de_partida(MARIA.subject) == ""


def test_vem_da_enviada_mais_recente(selecao):
    """FR-11011: a mais recente pelo instante do envio, e não a primeira que o banco devolver."""
    enviada_em_outra_vaga(selecao, telefone=OUTRO, ha_dias=30)
    enviada_em_outra_vaga(selecao, telefone=TELEFONE, ha_dias=2)
    enviada_em_outra_vaga(selecao, telefone=FIXO, ha_dias=10)

    assert telefone_de_partida(MARIA.subject) == TELEFONE


def test_a_enviada_sem_telefone_nao_apaga_o_de_uma_anterior(selecao):
    """As enviadas de antes da `206` não têm telefone: a busca passa por elas e segue."""
    enviada_em_outra_vaga(selecao, telefone=OUTRO, ha_dias=30)
    enviada_em_outra_vaga(selecao, telefone="", ha_dias=2)

    assert telefone_de_partida(MARIA.subject) == OUTRO


def test_o_rascunho_de_outra_vaga_nao_e_fonte(selecao):
    """Rascunho não é ato: o que está nele pode ser o número que a pessoa abandonou."""
    enviada_em_outra_vaga(selecao, telefone=OUTRO, status="RASCUNHO")

    assert telefone_de_partida(MARIA.subject) == ""


@pytest.mark.parametrize("antigo", ["(00) 99999-0000", "(27) 99999-9999", "28934"])
def test_o_que_a_validacao_de_hoje_recusa_nao_e_oferecido(selecao, antigo):
    """A tela não sugere um número que ela mesma recusaria; cai no anterior que serve."""
    enviada_em_outra_vaga(selecao, telefone=FIXO, ha_dias=30)
    enviada_em_outra_vaga(selecao, telefone=antigo, ha_dias=2)

    assert telefone_de_partida(MARIA.subject) == FIXO


def test_outra_identidade_com_o_mesmo_cpf_nao_e_fonte(selecao):
    """FR-11012: pela identidade, e nunca pelo CPF.

    Duas identidades podem declarar o mesmo CPF — é o caso que a `182` instrui. O telefone de uma
    não pode aparecer no campo da outra.
    """
    enviada_em_outra_vaga(selecao, subject="cand:outra-pessoa-com-o-mesmo-cpf", telefone=OUTRO)

    assert telefone_de_partida(MARIA.subject) == ""
    assert telefone_de_partida("cand:outra-pessoa-com-o-mesmo-cpf") == OUTRO


def test_a_propria_inscricao_fica_fora_quando_pedido(selecao):
    unica = enviada_em_outra_vaga(selecao, telefone=OUTRO)

    assert telefone_de_partida(MARIA.subject, exceto=unica) == ""


def test_o_rascunho_novo_nasce_com_o_telefone_da_ultima(selecao, candidatos_registrados):
    """FR-11011 e SC-4802, pelo comando que abre a inscrição."""
    enviada_em_outra_vaga(selecao, telefone=OUTRO)

    nova = abrir_inscricao(identidade=MARIA, edital_id=selecao.id, profile_id=PERFIL_DOCENTE)

    assert nova.telefone == OUTRO
    assert nova.status == Inscricao.Status.RASCUNHO


def test_sem_anterior_o_rascunho_nasce_sem_telefone(selecao, candidatos_registrados):
    nova = abrir_inscricao(identidade=MARIA, edital_id=selecao.id, profile_id=PERFIL_DOCENTE)

    assert nova.telefone == ""


def test_o_telefone_de_outra_pessoa_nao_entra_no_rascunho(selecao, candidatos_registrados):
    enviada_em_outra_vaga(selecao, telefone=OUTRO)

    de_joao = abrir_inscricao(identidade=JOAO, edital_id=selecao.id, profile_id=PERFIL_DOCENTE)

    assert de_joao.telefone == ""


def test_trocar_na_nova_nao_alcanca_a_anterior(selecao, candidatos_registrados):
    """FR-11013: é cópia, e não referência."""
    anterior = enviada_em_outra_vaga(selecao, telefone=OUTRO)
    nova = abrir_inscricao(identidade=MARIA, edital_id=selecao.id, profile_id=PERFIL_DOCENTE)

    nova = gravar_dados(
        identidade=MARIA,
        inscricao=nova,
        dados={"modality_id": MODALIDADE_AC, "telefone": FIXO},
    )

    anterior.refresh_from_db()
    assert nova.telefone == FIXO
    assert anterior.telefone == OUTRO


def test_a_cancelada_conta_e_quem_refaz_nao_digita_de_novo(selecao, inscricao_de_maria):
    """O caso-limite da `190`: cancelar e refazer no mesmo Perfil."""
    enviada = enviar(inscricao_de_maria)
    cancelar(enviada)

    refeita = abrir_inscricao(identidade=MARIA, edital_id=selecao.id, profile_id=PERFIL_DOCENTE)

    assert refeita.pk != enviada.pk
    assert refeita.telefone == TELEFONE


def test_a_enviada_pelo_comando_e_fonte_para_a_vaga_seguinte(selecao, inscricao_de_maria):
    enviar(inscricao_de_maria)

    outra = abrir_inscricao(identidade=MARIA, edital_id=selecao.id, profile_id=PERFIL_TECNICO)

    assert outra.telefone == TELEFONE
