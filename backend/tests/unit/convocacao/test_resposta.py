"""A situação da resposta, combinação a combinação (211, FR-11500 a FR-11508).

Inclui o facultativo sozinho (RT-07) e o requerimento de uma chamada anterior (RT-18).

O vencimento não aparece aqui, e é o ponto: ele é condição do gesto, e nunca prova do que a pessoa
deixou de fazer.
"""

from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

from processo_seletivo.convocacao.application.documentos import ItemLido, LeituraDocumental
from processo_seletivo.convocacao.domain import documentos as dominio
from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.convocacao.domain import resposta as r

OBRIGATORIO = dominio.OBRIGATORIO
FACULTATIVO = dominio.FACULTATIVO


def item(estado, *, situacao=OBRIGATORIO, proprio=False, condicional=False):
    """Um item no estado dado; `proprio` diz se a pessoa enviou arquivo dele nesta chamada."""
    sem_arquivo = estado in (nomes.ITEM_A_APRESENTAR,)
    apresentacoes = [] if sem_arquivo else [SimpleNamespace(arquivo="x" if proprio else "")]
    return ItemLido(
        item=SimpleNamespace(situacao=situacao, chave="doc"),
        requisito={"name": "Documento", **({"requiredWhen": "se couber"} if condicional else {})},
        estado=estado,
        apresentacoes=apresentacoes,
        conferencias=[],
    )


def documentos(*itens):
    estado = dominio.estado_da_convocacao([(i.item, i.estado) for i in itens], decidida=False)
    return LeituraDocumental(itens=list(itens), estado=estado)


def requerimento(situacao=r.NAO_COMECADO, *, na_convocacao=True, nesta_chamada=True):
    return r.Requerimento(
        exigido=True,
        pedido_na_chamada=na_convocacao,
        situacao=situacao,
        enviado_em=datetime(2026, 12, 20, tzinfo=UTC) if situacao == r.ENVIADO else None,
        nesta_chamada=situacao == r.ENVIADO and nesta_chamada,
    )


A_APRESENTAR = item(nomes.ITEM_A_APRESENTAR)
CONFORME_PROPRIO = item(nomes.ITEM_CONFORME, proprio=True)
CONFORME_APROVEITADO = item(nomes.ITEM_CONFORME)


@pytest.mark.parametrize(
    "itens, pedido, esperada",
    [
        pytest.param([item(nomes.ITEM_RECEBIDO, proprio=True)], None, r.ENVIOU, id="tudo-enviado"),
        pytest.param([CONFORME_PROPRIO], None, r.ENVIOU, id="tudo-conforme"),
        pytest.param([CONFORME_PROPRIO, A_APRESENTAR], None, r.ENVIOU, id="parcial"),
        pytest.param([item(nomes.ITEM_PENDENTE, proprio=True)], None, r.ENVIOU, id="pendente"),
        pytest.param(
            [item(nomes.ITEM_COMPLEMENTADO, proprio=True)], None, r.ENVIOU, id="corrigido"
        ),
        pytest.param(
            [A_APRESENTAR, item(nomes.ITEM_RECEBIDO, situacao=FACULTATIVO, proprio=True)],
            None,
            r.ENVIOU,
            id="so-o-facultativo",
        ),
        pytest.param([A_APRESENTAR], None, r.SEM_RESPOSTA, id="nada-enviado"),
        pytest.param([A_APRESENTAR], requerimento(r.ENVIADO), r.ENVIOU, id="so-o-requerimento"),
        pytest.param([], requerimento(r.ENVIADO), r.ENVIOU, id="requerimento-enviado"),
        pytest.param([], requerimento(r.COMECADO), r.SEM_RESPOSTA, id="requerimento-rascunho"),
        pytest.param([], requerimento(), r.SEM_RESPOSTA, id="requerimento-ausente"),
        pytest.param(
            [A_APRESENTAR],
            requerimento(r.ENVIADO, nesta_chamada=False),
            r.SEM_RESPOSTA,
            id="requerimento-de-outra-chamada-nao-responde-a-esta",
        ),
        pytest.param(
            [],
            requerimento(r.ENVIADO, nesta_chamada=False),
            r.ATENDIDA,
            id="requerimento-de-outra-chamada-atende",
        ),
        pytest.param([], None, r.SEM_EXIGENCIA, id="nada-pedido"),
        pytest.param(
            [],
            requerimento(r.ENVIADO, na_convocacao=False, nesta_chamada=False),
            r.SEM_EXIGENCIA,
            id="requerimento-da-inscricao-nao-e-exigencia-da-chamada",
        ),
        pytest.param(
            [item(nomes.ITEM_A_APRESENTAR, situacao=FACULTATIVO)],
            None,
            r.SEM_EXIGENCIA,
            id="so-facultativo-por-enviar",
        ),
        pytest.param(
            [item(nomes.ITEM_RECEBIDO)], None, r.NA_COMISSAO, id="aproveitado-por-conferir"
        ),
        pytest.param(
            [item(nomes.ITEM_RECEBIDO), A_APRESENTAR],
            None,
            r.NA_COMISSAO,
            id="aproveitado-por-conferir-e-outro-devido",
        ),
        pytest.param([CONFORME_APROVEITADO], None, r.ATENDIDA, id="aproveitado-e-conforme"),
        pytest.param(
            [CONFORME_APROVEITADO, A_APRESENTAR],
            None,
            r.SEM_RESPOSTA,
            id="aproveitado-e-o-resto-nao",
        ),
        pytest.param(
            [CONFORME_APROVEITADO],
            requerimento(),
            r.SEM_RESPOSTA,
            id="aproveitado-sem-requerimento",
        ),
        pytest.param(
            [item(nomes.ITEM_A_APRESENTAR, condicional=True)], None, r.NA_COMISSAO, id="condicional"
        ),
        pytest.param(
            [item(nomes.ITEM_A_APRESENTAR, condicional=True), A_APRESENTAR],
            None,
            r.SEM_RESPOSTA,
            id="condicional-e-outro-devido",
        ),
        pytest.param(
            [item(nomes.ITEM_PENDENTE, condicional=True)],
            None,
            r.SEM_RESPOSTA,
            id="condicional-que-a-comissao-disse-devido",
        ),
        pytest.param(
            [item(nomes.ITEM_NAO_SE_APLICA, condicional=True)],
            None,
            r.ATENDIDA,
            id="condicional-afastado",
        ),
        pytest.param(
            [item(nomes.ITEM_NAO_SE_APLICA)],
            None,
            r.NA_COMISSAO,
            id="nao-se-aplica-sem-condicao-e-da-comissao",
        ),
    ],
)
def test_a_situacao(itens, pedido, esperada):
    lida = r.derivar(documentos(*itens), pedido or r.SEM_REQUERIMENTO)
    assert lida.situacao == esperada
    assert lida.entra_no_lote == (esperada == r.SEM_RESPOSTA)


def test_o_envio_sucedido_por_rascunho_continua_sendo_resposta():
    """RT-67: o vigente é um rascunho, e o envio desta chamada aconteceu."""
    lida = r.derivar(
        documentos(),
        r.Requerimento(
            exigido=True, pedido_na_chamada=True, situacao=r.COMECADO, nesta_chamada=True
        ),
    )
    assert lida.situacao == r.ENVIOU and lida.entrega_incompleta and not lida.pronta


def test_a_lista_incompleta_so_importa_a_quem_nada_enviou():
    """FR-11504: a falha é do registro, e não prova que a pessoa devia algo."""
    assert r.derivar(documentos(A_APRESENTAR), lista_completa=False).situacao == r.INDETERMINADA
    assert r.derivar(documentos(CONFORME_PROPRIO), lista_completa=False).situacao == r.ENVIOU


class TestONomeDoCaso:
    """FR-11525: entrega incompleta e documentação desconforme não são não atendimento."""

    def test_incompleta_por_documento_e_por_requerimento(self):
        por_documento = r.derivar(documentos(CONFORME_PROPRIO, A_APRESENTAR))
        assert por_documento.entrega_incompleta
        assert not por_documento.documentacao_desconforme
        por_requerimento = r.derivar(documentos(CONFORME_PROPRIO), requerimento(r.COMECADO))
        assert por_requerimento.entrega_incompleta

    def test_desconforme_e_as_duas_juntas(self):
        pendente = item(nomes.ITEM_PENDENTE, proprio=True)
        so_desconforme = r.derivar(documentos(pendente))
        assert so_desconforme.documentacao_desconforme and not so_desconforme.entrega_incompleta
        ambas = r.derivar(documentos(pendente, A_APRESENTAR))
        assert ambas.documentacao_desconforme and ambas.entrega_incompleta

    def test_quem_nada_enviou_nao_tem_entrega_incompleta(self):
        nada = r.derivar(documentos(A_APRESENTAR))
        assert not nada.entrega_incompleta and not nada.documentacao_desconforme


class TestAPronta:
    """FR-11537: pronta é documentos conferidos **e** requerimento exigido enviado."""

    @pytest.mark.parametrize(
        "itens, pedido, pronta",
        [
            ([CONFORME_PROPRIO], None, True),
            ([CONFORME_PROPRIO], requerimento(r.ENVIADO), True),
            ([CONFORME_PROPRIO], requerimento(r.COMECADO), False),
            ([], requerimento(r.ENVIADO), True),
            # RT-68: enviado em chamada anterior, ele atende, mas a pessoa ainda não respondeu.
            ([], requerimento(r.ENVIADO, nesta_chamada=False), False),
            (
                [item(nomes.ITEM_A_APRESENTAR, situacao=FACULTATIVO)],
                requerimento(r.ENVIADO, nesta_chamada=False),
                False,
            ),
            ([CONFORME_PROPRIO], requerimento(r.ENVIADO, nesta_chamada=False), True),
            ([], None, False),
            ([item(nomes.ITEM_RECEBIDO, proprio=True)], requerimento(r.ENVIADO), False),
            ([CONFORME_PROPRIO, A_APRESENTAR], None, False),
        ],
    )
    def test_pronta(self, itens, pedido, pronta):
        assert r.derivar(documentos(*itens), pedido or r.SEM_REQUERIMENTO).pronta is pronta
