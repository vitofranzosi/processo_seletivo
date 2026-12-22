"""A pergunta sobre o município do candidato, na etapa Inscrição (205, US1)."""

import re

import pytest

from processo_seletivo.editais.application.residencia import OPERACAO
from processo_seletivo.interface.revisao import blocos
from processo_seletivo.interface.views import OPERACOES
from processo_seletivo.publicacoes.application.publish_edital import edital_snapshot
from tests.interface.test_compor_teto_de_inscricoes import (  # noqa: F401
    _url,
    elaboradora,
    em_elaboracao,
    formulario_da_etapa,
    reenviar,
)

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

SIM = {"solicita-municipio": "sim"}


def _secao(client, edital):
    corpo = client.get(_url(edital)).content.decode()
    inicio = corpo.index('<section aria-labelledby="inscricao-municipio"')
    return corpo[inicio : corpo.index("</section>", inicio)]


def test_nasce_com_nao_marcado_e_antes_do_requerimento(elaboradora, em_elaboracao):  # noqa: F811
    corpo = elaboradora.get(_url(em_elaboracao)).content.decode()

    assert formulario_da_etapa(elaboradora, em_elaboracao)["solicita-municipio"] == "nao"
    assert (
        corpo.index('id="inscricao-documentos"')
        < corpo.index('id="inscricao-municipio"')
        < corpo.index('id="inscricao-requerimento"')
    )


def test_uma_pergunta_duas_respostas_e_uma_linha_de_ajuda(elaboradora, em_elaboracao):  # noqa: F811
    """UX-2603, FR-10902: sem grau de obrigatoriedade e sem endereço completo."""
    secao = _secao(elaboradora, em_elaboracao)

    assert "Solicitar município e estado de residência do candidato?" in secao
    assert re.findall(r'type="(\w+)"', secao) == ["radio", "radio"]
    assert "<select" not in secao
    assert secao.split("<details")[0].count('class="ajuda"') == 1


def test_sim_fica_gravado_e_volta_marcado(elaboradora, em_elaboracao):  # noqa: F811
    resposta = reenviar(elaboradora, em_elaboracao, **SIM)

    em_elaboracao.refresh_from_db()
    assert resposta.status_code == 302, resposta.content
    assert em_elaboracao.solicita_municipio is True
    assert formulario_da_etapa(elaboradora, em_elaboracao)["solicita-municipio"] == "sim"


@pytest.mark.parametrize("etapa", ["cronograma", "conteudo", "inscricao"])
def test_regravar_as_etapas_nao_muda_a_escolha(elaboradora, em_elaboracao, etapa):  # noqa: F811
    reenviar(elaboradora, em_elaboracao, **SIM)

    reenviar(elaboradora, em_elaboracao, etapa)

    em_elaboracao.refresh_from_db()
    assert em_elaboracao.solicita_municipio is True


def test_o_envio_sem_o_campo_mantem_a_escolha(elaboradora, em_elaboracao):  # noqa: F811
    """A página aberta antes desta versão não desliga a pergunta sem que ninguém peça."""
    reenviar(elaboradora, em_elaboracao, **SIM)
    campos = formulario_da_etapa(elaboradora, em_elaboracao)
    del campos["solicita-municipio"]

    elaboradora.post(_url(em_elaboracao), campos)

    em_elaboracao.refresh_from_db()
    assert em_elaboracao.solicita_municipio is True


@pytest.mark.parametrize("momento", ["", "AT_CALL", "AT_ENROLLMENT"])
def test_a_escolha_vale_nos_tres_estados_do_requerimento(  # noqa: F811
    elaboradora,  # noqa: F811
    em_elaboracao,  # noqa: F811
    momento,
):
    """FR-10919, D-002: o que muda é de onde vem o dado, e não se ele pode ser pedido."""
    resposta = reenviar(
        elaboradora,
        em_elaboracao,
        **SIM,
        **{"requerimento-momento": momento, "requerimento-declaracao": "Declaro." * bool(momento)},
    )

    em_elaboracao.refresh_from_db()
    assert resposta.status_code == 302, resposta.content
    assert em_elaboracao.solicita_municipio is True
    assert "disabled" not in _secao(elaboradora, em_elaboracao)


def test_a_recusa_de_outro_campo_devolve_o_que_foi_marcado(  # noqa: F811
    elaboradora,  # noqa: F811
    em_elaboracao,  # noqa: F811
):
    resposta = reenviar(elaboradora, em_elaboracao, **SIM, **{"teto-inscricoes": "0"})

    corpo = resposta.content.decode()
    marcado = corpo[corpo.index('id="solicita-municipio-sim"') :].split(">")[0]
    em_elaboracao.refresh_from_db()
    assert resposta.status_code == 200
    assert "checked" in marcado
    assert em_elaboracao.solicita_municipio is False


def test_a_operacao_tem_rotulo_na_trilha():
    assert OPERACOES[OPERACAO] == "Alteração da pergunta sobre o município do candidato"


@pytest.mark.parametrize(
    ("campos", "esperado"),
    [
        ({}, "Não solicitados"),
        (SIM, "Solicitados na inscrição"),
        (
            {
                **SIM,
                "requerimento-momento": "AT_ENROLLMENT",
                "requerimento-declaracao": "Declaro.",
            },
            "Solicitados no Requerimento de Matrícula",
        ),
    ],
)
def test_a_revisao_diz_a_escolha_e_leva_de_volta(  # noqa: F811
    elaboradora,  # noqa: F811
    em_elaboracao,  # noqa: F811
    campos,
    esperado,
):
    reenviar(elaboradora, em_elaboracao, **campos)
    em_elaboracao.refresh_from_db()

    bloco = next(
        bloco
        for bloco in blocos(edital_snapshot(em_elaboracao))
        if bloco["titulo"] == "Município e estado do candidato"
    )

    assert bloco["etapa"] == "inscricao"
    assert bloco["itens"][0]["titulo"] == esperado
    corpo = elaboradora.get(_url(em_elaboracao, "revisao")).content.decode()
    assert esperado in corpo
