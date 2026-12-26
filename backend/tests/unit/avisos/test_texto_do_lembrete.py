"""O horário e o texto do lembrete e do comprovante da convocação (213)."""

import re
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from processo_seletivo.avisos.domain import lembrete, recebimento
from processo_seletivo.avisos.domain.pendencia import DOCUMENTO_DE_MODALIDADE, Pendente
from processo_seletivo.convocacao.domain.prazo_apresentado import apresentar

BRASILIA = ZoneInfo("America/Sao_Paulo")
#: Palavras que diriam que a entrega foi aceita (FR-11722, SC-5503).
APROVACAO = re.compile(r"aprovad|aceit|conforme|deferid|regular", re.I)


def em(*partes):
    return datetime(*partes, tzinfo=BRASILIA)


@pytest.mark.parametrize(
    "vencimento",
    [
        em(2026, 12, 21, 0, 0),
        em(2026, 12, 21, 2, 30),
        em(2026, 12, 21, 17, 0),
        em(2026, 12, 21, 23, 59),
        # 23h30 de Brasília já é o dia seguinte em UTC: conta o dia da pessoa.
        datetime(2026, 12, 22, 2, 30, tzinfo=UTC),
    ],
)
def test_sai_as_nove_do_segundo_dia_antes_do_dia_de_brasilia(vencimento):
    """Q-LN-2: o dia, e não a hora do vencimento."""
    assert lembrete.previsto_para(vencimento, BRASILIA) == em(2026, 12, 19, 9, 0)


@pytest.mark.parametrize(
    ("agora", "na_janela"),
    [
        (em(2026, 12, 19, 8, 59), False),
        (em(2026, 12, 19, 9, 0), True),
        (em(2026, 12, 21, 5, 0), True),
        (em(2026, 12, 21, 5, 1), False),
        (em(2026, 12, 25, 9, 0), False),
    ],
)
def test_vale_ate_doze_horas_antes_do_vencimento(agora, na_janela):
    """Q-LN-3, FR-11705."""
    assert lembrete.na_janela(em(2026, 12, 21, 17, 0), agora=agora, fuso=BRASILIA) is na_janela


@pytest.mark.parametrize(
    ("comunicada_em", "cabe"),
    [
        (em(2026, 12, 15, 10, 0), True),
        (em(2026, 12, 18, 14, 0), True),
        (em(2026, 12, 18, 23, 59), True),
        # Mais de 48 horas, e no mesmo dia do lembrete: a convocação acabou de chegar.
        (em(2026, 12, 19, 0, 0), False),
        (em(2026, 12, 19, 8, 57), False),
        # O dia é o de Brasília: 01h30 UTC do dia 19 ainda é 18.
        (datetime(2026, 12, 19, 1, 30, tzinfo=UTC), True),
        (em(2026, 12, 20, 10, 0), False),
    ],
)
def test_o_prazo_curto_nao_tem_lembrete(comunicada_em, cabe):
    """Q-LN-4, FR-11704."""
    assert lembrete.cabe(em(2026, 12, 21, 17, 0), comunicada_em, BRASILIA) is cabe


@pytest.mark.parametrize("hora", range(24))
def test_o_prazo_menor_que_dois_dias_nunca_cabe(hora):
    """Q-LN-4, seja qual for a hora do vencimento."""
    vencimento = em(2026, 12, 21, hora, 0)
    comunicada_em = vencimento - timedelta(hours=47, minutes=59)
    assert not lembrete.cabe(vencimento, comunicada_em, BRASILIA)


def _lembrete(**faltas):
    vencimento = em(2026, 12, 21, 17, 0)
    return lembrete.compor(
        instituicao="Ifes",
        assinatura="Cefor/Ifes",
        edital="Edital 72/2026",
        faltas=lembrete.Faltas(**faltas),
        prazo=apresentar(vencimento, vencimento - timedelta(days=2), BRASILIA),
        link="https://selecoes.exemplo.test/x",
        atendimento="selecao@exemplo.test",
    )


RG = Pendente("Documento de identificação", False)
LAUDO = Pendente("Laudo médico", True)


@pytest.mark.parametrize(
    ("faltas", "assunto"),
    [
        ({"a_enviar": (RG,)}, "falta um documento da sua convocação"),
        ({"a_enviar": (RG,), "a_corrigir": (LAUDO,)}, "faltam documentos da sua convocação"),
        ({"requerimento": True}, "falta o Requerimento de Matrícula da sua convocação"),
        (
            {"a_enviar": (RG, RG), "requerimento": True},
            "faltam documentos e o Requerimento de Matrícula da sua convocação",
        ),
        ({"nao_recebidos": (RG, RG)}, "pode faltar documento da sua convocação"),
        ({"se_for_o_caso": (RG,)}, "pode faltar documento da sua convocação"),
    ],
)
def test_o_assunto_diz_o_que_fazer_e_ate_quando(faltas, assunto):
    """UX-3300."""
    dito, _ = _lembrete(**faltas)
    assert dito == f"Ifes · Edital 72/2026: {assunto}, prazo até 21/12"


def test_o_corpo_diz_o_que_falta_primeiro_e_nao_altera_o_prazo():
    """FR-11707, FR-11708, UX-3301."""
    _, corpo = _lembrete(
        a_enviar=(RG,),
        a_corrigir=(LAUDO,),
        se_for_o_caso=(Pendente("Certificado militar, para candidatos do sexo masculino", False),),
        requerimento=True,
    )
    ordem = [
        "Este é um lembrete da sua convocação no Edital 72/2026.",
        "Falta enviar:",
        "- Documento de identificação\n- Requerimento de Matrícula",
        "Falta corrigir:",
        f"- {DOCUMENTO_DE_MODALIDADE}",
        "Só se for o seu caso:",
        "- Certificado militar, para candidatos do sexo masculino",
        "Prazo para atender: até segunda-feira, 21/12/2026, às 17h00.",
        "https://selecoes.exemplo.test/x",
        "Este aviso não é a convocação e não altera o seu prazo.",
    ]
    posicoes = [corpo.index(trecho) for trecho in ordem]
    assert posicoes == sorted(posicoes)
    assert "Laudo" not in corpo, "o nome do documento de modalidade a revelaria"


def test_na_entrega_pessoal_o_que_falta_se_leva():
    _, corpo = _lembrete(a_corrigir=(RG,), a_levar=True, local="Secretaria, sala 2.")
    assert "Falta levar pessoalmente:" in corpo and "Onde: Secretaria, sala 2." in corpo
    assert "Falta enviar" not in corpo


def test_o_comprovante_diz_o_que_chegou_e_que_ainda_se_vai_conferir():
    """FR-11722, SC-5503, UX-3302."""
    assunto, corpo = recebimento.compor(
        instituicao="Ifes",
        assinatura="Cefor/Ifes",
        edital="Edital 72/2026",
        recebidos=(
            recebimento.Recebido("Documento de identificação", "18/12/2026, às 10h05"),
            recebimento.Recebido("Laudo médico", "18/12/2026, às 10h07", de_modalidade=True),
        ),
        se_for_o_caso=(RG,),
        link="https://selecoes.exemplo.test/x",
        atendimento="selecao@exemplo.test",
    )
    assert assunto == "Ifes · Edital 72/2026: recebemos o que você enviou para a convocação"
    assert "- Documento de identificação: recebido em 18/12/2026, às 10h05" in corpo
    assert f"- {DOCUMENTO_DE_MODALIDADE}: recebido em 18/12/2026, às 10h07" in corpo
    assert "A comissão ainda vai conferir." in corpo
    assert "Se for o seu caso, ainda dá para enviar no prazo:" in corpo
    assert "Laudo" not in corpo
    assert not APROVACAO.search(f"{assunto} {corpo}")
