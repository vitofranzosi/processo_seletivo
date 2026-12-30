"""A porta do serviço de inferência, e a parte comum dos dois adaptadores (071, `R-008`).

**Uma função, e não uma plataforma** (`FR-1504`, `D-004`). Dois serviços, escolhidos por
configuração — o Ollama na L4, o OpenRouter para a avaliação —, cada um num adaptador de algumas
dezenas de linhas. Acrescentar um terceiro é escrever código, e não configurar: não há registro de
provedores, nem camada genérica.

**Uma chamada por invocação, e nenhuma retentativa** (`FR-1505`). Diferente da fonte do sorteio,
que tem tentativas por configuração, aqui não há o que tentar de novo: cada tentativa no serviço
externo custa, e na L4 disputa a GPU. A falha volta como exceção com código, e a aplicação a traduz
em estado (data-model §4).

**Nenhuma troca de serviço** (`FR-1499`): o adaptador é o da configuração, e o Ollama fora do ar é
`INDISPONIVEL` — nunca uma chamada ao outro.

**O pedido, as falhas e a recusa de redirecionamento são do app `ia`** (252), comuns a todos os
adaptadores. A mensagem de erro nunca traz o corpo enviado, os cabeçalhos ou a credencial (`R-014`,
`FR-1502`).
"""

from __future__ import annotations

from django.conf import settings

from processo_seletivo.duvidas.infrastructure import tokens
from processo_seletivo.ia.application import servico as institucional
from processo_seletivo.ia.domain import destino, nomes
from processo_seletivo.ia.domain.falhas import NAO_CONFIGURADO, FalhaDoServico
from processo_seletivo.ia.infrastructure import contagem, transporte

OLLAMA, OPENROUTER = "ollama", "openrouter"


class DoAmbiente:
    """O serviço das variáveis `ASSISTENTE_*`: só fora de produção, para desenvolver e avaliar.

    Lido das settings a cada uso, e com a porta e o contador chamados pelo módulo: é por aí que os
    testes trocam os dois.
    """

    suspenso = False

    @property
    def nome(self):
        return settings.ASSISTENTE_SERVICO

    @property
    def modelo(self):
        return settings.ASSISTENTE_MODELO

    @property
    def endereco(self):
        return settings.ASSISTENTE_ENDERECO

    @property
    def contexto(self):
        return settings.ASSISTENTE_CONTEXTO_TOKENS

    @property
    def tolerancia(self):
        return settings.ASSISTENTE_TOLERANCIA_DE_TOKENS

    @property
    def simultaneas(self):
        return settings.ASSISTENTE_TETO_SIMULTANEO

    @property
    def externo(self):
        return self.nome == OPENROUTER

    def parametros(self):
        return parametros_configurados()

    def contar(self, mensagens):
        return tokens.contar(mensagens)

    def conversar(self, mensagens, esquema, parametros):
        return conversar(mensagens, esquema, parametros)

    def reconhece(self, devolucao):
        return devolucao.modelo == self.modelo


class Institucional:
    """O serviço do Ifes, configurado pela interface (252). O mesmo formato do `DoAmbiente`."""

    nome = nomes.SERVICO

    def __init__(self, vigente):
        self.vigente = vigente
        self.suspenso = vigente.suspenso
        self.modelo = vigente.configuracao.modelo
        self.endereco = vigente.configuracao.endereco
        self.contexto = vigente.configuracao.contexto
        self.simultaneas = vigente.configuracao.simultaneas
        self.contador = vigente.contador
        self.tolerancia = self.contador.tolerancia

    @property
    def externo(self):
        # Externo é o destino, e não o nome do serviço (252, emenda à FR-1503 da `071`). O endereço
        # do Ifes não é; um autorizado pela implantação fora dele, sim.
        servidor = destino.servidor_de(self.vigente.configuracao.endereco)
        return not (destino.do_ifes(servidor) or destino.interno(servidor))

    def parametros(self):
        return {
            **parametros_configurados(),
            "contexto": self.contexto,
            "raciocinio": self.vigente.configuracao.raciocinio,
        }

    def contar(self, mensagens):
        try:
            return self.contador.contar(mensagens)
        except contagem.SemTokenizer as falta:
            raise tokens.SemTokenizer(str(falta)) from falta

    def conversar(self, mensagens, esquema, parametros):
        return institucional.conversar(self.vigente, mensagens, esquema, parametros)

    def reconhece(self, devolucao):
        # Quem respondeu já foi conferido em `institucional.conversar`, pela instalação e pelo nome:
        # o que é estranho nem chega aqui.
        return True


def servico_atual():
    """Quem responde agora: o configurado pela interface; na falta dele, o do ambiente (FR-15601).

    Uma leitura por pergunta, e a pergunta inteira usa a mesma: uma configuração nova no meio não
    mistura o contador de um modelo com a resposta de outro.
    """
    vigente = institucional.vigente()
    return Institucional(vigente) if vigente is not None else DoAmbiente()


def parametros_configurados() -> dict:
    """Os parâmetros de geração, todos explícitos (`FR-1498`). É o que a troca registra."""
    return {
        "temperatura": settings.ASSISTENTE_TEMPERATURA,
        "top_p": settings.ASSISTENTE_TOP_P,
        "semente": settings.ASSISTENTE_SEMENTE,
        "contexto": settings.ASSISTENTE_CONTEXTO_TOKENS,
        "saida_maxima": settings.ASSISTENTE_SAIDA_MAXIMA_TOKENS,
        "raciocinio": settings.ASSISTENTE_RACIOCINIO,
    }


def configuracao_do_servico() -> dict:
    """O que a configuração do ambiente tem, e o que falta, **sem abrir conexão** (170, FR-7501).

    É a mesma condição que `conversar` e o tokenizer usam para os estados `NAO_CONFIGURADO` e
    `SEM_TOKENIZER`, reunida num lugar que a página da administração lê (R-6). "Completa" não é
    "disponível": a conexão se verifica pelo comando da `073`, e a página diz isso (FR-7502).

    A credencial entra só como presença — o valor nunca sai daqui (FR-7500).
    """
    from importlib.util import find_spec
    from pathlib import Path

    configurada = institucional.ultima()
    if configurada is not None:
        return _configuracao_institucional(configurada)
    servico = settings.ASSISTENTE_SERVICO
    tokenizer = getattr(settings, "ASSISTENTE_TOKENIZER", "")
    credencial = bool(getattr(settings, "ASSISTENTE_CREDENCIAL", ""))
    faltas = []
    if not servico:
        faltas.append("servico")
    elif servico not in (OLLAMA, OPENROUTER):
        faltas.append("servico_desconhecido")
    if not settings.ASSISTENTE_ENDERECO:
        faltas.append("endereco")
    if not settings.ASSISTENTE_MODELO:
        faltas.append("modelo")
    if find_spec("tokenizers") is None:
        faltas.append("biblioteca_do_tokenizer")
    if not tokenizer or not Path(tokenizer).is_file():
        faltas.append("tokenizer")
    if servico == OPENROUTER and not credencial:
        faltas.append("credencial")
    return {
        "completa": not faltas,
        "faltas": faltas,
        "servico": servico,
        "endereco": settings.ASSISTENTE_ENDERECO,
        "modelo": settings.ASSISTENTE_MODELO,
        "tempo_limite": settings.ASSISTENTE_TEMPO_LIMITE_SEGUNDOS,
        "credencial_presente": credencial,
    }


def _configuracao_institucional(configurada) -> dict:
    faltas = []
    if not institucional.chave_legivel(configurada):
        faltas.append("chave_ilegivel")
    if configurada.estado.suspenso_em is not None:
        faltas.append("suspenso")
    return {
        "completa": not faltas,
        "faltas": faltas,
        "servico": nomes.SERVICO,
        "endereco": configurada.endereco,
        "modelo": configurada.modelo,
        "tempo_limite": configurada.espera,
        "credencial_presente": True,
    }


def externo() -> bool:
    """Se o serviço de agora sai da rede institucional (`FR-1503`)."""
    return servico_atual().externo


def postar(url: str, corpo: dict, *, cabecalhos: dict | None = None) -> dict:
    """Um `POST` JSON com o tempo-limite configurado, pelo transporte comum (252): recusa
    redirecionamento, e traduz as falhas."""
    return transporte.postar(
        url,
        corpo,
        tempo_limite=settings.ASSISTENTE_TEMPO_LIMITE_SEGUNDOS,
        cabecalhos=cabecalhos,
    ).dados


def obter(url: str, *, cabecalhos: dict | None = None) -> dict:
    """Um `GET` JSON: as leituras da verificação de conexão (`R-017`), com as mesmas falhas."""
    return transporte.obter(
        url, tempo_limite=settings.ASSISTENTE_TEMPO_LIMITE_SEGUNDOS, cabecalhos=cabecalhos
    ).dados


def conversar(mensagens, esquema, parametros):
    """A porta: uma chamada ao serviço configurado, e a `Devolucao`.

    Levanta `FalhaDoServico`. Com serviço, endereço ou modelo vazios, `NAO_CONFIGURADO` — que é o
    que a suíte encontra sem a porta falsa, e por isso nenhum teste chega à rede por esquecimento.
    """
    servico = settings.ASSISTENTE_SERVICO
    if not (servico and settings.ASSISTENTE_ENDERECO and settings.ASSISTENTE_MODELO):
        raise FalhaDoServico(NAO_CONFIGURADO, "o piloto não tem serviço configurado")
    if servico == OPENROUTER:
        from processo_seletivo.duvidas.infrastructure.inferencia import openrouter

        return openrouter.conversar(mensagens, esquema, parametros)
    if servico == OLLAMA:
        from processo_seletivo.duvidas.infrastructure.inferencia import ollama

        return ollama.conversar(mensagens, esquema, parametros)
    raise FalhaDoServico(NAO_CONFIGURADO, f"serviço desconhecido: {servico!r}")
