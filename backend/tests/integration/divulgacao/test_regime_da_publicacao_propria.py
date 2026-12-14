"""A Retificação não muda o regime da Etapa depois de ato dependente (185, FR-8713, SC-3027).

O regime decide de onde sai o prazo de recurso do resultado da Etapa — da preliminar dela ou da
publicação do marco — e se a classificação espera a definitiva. Mudá-lo depois de um ato apoiado no
vigente substituiria a regra que o regeu (D-003). A recusa nomeia o ato; sem ato, a mudança passa.

A conferência é chamada direto sobre o conteúdo base e o conteúdo retificado, como `retificacoes.py`
a chama na gravação e na publicação do ato.
"""

import copy

import pytest

from processo_seletivo.publicacoes.application.retificacoes import (
    _recusar_mudanca_de_regime_com_ato_dependente,
)
from processo_seletivo.publicacoes.application.selectors import effective_version
from processo_seletivo.shared.api.problems import DomainError
from tests.fixtures.divulgacao import emitir, montar_marco, pontuar, publicar_o_ato

pytestmark = [pytest.mark.integration, pytest.mark.django_db]


def _base_e_ligada(cenario):
    """O conteúdo vigente e a cópia em que a Etapa do marco passa a ter publicação própria."""
    base = effective_version(edital_id=cenario["edital"].id).content
    retificado = copy.deepcopy(base)
    etapa = next(item for item in retificado["stages"] if str(item["id"]) == str(cenario["etapa"]))
    etapa["ownResultPublication"] = True
    return base, retificado


@pytest.fixture
def com_marco(gestor, api_client, manager_headers, process_payload):
    cenario = montar_marco(
        gestor, api_client, manager_headers, process_payload, seed=185, codigo="1851"
    )
    cenario["inscricoes"] = pontuar(
        cenario, gestor, ["90.0000", "70.0000"], primeiro=1851, sufixo="51"
    )
    return cenario


def test_sem_ato_dependente_a_mudanca_de_regime_passa(com_marco):
    """SC-3027: a Etapa avaliada, mas sem nada divulgado nem emitido, ainda pode mudar."""
    base, retificado = _base_e_ligada(com_marco)

    _recusar_mudanca_de_regime_com_ato_dependente(com_marco["edital"], base, retificado)


def test_ligar_depois_da_ordem_emitida_e_recusado(com_marco, gestor):
    emitir(com_marco, gestor, chave="emitir-185-regime")
    base, retificado = _base_e_ligada(com_marco)

    with pytest.raises(DomainError) as recusa:
        _recusar_mudanca_de_regime_com_ato_dependente(com_marco["edital"], base, retificado)

    assert recusa.value.code == "regime_da_etapa_com_ato_dependente"
    assert "ordem de classificação emitida" in recusa.value.detail
    assert "Ligar a publicação própria" in recusa.value.detail


def test_ligar_depois_do_resultado_do_marco_divulgado_e_recusado(com_marco, gestor):
    """FR-8713: o resultado já saiu pela publicação do marco, com o prazo de recurso dela."""
    com_marco["ato"] = emitir(com_marco, gestor, chave="emitir-185-divulgado")
    publicar_o_ato(com_marco, chave="publicar-185-divulgado")
    base, retificado = _base_e_ligada(com_marco)

    with pytest.raises(DomainError) as recusa:
        _recusar_mudanca_de_regime_com_ato_dependente(com_marco["edital"], base, retificado)

    assert "resultado divulgado pela publicação de um marco" in recusa.value.detail


def test_mudar_outra_coisa_da_etapa_nao_e_mudar_o_regime(com_marco, gestor):
    """A conferência só olha a declaração: retificar o nome depois da ordem continua admitido."""
    emitir(com_marco, gestor, chave="emitir-185-nome")
    base = effective_version(edital_id=com_marco["edital"].id).content
    retificado = copy.deepcopy(base)
    retificado["stages"][0]["name"] = "Prova escrita (retificada)"

    _recusar_mudanca_de_regime_com_ato_dependente(com_marco["edital"], base, retificado)


def test_a_conferencia_da_tela_ja_recusa_a_mudanca_de_regime(com_marco, gestor):
    """A recusa aparece em "Ver o que vai mudar", e não só ao criar a Retificação (FR-8713)."""
    from processo_seletivo.interface.views import _recusar_mudanca_de_regime

    emitir(com_marco, gestor, chave="emitir-185-conferencia")
    base = effective_version(edital_id=com_marco["edital"].id).content
    ligar = {
        "targetPath": f"/stages/id={com_marco['etapa']}/ownResultPublication",
        "operation": "REPLACE",
        "newValue": True,
    }

    with pytest.raises(DomainError, match="ordem de classificação emitida"):
        _recusar_mudanca_de_regime(com_marco["edital"], base, [ligar])
