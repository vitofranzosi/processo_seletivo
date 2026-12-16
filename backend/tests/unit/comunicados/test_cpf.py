"""A detecção de CPF válido (192, FR-9461, FR-9462, SC-3205, T-009, D-005).

Determinístico: semente fixa. 1.000 CPFs com os dígitos verificadores certos, todos apontados; 1.000
com o último dígito errado, nenhum apontado; e nem CNPJ, nem telefone pontuado, nem data, nem onze
dígitos repetidos, nem pedaço de sequência maior.
"""

import random

import pytest

from processo_seletivo.comunicados.domain import nomes
from processo_seletivo.comunicados.domain.texto import cpfs, problemas
from processo_seletivo.inscricoes.domain.pessoais import cpf_valido

SEMENTE = 192


def _digitos_verificadores(base):
    numero = [int(d) for d in base]
    for tamanho in (9, 10):
        soma = sum(numero[i] * (tamanho + 1 - i) for i in range(tamanho))
        resto = (soma * 10) % 11
        numero.append(0 if resto == 10 else resto)
    return "".join(str(d) for d in numero)


def _validos(quantos):
    sorteio = random.Random(SEMENTE)
    gerados = []
    while len(gerados) < quantos:
        base = "".join(str(sorteio.randrange(10)) for _ in range(9))
        cpf = _digitos_verificadores(base)
        if cpf_valido(cpf):
            gerados.append(cpf)
    return gerados


def _formatado(cpf):
    return f"{cpf[:3]}.{cpf[3:6]}.{cpf[6:9]}-{cpf[9:]}"


def test_mil_validos_sao_todos_apontados():
    validos = _validos(1000)
    for indice, cpf in enumerate(validos):
        escrito = _formatado(cpf) if indice % 2 else cpf
        assert len(cpfs(f"O candidato {escrito} foi chamado.")) == 1, escrito


def test_mil_com_digito_errado_nenhum_e_apontado():
    for cpf in _validos(1000):
        errado = cpf[:10] + str((int(cpf[10]) + 1) % 10)
        assert cpfs(f"Número {_formatado(errado)} e {errado}.") == [], errado


@pytest.mark.parametrize(
    "texto",
    [
        "CNPJ 11.222.333/0001-81",
        "CNPJ 11222333000181",
        "Telefone (27) 99999-0000",
        "Telefone (27) 3357-7500",
        "Data 03/09/2026, às 19h",
        "Sequência 111.111.111-11 e 00000000000",
        "Processo 23147.001234/2026-98",
        "Protocolo 1529982247251 longo",
    ],
)
def test_nao_aponta_o_que_nao_e_cpf(texto):
    assert cpfs(texto) == []


def test_pedaco_de_sequencia_maior_nao_e_cpf():
    cpf = _validos(1)[0]

    assert cpfs(f"código 9{cpf}") == []
    assert cpfs(f"código {cpf}7") == []
    assert len(cpfs(f"código {cpf}.")) == 1


def test_o_aviso_nunca_contem_o_numero_inteiro():
    cpf = _validos(1)[0]
    achados = problemas("Título", f"linha um\nlinha dois {_formatado(cpf)}", None)

    com_cpf = [p for p in achados if p.codigo == nomes.COM_CPF]
    assert len(com_cpf) == 1
    assert com_cpf[0].linha == 2
    assert cpf not in com_cpf[0].mensagem
    assert _formatado(cpf) not in com_cpf[0].mensagem
    assert f"***.{cpf[3:6]}.{cpf[6:9]}-**" in com_cpf[0].mensagem


def test_o_cpf_no_titulo_e_no_motivo_tambem_e_apontado():
    cpf = _formatado(_validos(1)[0])

    campos = {p.campo for p in problemas(f"Aviso {cpf}", "texto", f"motivo longo {cpf}")}

    assert {"titulo", "motivo"} <= campos
