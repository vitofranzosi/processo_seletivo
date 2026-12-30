"""Um LiteLLM simulado, em `127.0.0.1` (252, SC-8600).

**Um servidor de verdade, e não uma função substituída**: é o transporte real que se exercita, com
cabeçalhos, códigos HTTP e redirecionamento. Responde como a versão 1.116.0 responde, inclusive no
que atrapalha: reescreve o `model` com o nome pedido, e só os cabeçalhos dizem quem respondeu.

`responder` decide a resposta de cada conversa. O padrão acerta as duas provas da conferência e,
para o assistente, devolve o que o caso mandar em `texto`.
"""

import json
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

CHAVE = "sk-CHAVE-FICTICIA-QUE-NAO-PODE-VAZAR-252"


class LiteLLMSimulado:
    def __init__(self):
        self.chaves = {CHAVE}
        self.modelos = {
            "conversa-27b": {"mode": "chat", "max_input_tokens": 32768, "id": "inst-a"},
            "busca": {"mode": "embedding", "max_input_tokens": 8192, "id": "inst-b"},
        }
        self.com_detalhes = True
        self.instalacao = "inst-a"
        self.servidor_do_modelo = "http://gpu-exemplo.ifes.edu.br:8000/v1"
        self.substitutos = 0
        self.falha = None  # (codigo, tipo) para toda conversa
        self.redirecionar_para = None
        self.corta_em = None  # tokens que o servidor lê, no máximo, sem avisar
        self.recusa_acima_de = None  # tokens a partir dos quais responde 400
        self.obedece_ao_esquema = True
        self.sobrecarga = 12
        self.raciocina_sem = ()  # os campos que desligam o raciocínio; vazio, não raciocina
        self.nome_devolvido = None  # versões antigas devolvem o nome do servidor do modelo
        self.texto = None
        self.pedidos = []
        self.autorizacoes = []

    @property
    def conversas(self):
        return [corpo for caminho, corpo in self.pedidos if caminho.endswith("/chat/completions")]

    # Conta como o tokenizer do sistema, para a conferência o reconhecer; sem a biblioteca, por
    # bytes, e a conferência cai na estimativa.
    @staticmethod
    def tokens(texto):
        from processo_seletivo.ia.infrastructure import contagem

        if contagem.disponiveis():
            return contagem.contar_com("qwen3.8-27b", texto)
        return round(len(texto.encode("utf-8")) * 0.31)

    def _conteudo(self, corpo, lidos):
        if self.texto is not None and "palavra" not in corpo["messages"][-1]["content"]:
            return self.texto(corpo["messages"]) if callable(self.texto) else self.texto
        if not self.obedece_ao_esquema:
            return "As árvores do Espírito Santo são muitas."
        tudo = "\n".join(mensagem["content"] for mensagem in corpo["messages"])
        primeira = re.search(r"primeira palavra da conferência é ([^.]+)\.", tudo)
        segunda = re.search(r"segunda palavra da conferência é ([^.]+)\.", tudo)
        cortou = self.corta_em is not None and lidos >= self.corta_em
        achadas = [] if cortou or primeira is None else [primeira[1]]
        achadas += [segunda[1]] if segunda else []
        return json.dumps({"situacao": "LIDO", "palavras": achadas or ["ipê"]}, ensure_ascii=False)

    def conversa(self, corpo):
        """`(codigo, cabecalhos, dados)`."""
        if self.falha:
            codigo, tipo = self.falha
            return codigo, {}, {"error": {"message": "detalhe interno", "type": tipo}}
        lidos = sum(self.tokens(m["content"]) for m in corpo["messages"]) + self.sobrecarga
        if self.recusa_acima_de and lidos > self.recusa_acima_de:
            return 400, {}, {"error": {"message": "context", "type": "context_window_exceeded"}}
        if self.corta_em:
            lidos = min(lidos, self.corta_em)
        mensagem = {"role": "assistant", "content": self._conteudo(corpo, lidos)}
        if self.raciocina_sem and not any(campo in corpo for campo in self.raciocina_sem):
            mensagem["reasoning_content"] = "pensando em voz alta"
        cabecalhos = {}
        if self.instalacao:
            cabecalhos["x-litellm-model-id"] = self.instalacao
        if self.servidor_do_modelo:
            cabecalhos["x-litellm-model-api-base"] = self.servidor_do_modelo
        if self.substitutos:
            cabecalhos["x-litellm-attempted-fallbacks"] = str(self.substitutos)
        return (
            200,
            cabecalhos,
            {
                "model": self.nome_devolvido or corpo["model"],
                "choices": [{"message": mensagem, "finish_reason": "stop"}],
                "usage": {"prompt_tokens": lidos, "completion_tokens": 20},
            },
        )


def _tratador(simulado):
    class Tratador(BaseHTTPRequestHandler):
        def _responder(self, codigo, dados, cabecalhos=None):
            bruto = json.dumps(dados, ensure_ascii=False).encode("utf-8")
            self.send_response(codigo)
            for nome, valor in (cabecalhos or {}).items():
                self.send_header(nome, valor)
            self.send_header("Content-Length", str(len(bruto)))
            self.end_headers()
            self.wfile.write(bruto)

        def _atender(self):
            tamanho = int(self.headers.get("Content-Length") or 0)
            corpo = json.loads(self.rfile.read(tamanho) or b"{}")
            simulado.pedidos.append((self.path, corpo))
            autorizacao = self.headers.get("Authorization") or ""
            simulado.autorizacoes.append(autorizacao)
            if simulado.redirecionar_para:
                return self._responder(302, {}, {"Location": simulado.redirecionar_para})
            if autorizacao.removeprefix("Bearer ") not in simulado.chaves:
                return self._responder(401, {"error": {"type": "auth_error", "message": "x"}})
            if self.path.endswith("/v1/models"):
                return self._responder(200, {"data": [{"id": n} for n in simulado.modelos]})
            if self.path.endswith("/v1/model/info"):
                if not simulado.com_detalhes:
                    return self._responder(403, {"error": {"type": "auth_error"}})
                return self._responder(
                    200,
                    {
                        "data": [
                            {"model_name": nome, "model_info": info}
                            for nome, info in simulado.modelos.items()
                        ]
                    },
                )
            codigo, cabecalhos, dados = simulado.conversa(corpo)
            return self._responder(codigo, dados, cabecalhos)

        do_GET = do_POST = _atender

        def log_message(self, *args):
            pass

    return Tratador


@pytest.fixture
def litellm(settings):
    """O serviço no ar, com a origem autorizada. `litellm.endereco` é o que se digita na tela."""
    simulado = LiteLLMSimulado()
    servidor = ThreadingHTTPServer(("127.0.0.1", 0), _tratador(simulado))
    servidor.daemon_threads = True
    fio = threading.Thread(target=servidor.serve_forever, daemon=True)
    fio.start()
    simulado.endereco = f"http://127.0.0.1:{servidor.server_address[1]}"
    settings.IA_DESTINOS_AUTORIZADOS = (simulado.endereco,)
    yield simulado
    servidor.shutdown()
    servidor.server_close()
    fio.join(timeout=5)
