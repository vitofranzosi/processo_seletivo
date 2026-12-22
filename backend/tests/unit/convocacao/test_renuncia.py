"""A situação da renúncia, a admissão e a declaração, sem banco (208, D-010, D-012, D-019)."""

from datetime import date

import pytest

from processo_seletivo.convocacao.domain import renuncia as dominio

HOJE = date(2027, 1, 10)
ADULTA = date(1990, 5, 20)


def motivo(**mudado):
    base = {
        "ligada": True,
        "estados": [dominio.EM_ABERTO],
        "ha_renuncia_valida": False,
        "processo_final": False,
        "nascimento": ADULTA,
        "hoje": HOJE,
    }
    return dominio.motivo_da_recusa(**{**base, **mudado})


@pytest.mark.parametrize(
    ("fatos", "esperada"),
    [
        ((False, False, False), dominio.A_ESPERA),
        ((False, False, True), dominio.SEM_REGISTRO),
        ((False, True, False), dominio.REGISTRADA),
        # O encerramento do Processo depois do registro não muda o que a pessoa lê.
        ((False, True, True), dominio.REGISTRADA),
        ((True, False, True), dominio.SEM_EFEITO),
    ],
)
def test_a_situacao_deriva_dos_fatos(fatos, esperada):
    sem_efeito, registrada, final = fatos

    assert (
        dominio.situacao(tornada_sem_efeito=sem_efeito, registrada=registrada, processo_final=final)
        == esperada
    )


def test_com_convocacao_em_aberto_a_renuncia_e_admitida():
    assert motivo() == ""
    assert motivo(estados=[dominio.EM_ABERTO, dominio.EM_ABERTO]) == ""


def test_quem_aceitou_renuncia_ate_os_dados_sairem_para_o_setor():
    """FR-11212: a saída só conta quando há aceite antes dela."""
    aceito = [dominio.COM_INCLUSAO, dominio.EM_ABERTO]
    assert motivo(estados=aceito) == ""
    assert motivo(estados=aceito, saiu_depois_do_aceite=True) == dominio.DEPOIS_DA_PASSAGEM
    assert dominio.DEPOIS_DA_PASSAGEM in dominio.ORIENTAM_AO_ATENDIMENTO


@pytest.mark.parametrize(
    ("mudado", "esperado"),
    [
        ({"ligada": False}, dominio.DESLIGADA),
        ({"estados": []}, dominio.SEM_CONVOCACAO),
        ({"ha_renuncia_valida": True}, dominio.RENUNCIA_EXISTENTE),
        ({"processo_final": True}, dominio.PROCESSO_ENCERRADO),
        ({"nascimento": date(2010, 1, 1)}, dominio.MENOR_DE_IDADE),
    ],
)
def test_cada_motivo_isolado(mudado, esperado):
    assert motivo(**mudado) == esperado


def test_quem_ja_renunciou_le_a_renuncia_antes_de_qualquer_outro_motivo():
    """A chave desligada e o Processo encerrado não apagam o que ela já fez (FR-11283)."""
    assert (
        motivo(ha_renuncia_valida=True, ligada=False, processo_final=True, estados=[])
        == dominio.RENUNCIA_EXISTENTE
    )


@pytest.mark.parametrize(
    ("nascimento", "menor"),
    [
        (date(2009, 1, 11), True),  # faz 18 amanhã
        (date(2009, 1, 10), False),  # faz 18 hoje
        (date(2009, 1, 9), False),
        (date(2008, 2, 29), False),
        # Sem a data, não se recusa: as inscrições anteriores à `180` não a têm.
        (None, False),
    ],
)
def test_a_maioridade_se_mede_no_dia_do_ato(nascimento, menor):
    assert dominio.e_menor(nascimento, HOJE) is menor


def test_nascida_em_29_de_fevereiro_faz_18_no_primeiro_de_marco():
    nascimento = date(2008, 2, 29)

    assert dominio.e_menor(nascimento, date(2026, 2, 28))
    assert not dominio.e_menor(nascimento, date(2026, 3, 1))


def test_a_declaracao_nomeia_o_curso_o_edital_e_o_alcance():
    frase = dominio.declaracao(curso="Técnico em Informática", edital="01/2027")

    assert "Técnico em Informática do Edital 01/2027" in frase
    assert "todas as listas desta inscrição" in frase
    assert "não poderei desfazer" in frase
