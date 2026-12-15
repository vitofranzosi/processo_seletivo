from types import SimpleNamespace

import pytest
from django.utils.dateparse import parse_datetime

from processo_seletivo.coincidencias.application.selectors import prazo_do_caso
from processo_seletivo.coincidencias.domain.estados import (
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
        (
            SinaisDoCaso(
                tem_solicitacao=True,
                tem_decisao_vigente=True,
                revisao_encerrada=True,
            ),
            EstadoDoCaso.DEFINITIVO,
        ),
        (
            SinaisDoCaso(
                tem_solicitacao=False,
                tem_decisao_vigente=True,
                revisao_encerrada=True,
            ),
            EstadoDoCaso.DEFINITIVO,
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
        revisao_encerrada=True,
    )

    assert derivar_estado(sinais) is EstadoDoCaso.EM_ANALISE


def test_revisao_pendente_prevalece_sobre_prazo_encerrado():
    sinais = SinaisDoCaso(
        tem_solicitacao=True,
        tem_decisao_vigente=True,
        tem_revisao_pendente=True,
        revisao_encerrada=True,
    )

    assert derivar_estado(sinais) is EstadoDoCaso.EM_REVISAO


def test_caso_decidido_sem_solicitacao_exibe_prazo_de_revisao_da_decisao():
    fim = "2026-12-03T23:59:00-03:00"
    evento = "00000000-0000-4000-8000-000000000182"
    versao = SimpleNamespace(
        content={
            "coincidentCpfRule": {"reviewEventId": evento},
            "schedule": [{"id": evento, "endAt": fim}],
        }
    )
    decisao = SimpleNamespace(versao_consolidada=versao)
    vazio = SimpleNamespace(all=lambda: [])
    caso = SimpleNamespace(
        solicitacoes=vazio,
        decisoes=SimpleNamespace(all=lambda: [decisao]),
    )

    assert prazo_do_caso(caso, estado=EstadoDoCaso.DECIDIDO) == parse_datetime(fim)


def test_todo_estado_tem_o_nome_que_a_tela_mostra():
    # A fila e o detalhe exibiam o valor cru ("AGUARDANDO_EVIDENCIA"); um estado novo sem nome
    # voltaria a vazar o código para a tela.
    assert {estado: estado.rotulo for estado in EstadoDoCaso}[EstadoDoCaso.DISSOLVIDO] == (
        "Dissolvido"
    )
    assert all(estado.rotulo and estado.rotulo != estado.value for estado in EstadoDoCaso)
