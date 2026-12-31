"""O alto da tela do sorteio, sem banco: a situação em uma frase e o que fazer agora (264)."""

from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

from processo_seletivo.interface import agora_no_sorteio as g
from processo_seletivo.interface import andamento as a
from processo_seletivo.interface import jornada_do_sorteio as j

PPI = "00000000-0000-4000-8000-000000000831"
C = a.Celula
FEITO, PENDENTE = C(a.FEITO), C(a.PENDENTE)
METODO = {"source": "Fonte", "occurrence": "5900"}
EXTRACAO = SimpleNamespace(
    indisponivel=False, ocorrida_nao_antes_de=datetime(2026, 12, 1, tzinfo=UTC)
)
MARCO = {"id": "m"}
EM_CURSO = SimpleNamespace(code="inscricoes_em_curso", detail="As inscrições ficam abertas.")
INVIAVEL = {
    "dia": datetime(2026, 12, 31, 3, tzinfo=UTC),
    "inclui_congelamento": True,
    "inscricoes_correndo": False,
}


def lista(lista_id="", *, relacao=FEITO, sorteio=None, resultado=None, **campos):
    """Uma lista já congelada, a não ser que o caso diga outra coisa."""
    base = {
        "lista_id": lista_id,
        "nome": "PPI" if lista_id else "Ampla concorrência",
        "projetados": 5,
        "congelada": relacao.situacao in (a.FEITO, a.OBSOLETO),
        "sorteio": None,
        "relacoes_sucessoras": [],
        "ocorrencias_disponiveis": [],
        "diagnostico_da_relacao": None,
        "celula_da_relacao": relacao,
        "celula_do_sorteio": sorteio or C(a.DEPOIS, razao="falta a semente"),
        "celula_do_resultado": resultado,
        "divulgacao": j.divulgacao(resultado),
    }
    if sorteio is FEITO:
        base["sorteio"] = object()
    return {**base, **campos}


def ler(*listas, semente=PENDENTE, conduz=True, publica=False, **estado):
    estado = {
        "metodo": METODO,
        "ocorrencia": None,
        "proxima_referencia": "5900",
        "inscricoes_em_curso": None,
        "congelar_agora_inviavel": None,
        **estado,
    }
    pontos = {
        tipo: a.Ponto(
            tipo,
            tipo,
            "g",
            marco=MARCO,
            celulas={x["lista_id"]: x[campo] for x in listas if x[campo]},
        )
        for tipo, campo in (
            (a.RELACAO, "celula_da_relacao"),
            (a.SORTEIO, "celula_do_sorteio"),
            (a.RESULTADO, "celula_do_resultado"),
        )
    }
    pontos[a.SEMENTE] = a.Ponto(
        a.SEMENTE, "s", "g", marco=MARCO, celulas={x["lista_id"]: semente for x in listas}
    )
    recortes = g.preparar(
        list(listas),
        metodo=estado["metodo"],
        ocorrencia=estado["ocorrencia"],
        inscricoes_em_curso=estado["inscricoes_em_curso"],
        pode_emitir=conduz,
    )
    passos = j.da_tela(pontos, recortes, conduz=conduz)
    return g.ler(recortes, passos, estado, semente=semente, conduz=conduz, pode_publicar=publica)


SORTEADA = {"relacao": FEITO, "sorteio": FEITO}


@pytest.mark.parametrize(
    ("listas", "extra", "frase", "acao"),
    [
        (
            [lista(relacao=PENDENTE), lista(PPI, relacao=PENDENTE)],
            {},
            "Falta congelar a relação das 2 listas.",
            g.CONGELAR,
        ),
        (
            [lista(), lista(PPI, relacao=PENDENTE)],
            {},
            "Falta congelar a relação da lista PPI.",
            g.CONGELAR,
        ),
        ([lista(relacao=PENDENTE)], {}, "Falta congelar a relação.", g.CONGELAR),
        (
            [lista(), lista(PPI)],
            {},
            "As relações estão congeladas. Falta obter a semente pública.",
            g.OBTER,
        ),
        ([lista()], {}, "A relação está congelada. Falta obter a semente pública.", g.OBTER),
        (
            [lista(sorteio=PENDENTE), lista(PPI, sorteio=PENDENTE)],
            {"semente": FEITO, "ocorrencia": EXTRACAO},
            "Falta sortear as 2 listas.",
            g.SORTEAR,
        ),
        (
            [lista(**SORTEADA), lista(PPI, sorteio=PENDENTE)],
            {"semente": FEITO, "ocorrencia": EXTRACAO},
            "Falta sortear a lista PPI.",
            g.SORTEAR,
        ),
        (
            [lista(**SORTEADA), lista(PPI, **SORTEADA)],
            {"semente": FEITO, "ocorrencia": EXTRACAO},
            "As 2 listas foram sorteadas.",
            "",
        ),
        (
            [lista(projetados=0, relacao=C(a.NAO_SE_APLICA))],
            {"semente": C(a.DEPOIS)},
            "Não há participantes para este sorteio.",
            "",
        ),
        ([lista()], {"metodo": None}, "O Edital não declara o método deste sorteio.", ""),
    ],
)
def test_a_situacao_em_uma_frase_e_a_acao_da_vez(listas, extra, frase, acao):
    lido = ler(*listas, **extra)
    assert lido.situacao.frase == frase
    assert lido.acao == acao
    # Texto que chega por variável escapa da varredura de vocabulário (a razão de `conceitos.py`).
    dito = f"{lido.situacao.frase} {lido.situacao.complemento}".lower()
    assert not any(termo in dito for termo in ("recorte", "faixa", "geração"))


def test_a_lista_vazia_nao_conta_nas_frases():
    """Duas listas com gente e uma sem ninguém: "as 2 listas", e não três."""
    vazia = lista("00000000-0000-4000-8000-000000000832", projetados=0, relacao=C(a.NAO_SE_APLICA))
    lido = ler(lista(relacao=PENDENTE), lista(PPI, relacao=PENDENTE), vazia)
    assert lido.situacao.frase.endswith("das 2 listas.")
    assert lido.listas == ["", PPI]


def test_enquanto_a_data_nao_chega_nao_ha_acao_e_a_fonte_continua_consultavel():
    """FR-16805: o ato continua disponível, e a tela não o apresenta como a vez."""
    dia = datetime(2027, 1, 5, 23, tzinfo=UTC)
    lido = ler(lista(), semente=C(a.AGUARDA, ate=dia))
    assert lido.situacao.frase == (
        "A relação está congelada. A extração está prevista para 05/01/2027."
    )
    assert lido.depois == "Depois da extração, obtenha aqui a semente pública."
    assert lido.acao == "" and lido.admite_observar


def test_com_as_inscricoes_em_curso_a_tela_diz_ate_quando():
    fim = datetime(2027, 1, 2, 19, tzinfo=UTC)
    lido = ler(
        lista(relacao=C(a.AGUARDA, ate=fim)),
        semente=C(a.DEPOIS),
        inscricoes_em_curso=EM_CURSO,
    )
    assert lido.situacao.frase == "As inscrições terminam em 02/01/2027 às 16:00."
    assert lido.acao == ""


def _presa(**campos):
    diagnostico = {
        "na_anulacao": False,
        "metodo_retificado": True,
        "falta_retificar": False,
        "congelada_em": object(),
        **campos,
    }
    return {"relacao": C(a.OBSOLETO), "diagnostico_da_relacao": diagnostico}


def test_as_relacoes_presas_sao_ditas_uma_vez_por_causa():
    lido = ler(lista(**_presa()), lista(PPI, **_presa()))
    assert lido.situacao.frase == "O sorteio das 2 listas seria recusado."
    assert lido.acao == g.SUCEDER and lido.listas == ["", PPI]
    assert [[r["nome"] for r in d["listas"]] for d in lido.diagnosticos] == [
        ["Ampla concorrência", "PPI"]
    ]
    assert lido.diagnosticos[0]["quais"] == "", "são todas, e a situação já disse"
    so_uma = ler(lista(**_presa()), lista(PPI))
    assert so_uma.diagnosticos[0]["quais"] == " de Ampla concorrência"


def test_com_uma_retificacao_por_vir_suceder_nao_e_a_acao_da_vez():
    lido = ler(lista(**_presa(falta_retificar=True)))
    assert lido.acao == "" and lido.diagnosticos


def test_a_anulacao_so_e_a_vez_com_os_dois_insumos():
    pronta = lista(
        sorteio=C(a.OBSOLETO),
        relacoes_sucessoras=[1],
        ocorrencias_disponiveis=[1],
    )
    pronta["sorteio"] = object()
    lido = ler(pronta, semente=FEITO, ocorrencia=EXTRACAO)
    assert lido.acao == g.ANULAR
    assert "precisa ser anulado e refeito" in lido.situacao.frase

    sem_extracao = {**pronta, "celula_do_sorteio": C(a.IMPEDIDO), "ocorrencias_disponiveis": []}
    lido = ler(sem_extracao, semente=PENDENTE)
    assert lido.acao == g.OBTER
    assert lido.situacao.complemento.endswith("Falta a semente da extração nova.")


def test_quem_nao_pratica_le_com_quem_esta():
    lido = ler(lista(relacao=PENDENTE), conduz=False)
    assert lido.acao == "" and not lido.admite_observar
    assert lido.com_outros == ["Aguardando o congelamento da relação por quem conduz a seleção."]


def test_divulgar_e_a_acao_de_quem_publica_resultado():
    a_publicar = C(a.PENDENTE, ato="Publicar o resultado", divulgado=a.NADA)
    sorteada = lista(**SORTEADA, resultado=a_publicar)
    conduz = ler(dict(sorteada), semente=FEITO, ocorrencia=EXTRACAO)
    assert conduz.acao == ""
    assert conduz.com_outros == ["Aguardando a publicação do resultado pelo Publicador."]
    publica = ler(dict(sorteada), semente=FEITO, ocorrencia=EXTRACAO, conduz=False, publica=True)
    assert publica.acao == g.DIVULGAR and publica.com_outros == []


@pytest.mark.parametrize(
    ("divulgado", "complemento"),
    [
        (a.NADA, "O resultado ainda não foi divulgado."),
        (a.PRELIMINAR, "O resultado preliminar está divulgado."),
        (a.DEFINITIVO, "O resultado definitivo está divulgado."),
    ],
)
def test_depois_do_sorteio_a_tela_diz_o_que_o_publico_le(divulgado, complemento):
    lido = ler(
        lista(**SORTEADA, resultado=C(a.PENDENTE, divulgado=divulgado)),
        semente=FEITO,
        ocorrencia=EXTRACAO,
    )
    assert lido.situacao.complemento == complemento


def test_sem_derivacao_os_formularios_continuam():
    """FR-4918 da `142`: a orientação falhou, e o trabalho não para."""
    recortes = g.preparar(
        [lista(relacao=PENDENTE, celula_da_relacao=None)],
        metodo=METODO,
        ocorrencia=None,
        inscricoes_em_curso=None,
        pode_emitir=True,
    )
    estado = {
        "metodo": METODO,
        "ocorrencia": None,
        "proxima_referencia": "5900",
        "inscricoes_em_curso": None,
        "congelar_agora_inviavel": None,
    }
    passos = j.da_tela({}, recortes, conduz=True)
    lido = g.ler(recortes, passos, estado, semente=None, conduz=True, pode_publicar=False)
    assert lido.acao == g.CONGELAR


# --- o que a revisão da 264 achou -------------------------------------------------------------


def test_a_lista_que_espera_a_habilitacao_nao_e_lista_sem_ninguem():
    """Antes da consolidação a projeção é zero, e a tela dizia que não havia participantes."""
    razao = "a relação só admite quem habilitou na Etapa de habilitação, ainda não feita"
    espera = lista(projetados=0, relacao=C(a.DEPOIS, razao=razao))
    lido = ler(espera, semente=C(a.DEPOIS))
    assert lido.situacao.frase == "Falta congelar a relação."
    assert lido.situacao.complemento == f"A{razao[1:]}."
    assert lido.acao == ""


def test_o_que_impede_uma_lista_e_dito_mesmo_quando_outra_tem_acao():
    lido = ler(lista(relacao=PENDENTE), lista(PPI, **_presa()))
    assert lido.acao == g.CONGELAR and lido.listas == [""]
    assert lido.situacao.frase == "Falta congelar a relação da lista Ampla concorrência."
    assert lido.situacao.complemento == "O sorteio da lista PPI seria recusado."
    assert [r["nome"] for r in lido.diagnosticos[0]["listas"]] == ["PPI"]

    # Uma congelada a tempo, e a outra esquecida até o dia da extração.
    esquecida = lista(PPI, relacao=C(a.IMPEDIDO, advertencia=True, quem_resolve=a.RETIFICA))
    lido = ler(lista(), esquecida, congelar_agora_inviavel=INVIAVEL)
    assert lido.acao == g.OBTER and lido.retificar_antes is INVIAVEL
    assert lido.situacao.frase == "Falta obter a semente pública."
    assert lido.situacao.complemento == "O sorteio da lista PPI seria recusado."


def test_a_lista_que_so_a_retificacao_destrava_nao_segura_as_outras():
    presa = _presa(falta_retificar=True)
    presa["relacao"] = C(a.OBSOLETO, quem_resolve=a.RETIFICA)
    lido = ler(lista(sorteio=PENDENTE), lista(PPI, **presa), semente=FEITO, ocorrencia=EXTRACAO)
    assert lido.acao == g.SORTEAR and lido.listas == [""]
    assert lido.situacao.frase == "Falta sortear a lista Ampla concorrência."
    assert lido.diagnosticos


def test_com_as_inscricoes_suspensas_a_frase_e_a_da_recusa():
    suspensas = SimpleNamespace(
        code="inscricoes_suspensas", detail="As inscrições estão suspensas."
    )
    fim = datetime(2027, 1, 2, 19, tzinfo=UTC)
    lido = ler(
        lista(relacao=C(a.AGUARDA, ate=fim)), semente=C(a.DEPOIS), inscricoes_em_curso=suspensas
    )
    assert "terminam em" not in lido.situacao.frase
    assert lido.situacao.complemento == "As inscrições estão suspensas."


def test_com_a_extracao_cedo_demais_e_as_inscricoes_correndo_o_aviso_vem_a_tempo():
    """Ainda sem inscrito nenhum, é quando há tempo de retificar (102, FR-2651)."""
    correndo = {**INVIAVEL, "inclui_congelamento": False, "inscricoes_correndo": True}
    lido = ler(
        lista(projetados=0, relacao=C(a.NAO_SE_APLICA)),
        semente=C(a.DEPOIS),
        inscricoes_em_curso=EM_CURSO,
        congelar_agora_inviavel=correndo,
    )
    assert lido.retificar_antes is correndo
    assert lido.depois == "", "mandaria congelar o que a extração já condena"


def test_o_aviso_de_congelar_nao_persegue_quem_so_le():
    """Da data da extração em diante, congelar é inviável para sempre."""
    so_a_sucessao = {**INVIAVEL, "inclui_congelamento": False}
    sorteada = lista(**SORTEADA, resultado=C(a.FEITO, divulgado=a.DEFINITIVO))
    lido = ler(
        sorteada,
        semente=FEITO,
        ocorrencia=EXTRACAO,
        conduz=False,
        congelar_agora_inviavel=so_a_sucessao,
    )
    assert lido.retificar_antes is None
    assert lido.situacao.complemento == "O resultado definitivo está divulgado."


def test_anular_sem_extracao_nova_manda_retificar():
    """O próximo passo não é de ninguém nesta tela, e "nada depende de você" o escondia."""
    impedida = C(a.IMPEDIDO, quem_resolve=a.RETIFICA, razao="a relação foi sucedida")
    lido = ler(lista(sorteio=impedida) | {"sorteio": object()}, semente=FEITO, ocorrencia=EXTRACAO)
    assert lido.acao == "" and lido.falta_outra_extracao
    assert "precisa ser anulado e refeito" in lido.situacao.frase

    # Já retificado, à espera da extração nova: pedir outra Retificação prenderia a relação nova.
    nova = C(a.AGUARDA, ate=datetime(2027, 1, 5, 23, tzinfo=UTC))
    lido = ler(lista(sorteio=impedida) | {"sorteio": object()}, semente=nova)
    assert not lido.falta_outra_extracao
    assert lido.depois == "Depois da extração, obtenha aqui a semente pública."


def test_quem_so_le_e_quem_so_publica_leem_a_frase_da_sua_situacao():
    sorteada = lista(**SORTEADA, resultado=C(a.PENDENTE, ato="Publicar o resultado"))
    por_sortear = lista(PPI, sorteio=PENDENTE)
    lido = ler(dict(sorteada), dict(por_sortear), semente=FEITO, ocorrencia=EXTRACAO, conduz=False)
    assert lido.situacao.frase == "Falta sortear a lista PPI."
    publica = ler(
        dict(sorteada),
        dict(por_sortear),
        semente=FEITO,
        ocorrencia=EXTRACAO,
        conduz=False,
        publica=True,
    )
    assert publica.acao == g.DIVULGAR
    assert publica.situacao.frase == "Falta divulgar o resultado da lista Ampla concorrência."


def test_a_anular_e_a_sortear_a_frase_e_da_acao():
    a_anular = lista(sorteio=C(a.OBSOLETO)) | {
        "sorteio": object(),
        "relacoes_sucessoras": [1],
        "ocorrencias_disponiveis": [1],
    }
    lido = ler(a_anular, lista(PPI, sorteio=PENDENTE), semente=FEITO, ocorrencia=EXTRACAO)
    assert lido.acao == g.SORTEAR and lido.situacao.frase == "Falta sortear a lista PPI."


def test_sem_derivacao_a_tela_nao_manda_fazer_o_que_o_aviso_desaconselha():
    recortes = [lista(relacao=PENDENTE, celula_da_relacao=None)]
    estado = {
        "metodo": METODO,
        "ocorrencia": None,
        "proxima_referencia": "5900",
        "inscricoes_em_curso": None,
        "congelar_agora_inviavel": INVIAVEL,
    }
    g.preparar(recortes, metodo=METODO, ocorrencia=None, inscricoes_em_curso=None, pode_emitir=True)
    passos = j.da_tela({}, recortes, conduz=True)
    lido = g.ler(recortes, passos, estado, semente=None, conduz=True, pode_publicar=False)
    assert lido.acao != g.CONGELAR and lido.retificar_antes is INVIAVEL


@pytest.mark.parametrize(
    ("primeira", "segunda", "complemento"),
    [
        (a.PRELIMINAR, a.NADA, "O resultado foi divulgado em 1 das 2 listas."),
        (
            a.PRELIMINAR,
            a.DEFINITIVO,
            "O resultado está divulgado: preliminar em 1 lista e definitivo em 1 lista.",
        ),
    ],
)
def test_com_listas_em_situacoes_diferentes_a_frase_diz_quantas(primeira, segunda, complemento):
    lido = ler(
        lista(**SORTEADA, resultado=C(a.AGUARDA, divulgado=primeira)),
        lista(
            PPI, **SORTEADA, resultado=C(a.PENDENTE, ato="Publicar o resultado", divulgado=segunda)
        ),
        semente=FEITO,
        ocorrencia=EXTRACAO,
    )
    assert lido.situacao.complemento == complemento
    assert lido.com_outros == ["Aguardando a publicação do resultado da lista PPI pelo Publicador."]
