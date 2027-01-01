"""O cálculo mudou desde a sua leitura: quem, com que efeito e por quê (229).

**O retrato só mostra; quem decide é a assinatura.** O formulário já levava o resumo do que foi
conferido, e o comando recusa quando ele não bate (015, FR-495 da 034). Um resumo não diz o que era
antes: por isso o formulário leva também as posições e as notas que a tela mostrou, assinadas pelo
servidor. Adulterado ou ausente, a página volta a dizer só que mudou.
"""

import base64
import uuid
from datetime import datetime
from decimal import Decimal

from django.core import signing
from django.utils import timezone

from processo_seletivo.classificacao.application import explicacao
from processo_seletivo.classificacao.domain import mudanca as dominio
from processo_seletivo.classificacao.domain.desempate import etapas_que_a_ordem_le
from processo_seletivo.classificacao.models import PosicaoNaOrdem
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.interface import porque_da_ordem
from processo_seletivo.interface.templatetags.interface_extras import contagem
from processo_seletivo.resultados.models import ResultadoEtapa

SAL = "gps.retrato-da-ordem"
#: Quantas pessoas a tabela nomeia. A Retificação que muda um peso muda a nota de todos.
NOMEADAS = 20
#: As recusas de quem grava sobre um cálculo que já não é o que foi lido.
RECUSAS = frozenset({"stale_ordering_calculation", "ordering_act_already_exists"})


def compor(proposta, lida, *, ato_vigente=None):
    """O retrato do que a tela mostra, para o formulário levar."""
    return signing.dumps(
        {
            "marco": str(proposta["marco"]["id"]),
            "lista": str(proposta["lista_id"] or ""),
            "versao": str(proposta["versao"].id),
            "vigente": str(ato_vigente.id) if ato_vigente is not None else "",
            "faixa": _ate(lida),
            "em": timezone.now().isoformat(),
            "ordem": [
                [_curto(chave), posicao, None if nota is None else str(nota)]
                for chave, (posicao, nota) in _da_proposta(proposta).items()
            ],
        },
        salt=SAL,
        compress=True,
    )


def desde_a_leitura(edital, retrato, proposta, lida, *, ato_vigente=None):
    """O que mudou desde o `retrato`, ou `None` quando não há retrato que se possa ler."""
    try:
        lido = signing.loads(retrato or "", salt=SAL)
    except signing.BadSignature:
        return None
    # O retrato de outra lista é autêntico e não serve: compararia duas ordens diferentes.
    if (lido["marco"], lido["lista"]) != (
        str(proposta["marco"]["id"]),
        str(proposta["lista_id"] or ""),
    ):
        return None
    antes = {
        _longo(chave): (posicao, None if nota is None else Decimal(nota))
        for chave, posicao, nota in lido["ordem"]
    }
    gerais = []
    retificado = lido["versao"] != str(proposta["versao"].id)
    if retificado:
        gerais.append("O Edital foi retificado.")
    if lido["vigente"] != (str(ato_vigente.id) if ato_vigente is not None else ""):
        gerais.append("Outra pessoa classificou esta lista.")
    desde = datetime.fromisoformat(lido["em"])
    return _montar(
        edital, proposta, antes, lido["faixa"], lida, gerais, desde if retificado else None
    )


def desde_o_ato(edital, ato, proposta, lida, *, ate_o_corte):
    """O que o cálculo de agora mudaria no ato vigente. `ate_o_corte` é o fim da faixa definida."""
    antes = {
        str(chave): (posicao, nota)
        for chave, posicao, nota in PosicaoNaOrdem.objects.filter(ato=ato).values_list(
            "inscricao_id", "posicao", "pontuacao_combinada"
        )
    }
    retificado = str(ato.versao_id) != str(proposta["versao"].id)
    return _montar(
        edital,
        proposta,
        antes,
        ate_o_corte,
        lida,
        [],
        ato.emitido_em if retificado else None,
    )


def em_uma_frase(mudanca):
    """`"Nilton Lacerda passa a avançar; Hugo Ferraz deixa de avançar."` — para o desfecho."""
    if mudanca is None:
        return ""
    ditas = [f"{pessoa['nome']} {_verbo(pessoa, mudanca)}" for pessoa in mudanca["pessoas"][:3]]
    resto = len(mudanca["pessoas"]) - len(ditas) + mudanca["nao_nomeadas"]
    if resto:
        ditas.append(f"e mais {contagem(resto, 'pessoa,pessoas')}")
    return " ".join(mudanca["gerais"] + ([f"{'; '.join(ditas)}."] if ditas else []))


def _verbo(pessoa, mudanca):
    if pessoa["lado"]:
        return mudanca["entra"] if pessoa["lado"] == dominio.ENTRA else mudanca["sai"]
    if pessoa["agora"] is None:
        return "saiu do cálculo"
    if pessoa["agora"]["posicao"] is None:
        return "ficou sem posição"
    if pessoa["antes"] is None or pessoa["antes"]["posicao"] is None:
        return f"entrou em {pessoa['agora']['posicao']}º"
    return f"mudou de nota e está em {pessoa['agora']['posicao']}º"


def _montar(edital, proposta, antes, ate_antes, lida, gerais, retificado_desde):
    """`retificado_desde` é o instante da leitura anterior, quando o Edital mudou depois dela."""
    agora, ate_agora = _da_proposta(proposta), _ate(lida)
    palavras = (lida or {}).get("palavras") or porque_da_ordem.AVANCAR
    lido = dominio.comparar(antes, agora, ate_antes=ate_antes, ate_agora=ate_agora)
    nomeadas = lido["pessoas"][:NOMEADAS]
    quem = {
        str(item["id"]): item
        for item in Inscricao.objects.filter(pk__in=[p["id"] for p in nomeadas]).values(
            "id", "nome", "protocolo", "status"
        )
    }
    causa = _causas(edital, proposta, nomeadas, quem, antes, agora, retificado_desde)
    if ate_antes is not None and ate_agora is not None and ate_antes != ate_agora:
        gerais = [*gerais, f"O limite era o {ate_antes}º lugar, e agora é o {ate_agora}º."]
    return {
        "gerais": gerais,
        "pessoas": [
            {
                **pessoa,
                "nome": (quem.get(pessoa["id"]) or {}).get("nome", ""),
                "protocolo": (quem.get(pessoa["id"]) or {}).get("protocolo", ""),
                "antes": _lado(pessoa["antes"]),
                "agora": _lado(pessoa["agora"]),
                "causa": causa(pessoa),
            }
            for pessoa in nomeadas
        ],
        "nao_nomeadas": len(lido["pessoas"]) - len(nomeadas),
        "so_de_posicao": lido["so_de_posicao"],
        "com_limite": ate_antes is not None and ate_agora is not None,
        # Como se diz que alguém trocou de lado: avançar, ou poder ser convocado (273).
        "entra": palavras["entra"],
        "sai": palavras["sai"],
    }


def _causas(edital, proposta, pessoas, quem, antes, agora, retificado_desde):
    """`pessoa → a causa`, dos registros: cancelamento, resultado, recurso, quem passou à frente."""
    marco, etapas = proposta["marco"], proposta["etapas"]
    lidas = set(etapas_que_a_ordem_le(marco))
    ultimos = {}
    for inscricao, etapa, origem, quando in (
        ResultadoEtapa.vigentes.filter(
            edital=edital,
            inscricao_id__in=[p["id"] for p in pessoas if p["propria"]],
        )
        .order_by("consolidado_em")
        .values_list("inscricao_id", "etapa_id", "origem", "consolidado_em")
    ):
        # Quem **entrou** no cálculo pode ter voltado por uma Etapa que o marco não lê; para os
        # outros, só o que a ordem lê muda a nota.
        if str(etapa) not in lidas and antes.get(str(inscricao)) is not None:
            continue
        nome = (etapas.get(str(etapa)) or {}).get("name") or ""
        ultimos[str(inscricao)] = (
            f"Recurso decidido na Etapa {nome}"
            if origem == ResultadoEtapa.Origem.RECURSO
            else f"Resultado da Etapa {nome}",
            quando,
        )
    fora = {}
    if any(p["agora"] is None for p in pessoas):
        # Quem deixou de estar no cálculo tem o motivo que a página da lista já sabe dizer (228).
        fora = {
            str(item["id"]): motivo
            for motivo, itens in explicacao.quem_nao_chegou(
                edital=edital,
                conteudo=proposta["versao"].content,
                perfil_id=proposta["perfil"]["id"],
                marco=marco,
                lista_id=proposta["lista_id"],
                participantes=set(agora),
            )
            for item in itens
        }

    def nomear(chaves, um, varios):
        if len(chaves) > 1:
            return f"{len(chaves)} pessoas {varios}"
        [chave] = chaves
        nome = (quem.get(chave) or {}).get("nome")
        return f"{nome} {um}" if nome else f"1 pessoa {um}"

    def causa(pessoa):
        chave = pessoa["id"]
        if (quem.get(chave) or {}).get("status") == Inscricao.Status.CANCELADA:
            return "Inscrição cancelada"
        if pessoa["agora"] is None:
            return fora.get(chave, "")
        if pessoa["propria"]:
            texto, quando = ultimos.get(chave) or ("", None)
            # Com o Edital retificado, a nota pode ter mudado sem resultado novo nenhum. **Só
            # então** é dele a causa: a Retificação do cronograma não muda a nota de ninguém.
            novo = quando is not None and retificado_desde is not None and quando > retificado_desde
            return "Retificação do Edital" if retificado_desde and not novo else texto
        passaram, deixaram = dominio.quem_passou(chave, antes, agora)
        if pessoa["lado"] == dominio.SAI and passaram:
            return nomear(passaram, "passou à frente", "passaram à frente")
        if pessoa["lado"] == dominio.ENTRA and deixaram:
            return nomear(deixaram, "deixou de estar à frente", "deixaram de estar à frente")
        return "O limite mudou de lugar"

    return causa


def _da_proposta(proposta):
    return {
        str(item["inscricao_id"]): (item["posicao"], item["pontuacao"])
        for item in proposta["posicoes"] + proposta["sem_posicao"]
    }


def _ate(lida):
    """Só a faixa **prevista** se compara: a definida é de outro ato, e pode ter ido além dela."""
    return lida["ultima"] if lida and lida["especie"] == porque_da_ordem.PREVISTA else None


def _lado(lido):
    return None if lido is None else {"posicao": lido[0], "pontuacao": lido[1]}


def _curto(chave):
    return base64.urlsafe_b64encode(uuid.UUID(chave).bytes).decode().rstrip("=")


def _longo(chave):
    return str(uuid.UUID(bytes=base64.urlsafe_b64decode(chave + "==")))


__all__ = [
    "RECUSAS",
    "compor",
    "desde_a_leitura",
    "desde_o_ato",
    "em_uma_frase",
]
