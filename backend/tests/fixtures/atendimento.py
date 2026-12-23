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
):
    documentos = LeituraDocumental(
        itens=list(itens),
        estado=dominio.estado_da_convocacao([(i.item, i.estado) for i in itens], decidida=False),
    )
    aberta = desfecho is None and renuncia is None
    identidade = uuid4()
    return {
        "convocacao": SimpleNamespace(id=identidade, inscricao_id=uuid4(), vencimento="v"),
        "inscricao": {"nome": nome, "protocolo": f"INS-{str(identidade)[:8]}"},
        "estado": estado,
        "desfecho": desfecho,
        "renuncia": renuncia,
        "enviadaEm": None if estado == NAO_INICIADO else "e",
        "resposta": r.derivar(documentos, pedido, lista_completa=lista_completa)
        if aberta
        else None,
    }
