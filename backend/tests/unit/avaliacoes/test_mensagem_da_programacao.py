"""O texto do aviso da programação a quem avalia (179, FR-8223, SC-2848)."""

import inspect
from datetime import date

from processo_seletivo.avaliacoes.domain import mensagem_da_programacao as mensagem

LINK = "https://gps.exemplo.test/gestao/minhas-etapas/1/2"


def compor(**mudancas):
    return mensagem.compor(
        **{
            "nome": "Ana Lima",
            "etapa": "Entrevista",
            "edital": "Edital 28/2026",
            "entrevistas": 14,
            "primeiro_dia": date(2026, 11, 25),
            "ultimo_dia": date(2026, 11, 26),
            "bancas": ["Banca 01", "Banca 02"],
            "link": LINK,
            "assinatura": "Cefor/Ifes",
            **mudancas,
        }
    )


def test_o_primeiro_aviso_diz_quanto_quando_e_onde_ver():
    assunto, corpo = compor()
    assert assunto == "Sua programação de entrevistas: Entrevista — Edital 28/2026"
    assert corpo.startswith("Olá, Ana Lima.\n\n")
    assert "14 entrevistas, de 25/11/2026 a 26/11/2026 (Banca 01, Banca 02)." in corpo
    assert LINK in corpo
    assert "A programação que vale é a do GPS" in corpo
    assert corpo.endswith("Cefor/Ifes — Seleções\nEsta mensagem é automática; não responda.")
    assert "mudou" not in assunto + corpo


def test_o_aviso_da_mudanca_diz_que_mudou_e_desde_quando():
    assunto, corpo = compor(avisada_em=date(2026, 11, 20))
    assert assunto.startswith("Sua programação de entrevistas mudou: ")
    assert "mudou depois do aviso de 20/11/2026. Agora: 14 entrevistas" in corpo


def test_uma_entrevista_e_um_dia_so_no_singular():
    _, corpo = compor(entrevistas=1, ultimo_dia=date(2026, 11, 25), bancas=["Banca 01"])
    assert "1 entrevista, em 25/11/2026 (Banca 01)." in corpo


def test_o_assunto_cabe_na_coluna_com_uma_etapa_de_nome_longo():
    assert len(compor(etapa="Entrevista " * 30)[0]) == 150


def test_a_funcao_nem_recebe_dado_de_candidato():
    """SC-2848: o que ela não recebe, não há como vazar."""
    assert set(inspect.signature(mensagem.compor).parameters) == {
        "nome",
        "etapa",
        "edital",
        "entrevistas",
        "primeiro_dia",
        "ultimo_dia",
        "bancas",
        "link",
        "assinatura",
        "avisada_em",
    }
