"""Experimentar o assistente, dentro da administração (253).

**À esquerda, o que o candidato veria; à direita, o que só a administração vê** (UX-4600). A
esquerda é o corpo do painel da página pública, o mesmo trecho; a direita lê a troca gravada e a põe
em palavras.

**"Seria mostrada" não é "certa"** (FR-15711, D-005). O que o GPS prova é que a resposta aponta para
trechos do Edital e não inventa valor. A página diz isso ao lado de toda resposta que passou.

A regra — de quem é a conversa, com que modelo, se cabe — é de
`duvidas/application/experimentar.py`.
"""

import math
import uuid

from django.conf import settings
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.duvidas.application import compatibilidade
from processo_seletivo.duvidas.application import experimentar as casos
from processo_seletivo.duvidas.application.consultar import contexto
from processo_seletivo.duvidas.domain import estruturas_do_piloto as nomes
from processo_seletivo.ia.application.conferencia import em_mil
from processo_seletivo.interface import painel_do_assistente as painel_
from processo_seletivo.interface.servico_de_ia import pagina
from processo_seletivo.shared.api.problems import DomainError

MOTIVO_EM_PALAVRAS = {
    nomes.FORMA: "O modelo não respondeu no formato exigido, e não há como conferi-lo.",
    nomes.FONTE_INEXISTENTE: "Apontou para uma fonte que não existe neste Edital.",
    nomes.CITACAO_NAO_LITERAL: "Apresentou como citação o que não está no Edital: “{valor}”.",
    nomes.VALOR_SEM_FONTE: "O valor “{valor}” não está nos trechos que a resposta aponta.",
    nomes.TIPO_SEM_FONTE: "Disse responder pelo Edital, e não apontou trecho que o sustente.",
    nomes.NEGATIVA_NAO_DECLARADA: "Afirmou “{valor}”, e nenhum trecho apontado diz isso.",
}
# O que barra a resposta antes da conferência dela.
BARRADAS = {
    nomes.INCOMPLETA: "O modelo parou antes de terminar a resposta.",
    nomes.POSSIVEL_CORTE: "O serviço leu menos do que recebeu: o Edital pode ter sido cortado.",
    nomes.RESPOSTA_MALFORMADA: "O serviço devolveu uma resposta que o GPS não consegue ler.",
    nomes.MODELO_DIFERENTE: "Quem respondeu não foi a instalação que o GPS conferiu.",
}
SEM_RESPOSTA = {
    nomes.INDISPONIVEL: "O serviço de IA não respondeu.",
    nomes.TEMPO_ESGOTADO: "O modelo não terminou a tempo.",
    nomes.LIMITE_DO_SERVICO: "O serviço de IA recusou por excesso de pedidos.",
    nomes.ORCAMENTO_ESGOTADO: "A chave chegou ao limite de gasto.",
    nomes.LIMITE_DE_USO: "Não havia vaga para mais uma pergunta, ou a conversa chegou ao limite.",
    nomes.EXCEDE_O_CONTEXTO: "Este Edital não coube inteiro no modelo.",
    nomes.PERGUNTA_RECUSADA: "A pergunta não foi enviada: estava vazia ou grande demais.",
    nomes.SEM_TOKENIZER: "O GPS não tem como contar o texto para este modelo.",
}
MOSTRADA, BARRADA, PRONTA, FALHOU = "mostrada", "barrada", "pronta", "sem-resposta"
PILULA = {
    MOSTRADA: ("Seria mostrada ao candidato", "em-curso"),
    BARRADA: ("Barrada pelo GPS", "falha"),
    PRONTA: ("Resposta pronta, sem o modelo", "nao-se-aplica"),
    FALHOU: ("Sem resposta", "atencao"),
}


def _rota(nome, *args, **consulta):
    destino = reverse(f"interface:{nome}", args=args)
    return destino + ("?" + "&".join(f"{k}={v}" for k, v in consulta.items()) if consulta else "")


def _relancar(recusa):
    if recusa.status in (403, 404):
        raise recusa


# --- Escolher, e o histórico ----------------------------------------------------------------------


def _mil_para_cima(tokens):
    """Para cima: "pede 32 mil, lê 32 mil" e "não cabe", juntos, não se entenderiam."""
    return f"{math.ceil(tokens / 1000)} mil"


def _cabimento(cabimento):
    if cabimento is None:
        return None
    return {
        "cabe": cabimento.cabe,
        "pede": _mil_para_cima(cabimento.pede),
        "contexto": em_mil(cabimento.contexto),
        "falta": _mil_para_cima(max(cabimento.pede - cabimento.contexto, 0)),
        "turnos": min(cabimento.turnos, settings.ASSISTENTE_TURNOS_POR_CONVERSA),
        "maximo": cabimento.turnos >= settings.ASSISTENTE_TURNOS_POR_CONVERSA,
    }


@pagina("GET", "POST")
def inicio(request, ator):
    """A escolha do Edital, da versão e do modelo, com o que cabe; e as conversas de antes."""
    dados = request.POST if request.method == "POST" else request.GET
    pedido = request.POST.get("edital") or request.GET.get("edital")
    modelos = casos.modelos(ator)
    editais = list(casos.editais())
    recusa, status = None, 200
    if request.method == "POST":
        try:
            novo = casos.comecar(
                ator,
                edital_id=_uuid(request.POST.get("edital")),
                versao=dados.get("versao", ""),
                modelo=dados.get("modelo", ""),
            )
        except DomainError as recusada:
            _relancar(recusada)
            recusa, status = recusada, recusada.status
        else:
            return redirect("interface:experimento", experimento_id=novo.pk)
    escolhido = next((e for e in editais if str(e.pk) == pedido), None)
    escolhido = escolhido or (editais[0] if editais else None)
    versoes = casos.versoes(escolhido.pk) if escolhido else []
    versao = next((v for v in versoes if v.chave == dados.get("versao")), None)
    versao = versao or (versoes[0] if versoes else None)
    modelo = next((m for m in modelos if m.chave == dados.get("modelo")), None)
    modelo = modelo or (modelos[0] if modelos else None)
    escolha = None
    if escolhido and versao and modelo:
        escolha = casos.escolher(
            ator, edital_id=escolhido.pk, versao=versao.chave, modelo=modelo.chave
        )
    return render(
        request,
        "interface/experimentar.html",
        {
            "modelos": modelos,
            "editais": editais,
            "versoes": versoes,
            "escolhido": escolhido,
            "versao": versao,
            "modelo": modelo,
            "cabimento": _cabimento(escolha.cabimento) if escolha else None,
            "alternativas": escolha.alternativas if escolha else [],
            "historico": casos.historico(ator),
            "dias": casos.PRAZO.days,
            "recusa": recusa,
            "apagada": request.GET.get("apagada") == "1",
        },
        status=status,
    )


def _uuid(valor):
    try:
        return uuid.UUID(str(valor))
    except ValueError:
        raise DomainError("not_found", "Recurso não encontrado.", 404) from None


@pagina("GET")
def compatibilidade_dos_editais(request, ator):
    """Os Editais publicados contra os modelos conferidos, sem conversar com nenhum (FR-15727)."""
    modelos = casos.modelos(ator)
    linhas, ha_mais = (
        compatibilidade.dos_editais([m.servico for m in modelos]) if modelos else ([], False)
    )
    return render(
        request,
        "interface/experimentar_compatibilidade.html",
        {
            "modelos": [
                {"nome": m.nome, "em_uso": m.em_uso, "le": em_mil(m.contexto)} for m in modelos
            ],
            "linhas": [
                {
                    "edital": edital,
                    "pede": _mil_para_cima(max(c.pede for c in cabimentos)),
                    "cabimentos": [
                        {"modelo": m.nome, **_cabimento(c)}
                        for m, c in zip(modelos, cabimentos, strict=True)
                    ],
                }
                for edital, cabimentos in linhas
            ],
            "ha_mais": ha_mais,
            "maximo": compatibilidade.MAXIMO_DE_EDITAIS,
        },
    )


# --- A análise ------------------------------------------------------------------------------------


def _situacao(troca):
    if troca.estado == nomes.RESPONDIDA_E_CONFERIDA:
        return MOSTRADA
    if troca.estado == nomes.RESPOSTA_DA_SUGESTAO:
        return PRONTA
    if troca.estado == nomes.NAO_PASSOU_NA_CONFERENCIA or troca.estado in BARRADAS:
        return BARRADA
    return FALHOU


def _motivos(troca):
    if troca.estado in BARRADAS:
        return [BARRADAS[troca.estado]]
    if troca.estado in SEM_RESPOSTA:
        return [SEM_RESPOSTA[troca.estado]]
    vistos = []
    for motivo in troca.conferencia or []:
        frase = MOTIVO_EM_PALAVRAS.get(motivo["regra"], motivo["regra"]).format(
            valor=motivo.get("valor") or ""
        )
        if frase not in vistos:
            vistos.append(frase)
    return vistos


def _texto(troca):
    """O que o modelo escreveu, trecho a trecho, quando houve o que ler."""
    return [
        trecho["texto"]
        for trecho in troca.trechos or []
        if trecho["natureza"] not in ("contexto", "dado" if _situacao(troca) == PRONTA else "")
    ]


def _tempo(segundos):
    if segundos is None:
        return ""
    inteiros = round(segundos)
    return "menos de 1 segundo" if inteiros < 1 else f"{inteiros} segundo{'s'[: inteiros > 1]}"


def _resumo(experimento, troca):
    situacao = _situacao(troca)
    rotulo, classe = PILULA[situacao]
    return {
        "modelo": experimento.modelo,
        "situacao": situacao,
        "rotulo": rotulo,
        "classe": classe,
        "texto": _texto(troca),
        "motivos": _motivos(troca) if situacao in (BARRADA, FALHOU) else [],
        "tempo": _tempo(troca.experimento.segundos),
        "endereco": _rota("experimento", experimento.pk, troca=troca.ordem) + "#analise",
    }


def _analise(ator, experimento, troca):
    medidas = troca.experimento
    lidos = medidas.tokens_lidos or medidas.tokens_medidos
    citadas = [fonte for fonte in troca.fontes_citadas or [] if not fonte.get("aviso_da_aplicacao")]
    pronta = _situacao(troca) == PRONTA
    return {
        **_resumo(experimento, troca),
        "ordem": troca.ordem,
        "pergunta": troca.pergunta,
        "copiada": medidas.copiada,
        "fontes": [
            painel_.fonte_da_070(fonte)
            if pronta
            else {**painel_.fonte_do_piloto(fonte), "ato": fonte.get("ato", "")}
            for fonte in citadas
        ],
        "outros": [_resumo(outro, feita) for outro, feita in casos.em_outros_modelos(ator, troca)],
        "tecnico": {
            "instalacao": medidas.instalacao,
            "lidos": medidas.tokens_lidos,
            "contados": medidas.tokens_medidos,
            "escritos": medidas.tokens_escritos,
            "ocupacao": round(100 * lidos / experimento.contexto) if lidos else None,
            "contexto": em_mil(experimento.contexto),
            "instrucoes": troca.versao_das_instrucoes,
            "estado": troca.estado,
            "versao": troca.versao_curta,
        },
    }


def _versao_do(experimento):
    if experimento.instante is None:
        return None
    return next(
        (v for v in casos.versoes(experimento.edital_id) if v.instante == experimento.instante),
        None,
    )


@pagina("GET")
def conversa(request, ator, experimento_id):
    return _mostrar(request, ator, casos.ler(ator, experimento_id))


def _mostrar(request, ator, experimento, *, recusa=None):
    trocas = casos.trocas(experimento)
    pedida = request.GET.get("troca", "")
    em_analise = next((t for t in trocas if str(t.ordem) == pedida), trocas[-1] if trocas else None)
    modelo = casos.modelo_do(ator, experimento)
    lido = contexto(
        edital_id=experimento.edital_id, instante=experimento.instante or timezone.now()
    )
    outros = []
    if em_analise is not None and _situacao(em_analise) != PRONTA:
        for item in casos.modelos(ator):
            if (item.endereco, item.nome) != (experimento.endereco, experimento.modelo):
                outros.append(item)
    dados = painel_.contexto_do_painel(
        request,
        experimento.edital,
        lido,
        conversa=str(experimento.pk),
        rotas={
            envio: _rota(f"experimento-{envio}", experimento.pk)
            for envio in ("perguntar", "sugestao", "nova")
        },
    )
    return render(
        request,
        "interface/experimento.html",
        {
            **dados,
            "experimento": experimento,
            "versao_anterior": _versao_do(experimento),
            "apaga_em": experimento.criado_em + casos.PRAZO,
            "em_analise": em_analise.ordem if em_analise else None,
            "analise": _analise(ator, experimento, em_analise) if em_analise else None,
            "outros_modelos": outros,
            "so_leitura": modelo is None,
            "modelo_em_uso": modelo is not None and modelo.em_uso,
            "recusa_do_ato": recusa,
        },
        status=recusa.status if recusa else 200,
    )


# --- Os envios ------------------------------------------------------------------------------------


def _depois(experimento, troca):
    return redirect(_rota("experimento", experimento.pk, troca=troca.ordem) + "#analise")


@pagina("POST")
def perguntar(request, ator, experimento_id):
    experimento = casos.ler(ator, experimento_id)
    try:
        troca = casos.fazer_pergunta(ator, experimento, request.POST.get("pergunta", ""))
    except DomainError as recusa:
        _relancar(recusa)
        return _mostrar(request, ator, experimento, recusa=recusa)
    return _depois(experimento, troca)


@pagina("POST")
def sugestao(request, ator, experimento_id):
    experimento = casos.ler(ator, experimento_id)
    try:
        return painel_.enviar_sugestao(
            request,
            experimento.edital,
            str(experimento.pk),
            lambda **consulta: _rota("experimento", experimento.pk, **consulta),
            origem=nomes.EXPERIMENTO,
            instante=experimento.instante,
            responder=lambda codigo, perfil: casos.escolher_sugestao(
                ator, experimento, codigo=codigo, perfil=perfil
            ),
        )
    except DomainError as recusa:
        _relancar(recusa)
        return _mostrar(request, ator, experimento, recusa=recusa)


@pagina("POST")
def nova(request, ator, experimento_id):
    """Outra conversa com a mesma escolha."""
    experimento = casos.ler(ator, experimento_id)
    try:
        novo = casos.recomecar(ator, experimento)
    except DomainError as recusa:
        _relancar(recusa)
        return _mostrar(request, ator, experimento, recusa=recusa)
    return redirect("interface:experimento", experimento_id=novo.pk)


@pagina("POST")
def repetir(request, ator, experimento_id, ordem):
    """Uma chamada, a pedido (FR-15715)."""
    experimento = casos.ler(ator, experimento_id)
    try:
        novo, troca = casos.repetir(
            ator, experimento, ordem=ordem, modelo=request.POST.get("modelo", "")
        )
    except DomainError as recusa:
        _relancar(recusa)
        return _mostrar(request, ator, experimento, recusa=recusa)
    return _depois(novo, troca)


@pagina("POST")
def apagar(request, ator, experimento_id):
    casos.apagar(ator, casos.ler(ator, experimento_id))
    return redirect(_rota("experimentar", apagada=1))
