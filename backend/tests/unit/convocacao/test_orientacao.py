"""A orientação de atendimento: o que se recusa e o que o candidato lê (214, US3)."""

from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from processo_seletivo.convocacao.domain import orientacao as o
from processo_seletivo.shared.api.problems import DomainError

VENCIMENTO = datetime(2026, 12, 30, 20, tzinfo=UTC)
FUSO = ZoneInfo("America/Sao_Paulo")


def conferir(vencimento=VENCIMENTO, pede=False, regulariza=False, **campos):
    return o.conferir(
        o.Orientacao(**campos), vencimento=vencimento, pede_por_aqui=pede, regulariza=regulariza
    )


def test_tudo_em_branco_e_sem_orientacao():
    """FR-11871: convocar não a exige."""
    assert o.conferir(None, vencimento=None, pede_por_aqui=False, regulariza=False) is None
    assert conferir(o_que_fazer="  ", local="\r\n") is None


@pytest.mark.parametrize(
    "campos, codigo, campo",
    [
        (dict(local="Secretaria"), o.SEM_TIPO, "orientacao_tipo"),
        (dict(tipo="OUTRA"), o.SEM_TIPO, "orientacao_tipo"),
        (dict(tipo=o.OUTRO_CANAL), o.SEM_O_QUE_FAZER, "orientacao_o_que_fazer"),
        (
            dict(tipo=o.PRESENCIAL, inicio=VENCIMENTO + timedelta(minutes=1)),
            o.INICIO_DEPOIS_DO_PRAZO,
            "orientacao_inicio",
        ),
        (dict(tipo=o.PRESENCIAL, local="x" * 256), o.LONGA_DEMAIS, "orientacao_local"),
        (dict(tipo=o.NADA_A_FAZER, pede=True), o.NADA_COM_PEDIDO, "orientacao_tipo"),
        (dict(tipo=o.NADA_A_FAZER, regulariza=True), o.NADA_COM_PEDIDO, "orientacao_tipo"),
    ],
)
def test_cada_recusa_diz_o_campo(campos, codigo, campo):
    """FR-11875, FR-11880, FR-11881."""
    with pytest.raises(DomainError) as erro:
        conferir(**campos)
    assert (erro.value.code, erro.value.campo) == (codigo, campo)


def test_nada_a_fazer_descarta_o_que_ficou_escrito_de_outra_escolha():
    assert conferir(tipo=o.NADA_A_FAZER, local="Secretaria") == o.Orientacao(tipo=o.NADA_A_FAZER)


def test_o_inicio_no_proprio_vencimento_e_sem_vencimento_vale():
    assert conferir(tipo=o.PRESENCIAL, inicio=VENCIMENTO)
    assert conferir(vencimento=None, tipo=o.PRESENCIAL, inicio=VENCIMENTO)


INICIO = datetime(2026, 12, 28, 12, tzinfo=UTC)


@pytest.mark.parametrize(
    "campos, vencimento, esperado",
    [
        (
            dict(inicio=INICIO, horario="das 9h às 12h."),
            VENCIMENTO,
            "De 28/12/2026, às 09h00, até 30/12/2026, às 17h00. Atendimento: das 9h às 12h.",
        ),
        (
            dict(horario="das 9h às 12h"),
            VENCIMENTO,
            "Até 30/12/2026, às 17h00. Atendimento: das 9h às 12h.",
        ),
        (dict(inicio=INICIO), None, "A partir de 28/12/2026, às 09h00."),
        (dict(horario="das 9h às 12h"), None, "Atendimento: das 9h às 12h."),
    ],
)
def test_quando_so_diz_o_que_ha(campos, vencimento, esperado):
    orientacao = o.Orientacao(tipo=o.PRESENCIAL, **campos)
    assert o.linhas(orientacao, vencimento=vencimento, fuso=FUSO) == (("Quando", esperado),)


def test_sem_inicio_nem_horario_o_prazo_nao_se_repete():
    assert o.linhas(o.Orientacao(tipo=o.PRESENCIAL), vencimento=VENCIMENTO, fuso=FUSO) == ()


def test_o_registro_publico_vai_e_volta():
    orientacao = conferir(tipo=o.PRESENCIAL, local="Secretaria", inicio=INICIO, o_que_levar="RG")
    assert o.do_publico(o.para_o_publico(orientacao)) == orientacao
    assert o.para_o_publico(None) is None and o.do_publico(None) is None


def test_a_assinatura_e_do_texto_e_nao_do_fuso():
    """FR-11877: a mesma hora em outro fuso é o mesmo texto; outra palavra, não."""
    base = o.Orientacao(tipo=o.PRESENCIAL, inicio=INICIO)
    mesma = o.Orientacao(tipo=o.PRESENCIAL, inicio=INICIO.astimezone(FUSO))
    assert o.texto_assinado(base) == o.texto_assinado(mesma)
    assert o.mudou(base, o.Orientacao(tipo=o.PRESENCIAL)) and not o.mudou(base, mesma)
    assert o.mudou(base, o.Orientacao()) and not o.mudou(None, o.Orientacao())


def test_a_quebra_de_linha_do_navegador_nao_e_mudanca():
    """Sem isto, toda correção de prazo com texto de duas linhas pediria outra conferência."""
    gravada = o.Orientacao(tipo=o.PRESENCIAL, o_que_levar="RG\nHistórico")
    devolvida = o.Orientacao(tipo=o.PRESENCIAL, o_que_levar="RG\r\nHistórico ")
    assert not o.mudou(gravada, devolvida)


def test_o_ponto_de_partida_nao_traz_datas():
    """FR-11873: o início e o horário eram daquela chamada."""
    antes = o.Orientacao(tipo=o.PRESENCIAL, local="Secretaria", inicio=INICIO, horario="9h")
    assert o.sem_as_datas(antes) == o.Orientacao(tipo=o.PRESENCIAL, local="Secretaria")
