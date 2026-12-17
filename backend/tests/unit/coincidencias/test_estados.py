from types import SimpleNamespace

import pytest

from processo_seletivo.coincidencias.application.selectors import prazo_do_caso
from processo_seletivo.coincidencias.domain.estados import (
    ENCERRADOS,
    EstadoDoCaso,
    SinaisDoCaso,
    derivar_estado,
)


@pytest.mark.parametrize(
    ("sinais", "esperado"),
    [
        (SinaisDoCaso(), EstadoDoCaso.DETECTADO),
        (
            SinaisDoCaso(
                tem_solicitacao=True,
                janela_de_evidencia_aberta=True,
                identidades_sem_evidencia=True,
            ),
            EstadoDoCaso.AGUARDANDO_EVIDENCIA,
        ),
        (
            SinaisDoCaso(tem_solicitacao=True, aguarda_manifestacao=True),
            EstadoDoCaso.AGUARDANDO_MANIFESTACAO,
        ),
        (SinaisDoCaso(tem_solicitacao=True), EstadoDoCaso.EM_ANALISE),
        (
            SinaisDoCaso(tem_solicitacao=True, tem_decisao_vigente=True),
            EstadoDoCaso.DECIDIDO,
        ),
        (
            SinaisDoCaso(tem_solicitacao=False, tem_decisao_vigente=True),
            EstadoDoCaso.DECIDIDO,
        ),
        (
            SinaisDoCaso(
                tem_solicitacao=True,
                tem_decisao_vigente=True,
                tem_revisao_pendente=True,
            ),
            EstadoDoCaso.EM_REVISAO,
        ),
    ],
)
def test_estado_e_derivado_dos_atos_e_janelas(sinais, esperado):
    assert derivar_estado(sinais) is esperado


def test_decisao_que_nao_cobre_o_universo_volta_para_analise():
    sinais = SinaisDoCaso(
        tem_solicitacao=True,
        tem_decisao_vigente=True,
        decisao_cobre_universo=False,
    )

    assert derivar_estado(sinais) is EstadoDoCaso.EM_ANALISE


def test_revisao_pendente_prevalece_sobre_a_decisao():
    # Desde a `193` (D-001) a decisão vale na confirmação; um pedido de revisão registrado
    # depois dela devolve o caso à pendência, sem prazo de revisão a consultar.
    sinais = SinaisDoCaso(
        tem_solicitacao=True,
        tem_decisao_vigente=True,
        tem_revisao_pendente=True,
    )

    assert derivar_estado(sinais) is EstadoDoCaso.EM_REVISAO


def test_caso_decidido_nao_exibe_prazo():
    # A `182` mostrava o fim do evento de revisão; sem esse evento (193), decidido não tem prazo.
    caso = SimpleNamespace(solicitacoes=SimpleNamespace(all=lambda: []))

    assert prazo_do_caso(caso, estado=EstadoDoCaso.DECIDIDO) is None


def test_decidido_e_terminal():
    assert "DEFINITIVO" not in EstadoDoCaso.__members__
    assert ENCERRADOS == {EstadoDoCaso.DECIDIDO, EstadoDoCaso.DISSOLVIDO}


def test_todo_estado_tem_o_nome_que_a_tela_mostra():
    # A fila e o detalhe exibiam o valor cru ("AGUARDANDO_EVIDENCIA"); um estado novo sem nome
    # voltaria a vazar o código para a tela.
    assert {estado: estado.rotulo for estado in EstadoDoCaso}[EstadoDoCaso.DISSOLVIDO] == (
        "Dissolvido"
    )
    assert all(estado.rotulo and estado.rotulo != estado.value for estado in EstadoDoCaso)
