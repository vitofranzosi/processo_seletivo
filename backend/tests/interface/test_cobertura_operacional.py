"""A matriz de cobertura conferida (196, FR-9810, SC-3610, R-013).

Três sentidos: toda natureza que a derivação conhece está no registro; toda natureza do registro
existe na derivação; e toda linha da matriz da auditoria está coberta, fora com motivo, ou
pendente com motivo — nenhuma some em silêncio.
"""

from processo_seletivo.interface import centro as cc
from processo_seletivo.interface import cobertura

LINHAS_DA_MATRIZ = {str(n) for n in range(1, 90)} | {"67a", "72a", "80a", "80b", "80c"}


def test_toda_natureza_da_derivacao_esta_no_registro_e_vice_versa():
    assert set(cc.NATUREZAS_CONHECIDAS) == set(cobertura.DA_DERIVACAO), (
        "natureza nova na derivação sem linha na matriz de cobertura (196, FR-9810): "
        f"{set(cc.NATUREZAS_CONHECIDAS) ^ set(cobertura.DA_DERIVACAO)}"
    )


def test_toda_linha_da_matriz_esta_coberta_fora_ou_pendente_com_motivo():
    cobertas = {
        linha
        for registro in (cobertura.DA_DERIVACAO, cobertura.DA_PAGINA)
        for entrada in registro.values()
        for linha in entrada.linhas
    }
    decididas = cobertas | set(cobertura.FORA) | set(cobertura.PENDENTES)
    assert LINHAS_DA_MATRIZ - decididas == set(), sorted(LINHAS_DA_MATRIZ - decididas, key=str)
    assert decididas - LINHAS_DA_MATRIZ == set()
    assert not (set(cobertura.FORA) & cobertas), "linha dita fora e coberta ao mesmo tempo"
    assert not (set(cobertura.PENDENTES) & cobertas), "linha pendente e coberta ao mesmo tempo"
    assert all(motivo for motivo in [*cobertura.FORA.values(), *cobertura.PENDENTES.values()])


def test_as_naturezas_da_pagina_sao_as_que_ela_emite():
    from processo_seletivo.interface import atividades

    emitidas = {"coincidencia_cpf", "edital", "retificacao", "recursos", "comunicado"} | {
        f"processo_{chave}" for chave in ("comissao", "encerrar")
    }
    assert set(cobertura.DA_PAGINA) == emitidas
    assert atividades.linhas_do_processo is not None


def test_as_linhas_autorizadas_em_18_12_sairam_das_pendentes():
    """Alocar membros à Etapa (9) e o comunicado em rascunho (87), autorizadas em 18/12."""
    assert "9" in cobertura.DA_DERIVACAO["alocar"].linhas
    assert "87" in cobertura.DA_PAGINA["comunicado"].linhas
    assert not {"9", "87"} & set(cobertura.PENDENTES)
