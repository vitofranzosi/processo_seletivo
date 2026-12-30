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
    ("vencida-pronta", f.linha(f.VENCIDA, f.item("diploma", f.CONFORME)), a.PRONTAS, a.PRONTA),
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
    ("em-curso-pronta", f.linha(f.EM_CURSO, f.item("diploma", f.CONFORME)), a.PRONTAS, a.PRONTA),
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


def test_o_nao_se_aplica_a_refazer_espera_a_conferencia():
    linha = f.linha(f.EM_CURSO, f.item("diploma", f.CONFORME))
    linha["resposta"].documentos.estado = nomes.DOCUMENTOS_COM_PENDENCIA
    object.__setattr__(linha["resposta"], "situacao", r.ENVIOU)
    linha["resposta"].documentos.itens[0].estado = nomes.ITEM_NAO_SE_APLICA

    atendimento = a.classificar(linha)

    assert atendimento.passo == a.REFAZER
    assert atendimento.por_conferir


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


def test_quem_nada_tem_a_fazer_nao_espera_conferencia():
    """251, FR-15531: a contagem do grupo é de documento a conferir, e aqui não há nenhum."""
    assert not a.classificar(f.linha(f.EM_CURSO, orientacao=o.NADA_A_FAZER)).por_conferir


def _pronta(**extra):
    return {**f.linha(f.VENCIDA, f.item("diploma", f.CONFORME)), **extra}


def _para_regularizar():
    linha = _pronta()
    linha["convocacao"].especie = nomes.PARA_REGULARIZAR
    return linha


@pytest.mark.parametrize(
    ("linha", "razao"),
    [
        (_para_regularizar(), a.REGULARIZAR),
        (_pronta(reaberta=True), a.REABERTA),
        (
            f.linha(f.VENCIDA, f.item("diploma", f.CONFORME), lista_completa=False),
            a.LISTA_INCOMPLETA,
        ),
        (
            f.linha(f.VENCIDA, f.item("cursos", situacao="FACULTATIVO")),
            a.NADA_ENTREGUE,
        ),
        (_pronta(impedimentoDoRecorte=a.OUTRA_LISTA), a.OUTRA_LISTA),
        (_pronta(impedimentoDoRecorte=a.VAGA_DESTINADA), a.VAGA_DESTINADA),
        (_pronta(impedimentoDoRecorte=a.SEM_VAGA_PARA_TODAS), a.SEM_VAGA_PARA_TODAS),
    ],
)
def test_a_pronta_que_o_lote_do_aceite_nao_alcanca_se_decide_uma_a_uma(linha, razao):
    """251, FR-15502, D-005."""
    atendimento = a.classificar(linha)

    assert a.esta_pronta(linha) and not a.o_aceite_em_lote_alcanca(linha)
    assert a.impedimento_do_lote(linha) == razao
    assert (atendimento.grupo, atendimento.passo) == (a.INDIVIDUAL, a.PRONTA)


def test_quem_nao_foi_comunicado_renunciou_ou_tem_desfecho_nao_esta_pronto():
    conforme = f.item("diploma", f.CONFORME)
    for linha in (
        f.linha(f.NAO_INICIADO, conforme),
        f.linha(f.VENCIDA, conforme, renuncia=object()),
        f.linha(f.VENCIDA, conforme, desfecho=object()),
    ):
        assert not a.o_aceite_em_lote_alcanca(linha)
        assert a.classificar(linha).grupo != a.PRONTAS


def test_o_grupo_das_prontas_e_o_alcance_sao_as_mesmas_pessoas():
    """251, FR-15503."""
    for _, linha, grupo, _ in CASOS:
        assert (grupo == a.PRONTAS) == a.o_aceite_em_lote_alcanca(linha)
