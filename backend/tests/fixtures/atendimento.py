"""Linhas da leitura do recorte montadas à mão, uma por situação do data-model da `216`.

Sem banco: o que se prova com elas é a classificação, a consulta e as colunas.
"""

from types import SimpleNamespace
from uuid import uuid4

from processo_seletivo.convocacao.application.documentos import ItemLido, LeituraDocumental
from processo_seletivo.convocacao.domain import documentos as dominio
from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.convocacao.domain import resposta as r

EM_CURSO = nomes.CONVOCADO_PRAZO_EM_CURSO
VENCIDA = nomes.CONVOCADO_VENCIMENTO_DECORRIDO
NAO_INICIADO = nomes.CONVOCADO_PRAZO_NAO_INICIADO

A_APRESENTAR = nomes.ITEM_A_APRESENTAR
RECEBIDO = nomes.ITEM_RECEBIDO
PENDENTE = nomes.ITEM_PENDENTE
CONFORME = nomes.ITEM_CONFORME


def item(
    chave,
    estado=A_APRESENTAR,
    *,
    situacao=dominio.OBRIGATORIO,
    condicional=False,
    arquivo=True,
    nome=None,
    ordem=0,
    gravada_em="1",
    nunca_enviado=False,
):
    """`arquivo=False` é o aproveitado; `nunca_enviado`, o pendente sem apresentação nenhuma."""
    vazio = estado == A_APRESENTAR or nunca_enviado
    requisito = {"name": nome or chave.capitalize(), "order": ordem}
    if condicional:
        requisito["requiredWhen"] = "se couber"
    return ItemLido(
        item=SimpleNamespace(
            situacao=situacao, chave=chave, requisito_id=uuid4(), gravada_em=gravada_em
        ),
        requisito=requisito,
        estado=estado,
        apresentacoes=[]
        if vazio
        else [SimpleNamespace(arquivo="x" if arquivo else "", id=uuid4(), sucessora=None)],
        conferencias=[],
    )


def requerimento(situacao=r.NAO_COMECADO):
    return r.Requerimento(
        exigido=True,
        pedido_na_chamada=True,
        situacao=situacao,
        nesta_chamada=situacao == r.ENVIADO,
    )


def linha(
    estado,
    *itens,
    pedido=r.SEM_REQUERIMENTO,
    desfecho=None,
    renuncia=None,
    nome="Pessoa",
    lista_completa=True,
    orientacao="",
):
    documentos = LeituraDocumental(
        itens=list(itens),
        estado=dominio.estado_da_convocacao([(i.item, i.estado) for i in itens], decidida=False),
    )
    aberta = desfecho is None and renuncia is None
    identidade = uuid4()
    return {
        "convocacao": SimpleNamespace(
            id=identidade, inscricao_id=uuid4(), vencimento="v", especie=nomes.VAGA_INICIAL
        ),
        "inscricao": {"nome": nome, "protocolo": f"INS-{str(identidade)[:8]}"},
        "estado": estado,
        "desfecho": desfecho,
        "renuncia": renuncia,
        "enviadaEm": None if estado == NAO_INICIADO else "e",
        "resposta": r.derivar(
            documentos, pedido, lista_completa=lista_completa, orientacao=orientacao
        )
        if aberta
        else None,
    }


def endereco_da_pessoa(convocacao, consulta=""):
    from django.urls import reverse

    return (
        reverse(
            "interface:convocacao-da-pessoa",
            args=[convocacao.edital_id, convocacao.marco_id, convocacao.id],
        )
        + consulta
    )


def pagina_da_pessoa(client, convocacao, consulta=""):
    """A página da convocação, onde moram os atos que eram do cartão (216)."""
    resposta = client.get(endereco_da_pessoa(convocacao, consulta))
    assert resposta.status_code == 200, resposta.status_code
    return resposta.content.decode()


def pagina_da_unica(client, edital):
    """A da única convocação vigente do Edital."""
    from processo_seletivo.convocacao.models import Convocacao

    return pagina_da_pessoa(client, Convocacao.objects.get(edital=edital, sucessoras__isnull=True))


def documentos_na_convocacao(quantos):
    """`quantos` documentos pedidos só na convocação, com nomes do tamanho dos publicados."""
    from tests.fixtures.documentos_da_convocacao import IDENTIDADE, _documento
    from tests.fixtures.edital import identificador

    return [
        _documento(IDENTIDADE, "identidade", "Documento de identificação", 1),
        *(
            _documento(
                identificador(2160 + n, 0),
                f"pedido-{n}",
                f"Comprovante número {n} de quitação e de regularidade do convocado",
                n + 1,
                momento="AT_CALL",
            )
            for n in range(1, quantos + 1)
        ),
    ]


def semear_comunicadas(edital, quantas, *, desde=0, vencimento):
    """`quantas` convocações com mensagem enviada e a lista de documentos gravada.

    Direto no banco, como o `semear` da medição: o que se prova é a leitura.
    """
    from django.utils import timezone

    from processo_seletivo.convocacao.application.documentos import gravar_lista_da_chamada
    from processo_seletivo.convocacao.models import ComunicacaoEmitida, Convocacao
    from processo_seletivo.publicacoes.application.selectors import effective_version
    from tests.performance.test_convocacao import semear

    inscricoes = semear(edital, quantas, desde=desde, vencimento=vencimento)
    convocacoes = list(
        Convocacao.objects.filter(inscricao__in=inscricoes).select_related("inscricao")
    )
    versao = effective_version(edital_id=edital.id)
    for convocacao in convocacoes:
        gravar_lista_da_chamada(convocacao, versao=versao)
    ComunicacaoEmitida.objects.bulk_create(
        ComunicacaoEmitida(
            convocacao=convocacao,
            forma="INDIVIDUAL_MESSAGE",
            enviado_em=timezone.now(),
            resultado="ENVIADA",
        )
        for convocacao in convocacoes
    )
    return convocacoes
