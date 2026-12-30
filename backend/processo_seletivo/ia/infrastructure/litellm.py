"""O LiteLLM do Ifes: listar os modelos que a chave alcança, e conversar (252, FR-15607 a FR-15610).

**O formato é o da OpenAI, e o adaptador é do LiteLLM.** O que importa aqui não faz parte do padrão:
pedir que não haja substituto, que a pergunta não vá ao cache nem ao registro, e ler quem respondeu.
Um adaptador genérico teria de abrir mão das três.

**Pedir não é garantir.** `no-log` pode ser ignorado por configuração do LiteLLM, e o que acontece
depois dele o GPS não vê. A página da administração diz isso (FR-15628).

Nomes lidos na documentação e no código público da versão 1.116.0, em 30/12/2026. A instalação do
Ifes pode ser outra: a conferência mede o comportamento, e não confia na versão.
"""

from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urlsplit

from processo_seletivo.ia.domain import falhas
from processo_seletivo.ia.domain.conversa import Devolucao
from processo_seletivo.ia.domain.falhas import FalhaDoServico
from processo_seletivo.ia.domain.segredo import Segredo
from processo_seletivo.ia.infrastructure import transporte

#: Os jeitos conhecidos de desligar o raciocínio, do mais neutro ao mais específico. Não há um que
#: valha para todo modelo, e a documentação do LiteLLM não promete nenhum: a conferência experimenta
#: na ordem, e a configuração guarda o que funcionou.
RACIOCINIO = {
    "": {},
    "molde": {"chat_template_kwargs": {"enable_thinking": False}},
    "esforco": {"reasoning_effort": "none"},
}


@dataclass(frozen=True)
class ModeloOferecido:
    nome: str
    contexto: int | None = None
    conversa: bool = True
    instalacoes: tuple[str, ...] = ()


def _autorizacao(chave):
    return {"Authorization": Segredo(f"Bearer {chave}")}


def _inteiro(valor):
    try:
        return int(valor)
    except (TypeError, ValueError):
        return None


def _detalhes(endereco, chave, tempo_limite) -> dict:
    """O que o LiteLLM diz de cada modelo, por nome. Uma chave pode não ter acesso a esta rota, e a
    versão pode não a ter: sem ela, a lista vale assim mesmo, e a conferência mede o resto."""
    try:
        dados = transporte.obter(
            f"{endereco}/v1/model/info", tempo_limite=tempo_limite, cabecalhos=_autorizacao(chave)
        ).dados
    except FalhaDoServico:
        return {}
    por_nome = {}
    for item in dados.get("data") or []:
        if not isinstance(item, dict):
            continue
        info = item.get("model_info") if isinstance(item.get("model_info"), dict) else {}
        atual = por_nome.setdefault(
            str(item.get("model_name") or ""), {"modos": set(), "contextos": [], "ids": []}
        )
        atual["modos"].add(str(info.get("mode") or ""))
        # Só `max_input_tokens`. O `max_tokens` do LiteLLM costuma ser o limite da **resposta**:
        # lido como contexto, um modelo de 128 mil que responde até 4 mil pareceria ler 4 mil. Sem a
        # declaração, a conferência mede.
        contexto = _inteiro(info.get("max_input_tokens"))
        if contexto:
            atual["contextos"].append(contexto)
        if info.get("id"):
            atual["ids"].append(str(info["id"])[:128])
    return por_nome


def listar(endereco, chave, *, tempo_limite) -> list[ModeloOferecido]:
    """Os modelos que a chave alcança. Levanta `FalhaDoServico`."""
    dados = transporte.obter(
        f"{endereco}/v1/models", tempo_limite=tempo_limite, cabecalhos=_autorizacao(chave)
    ).dados
    if not isinstance(dados.get("data"), list):
        raise FalhaDoServico(
            falhas.RESPOSTA_MALFORMADA, "a lista de modelos não tem a forma esperada"
        )
    nomes = sorted(
        {
            str(item["id"])[:200]
            for item in dados["data"]
            if isinstance(item, dict) and item.get("id")
        }
    )
    detalhes = _detalhes(endereco, chave, tempo_limite)
    modelos = []
    for nome in nomes:
        detalhe = detalhes.get(nome) or {"modos": set(), "contextos": [], "ids": []}
        modos = detalhe["modos"] - {""}
        modelos.append(
            ModeloOferecido(
                nome=nome,
                # O menor: com duas instalações sob o mesmo nome, a pergunta cai em qualquer uma.
                contexto=min(detalhe["contextos"], default=None),
                conversa=not modos or bool(modos & {"chat", "completion", "responses"}),
                instalacoes=tuple(sorted(set(detalhe["ids"]))),
            )
        )
    return modelos


def corpo(modelo, mensagens, esquema, parametros, *, raciocinio="") -> dict:
    return {
        "model": modelo,
        "messages": list(mensagens),
        "stream": False,
        "max_tokens": parametros["saida_maxima"],
        "temperature": parametros["temperatura"],
        "top_p": parametros["top_p"],
        "seed": parametros["semente"],
        "response_format": {
            "type": "json_schema",
            "json_schema": {"name": "resposta_do_gps", "strict": True, "schema": esquema},
        },
        # Sem substituto: a resposta é do modelo conferido, ou não é (FR-15607).
        "disable_fallbacks": True,
        "cache": {"no-cache": True, "no-store": True},
        "no-log": True,
        **RACIOCINIO[raciocinio],
    }


def _servidor(valor) -> str:
    if not valor:
        return ""
    try:
        return (urlsplit(valor if "://" in valor else f"//{valor}").hostname or "")[:255]
    except ValueError:
        return ""


def conversar(
    endereco, chave, modelo, mensagens, esquema, parametros, *, tempo_limite, raciocinio=""
) -> Devolucao:
    resposta = transporte.postar(
        f"{endereco}/v1/chat/completions",
        corpo(modelo, mensagens, esquema, parametros, raciocinio=raciocinio),
        tempo_limite=tempo_limite,
        cabecalhos=_autorizacao(chave),
    )
    dados, recebidos = resposta.dados, resposta.cabecalhos
    try:
        escolha = dados["choices"][0]
        mensagem = escolha["message"]
        uso = dados.get("usage") or {}
        return Devolucao(
            texto=mensagem.get("content") or "",
            modelo=dados.get("model") or "",
            tokens_de_entrada=uso.get("prompt_tokens"),
            tokens_de_saida=uso.get("completion_tokens"),
            termino=escolha.get("finish_reason") or "",
            raciocinio=mensagem.get("reasoning_content") or mensagem.get("reasoning") or "",
            instalacao=str(recebidos.get("x-litellm-model-id") or "")[:128],
            servidor=_servidor(recebidos.get("x-litellm-model-api-base")),
            substitutos=_inteiro(recebidos.get("x-litellm-attempted-fallbacks")) or 0,
        )
    except (KeyError, IndexError, TypeError, AttributeError):
        raise FalhaDoServico(
            falhas.RESPOSTA_MALFORMADA, "a resposta não tem a forma esperada"
        ) from None
