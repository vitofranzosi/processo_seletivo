"""O que os visitantes perguntaram ao assistente na página pública do Edital (258).

**Para agir durante a seleção**: a lista traz o que o assistente não encontrou e o que ele respondeu
e não esclareceu, enquanto ainda dá tempo de um comunicado ou de uma Retificação.

**Quem lê é quem gere a comissão** (`pode_gerir_comissao`, D-007): o Gestor da unidade e a
presidência deste Processo. O texto é livre, e de candidatos.

**Dois períodos na mesma página** (FR-16221): os números abrangem todo o uso, e as perguntas ficam
pelo prazo da retenção. Por isso a lista vazia tem mais de uma razão, e a página diz qual
(FR-16222).

**Só lê** (FR-16223): nem exporta, nem grava.
"""

from __future__ import annotations

from django.conf import settings
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import Http404
from django.shortcuts import render
from django.views.decorators.http import require_http_methods

from processo_seletivo.comissoes.domain.autorizacao import (
    BASES_DA_GESTAO_DA_COMISSAO,
    pode_gerir_comissao,
)
from processo_seletivo.duvidas.application import uso
from processo_seletivo.duvidas.domain import retencao
from processo_seletivo.duvidas.domain.estruturas import (
    DEPENDE_DA_LEITURA,
    DETALHE_EM_ANEXO,
    FONTES_DIVERGENTES,
    NAO_INFORMA,
    RESPONDIDA,
)
from processo_seletivo.duvidas.domain.estruturas_do_piloto import (
    DECISAO_NAO_TOMADA,
    ESTADOS_MOSTRADOS,
    FORA_DO_ESCOPO,
    OUTRA_SELECAO,
    PAGINA,
)
from processo_seletivo.duvidas.models import TrocaDoPiloto
from processo_seletivo.interface import identidade
from processo_seletivo.interface import painel_do_assistente as painel_
from processo_seletivo.processos.models import Edital
from processo_seletivo.publicacoes.application.selectors import effective_version
from processo_seletivo.seguranca.application.authorization import require_authorization_base
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.http import marcar_como_privada

POR_PAGINA = 20

#: O tipo de cada resposta, para quem conduz a seleção. O primeiro **não** afirma que a informação
#: falta no Edital: quem o diz é o assistente, que pode não a ter achado (FR-16224).
NOME_DO_TIPO = {
    NAO_INFORMA: "Informação não encontrada pelo assistente",
    RESPONDIDA: "Respondida com o Edital",
    DEPENDE_DA_LEITURA: "Depende da leitura do Edital",
    DETALHE_EM_ANEXO: "O detalhe está num anexo",
    FONTES_DIVERGENTES: "Trechos do Edital que divergem",
    DECISAO_NAO_TOMADA: "Decisão que cabe à comissão",
    OUTRA_SELECAO: "Pergunta sobre outra seleção",
    FORA_DO_ESCOPO: "Fora do assunto do Edital",
}

NAO_ENCONTRADA = Q(tipo=NAO_INFORMA)
NAO_ESCLARECEU = Q(esclareceu=False)
MOSTRADAS = Q(estado__in=ESTADOS_MOSTRADOS)
#: "Merecem atenção" é a união numa consulta só: a pergunta que cabe nos dois filtros aparece uma
#: vez. "Todas" não filtra nada, e por isso traz também as que ficaram sem resposta (FR-16230).
ATENCAO, TODAS = "atencao", "todas"
FILTROS = {
    ATENCAO: ("Merecem atenção", MOSTRADAS & (NAO_ENCONTRADA | NAO_ESCLARECEU)),
    "nao-encontrada": ("Informação não encontrada", MOSTRADAS & NAO_ENCONTRADA),
    "nao-esclareceu": ("Não esclareceu", MOSTRADAS & NAO_ESCLARECEU),
    TODAS: ("Todas as perguntas", Q()),
}
PADRAO = ATENCAO
SEM_RESPOSTA = "Sem resposta"

# Por que a lista está vazia (FR-16222).
NINGUEM_PERGUNTOU, JA_SAIRAM = "ninguem-perguntou", "ja-sairam"
NENHUMA_MERECE, FILTRO_VAZIO = "nenhuma-merece", "filtro-vazio"


def pode_ver(ator, edital) -> bool:
    return pode_gerir_comissao(ator, edital.processo) is not None


def _versao_vigente(edital_id) -> str:
    try:
        return str(effective_version(edital_id=edital_id).id)
    except DomainError:
        return ""


def _por_tipo(numeros):
    """Uma linha por tipo de resposta mostrada, da mais frequente; as sem resposta, por último."""
    somas = {}
    for linha in numeros.linhas:
        if linha.mostrada:
            soma = somas.setdefault(linha.tipo, [0, 0, 0])
            soma[0] += linha.perguntas
            soma[1] += linha.esclareceu
            soma[2] += linha.nao_esclareceu
    return [
        {
            "nome": NOME_DO_TIPO.get(tipo, "Outra"),
            "perguntas": perguntas,
            "esclareceu": sim,
            "nao_esclareceu": nao,
            "sem_avaliacao": perguntas - sim - nao,
        }
        for tipo, (perguntas, sim, nao) in sorted(
            somas.items(), key=lambda item: (-item[1][0], NOME_DO_TIPO.get(item[0], ""))
        )
    ]


def _pergunta(troca, versao_vigente):
    """A pergunta como a lista a mostra. Sem resposta, vai o que o candidato leu no lugar dela, e
    nunca o que o GPS barrou, que ninguém leu."""
    lida = painel_.mensagem(troca, versao_vigente=versao_vigente)
    maxima = settings.ASSISTENTE_PERGUNTA_MAXIMA
    pergunta = troca.pergunta.strip() or "(pergunta vazia)"
    if len(pergunta) > maxima:  # a recusada por tamanho fica gravada inteira
        pergunta = pergunta[:maxima].rstrip() + "…"
    tipo = NOME_DO_TIPO.get(troca.tipo, "Outra") if lida["respondida"] else SEM_RESPOSTA
    return {
        **lida,
        "pergunta": pergunta,
        "quando": troca.criada_em,
        "tipo": tipo,
        "nao_encontrada": lida["respondida"] and troca.tipo == NAO_INFORMA,
    }


def _vazia(numeros, contagens, filtro):
    if not numeros.perguntas:
        return NINGUEM_PERGUNTOU
    if not contagens[TODAS]:
        return JA_SAIRAM
    if contagens[filtro]:
        return ""
    return NENHUMA_MERECE if filtro == ATENCAO else FILTRO_VAZIO


@require_http_methods(["GET"])
def duvidas_dos_visitantes(request, edital_id):
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    edital = (
        Edital.objects.filter(pk=edital_id, institution_scope=ator.institution_scope)
        .select_related("processo")
        .first()
    )
    if edital is None:
        raise Http404
    require_authorization_base(pode_ver(ator, edital), bases=BASES_DA_GESTAO_DA_COMISSAO)

    filtro = request.GET.get("mostrar", PADRAO)
    if filtro not in FILTROS:
        filtro = PADRAO
    numeros = uso.numeros(edital.pk)
    guardadas = TrocaDoPiloto.objects.filter(origem=PAGINA, edital=edital)
    contagens = guardadas.aggregate(
        **{
            chave.replace("-", "_"): Count("pk", filter=regra)
            for chave, (_, regra) in FILTROS.items()
        }
    )
    contagens = {chave.replace("_", "-"): quantas for chave, quantas in contagens.items()}
    pagina = Paginator(
        guardadas.filter(FILTROS[filtro][1]).order_by("-criada_em", "-pk"), POR_PAGINA
    ).get_page(request.GET.get("pagina"))
    vigente = _versao_vigente(edital.pk)
    return marcar_como_privada(
        render(
            request,
            "interface/duvidas_dos_visitantes.html",
            {
                "edital": edital,
                "processo": edital.processo,
                "numeros": numeros,
                "por_tipo": _por_tipo(numeros),
                "partes": uso.partes_mais_citadas(edital.pk),
                "dias": retencao.PRAZO.days,
                "filtro": filtro,
                "e_todas": filtro == TODAS,
                "filtros": [
                    {"codigo": codigo, "rotulo": rotulo, "quantidade": contagens[codigo]}
                    for codigo, (rotulo, _) in FILTROS.items()
                ],
                "pagina": pagina,
                "perguntas": [_pergunta(troca, vigente) for troca in pagina],
                "vazia": _vazia(numeros, contagens, filtro),
            },
        )
    )
