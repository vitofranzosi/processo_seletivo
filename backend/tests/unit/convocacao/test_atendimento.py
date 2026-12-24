"""Em que grupo e em que passo está cada convocação, condição a condição (216, data-model)."""

import pytest

from processo_seletivo.convocacao.domain import alcance, nomes
from processo_seletivo.convocacao.domain import atendimento as a
from processo_seletivo.convocacao.domain import orientacao as o
from processo_seletivo.convocacao.domain import resposta as r
from tests.fixtures import atendimento as f

CASOS = [
    ("renuncia", f.linha(f.EM_CURSO, renuncia="r"), a.INDIVIDUAL, a.RENUNCIA),
    (
        "renuncia-depois-do-aceite",
        f.linha(nomes.DESFECHADO, renuncia="r", desfecho="d"),
        a.INDIVIDUAL,
        a.RENUNCIA,
    ),
    ("decidida", f.linha(nomes.DESFECHADO, desfecho="d"), a.DECIDIDA, a.DECIDIDO),
    (
        "nao-comunicada",
        f.linha(f.NAO_INICIADO, f.item("diploma")),
        a.NAO_INICIADO,
        a.COMUNICAR,
    ),
    ("sem-envio", f.linha(f.VENCIDA, f.item("diploma")), a.SEM_ENVIO, a.REGISTRAR),
    (
        "so-rascunho-do-requerimento",
        f.linha(f.VENCIDA, pedido=f.requerimento(r.COMECADO)),
        a.SEM_ENVIO,
        a.REGISTRAR,
    ),
    (
        "vencida-a-conferir",
        f.linha(f.VENCIDA, f.item("diploma", f.RECEBIDO), f.item("historico")),
        a.INDIVIDUAL,
        a.CONFERIR,
    ),
    ("vencida-pronta", f.linha(f.VENCIDA, f.item("diploma", f.CONFORME)), a.INDIVIDUAL, a.PRONTA),
    (
        "vencida-incompleta",
        f.linha(f.VENCIDA, f.item("diploma", f.CONFORME), f.item("historico")),
        a.INDIVIDUAL,
        a.DECIDIR,
    ),
    (
        "vencida-desconforme",
        f.linha(f.VENCIDA, f.item("diploma", f.PENDENTE)),
        a.INDIVIDUAL,
        a.DECIDIR,
    ),
    (
        "vencida-sob-condicao",
        f.linha(f.VENCIDA, f.item("quitacao", condicional=True)),
        a.INDIVIDUAL,
        a.DECIDIR,
    ),
    ("vencida-nada-exigido", f.linha(f.VENCIDA), a.INDIVIDUAL, a.DECIDIR),
    (
        "vencida-lista-incompleta",
        f.linha(f.VENCIDA, f.item("diploma"), lista_completa=False),
        a.INDIVIDUAL,
        a.DECIDIR,
    ),
    (
        "em-curso-a-conferir",
        f.linha(f.EM_CURSO, f.item("diploma", f.RECEBIDO)),
        a.EM_CURSO,
        a.CONFERIR,
    ),
    ("em-curso-pronta", f.linha(f.EM_CURSO, f.item("diploma", f.CONFORME)), a.EM_CURSO, a.PRONTA),
    (
        "em-curso-a-refazer",
        f.linha(f.EM_CURSO, f.item("diploma", nomes.ITEM_NAO_SE_APLICA), f.item("x", f.PENDENTE)),
        a.EM_CURSO,
        a.PENDENCIA,
    ),
    (
        "em-curso-com-pendencia",
        f.linha(f.EM_CURSO, f.item("diploma", f.PENDENTE), f.item("historico")),
        a.EM_CURSO,
        a.PENDENCIA,
    ),
    (
        "em-curso-faltando-documento",
        f.linha(f.EM_CURSO, f.item("diploma"), pedido=f.requerimento()),
        a.EM_CURSO,
        a.DOCUMENTOS,
    ),
    (
        "em-curso-faltando-so-o-requerimento",
        f.linha(f.EM_CURSO, f.item("diploma", f.CONFORME), pedido=f.requerimento()),
        a.EM_CURSO,
        a.REQUERIMENTO,
    ),
    ("em-curso-nada-pedido", f.linha(f.EM_CURSO), a.EM_CURSO, a.RESPOSTA),
    (
        "em-curso-nada-a-fazer",
        f.linha(f.EM_CURSO, orientacao=o.NADA_A_FAZER),
        a.EM_CURSO,
        a.NADA_A_FAZER,
    ),
    (
        "vencida-por-outro-meio",
        f.linha(f.VENCIDA, f.item("diploma"), orientacao=o.PRESENCIAL),
        a.INDIVIDUAL,
        a.DECIDIR,
    ),
]


@pytest.mark.parametrize(
    ("linha", "grupo", "passo"), [c[1:] for c in CASOS], ids=[c[0] for c in CASOS]
)
def test_cada_convocacao_tem_um_grupo_e_um_passo(linha, grupo, passo):
    """FR-12100, FR-12101."""
    atendimento = a.classificar(linha)

    assert (atendimento.grupo, atendimento.passo) == (grupo, passo)
    assert atendimento.filtros == {passo}
    assert atendimento.grupo in a.GRUPOS and atendimento.passo in a.PASSOS


def test_o_nao_se_aplica_a_refazer_e_trabalho_da_comissao():
    linha = f.linha(f.EM_CURSO, f.item("diploma", f.CONFORME))
    linha["resposta"].documentos.estado = nomes.DOCUMENTOS_COM_PENDENCIA
    object.__setattr__(linha["resposta"], "situacao", r.ENVIOU)
    linha["resposta"].documentos.itens[0].estado = nomes.ITEM_NAO_SE_APLICA

    atendimento = a.classificar(linha)

    assert atendimento.passo == a.REFAZER
    assert atendimento.tem_trabalho


def test_quem_nao_foi_comunicado_e_ja_tem_documento_a_conferir_atende_aos_dois_filtros():
    """O aproveitado da inscrição nasce com a convocação, e a providência de conferir o conta."""
    linha = f.linha(f.NAO_INICIADO, f.item("diploma", f.RECEBIDO, arquivo=False))

    atendimento = a.classificar(linha)

    assert atendimento.grupo == a.NAO_INICIADO and atendimento.passo == a.COMUNICAR
    assert atendimento.filtros == {a.COMUNICAR, a.CONFERIR}


def test_o_grupo_sem_nenhum_envio_e_o_lote_sao_as_mesmas_pessoas():
    """FR-12102."""
    linhas = [caso[1] for caso in CASOS]

    do_grupo = [x for x in linhas if a.classificar(x).grupo == a.SEM_ENVIO]

    assert list(alcance.vencidas(linhas).alcancadas) == do_grupo
    assert len(do_grupo) == 2, "há quem entra, e há quem fica de fora"


def test_a_vencida_que_nada_tinha_a_fazer_continua_entre_as_que_se_decidem_uma_a_uma():
    """214, FR-11882: o passo é registrar o resultado, e a providência das vencidas a conta."""
    atendimento = a.classificar(f.linha(f.VENCIDA, orientacao=o.NADA_A_FAZER))

    assert (atendimento.grupo, atendimento.passo) == (a.INDIVIDUAL, a.NADA_A_FAZER)
    assert atendimento.filtros == {a.NADA_A_FAZER, a.DECIDIR}


def test_quem_nada_tem_a_fazer_e_trabalho_da_comissao_com_o_prazo_correndo():
    assert a.classificar(f.linha(f.EM_CURSO, orientacao=o.NADA_A_FAZER)).tem_trabalho
