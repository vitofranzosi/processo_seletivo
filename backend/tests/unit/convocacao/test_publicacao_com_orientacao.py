"""A relação publicada com a orientação, e a de antes sem ela (214, FR-11876, FR-11891, D-010)."""

from datetime import UTC, datetime

from processo_seletivo.convocacao.domain import orientacao as da_orientacao
from processo_seletivo.convocacao.domain import publicacao as dominio

VENCIMENTO = datetime(2026, 12, 30, 20, tzinfo=UTC)
PRESENCIAL = da_orientacao.para_o_publico(
    da_orientacao.Orientacao(tipo="PRESENCIAL", local="Secretaria", horario="das 9h às 12h")
)
NADA = da_orientacao.para_o_publico(da_orientacao.Orientacao(tipo="NADA_A_FAZER"))


def linha(protocolo, orientacao=None, vencimento=VENCIMENTO):
    return {
        "chave": "ampla",
        "ordem": 0,
        "perfil": "Professor",
        "lista": "Ampla concorrência",
        "marco": "Resultado",
        "efeito": dominio.CONVOCA,
        "canal": "",
        "vencimento": vencimento,
        "nome": "Ana",
        "protocolo": protocolo,
        "corrige": None,
        "orientacao": orientacao,
    }


def test_cada_orientacao_e_um_grupo_e_o_marco_nao_entra_por_isso():
    grupos = dominio.compor_grupos([linha("1", PRESENCIAL), linha("2", NADA), linha("3", NADA)])
    assert [len(g["pessoas"]) for g in grupos] == [1, 2]
    assert [g["marco"] for g in grupos] == ["", ""]


def test_o_grupo_diz_como_atender():
    [grupo] = dominio.compor_grupos([linha("1", PRESENCIAL)])
    lido = dominio.como_atender(grupo)
    assert lido["titulo"] == "Comparecer pessoalmente"
    assert lido["linhas"] == (
        ("Quando", "Até 30/12/2026, às 17h00. Atendimento: das 9h às 12h."),
        ("Onde", "Secretaria"),
    )


def test_com_prazos_diferentes_o_grupo_nao_escolhe_um():
    outro = datetime(2026, 12, 31, 20, tzinfo=UTC)
    [grupo] = dominio.compor_grupos([linha("1", PRESENCIAL), linha("2", PRESENCIAL, outro)])
    assert dominio.como_atender(grupo)["linhas"][0] == ("Quando", "Atendimento: das 9h às 12h.")


def test_nada_a_fazer_fala_das_pessoas_e_nao_de_voce():
    [grupo] = dominio.compor_grupos([linha("1", NADA)])
    assert dominio.como_atender(grupo) == {
        "nada": True,
        "titulo": dominio.NADA_A_FAZER,
        "linhas": (),
    }


def test_o_conteudo_da_versao_1_se_le_sem_orientacao():
    """FR-11891: a chave não existia, e os bytes não mudam."""
    [grupo] = dominio.compor_grupos([linha("1")])
    grupo.pop("orientacao")
    assert dominio.como_atender(grupo) is None
