"""A conferência do modelo: seis itens, um pedido de cada vez (252, FR-15622 a FR-15632).

**Prova por comportamento, e não por declaração.** O serviço pode dizer que aceita o esquema e
descartá-lo; pode dizer que lê 128 mil tokens e cortar o começo. O que ele declara serve para saber
por onde começar.

**Cada chamada de `avancar` faz no máximo uma conversa com o modelo.** O servidor de aplicação
desiste em 120 segundos, e a página chama de novo enquanto houver o que fazer.

As duas fases com conversa:

1. **formato** — até três tentativas, uma por jeito de desligar o raciocínio; fica o primeiro que
   responde no esquema sem raciocinar;
2. **leitura** — do maior contexto que o serviço declara ao menor que o GPS aceita, até um passar.

Os outros quatro itens saem do que essas conversas mostraram.

**Falha de operação não reprova o modelo.** Chave recusada, serviço fora do ar ou limite de uso
interrompem a conferência, que continua de onde parou.
"""

import hashlib
import time
from contextlib import contextmanager

from django.conf import settings
from django.db import connection
from django.utils import timezone

from processo_seletivo.ia.application import configuracao, servico
from processo_seletivo.ia.application.acesso import exigir
from processo_seletivo.ia.domain import destino, falhas, nomes, prova
from processo_seletivo.ia.domain.falhas import FalhaDoServico
from processo_seletivo.ia.infrastructure import contagem, litellm, transporte
from processo_seletivo.ia.models import ConferenciaDoServico
from processo_seletivo.shared.api.problems import DomainError

#: O maior contexto que se tenta provar. É limite de segurança, e não de modelo: cada pergunta relê
#: tudo o que se manda, e acima daqui uma só ocuparia a GPU por minutos. O maior Edital medido, o
#: 92/2026, ocupa 81 mil.
CONTEXTO_MAXIMO = 131_072
#: Onde se tenta de novo quando o declarado não passa, do maior ao menor. O 92/2026 pede cerca de 88
#: mil: daí o degrau de 98 mil, sem o qual um modelo de 100 mil cairia direto em 65 mil.
CONTEXTOS = (CONTEXTO_MAXIMO, 98_304, 65_536, 49_152, 32_768)
#: Abaixo disto nem um Edital comum cabe com a resposta.
CONTEXTO_MINIMO = 24_576
SAIDA = 2_048
#: A mesma folga do orçamento da pergunta (`R-007` da `071`).
FOLGA = 0.05
#: Quanto o serviço pode ter lido a menos do que o previsto antes de se dizer que cortou.
CORTE = 0.85
#: Abaixo disto do previsto, o texto da prova não encheu o contexto: vale só o que foi provado.
CHEIO = 0.98

PARAMETROS = {"temperatura": 0.0, "top_p": 0.9, "semente": 7, "saida_maxima": SAIDA}

DE_OPERACAO = {
    falhas.CHAVE_RECUSADA,
    falhas.CHAVE_ILEGIVEL,
    falhas.MODELO_NAO_LIBERADO,
    falhas.INDISPONIVEL,
    falhas.LIMITE_DO_SERVICO,
    falhas.ORCAMENTO_ESGOTADO,
    falhas.REDIRECIONAMENTO,
}


def _em_producao():
    return bool(getattr(settings, "AMBIENTE_DE_PRODUCAO", False))


def _contextos(declarado):
    """O que se tenta provar: o declarado, até o máximo, e depois os degraus abaixo dele.

    O declarado vem primeiro **como ele é**: arredondado para o degrau de baixo, um modelo de 128
    mil seria provado só até 65 mil, e recusaria um Edital que cabe nele. Sem declaração, os
    degraus.
    """
    if not declarado:
        return list(CONTEXTOS)
    if declarado < CONTEXTO_MINIMO:
        return []
    primeiro = min(declarado, CONTEXTO_MAXIMO)
    return [primeiro, *(nivel for nivel in CONTEXTOS if nivel < primeiro)]


def _previstos(contexto):
    """Os tokens que uma pergunta pode ocupar nesse contexto: sem a folga e sem a resposta."""
    return int(contexto * (1 - FOLGA)) - SAIDA


def _provado(contexto, informados):
    """O contexto que a leitura sustenta. Se o texto saiu menor do que devia, vale o que se leu."""
    if not informados or informados >= _previstos(contexto) * CHEIO:
        return contexto
    return int((informados + SAIDA) / (1 - FOLGA))


def iniciar(ator, *, chave, modelo):
    """Começa a conferência de um modelo que a chave alcança agora."""
    exigir(ator)
    ofertas = {oferta.nome: oferta for oferta in configuracao.modelos(ator, chave)}
    oferta = ofertas.get(modelo)
    if oferta is None or not oferta.conversa:
        raise DomainError(nomes.MODELO_INVALIDO, "Escolha um dos modelos da lista.", 422)
    return ConferenciaDoServico.objects.create(
        chave=chave,
        modelo=modelo,
        oferta={"contexto": oferta.contexto, "instalacoes": list(oferta.instalacoes)},
        andamento={
            "fase": nomes.FORMATO,
            "tentativa": 0,
            "observadas": [],
            "servidores": [],
            "nomes": [],
            "substitutos": 0,
            "segundos": [],
        },
        autor=ator.subject,
        criada_em=timezone.now(),
    )


def ler(ator, conferencia_id):
    exigir(ator)
    conferencia = (
        ConferenciaDoServico.objects.select_related("chave").filter(pk=conferencia_id).first()
    )
    if conferencia is None:
        raise DomainError("not_found", "Recurso não encontrado.", 404)
    return conferencia


@contextmanager
def _sozinha(conferencia_id):
    """Uma chamada de cada vez por conferência: dois cliques não viram duas conversas.

    Trava de sessão, e não de transação: a chamada ao modelo não segura transação aberta.
    """
    if connection.vendor != "postgresql":
        yield True
        return
    resumo = hashlib.blake2b(f"ia:conferencia:{conferencia_id}".encode(), digest_size=8).digest()
    numero = int.from_bytes(resumo, "big", signed=True)
    with connection.cursor() as cursor:
        cursor.execute("SELECT pg_try_advisory_lock(%s)", [numero])
        obtida = cursor.fetchone()[0]
    try:
        yield obtida
    finally:
        if obtida:
            with connection.cursor() as cursor:
                cursor.execute("SELECT pg_advisory_unlock(%s)", [numero])


def avancar(ator, conferencia_id):
    """Um passo. Volta a conferência como ficou; sem o que fazer, volta como estava."""
    exigir(ator)
    with _sozinha(conferencia_id) as obtida:
        conferencia = ler(ator, conferencia_id)
        if not obtida or conferencia.estado not in (nomes.EM_CURSO, nomes.INTERROMPIDA):
            return conferencia
        conferencia.estado, conferencia.falha = nomes.EM_CURSO, ""
        try:
            if conferencia.andamento["fase"] == nomes.FORMATO:
                _formato(conferencia)
            else:
                _leitura(conferencia)
        except FalhaDoServico as falha:
            conferencia.estado, conferencia.falha = nomes.INTERROMPIDA, falha.codigo
        conferencia.save()
    return conferencia


# --- As conversas ---------------------------------------------------------------------------------


def _conversar(conferencia, mensagens, raciocinio):
    """A devolução, ou `None` quando o serviço recusou o pedido ou não terminou a tempo — que são
    resultado da prova. As falhas de operação sobem."""
    andamento = conferencia.andamento
    inicio = time.monotonic()
    try:
        devolucao = litellm.conversar(
            conferencia.chave.endereco,
            servico.abrir_chave(conferencia.chave),
            conferencia.modelo,
            mensagens,
            prova.ESQUEMA,
            PARAMETROS,
            tempo_limite=nomes.ESPERA_PADRAO,
            raciocinio=raciocinio,
        )
    except FalhaDoServico as falha:
        if falha.codigo in DE_OPERACAO:
            raise
        andamento["ultima_recusa"] = falha.codigo
        return None
    andamento["ultima_recusa"] = ""
    andamento["segundos"].append(round(time.monotonic() - inicio, 1))
    andamento["substitutos"] += devolucao.substitutos
    # O vazio também se guarda: uma resposta sem identificação entre outras com ela não é "o mesmo".
    vistos = {
        "observadas": devolucao.instalacao,
        "servidores": devolucao.servidor,
        "nomes": devolucao.modelo[:200],
    }
    for lista, visto in vistos.items():
        if visto not in andamento[lista]:
            andamento[lista].append(visto)
    return devolucao


def _item(conferencia, item, resultado, evidencia, porque=""):
    conferencia.itens[item] = {
        "resultado": resultado,
        "evidencia": evidencia,
        "porque": porque,
    }


def _formato(conferencia):
    andamento = conferencia.andamento
    jeitos = list(litellm.RACIOCINIO)
    jeito = jeitos[andamento["tentativa"]]
    mensagens = prova.do_formato()
    devolucao = _conversar(conferencia, mensagens, jeito)
    if andamento["ultima_recusa"] == falhas.TEMPO_ESGOTADO:
        # O texto daqui é curto: quem não o responde a tempo está parado ou ocupado, e não fora do
        # formato. A conferência continua daqui quando ele voltar.
        raise FalhaDoServico(falhas.TEMPO_ESGOTADO, transporte.ESGOTADO)
    andamento["tentativa"] += 1
    obedeceu = (
        devolucao is not None
        and devolucao.termino == "stop"
        and prova.obedece(devolucao.texto) is not None
    )
    if obedeceu:
        informados = devolucao.tokens_de_entrada
        andamento["proporcao"] = contagem.proporcao(mensagens, informados) if informados else 0
        andamento["lidos_no_formato"] = informados or 0
        if not devolucao.raciocinio:
            return _formato_aprovado(conferencia, jeito, raciocina=False)
        # Obedece, mas raciocina antes: serve, se nenhum dos outros jeitos o calar.
        andamento.setdefault("raciocinando", jeito)
    if andamento["tentativa"] < len(jeitos):
        return None
    if "raciocinando" in andamento:
        return _formato_aprovado(conferencia, andamento["raciocinando"], raciocina=True)
    _item(
        conferencia,
        nomes.FORMATO,
        nomes.REPROVADO,
        "Não respondeu no formato exigido."
        if andamento["ultima_recusa"] != falhas.PEDIDO_NAO_ACEITO
        else "O serviço não aceitou o formato exigido.",
        "Sem o formato, o GPS não consegue conferir a resposta contra o Edital.",
    )
    return _encerrar(conferencia)


def _formato_aprovado(conferencia, jeito, *, raciocina):
    andamento = conferencia.andamento
    andamento["raciocinio"] = jeito
    _item(
        conferencia,
        nomes.FORMATO,
        nomes.APROVADO,
        "Respondeu no formato exigido, mesmo quando a pergunta pedia outro."
        + (" Ele raciocina antes de responder, e por isso demora mais." if raciocina else ""),
    )
    andamento["fase"] = nomes.LEITURA
    andamento["tentativa"] = 0
    if not _contextos(conferencia.oferta["contexto"]):
        _item(
            conferencia,
            nomes.LEITURA,
            nomes.REPROVADO,
            f"O serviço diz que o modelo lê {em_mil(conferencia.oferta['contexto'])} tokens de uma "
            f"vez. O GPS precisa de pelo menos {em_mil(CONTEXTO_MINIMO)}.",
            CORTADO,
        )
        _encerrar(conferencia)


CORTADO = "Um Edital cortado perde condições e exceções, e a resposta sai errada sem avisar."


def em_mil(tokens):
    """`32768` como se diz: "32 mil"."""
    return f"{tokens // 1000} mil" if tokens >= 1000 else str(tokens)


def _leitura(conferencia):
    andamento = conferencia.andamento
    niveis = _contextos(conferencia.oferta["contexto"])
    contexto = niveis[andamento["tentativa"]]
    previstos = _previstos(contexto)
    # Sem a contagem do serviço, a proporção típica do português nos tokenizers de hoje.
    proporcao = andamento.get("proporcao") or 0.32
    palavras = prova.par_de_palavras()
    mensagens = prova.da_leitura(palavras, int(previstos / proporcao))
    devolucao = _conversar(conferencia, mensagens, andamento["raciocinio"])
    andamento["tentativa"] += 1

    saida = prova.obedece(devolucao.texto) if devolucao is not None else None
    lidas = [palavra.strip().lower() for palavra in saida["palavras"]] if saida else []
    informados = devolucao.tokens_de_entrada if devolucao is not None else None
    cortou = informados is not None and informados < previstos * CORTE
    if lidas == list(palavras) and not cortou:
        andamento["contexto"] = _provado(contexto, informados)
        andamento["lidos"] = informados
        _item(
            conferencia,
            nomes.LEITURA,
            nomes.APROVADO,
            f"Leu {em_mil(informados or previstos)} tokens sem cortar, e achou o que estava no "
            "começo e no fim.",
        )
        _contagem(conferencia, mensagens, informados)
        return _encerrar(conferencia)
    if andamento["tentativa"] < len(niveis):
        return None
    if devolucao is None:
        evidencia = {
            falhas.TEMPO_ESGOTADO: f"Não terminou de ler {em_mil(previstos)} tokens em "
            f"{nomes.ESPERA_PADRAO} segundos.",
        }.get(andamento["ultima_recusa"], f"O serviço não aceitou {em_mil(previstos)} tokens.")
    elif cortou or palavras[0] not in lidas:
        evidencia = "Cortou o texto"
        if palavras[0] not in lidas:
            evidencia += ": não achou o que estava no começo"
        if cortou:
            evidencia += f". Recebeu {em_mil(previstos)} tokens e diz que leu {em_mil(informados)}"
        evidencia += "."
    else:
        evidencia = "Não achou no texto o que se pediu."
    _item(conferencia, nomes.LEITURA, nomes.REPROVADO, evidencia, CORTADO)
    return _encerrar(conferencia)


# --- O que as conversas mostraram -----------------------------------------------------------------


def _contagem(conferencia, mensagens, informados):
    andamento = conferencia.andamento
    andamento.update(tokenizer="", por_chamada=0)
    if not informados:
        _item(
            conferencia,
            nomes.CONTAGEM,
            nomes.REPROVADO,
            "O serviço não diz quantos tokens leu.",
            "Sem isso, o GPS não percebe quando um Edital é cortado.",
        )
        return
    tokenizer, texto, acrescimo = contagem.reconhecer(
        (prova.do_formato(), andamento.get("lidos_no_formato", 0)), (mensagens, informados)
    )
    if tokenizer:
        andamento["tokenizer"] = tokenizer
        andamento["por_chamada"] = max(acrescimo - contagem.POR_MENSAGEM * len(mensagens), 0)
        _item(
            conferencia,
            nomes.CONTAGEM,
            nomes.APROVADO,
            f"O GPS contou {_numero(texto)} tokens, e o serviço, {_numero(informados)}.",
        )
        return
    andamento["proporcao"] = contagem.proporcao(mensagens, informados)
    evidencia = "O GPS não tem o contador deste modelo."
    if _em_producao():
        _item(
            conferencia,
            nomes.CONTAGEM,
            nomes.REPROVADO,
            evidencia,
            "Em produção a contagem precisa ser exata. O contador entra numa atualização do GPS.",
        )
    else:
        _item(
            conferencia,
            nomes.CONTAGEM,
            nomes.NAO_COMPROVADO,
            f"{evidencia} A contagem será estimada, com folga, e só fora de produção.",
        )


def _numero(valor):
    return f"{valor:,}".replace(",", ".")


def _mesmo_modelo(conferencia):
    andamento = conferencia.andamento
    observadas = andamento["observadas"]
    declaradas = conferencia.oferta["instalacoes"]
    andamento["instalacoes"] = sorted({*declaradas, *observadas} - {""}) if all(observadas) else []
    if andamento["substitutos"]:
        _item(
            conferencia,
            nomes.MESMO_MODELO,
            nomes.REPROVADO,
            "O serviço usou um modelo substituto, embora o GPS peça que não use.",
            "A resposta viria de um modelo que ninguém conferiu.",
        )
    elif not all(observadas) or not observadas:
        _item(
            conferencia,
            nomes.MESMO_MODELO,
            nomes.NAO_COMPROVADO,
            "O serviço não identifica quem respondeu. O GPS não vai perceber uma troca de modelo.",
        )
    else:
        quantas = len(andamento["segundos"])
        varias = len(andamento["instalacoes"])
        _item(
            conferencia,
            nomes.MESMO_MODELO,
            nomes.APROVADO,
            f"{quantas} respostas sem substituto, "
            + (
                "da mesma instalação."
                if varias == 1
                else f"de um serviço com {varias} instalações sob este nome."
            ),
        )


def _no_ifes(conferencia):
    servidores = conferencia.andamento["servidores"]
    fora = [
        servidor
        for servidor in servidores
        if servidor and not (destino.servidor_autorizado(servidor) or destino.interno(servidor))
    ]
    if fora:
        _item(
            conferencia,
            nomes.NO_IFES,
            nomes.REPROVADO,
            f"O serviço informou que processou em {fora[0]}, fora do Ifes.",
            "A pergunta do candidato sairia da rede institucional.",
        )
    elif not servidores or not all(servidores):
        _item(
            conferencia,
            nomes.NO_IFES,
            nomes.NAO_COMPROVADO,
            "O serviço não informa em que máquina processou. A confirmação é da equipe dele.",
        )
    else:
        _item(
            conferencia,
            nomes.NO_IFES,
            nomes.APROVADO,
            f"O serviço informou que processou em {', '.join(sorted(servidores))}.",
        )


def _tempo(conferencia):
    segundos = conferencia.andamento["segundos"]
    if not segundos:
        return
    maior = round(max(segundos))
    levou = f"{maior} segundos" if maior > 1 else "cerca de 1 segundo"
    _item(
        conferencia,
        nomes.TEMPO,
        nomes.APROVADO,
        f"A resposta mais demorada levou {levou}. O limite é {nomes.ESPERA_PADRAO}.",
    )


def _encerrar(conferencia):
    _mesmo_modelo(conferencia)
    _no_ifes(conferencia)
    _tempo(conferencia)
    for item in nomes.ITENS:
        if item not in conferencia.itens:
            _item(conferencia, item, nomes.NAO_COMPROVADO, "Não conferido: outro item reprovou.")
    reprovou = any(item["resultado"] == nomes.REPROVADO for item in conferencia.itens.values())
    conferencia.estado = nomes.REPROVADA if reprovou else nomes.APROVADA
    conferencia.concluida_em = timezone.now()


# --- O recado -------------------------------------------------------------------------------------


TECNICOS = {
    nomes.FORMATO: (
        "Saída em JSON Schema (response_format json_schema, strict): a resposta não seguiu o "
        "esquema. Verificar o suporte do servidor do modelo e se drop_params está ligado."
    ),
    nomes.LEITURA: (
        f"Contexto efetivo: o GPS precisa de pelo menos {_numero(CONTEXTOS[-1])} tokens, sem corte "
        "silencioso, e de erro quando o pedido passar do limite. Para os Editais maiores, "
        f"{_numero(CONTEXTOS[0])}."
    ),
    nomes.CONTAGEM: (
        "Contagem: informar usage.prompt_tokens e o modelo original com a revisão, para o GPS "
        "incluir o tokenizer."
    ),
    nomes.MESMO_MODELO: (
        "Substituto: houve fallback com disable_fallbacks no pedido. Desligá-lo nesta chave "
        "(metadata.disable_fallbacks)."
    ),
    nomes.NO_IFES: (
        "Destino: x-litellm-model-api-base aponta para fora do Ifes. A chave do GPS só pode "
        "alcançar modelos servidos na instituição."
    ),
}


def recado(conferencia) -> str:
    """O texto técnico para a equipe do serviço, sem a chave (FR-15629)."""
    reprovados = [
        item
        for item in TECNICOS
        if conferencia.itens.get(item, {}).get("resultado") == nomes.REPROVADO
    ]
    quando = timezone.localtime(conferencia.concluida_em)
    instalacoes = ", ".join(filter(None, conferencia.andamento["observadas"])) or "não informada"
    linhas = [
        f"O GPS conferiu o modelo {conferencia.modelo} em {quando:%d/%m/%Y}, às {quando:%H:%M}, e "
        "ele não atendeu ao que segue:"
    ]
    for indice, item in enumerate(reprovados, start=1):
        evidencia = conferencia.itens[item]["evidencia"]
        linhas.append(f"{indice}. {TECNICOS[item]} Resultado: {evidencia}")
    linhas.append(f"Instalação que respondeu: {instalacoes}.")
    return "\n".join(linhas)
