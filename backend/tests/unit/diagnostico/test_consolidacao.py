"""O veredito e as capacidades, por tabela de casos (222, FR-12447 a FR-12452, SC-6006).

A regra tem quatro degraus e uma ordem. Cada linha abaixo é uma combinação de situações e o
veredito que a spec lhe dá; a que mais importa é a primeira, a do parecer de 24/12/2026: uma falha
crítica entre trinta verificações bem-sucedidas.
"""

import pytest

from processo_seletivo.diagnostico.domain import consolidacao, nomes

C, IM, F = nomes.CRITICA, nomes.IMPORTANTE, nomes.INFORMATIVA
OK, AT, FA = nomes.OPERACIONAL, nomes.ATENCAO, nomes.FALHA
NC, NA, NV = nomes.NAO_CONFIGURADO, nomes.NAO_SE_APLICA, nomes.NAO_VERIFICADO


def _itens(*pares):
    return [
        (f"v{indice}", criticidade, situacao)
        for indice, (criticidade, situacao) in enumerate(pares)
    ]


TRINTA_BOAS = [(C, OK)] * 15 + [(IM, OK)] * 10 + [(F, OK)] * 5

CASOS = [
    # --- 1. comprometido: alguma crítica em falha, e mais nada importa
    ("uma falha crítica entre trinta boas", [*TRINTA_BOAS, (C, FA)], nomes.COMPROMETIDO),
    ("só uma crítica, em falha", [(C, FA)], nomes.COMPROMETIDO),
    ("crítica em falha vence crítica não verificada", [(C, NV), (C, FA)], nomes.COMPROMETIDO),
    ("crítica em falha vence crítica não configurada", [(C, NC), (C, FA)], nomes.COMPROMETIDO),
    (
        "crítica em falha com tudo o mais em atenção",
        [(C, FA), (IM, AT), (F, AT)],
        nomes.COMPROMETIDO,
    ),
    ("duas críticas em falha", [(C, FA), (C, FA), (C, OK)], nomes.COMPROMETIDO),
    ("crítica em falha e opcional que não se aplica", [(C, FA), (C, NA)], nomes.COMPROMETIDO),
    # --- 2. não comprovado: nenhuma crítica falha, alguma crítica sem evidência
    ("crítica não verificada entre trinta boas", [*TRINTA_BOAS, (C, NV)], nomes.NAO_COMPROVADO),
    ("crítica não configurada entre trinta boas", [*TRINTA_BOAS, (C, NC)], nomes.NAO_COMPROVADO),
    ("crítica não verificada vence importante em falha", [(C, NV), (IM, FA)], nomes.NAO_COMPROVADO),
    ("crítica não verificada vence atenção", [(C, NV), (C, AT)], nomes.NAO_COMPROVADO),
    ("todas as críticas não verificadas", [(C, NV), (C, NV)], nomes.NAO_COMPROVADO),
    ("crítica não configurada e informativa em falha", [(C, NC), (F, FA)], nomes.NAO_COMPROVADO),
    # --- 3. pronto com ressalvas: críticas todas boas, e alguma ressalva
    ("crítica em atenção", [(C, AT), (C, OK)], nomes.PRONTO_COM_RESSALVAS),
    ("importante em atenção", [(C, OK), (IM, AT)], nomes.PRONTO_COM_RESSALVAS),
    ("informativa em atenção", [(C, OK), (F, AT)], nomes.PRONTO_COM_RESSALVAS),
    ("importante em falha", [(C, OK), (IM, FA)], nomes.PRONTO_COM_RESSALVAS),
    ("informativa em falha", [(C, OK), (F, FA)], nomes.PRONTO_COM_RESSALVAS),
    ("importante não verificada", [(C, OK), (IM, NV)], nomes.PRONTO_COM_RESSALVAS),
    ("informativa não verificada", [(C, OK), (F, NV)], nomes.PRONTO_COM_RESSALVAS),
    ("importante não configurada", [(C, OK), (IM, NC)], nomes.PRONTO_COM_RESSALVAS),
    ("só importantes, todas em falha", [(IM, FA), (IM, FA)], nomes.PRONTO_COM_RESSALVAS),
    ("uma atenção entre trinta boas", [*TRINTA_BOAS, (IM, AT)], nomes.PRONTO_COM_RESSALVAS),
    # --- 4. pronto: nada pesa
    ("trinta boas", TRINTA_BOAS, nomes.PRONTO),
    ("uma crítica boa", [(C, OK)], nomes.PRONTO),
    ("boas e opcionais que não se aplicam", [(C, OK), (C, NA), (IM, NA), (F, NA)], nomes.PRONTO),
    ("tudo não se aplica", [(C, NA), (IM, NA)], nomes.PRONTO),
    ("nenhuma verificação", [], nomes.PRONTO),
    # --- "não se aplica" não pesa em nenhum degrau
    ("não se aplica ao lado de atenção", [(C, NA), (IM, AT)], nomes.PRONTO_COM_RESSALVAS),
    ("não se aplica ao lado de crítica não verificada", [(IM, NA), (C, NV)], nomes.NAO_COMPROVADO),
    ("crítica que não se aplica não é falta de evidência", [(C, NA), (C, OK)], nomes.PRONTO),
]


def test_a_tabela_tem_ao_menos_trinta_combinacoes():
    assert len(CASOS) >= 30


@pytest.mark.parametrize(("caso", "pares", "esperado"), CASOS, ids=[caso[0] for caso in CASOS])
def test_o_veredito_segue_a_regra(caso, pares, esperado):
    assert consolidacao.concluir(_itens(*pares)).veredito == esperado


def test_a_quantidade_nao_entra_na_regra():
    """FR-12448: mil boas e uma crítica em falha dão o mesmo que uma crítica em falha."""
    muitas = _itens(*([(C, OK)] * 1000), (C, FA))
    assert consolidacao.concluir(muitas).veredito == nomes.COMPROMETIDO


def test_o_veredito_diz_quais_verificacoes_pesaram():
    itens = [("a", C, OK), ("b", C, FA), ("c", C, NV), ("d", IM, AT)]
    conclusao = consolidacao.concluir(itens)
    assert conclusao.veredito == nomes.COMPROMETIDO
    # Só as que decidiram: a não verificada e a atenção existem, e não foram elas.
    assert conclusao.pesam == ("b",)
    assert consolidacao.concluir([("a", C, OK), ("c", C, NV), ("d", IM, AT)]).pesam == ("c",)
    assert consolidacao.concluir([("a", C, OK), ("d", IM, AT), ("e", F, NV)]).pesam == ("d", "e")
    assert consolidacao.concluir([("a", C, OK)]).pesam == ()


def test_a_capacidade_olha_so_para_as_verificacoes_de_que_depende():
    """FR-12450: a falha de uma verificação não contamina a capacidade que não depende dela."""
    itens = [("banco", C, OK), ("despacho", C, FA), ("backup", C, NV), ("cep", IM, AT)]
    dependencias = [
        ("inscricao", ("banco", "cep")),
        ("convocacao", ("banco", "despacho")),
        ("recuperacao", ("backup",)),
        ("acesso", ("banco",)),
    ]
    resultado = {c["codigo"]: c for c in consolidacao.capacidades(itens, dependencias)}
    assert resultado["inscricao"]["situacao"] == nomes.CAPACIDADE_ATENCAO
    assert resultado["convocacao"]["situacao"] == nomes.CAPACIDADE_COMPROMETIDA
    assert resultado["convocacao"]["pesam"] == ["despacho"]
    assert resultado["recuperacao"]["situacao"] == nomes.CAPACIDADE_NAO_COMPROVADA
    assert resultado["acesso"]["situacao"] == nomes.CAPACIDADE_OPERACIONAL


def test_a_capacidade_ignora_a_verificacao_que_o_conjunto_nao_executou():
    """FR-12415: na contínua, a amostra de integridade não existe, e não vira falta de evidência."""
    dependencias = [("submissao", ("arquivos", "integridade"))]
    resultado = consolidacao.capacidades([("arquivos", C, OK)], dependencias)
    assert resultado[0]["situacao"] == nomes.CAPACIDADE_OPERACIONAL


def test_as_capacidades_saem_na_ordem_das_dependencias():
    dependencias = [("b", ()), ("a", ()), ("c", ())]
    assert [c["codigo"] for c in consolidacao.capacidades([], dependencias)] == ["b", "a", "c"]
