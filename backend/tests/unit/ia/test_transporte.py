"""O transporte: a chave não segue redirecionamento, e as falhas se distinguem (252)."""

import http.client
import io
import urllib.error

import pytest

from processo_seletivo.duvidas.infrastructure import inferencia
from processo_seletivo.ia.domain import falhas
from processo_seletivo.ia.domain.falhas import FalhaDoServico
from processo_seletivo.ia.infrastructure import litellm as adaptador
from processo_seletivo.ia.infrastructure import transporte
from tests.fixtures.servico_de_ia import CHAVE, LiteLLMSimulado

PARAMETROS = {
    "temperatura": 0.2,
    "top_p": 0.9,
    "semente": 7,
    "contexto": 32768,
    "saida_maxima": 2048,
    "raciocinio": False,
}
MENSAGENS = [{"role": "user", "content": "Olá"}]


@pytest.fixture
def outro_destino(settings):
    """Um segundo servidor, para onde o primeiro manda. Não pode receber nada."""
    import threading
    from http.server import ThreadingHTTPServer

    from tests.fixtures.servico_de_ia import _tratador

    simulado = LiteLLMSimulado()
    servidor = ThreadingHTTPServer(("127.0.0.1", 0), _tratador(simulado))
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    simulado.endereco = f"http://localhost:{servidor.server_address[1]}"
    yield simulado
    servidor.shutdown()
    servidor.server_close()


@pytest.mark.parametrize("servico", ["ollama", "openrouter", "litellm"])
def test_nenhum_adaptador_segue_redirecionamento(litellm, outro_destino, settings, servico):
    litellm.redirecionar_para = f"{outro_destino.endereco}/x"
    settings.ASSISTENTE_SERVICO = servico
    settings.ASSISTENTE_ENDERECO = litellm.endereco
    settings.ASSISTENTE_MODELO = "conversa-27b"
    settings.ASSISTENTE_CREDENCIAL = CHAVE

    with pytest.raises(FalhaDoServico) as recusa:
        if servico == "litellm":
            adaptador.conversar(
                litellm.endereco, CHAVE, "conversa-27b", MENSAGENS, {}, PARAMETROS, tempo_limite=5
            )
        else:
            inferencia.conversar(MENSAGENS, {}, PARAMETROS)

    assert recusa.value.codigo == falhas.REDIRECIONAMENTO
    assert len(litellm.pedidos) == 1
    assert outro_destino.pedidos == []


def test_a_listagem_tambem_nao_segue(litellm, outro_destino):
    litellm.redirecionar_para = f"{outro_destino.endereco}/v1/models"
    with pytest.raises(FalhaDoServico) as recusa:
        adaptador.listar(litellm.endereco, CHAVE, tempo_limite=5)
    assert recusa.value.codigo == falhas.REDIRECIONAMENTO
    assert outro_destino.pedidos == []


@pytest.mark.parametrize(
    ("codigo", "tipo", "esperado"),
    [
        (401, "auth_error", falhas.CHAVE_RECUSADA),
        (403, "key_model_access_denied", falhas.MODELO_NAO_LIBERADO),
        (429, "throttling_error", falhas.LIMITE_DO_SERVICO),
        # O LiteLLM responde 429 também ao gasto: o que separa é o tipo.
        (429, "budget_exceeded", falhas.ORCAMENTO_ESGOTADO),
        (402, "", falhas.ORCAMENTO_ESGOTADO),
        (400, "context_window_exceeded", falhas.PEDIDO_NAO_ACEITO),
        (413, "", falhas.PEDIDO_NAO_ACEITO),
        (504, "", falhas.TEMPO_ESGOTADO),
        (500, "", falhas.INDISPONIVEL),
        (503, "", falhas.INDISPONIVEL),
    ],
)
def test_cada_recusa_tem_o_seu_codigo_e_nao_repete_o_servico(litellm, codigo, tipo, esperado):
    litellm.falha = (codigo, tipo)
    with pytest.raises(FalhaDoServico) as recusa:
        adaptador.conversar(
            litellm.endereco, CHAVE, "conversa-27b", MENSAGENS, {}, PARAMETROS, tempo_limite=5
        )
    assert recusa.value.codigo == esperado
    assert "detalhe interno" not in str(recusa.value)
    assert CHAVE not in str(recusa.value)
    assert len(litellm.conversas) == 1


class _Corpo(io.BytesIO):
    headers = {}


@pytest.mark.parametrize(
    ("efeito", "esperado"),
    [
        (TimeoutError(), falhas.TEMPO_ESGOTADO),
        (UnicodeEncodeError("idna", "", 0, 1, "x"), falhas.INDISPONIVEL),
        (urllib.error.URLError(TimeoutError()), falhas.TEMPO_ESGOTADO),
        (urllib.error.URLError(ConnectionRefusedError()), falhas.INDISPONIVEL),
        (http.client.RemoteDisconnected(), falhas.INDISPONIVEL),
        (_Corpo(b"<html>"), falhas.RESPOSTA_MALFORMADA),
        (_Corpo(b"[]"), falhas.RESPOSTA_MALFORMADA),
        (_Corpo(b" " * (transporte.LEITURA_MAXIMA + 1)), falhas.RESPOSTA_MALFORMADA),
    ],
)
def test_a_rede_que_falha_vira_codigo(monkeypatch, efeito, esperado):
    def abrir(pedido, *, timeout):
        if isinstance(efeito, Exception):
            raise efeito
        return efeito

    monkeypatch.setattr(transporte, "abrir", abrir)
    with pytest.raises(FalhaDoServico) as recusa:
        transporte.obter("https://ia.ifes.edu.br/v1/models", tempo_limite=1)
    assert recusa.value.codigo == esperado
