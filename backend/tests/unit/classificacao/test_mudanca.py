"""O que mudou entre duas leituras da mesma lista (229, FR-13100, FR-13101)."""

from decimal import Decimal

from processo_seletivo.classificacao.domain.mudanca import ENTRA, SAI, comparar, quem_passou


def ordem(**pessoas):
    return {
        nome: (posicao, None if nota is None else Decimal(nota))
        for nome, (posicao, nota) in pessoas.items()
    }


ANTES = ordem(ana=(1, "9"), bia=(2, "8"), caio=(3, "7"), davi=(None, None))


def test_a_nota_que_entra_nomeia_quem_mudou_e_conta_quem_foi_empurrado():
    agora = ordem(ana=(1, "9"), davi=(2, "8.5"), bia=(3, "8"), caio=(4, "7"))

    lido = comparar(ANTES, agora, ate_antes=2, ate_agora=2)

    assert [(p["id"], p["lado"], p["propria"]) for p in lido["pessoas"]] == [
        ("davi", ENTRA, True),
        ("bia", SAI, False),
    ]
    assert lido["so_de_posicao"] == 1, "Caio só desceu, e não estava na faixa"
    assert quem_passou("bia", ANTES, agora) == ({"davi"}, set())


def test_sem_faixa_nas_duas_leituras_nao_ha_lado():
    agora = ordem(ana=(1, "9"), davi=(2, "8.5"), bia=(3, "8"), caio=(4, "7"))

    lido = comparar(ANTES, agora, ate_antes=None, ate_agora=2)

    assert [(p["id"], p["lado"]) for p in lido["pessoas"]] == [("davi", None)]


def test_quem_sai_do_calculo_e_quem_entra_no_lugar():
    agora = ordem(bia=(1, "8"), caio=(2, "7"), davi=(None, None))

    lido = comparar(ANTES, agora, ate_antes=2, ate_agora=2)

    assert [(p["id"], p["lado"], p["agora"]) for p in lido["pessoas"]] == [
        ("caio", ENTRA, (2, Decimal("7"))),
        ("ana", SAI, None),
    ]
    assert quem_passou("caio", ANTES, agora) == (set(), {"ana"})


def test_a_mesma_leitura_nao_muda_nada():
    assert comparar(ANTES, dict(ANTES), ate_antes=2, ate_agora=2) == {
        "pessoas": [],
        "so_de_posicao": 0,
    }


def test_a_mesma_nota_escrita_com_outras_casas_e_a_mesma():
    assert not comparar(ordem(ana=(1, "9.00")), ordem(ana=(1, "9.0000")))["pessoas"]
