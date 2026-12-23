"""O atendimento da convocação: a situação, o que fazer e os passos (214, FR-11801 a FR-11811)."""

import re
import uuid
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

from processo_seletivo.convocacao.domain import nomes, o_que_fazer
from processo_seletivo.editais.domain import secoes
from processo_seletivo.portal import atendimento as a
from processo_seletivo.portal import obrigacoes as o
from processo_seletivo.requerimentos.domain import nomes as req
from tests.unit.portal.test_obrigacoes_da_convocacao import VENCIMENTO, disp, lido, projetar

EM_CURSO = nomes.CONVOCADO_PRAZO_EM_CURSO
NAO_INICIADO = nomes.CONVOCADO_PRAZO_NAO_INICIADO
VENCIDO = nomes.CONVOCADO_VENCIMENTO_DECORRIDO
INSCRICAO = SimpleNamespace(id=uuid.uuid4(), edital_id=uuid.uuid4())
FALTA = nomes.ITEM_A_APRESENTAR
RECEBIDO = nomes.ITEM_RECEBIDO


def secao(chave, titulo, texto):
    return {"key": chave, "title": titulo, "order": 1, "type": "TEXTUAL", "content": texto}


CONTEUDO = {
    "sections": [
        secao("convocacao", "Da Convocação", "A convocação sai no portal."),
        secao("matricula", "Da Matrícula", "Compareça à secretaria."),
        secao("recursos", "Dos Recursos", "Cabe recurso em dois dias."),
    ]
}


def ler(
    itens=None, *, politica=None, estado=EM_CURSO, especie=None, final="", conteudo=None, **kwargs
):
    """O atendimento, montado como a view o monta."""
    momento = o.ABERTA
    if especie:
        momento = o.DECIDIDA
    elif final:
        momento = o.ENCERRADA_PELO_PROCESSO
    elif estado == VENCIDO:
        momento = o.ENCERRADA_PELO_PRAZO
    aberta = momento == o.ABERTA
    requerimento = ""
    if politica is not None and politica.exigido:
        requerimento = "conferir" if politica.enviado else "preencher" if aberta else ""
    return a.do_candidato(
        inscricao=INSCRICAO,
        obrigacoes=projetar(itens, momento, requerimento=politica, estado=estado)
        if itens
        else None,
        politica=politica,
        requerimento=requerimento,
        estado=estado,
        desfecho=SimpleNamespace(especie=especie) if especie else None,
        vencimento=kwargs.get("vencimento", VENCIMENTO),
        status_do_processo=final,
        conteudo=conteudo,
        rotulo_do_desfecho="Vaga aceita" if especie else "",
    )


ENVIADO = disp(status=req.ENVIADO)
#: Cada célula da matriz desta entrega: os argumentos, a situação e o estado de "Sua parte".
MATRIZ = {
    "documentos a enviar": (dict(itens=[lido(FALTA)]), a.TAREFA_NO_GPS, a.AGORA),
    "documento a corrigir": (
        dict(itens=[lido(nomes.ITEM_PENDENTE), lido(RECEBIDO)]),
        a.TAREFA_NO_GPS,
        a.AGORA,
    ),
    "documentos enviados, falta o Requerimento": (
        dict(itens=[lido(RECEBIDO)], politica=disp()),
        a.TAREFA_NO_GPS,
        a.AGORA,
    ),
    "só o Requerimento": (dict(politica=disp()), a.TAREFA_NO_GPS, a.AGORA),
    "nada pedido": ({}, a.SO_NO_EDITAL, a.AGORA),
    "Requerimento da inscrição, enviado": (
        dict(politica=disp(req.NA_INSCRICAO, status=req.ENVIADO)),
        a.SO_NO_EDITAL,
        a.AGORA,
    ),
    "tudo enviado": (dict(itens=[lido(RECEBIDO)]), a.PARTE_FEITA, a.FEITO),
    "tudo conferido": (dict(itens=[lido(nomes.ITEM_CONFORME)]), a.PARTE_FEITA, a.FEITO),
    "Requerimento enviado": (dict(politica=ENVIADO), a.PARTE_FEITA, a.FEITO),
    "só opcional": (
        dict(itens=[lido(FALTA, obrigatorio=False)]),
        a.PARTE_FEITA,
        a.NADA_OBRIGATORIO,
    ),
    "vencida, faltou": (
        dict(itens=[lido(FALTA)], estado=VENCIDO),
        a.VENCIDA,
        a.PRAZO_ENCERRADO,
    ),
    "vencida, tudo enviado": (dict(itens=[lido(RECEBIDO)], estado=VENCIDO), a.VENCIDA, a.FEITO),
    "vencida, nada pedido": (dict(estado=VENCIDO), a.VENCIDA, a.SEM_REGISTRO),
    "Processo encerrado, faltou": (
        dict(itens=[lido(FALTA)], final="ENCERRADO"),
        a.FECHADA,
        a.ENVIO_ENCERRADO,
    ),
    "Processo cancelado, nada pedido": (dict(final="CANCELADO"), a.FECHADA, a.SEM_REGISTRO),
    "Processo encerrado vence o prazo": (
        dict(estado=VENCIDO, final="ENCERRADO"),
        a.FECHADA,
        a.SEM_REGISTRO,
    ),
    "resultado, nada pedido": (dict(especie=nomes.ACEITE), a.RESULTADO, a.SEM_REGISTRO),
    "resultado vence o Processo encerrado": (
        dict(especie=nomes.ACEITE, final="ENCERRADO"),
        a.RESULTADO,
        a.SEM_REGISTRO,
    ),
}


@pytest.fixture(params=MATRIZ, ids=list(MATRIZ))
def celula(request):
    argumentos, situacao, sua_parte = MATRIZ[request.param]
    return ler(**argumentos), situacao, sua_parte


def frases(lido_):
    passos = " ".join(f"{p.nome} {p.estado} {p.detalhe}" for p in lido_.passos)
    elos = " ".join(e.rotulo for e in (lido_.acao, *lido_.secundarios) if e)
    return " ".join((lido_.titulo_do_bloco, *lido_.frases, lido_.proximo_passo, passos, elos))


def test_a_situacao_e_sua_parte(celula):
    """FR-11801 e FR-11805, pela primeira linha que vale."""
    lido_, situacao, sua_parte = celula
    assert lido_.situacao == situacao
    assert lido_.passos[1].estado == sua_parte


def test_quatro_passos_e_no_maximo_um_atual(celula):
    lido_, _, _ = celula
    assert [p.nome for p in lido_.passos] == [
        "Convocação",
        "Sua parte",
        "Com a comissão",
        "Resultado",
    ]
    assert sum(p.atual for p in lido_.passos) == (0 if lido_.situacao == a.FECHADA else 1)
    assert all(p.estado for p in lido_.passos), "o estado é palavra (FR-11805)"


def test_sempre_ha_um_caminho_que_nao_e_desistir(celula):
    """FR-11811: ação onde há o que fazer; link onde não há."""
    lido_, situacao, _ = celula
    assert (lido_.acao is not None) == (situacao in a.A_FAZER)
    assert lido_.acao or lido_.secundarios or lido_.proximo_passo_no_edital


def test_nenhuma_frase_diz_o_que_o_gps_nao_sabe(celula):
    """FR-11804, FR-11805."""
    lido_, _, _ = celula
    texto = frases(lido_).lower()
    assert not re.search(r"concluíd|aprovad|ocupada|tudo certo|enviou tudo|%", texto)
    assert "siga as instruções" not in texto


def test_o_que_nao_foi_pedido_nao_e_feito_nem_dispensado():
    """FR-11803, FR-11804: a página diz o que sabe, e não que não há nada a fazer."""
    aberta, vencida = ler(), ler(estado=VENCIDO)
    assert aberta.frases == (o_que_fazer.SEM_PEDIDO_NO_GPS,)
    assert aberta.acao.rotulo == a.VER_O_EDITAL
    for lido_ in (aberta, vencida):
        assert a.O_GPS_NAO_RECEBE in frases(lido_)
        assert a.FEITO not in [p.estado for p in lido_.passos[1:]]


def test_vencida_sem_pedido_nao_manda_atender_nem_fala_de_envio():
    """FR-11808."""
    texto = " ".join((*ler(estado=VENCIDO).frases, ler(estado=VENCIDO).contato))
    assert "enviou" not in texto and "atenda" not in texto.lower()
    assert o.NUCLEO_DO_PRAZO in texto and a.GUARDE_O_COMPROVANTE in texto


@pytest.mark.parametrize("final", ["ENCERRADO", "CANCELADO"])
def test_processo_encerrado_nao_promete_conferencia_nem_resultado(final):
    """D-015 da `118`: em estado final, ninguém confere nem registra."""
    lido_ = ler(final=final)
    participio = o.ENCERRADO_OU_CANCELADO[final]
    assert f"foi {participio}" in lido_.frases[0]
    assert lido_.passos[2].estado == f"Processo {participio}"
    assert a.AINDA_VAI_REGISTRAR not in frases(lido_) and a.APARECE_AQUI not in frases(lido_)


def test_a_consequencia_so_com_o_que_fazer_e_prazo_correndo(celula):
    lido_, situacao, _ = celula
    assert lido_.cabe_a_consequencia is (situacao in a.A_FAZER)


@pytest.mark.parametrize(
    "argumentos", [dict(estado=NAO_INICIADO), dict(vencimento=None)], ids=["não iniciado", "sem"]
)
def test_sem_prazo_correndo_a_frase_nao_fala_de_prazo(argumentos):
    """FR-11810, e o caso sem vencimento: a página não aponta um prazo que não mostra."""
    lido_ = ler(**argumentos)
    assert not lido_.cabe_a_consequencia
    assert lido_.frases == (o_que_fazer.SEM_PEDIDO_NO_GPS_NEM_PRAZO,)


def test_as_contagens_vao_aos_passos_sem_zeros():
    """FR-3865 da `121`, revista: sem barra, sem percentual, e só o que conta algo."""
    lido_ = ler([lido(FALTA), lido(FALTA), lido(nomes.ITEM_PENDENTE), lido(RECEBIDO)])
    assert lido_.passos[1].detalhe == "A corrigir: 1. A enviar: 2."
    assert (lido_.passos[2].estado, lido_.passos[2].detalhe) == (
        a.EM_PARALELO,
        "Aguardando conferência: 1.",
    )


def test_o_requerimento_recebido_diz_quando():
    em = datetime(2026, 12, 23, 13, 5, tzinfo=UTC)
    politica = SimpleNamespace(enviado_em=em)
    assert a.requerimento_recebido(politica).startswith(
        "Recebemos o seu Requerimento de Matrícula em 23/12/2026, às 10h05."
    )


def test_a_ressalva_so_fala_do_que_enviar_a_quem_algo_foi_pedido():
    assert ler().ressalva == a.RESSALVA_SEM_PEDIDO
    assert ler(politica=disp()).ressalva == o.RESSALVA_DA_MATRICULA
    assert ler(estado=VENCIDO).ressalva == ""


class TestOTrechoDoEdital:
    """FR-11803, D-009."""

    def test_as_duas_secoes_com_o_titulo_do_edital(self):
        trechos = ler(conteudo=CONTEUDO).trechos
        assert [(t.titulo, t.texto) for t in trechos] == [
            ("Da Convocação", "A convocação sai no portal."),
            ("Da Matrícula", "Compareça à secretaria."),
        ]

    def test_vazia_nao_aparece(self):
        assert ler(conteudo={"sections": [secao("matricula", "Da Matrícula", " ")]}).trechos == ()

    def test_por_perguntas_as_partes_da_matricula_vem_juntas(self):
        """A instrução pode estar no acesso ao curso, sob o mesmo título da matrícula."""
        textos = {"matricula": "Compareça.", "acesso-ao-curso": "Use o ambiente virtual."}
        conteudo = {
            "sections": [
                {"key": s.key, "title": s.title, "order": s.order, "content": textos.get(s.key, "")}
                for s in secoes.CATALOGO_DA_069
            ]
        }
        (trecho,) = a.trechos_do_edital(conteudo)
        assert trecho.titulo == "Como será a matrícula?"
        assert trecho.texto.startswith("Compareça.\n\n")
        assert trecho.texto.endswith("\n\nUse o ambiente virtual.")

    def test_so_onde_nada_foi_pedido(self):
        assert ler([lido(FALTA)], conteudo=CONTEUDO).trechos == ()


class TestOProximoPasso:
    """FR-6410 a FR-6414 da `156`, por FR-11809."""

    @pytest.mark.parametrize("especie", [nomes.ACEITE, nomes.REGULARIZACAO])
    def test_a_secao_da_matricula_ou_o_edital(self, especie):
        assert ler(especie=especie, conteudo=CONTEUDO).proximo_passo_em_texto == (
            "O Edital explica o que vem depois em «Da Matrícula»."
        )
        sem = ler(especie=especie)
        assert sem.proximo_passo_em_texto == (
            "Consulte o Edital publicado para saber o que vem depois."
        )

    def test_por_perguntas_o_titulo_e_o_do_documento(self):
        """R-003 da `156`: a seção sai pelo texto de qualquer parte dela."""
        conteudo = {
            "sections": [
                {
                    "key": s.key,
                    "title": s.title,
                    "order": s.order,
                    "content": "Pelo portal." if s.key == "acesso-ao-curso" else "",
                }
                for s in secoes.CATALOGO_DA_069
            ]
        }
        assert ler(especie=nomes.ACEITE, conteudo=conteudo).proximo_passo_em_texto == (
            "O Edital explica o que vem depois em «Como será a matrícula?»."
        )

    def test_o_indeferimento_aponta_o_recurso_que_o_edital_tem(self):
        com = ler(especie=nomes.INDEFERIMENTO, conteudo=CONTEUDO)
        assert com.proximo_passo_em_texto == ("O Edital diz se e como recorrer em «Dos Recursos».")
        assert ler(especie=nomes.INDEFERIMENTO).proximo_passo_em_texto == ""

    @pytest.mark.parametrize("especie", nomes.ESPECIES_DE_DESFECHO)
    def test_todo_resultado_tem_contato_e_caminho(self, especie):
        lido_ = ler(especie=especie)
        assert lido_.contato
        assert lido_.proximo_passo_no_edital or lido_.secundarios


@pytest.mark.parametrize("especie", nomes.ESPECIES_DE_DESFECHO)
def test_o_verde_e_so_de_quem_foi_incluido(especie):
    esperada = "nada-a-fazer" if especie in nomes.DESFECHOS_QUE_INCLUEM else "encerrado"
    assert ler(especie=especie).marca == esperada
