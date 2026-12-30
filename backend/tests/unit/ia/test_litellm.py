"""O adaptador do LiteLLM (252, FR-15607, FR-15608)."""

import pytest

from processo_seletivo.ia.domain import falhas
from processo_seletivo.ia.domain.falhas import FalhaDoServico
from processo_seletivo.ia.infrastructure import litellm as adaptador
from tests.fixtures.servico_de_ia import CHAVE
from tests.unit.ia.test_transporte import MENSAGENS, PARAMETROS


def _conversar(simulado, **opcoes):
    return adaptador.conversar(
        simulado.endereco,
        CHAVE,
        "conversa-27b",
        MENSAGENS,
        {"type": "object"},
        PARAMETROS,
        tempo_limite=5,
        **opcoes,
    )


def test_o_pedido_leva_as_tres_recusas_e_os_parametros(litellm):
    _conversar(litellm)
    (corpo,) = litellm.conversas
    assert corpo["disable_fallbacks"] is True
    assert corpo["cache"] == {"no-cache": True, "no-store": True}
    assert corpo["no-log"] is True
    assert corpo["stream"] is False
    assert (corpo["temperature"], corpo["top_p"], corpo["seed"]) == (0.2, 0.9, 7)
    assert corpo["max_tokens"] == 2048
    assert corpo["response_format"]["json_schema"]["strict"] is True
    assert litellm.autorizacoes == [f"Bearer {CHAVE}"]
    assert CHAVE not in str(corpo)


def test_quem_respondeu_vem_dos_cabecalhos_e_nao_do_modelo(litellm):
    litellm.instalacao = "inst-z"
    litellm.substitutos = 1
    devolucao = _conversar(litellm)
    # O nome é sempre o pedido: comparar por ele não acusaria a troca.
    assert devolucao.modelo == "conversa-27b"
    assert devolucao.instalacao == "inst-z"
    assert devolucao.servidor == "gpu-exemplo.ifes.edu.br"
    assert devolucao.substitutos == 1


def test_sem_os_cabecalhos_a_identificacao_fica_vazia(litellm):
    litellm.instalacao = litellm.servidor_do_modelo = None
    devolucao = _conversar(litellm)
    assert (devolucao.instalacao, devolucao.servidor, devolucao.substitutos) == ("", "", 0)


def test_cada_jeito_de_desligar_o_raciocinio_acrescenta_so_o_seu_campo(litellm):
    base = set(adaptador.corpo("m", [], {}, PARAMETROS))
    assert set(adaptador.corpo("m", [], {}, PARAMETROS, raciocinio="molde")) - base == {
        "chat_template_kwargs"
    }
    assert set(adaptador.corpo("m", [], {}, PARAMETROS, raciocinio="esforco")) - base == {
        "reasoning_effort"
    }


def test_a_lista_traz_o_contexto_e_separa_o_que_nao_conversa(litellm):
    modelos = {m.nome: m for m in adaptador.listar(litellm.endereco, CHAVE, tempo_limite=5)}
    assert modelos["conversa-27b"].contexto == 32768
    assert modelos["conversa-27b"].instalacoes == ("inst-a",)
    assert modelos["conversa-27b"].conversa
    assert not modelos["busca"].conversa


def test_sem_acesso_aos_detalhes_a_lista_vale_assim_mesmo(litellm):
    litellm.com_detalhes = False
    modelos = adaptador.listar(litellm.endereco, CHAVE, tempo_limite=5)
    assert [m.nome for m in modelos] == ["busca", "conversa-27b"]
    assert all(m.conversa and m.contexto is None for m in modelos)


def test_a_chave_errada_e_dita(litellm):
    with pytest.raises(FalhaDoServico) as recusa:
        adaptador.listar(litellm.endereco, "sk-outra", tempo_limite=5)
    assert recusa.value.codigo == falhas.CHAVE_RECUSADA
