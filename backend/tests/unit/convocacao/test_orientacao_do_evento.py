"""O local e o início que vêm do Evento do prazo (214, FR-11872, CA-F4)."""

from datetime import datetime
from types import SimpleNamespace
from zoneinfo import ZoneInfo

from processo_seletivo.convocacao.application import orientacao as o
from processo_seletivo.convocacao.domain.orientacao import NADA_A_FAZER, PRESENCIAL, Orientacao

FUSO = ZoneInfo("America/Sao_Paulo")
VERSAO = SimpleNamespace(
    content={
        "schedule": [
            {
                "id": "a",
                "type": "MATRICULA",
                "description": "Entrega de documentos",
                "location": "Secretaria",
                "startAt": "2026-12-28T12:00:30+00:00",
            },
            {"id": "b", "type": "OUTRO", "description": "Prazo sem lugar", "location": ""},
        ]
    }
)
ENTREGA, SEM_LUGAR = o.do_evento(VERSAO, "a"), o.do_evento(VERSAO, "b")
INICIO = datetime(2026, 12, 28, 9, tzinfo=FUSO)


def test_o_evento_traz_o_lugar_e_o_inicio_sem_segundos():
    assert ENTREGA == {"rotulo": "Entrega de documentos", "local": "Secretaria", "inicio": INICIO}
    assert o.do_evento(VERSAO, "") is None and o.do_evento(VERSAO, "outro") is None


def test_preenche_o_que_esta_em_branco_e_nao_marca_o_tipo():
    """O Cronograma diz onde e quando, e não que a pessoa precisa ir."""
    preenchida = o.com_o_evento(Orientacao(), ENTREGA)
    assert (preenchida.tipo, preenchida.local, preenchida.inicio) == ("", "Secretaria", INICIO)


def test_o_que_a_pessoa_escreveu_fica():
    digitada = Orientacao(tipo=PRESENCIAL, local="Sala 12", inicio=INICIO.replace(hour=14))
    assert o.com_o_evento(digitada, ENTREGA, antes=ENTREGA) == digitada
    assert o.difere_do_evento(digitada, ENTREGA) == [
        "Secretaria",
        "a partir de 28/12/2026 às 09h00",
    ]


def test_trocado_o_evento_o_que_veio_do_antigo_sai():
    do_antigo = Orientacao(tipo=PRESENCIAL, local="Secretaria", inicio=INICIO, horario="9h")
    trocada = o.com_o_evento(do_antigo, SEM_LUGAR, antes=ENTREGA)
    assert (trocada.local, trocada.inicio, trocada.horario) == ("", None, "9h")
    sem_evento = o.com_o_evento(do_antigo, None, antes=ENTREGA)
    assert (sem_evento.local, sem_evento.inicio) == ("", None)


def test_nada_a_fazer_nao_difere_de_nada():
    assert o.difere_do_evento(Orientacao(tipo=NADA_A_FAZER), ENTREGA) == []
