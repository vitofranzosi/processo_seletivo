"""A conta da reprogramação, sem banco (244, FR-14605 a FR-14607, FR-14610, FR-14613 a FR-14615)."""

from datetime import date, datetime

import pytest

from processo_seletivo.editais.domain import reprogramacao as regra
from processo_seletivo.shared.tempo import ZONA


def instante(texto):
    return datetime.fromisoformat(texto).replace(tzinfo=ZONA)


def evento(identidade, inicio, termino=None, **extra):
    return {
        "id": identidade,
        "type": "EVENTO",
        "description": identidade,
        "startAt": instante(inicio),
        "endAt": instante(termino) if termino else None,
        "location": "Sala 1",
        **extra,
    }


CRONOGRAMA = [
    evento("publicacao", "2025-12-01T08:00"),
    evento("inscricoes", "2025-12-01T08:00", "2026-01-11T23:59", isRegistrationPeriod=True),
    evento("recurso", "2026-01-19T00:00", "2026-01-21T23:59"),
    evento("aulas", "2026-02-24T19:30"),
]


def test_todos_andam_os_mesmos_dias_e_guardam_a_hora():
    datas = regra.calcular(CRONOGRAMA, de=date(2025, 12, 1), para=date(2027, 3, 1))
    novos = regra.com_as_datas(CRONOGRAMA, datas)
    assert [(n["startAt"] - a["startAt"]).days for n, a in zip(novos, CRONOGRAMA, strict=True)] == (
        [455] * 4
    )
    assert novos[1]["endAt"] == instante("2027-04-11T23:59")
    assert novos[3]["startAt"] == instante("2027-05-25T19:30")
    assert novos[0]["endAt"] is None


def test_so_as_datas_mudam():
    datas = regra.calcular(CRONOGRAMA, de=date(2025, 12, 1), para=date(2027, 3, 1))
    for novo, antigo in zip(regra.com_as_datas(CRONOGRAMA, datas), CRONOGRAMA, strict=True):
        assert novo.keys() == antigo.keys()
        assert {c for c in novo if novo[c] != antigo[c]} <= {"startAt", "endAt"}


def test_a_mesma_data_devolve_o_proprio_instante():
    novos = regra.com_as_datas(CRONOGRAMA, regra.atuais(CRONOGRAMA))
    assert novos == CRONOGRAMA


def test_atravessar_o_29_de_fevereiro_conta_dias():
    linhas = [evento("a", "2027-02-27T10:00"), evento("b", "2027-03-02T10:00")]
    datas = regra.calcular(linhas, de=date(2027, 2, 27), para=date(2028, 2, 27))
    assert datas["b"][0] == date(2028, 3, 1)


def test_a_partida_e_a_inscricao_ou_o_primeiro_a_comecar():
    assert regra.partida(CRONOGRAMA)["id"] == "inscricoes"
    sem_marca = [evento("depois", "2027-05-01T08:00"), evento("antes", "2027-04-01T08:00")]
    assert regra.partida(sem_marca)["id"] == "antes"


def test_o_ano_errado_e_suspeito_e_so_ele():
    """O 28/2026, como o PDF o escreve: a abertura e o resultado dos recursos com o ano de 2025."""
    linhas = [
        evento("publicacao", "2026-04-07T08:00"),
        evento("inscricoes", "2025-04-07T08:00", "2026-05-06T23:59", isRegistrationPeriod=True),
        evento("situacao", "2026-05-08T08:00"),
        evento("recurso", "2026-06-08T08:00", "2026-06-10T23:59"),
        evento("resultado", "2025-06-12T08:00"),
        evento("convocacao", "2026-06-12T08:00"),
    ]
    assert regra.partida_suspeita(linhas)
    assert regra.distantes([regra.dia(e["startAt"]) for e in linhas]) == {1, 4}


@pytest.mark.parametrize("quantos", [1, 2, 4])
def test_o_cronograma_comum_nao_e_suspeito(quantos):
    assert not regra.partida_suspeita(CRONOGRAMA[:quantos])


def test_a_correcao_vale_para_a_conta_e_nao_mexe_no_termino():
    linhas = [
        evento("publicacao", "2026-04-07T08:00"),
        evento("inscricoes", "2025-04-07T08:00", "2026-05-06T23:59", isRegistrationPeriod=True),
    ]
    datas = regra.calcular(linhas, de=date(2026, 4, 7), para=date(2027, 4, 6))
    assert datas["inscricoes"] == (date(2027, 4, 6), date(2027, 5, 5))
    assert datas["publicacao"] == (date(2027, 4, 6), None)


def test_o_que_impede_de_gravar():
    periodo, pontual = CRONOGRAMA[1], CRONOGRAMA[0]
    dia = date(2027, 3, 1)
    assert regra.problema(periodo, dia, dia) == ""
    assert "antes do início" in regra.problema(periodo, dia, date(2027, 2, 28))
    assert "2000 e 2100" in regra.problema(periodo, dia, None)
    assert "2000 e 2100" in regra.problema(pontual, date(1999, 1, 1), None)
    assert regra.problema(pontual, dia, None) == ""
    # No mesmo dia, a hora decide: o término às 08h de um Evento que começa às 23h59.
    invertido = evento("x", "2027-03-01T23:59", "2027-03-02T08:00")
    assert "antes do início" in regra.problema(invertido, dia, dia)


def test_as_marcas_dizem_e_nao_impedem():
    marcas = regra.marcas(
        date(2026, 12, 26), date(2026, 12, 27), hoje=date(2026, 12, 29), ano=2027, distante=True
    )
    assert marcas == [
        "antes de hoje",
        "começa no sábado",
        "termina no domingo",
        "fora de 2027",
        "longe dos Eventos vizinhos",
    ]
    assert regra.marcas(date(2027, 3, 1), None, hoje=date(2026, 12, 29), ano=2027) == []


@pytest.mark.parametrize("ano", [1, 9999])
def test_a_conta_que_sai_do_calendario_nomeia_o_evento(ano):
    linhas = [
        evento("inscricoes", "2025-12-01T08:00", isRegistrationPeriod=True),
        evento("longe", f"{ano:04d}-06-15T08:00"),
    ]
    para = date(2024, 1, 1) if ano == 1 else date(2027, 1, 1)
    with pytest.raises(regra.ForaDoCalendario) as recusa:
        regra.calcular(linhas, de=date(2025, 12, 1), para=para)
    assert recusa.value.evento["id"] == "longe"
