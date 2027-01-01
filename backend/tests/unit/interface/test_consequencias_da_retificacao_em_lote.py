"""As consequências que a conferência da Retificação declara (051, FR-941, R-015).

As três perguntas são as das telas de condução — a ordem emitida, a divulgação —, e aqui elas são
substituídas por respostas fixas: o que se prende é **quando** a conferência as faz e o que diz,
e não o banco que as responde, que tem os testes dele.
"""

import copy

import pytest

# Estes três módulos não se usam aqui: são importados **antes** de a *fixture* `respostas` trocar as
# funções. A conferência os importa durante o caso e, importados ali pela primeira vez, ficariam com
# a função falsa pelo resto do processo: testes de outros arquivos liam um marco sem ordem, e
# falhavam só quando o xdist os punha depois destes.
import processo_seletivo.interface.supervisao  # noqa: F401
import processo_seletivo.ocupacao.application.acrescimo  # noqa: F401
import processo_seletivo.ocupacao.application.destinacao  # noqa: F401
from processo_seletivo.interface import aplicacao_na_retificacao as gesto
from tests.unit.publicacoes.test_aplicacao_na_retificacao import _conteudo, _id, _marco


class _Ato:
    pass


@pytest.fixture
def respostas(monkeypatch):
    """Quais marcos têm ordem emitida e quais têm resultado divulgado."""
    estado = {"com_ordem": set(), "divulgados": set()}
    monkeypatch.setattr(
        "processo_seletivo.classificacao.application.selectors.ato_vigente",
        lambda *, edital, marco_id, lista_id=None: (
            _Ato() if str(marco_id) in estado["com_ordem"] else None
        ),
    )
    monkeypatch.setattr(
        "processo_seletivo.divulgacao.application.selectors.historico_do_marco",
        lambda *, edital, marco_id: (
            [{"vigente": True}] if str(marco_id) in estado["divulgados"] else []
        ),
    )
    return estado


def test_a_janela_muda_em_marco_ordenado_e_divulgado(respostas):
    vigente = _conteudo()
    resultante = copy.deepcopy(vigente)
    for n in (1, 2, 3):
        _marco(resultante, n)["appealWindow"]["durationDays"] = 3
    respostas["com_ordem"] |= {_id("c", 1), _id("c", 2)}
    respostas["divulgados"] |= {_id("c", 2)}

    frases = gesto.consequencias(None, vigente, resultante)

    assert frases == [
        "A ordem emitida do marco Classificação P1, do Perfil P1, fica obsoleta: a regra que ela "
        "cita muda, e ela terá de ser emitida de novo.",
        "A ordem emitida do marco Classificação P2, do Perfil P2, fica obsoleta: a regra que ela "
        "cita muda, e ela terá de ser emitida de novo.",
        "O marco Classificação P2, do Perfil P2, já tem resultado divulgado, e a regra de recurso "
        "dele muda: Cabe recurso em 2 dia(s) corrido(s) → Cabe recurso em 3 dia(s) corrido(s).",
    ]


def test_o_corte_nao_obsoleta_a_ordem(respostas):
    """O corte lê a ordem, e não a produz (`recorte_da_regra`, FR-205 da `014`)."""
    vigente = _conteudo()
    resultante = copy.deepcopy(vigente)
    _marco(resultante, 1)["cutRule"]["surplusCount"] = 3
    respostas["com_ordem"].add(_id("c", 1))

    assert gesto.consequencias(None, vigente, resultante) == []


def test_a_cota_que_nasce_em_perfil_ordenado_nasce_sem_ordem(respostas):
    """FR-781 da `048`."""
    vigente = _conteudo()
    resultante = copy.deepcopy(vigente)
    resultante["profiles"][1]["competitionModalities"].append(
        {"id": _id("z", 9), "code": "PCD", "name": "PcD", "description": "", "normativeRule": None}
    )
    respostas["com_ordem"].add(_id("c", 2))

    assert gesto.consequencias(None, vigente, resultante) == [
        "O recorte da Modalidade PCD, que nasce no Perfil P2, nasce sem ordem: o marco "
        "Classificação P2 já tem ordem emitida nos outros."
    ]


def test_sem_ordem_nem_divulgacao_nada_a_dizer(respostas):
    vigente = _conteudo()
    resultante = copy.deepcopy(vigente)
    _marco(resultante, 1)["appealWindow"]["durationDays"] = 3
    assert gesto.consequencias(None, vigente, resultante) == []


# ---- a conferência em palavras (UX-112) ---------------------------------------------------------


def _bloco(conteudo, unidade, *, alvo):
    from processo_seletivo.publicacoes.domain import aplicacao as regra

    efeitos = regra.efeitos(
        conteudo, unidade=unidade, perfil=conteudo["profiles"][0]["id"], alvo=alvo
    )
    calculado = gesto.Calculado(
        gesto=gesto.Gesto(f"{unidade}:g1", unidade, {}, True, frozenset(), ""),
        efeitos=efeitos,
        incluidos=frozenset(e.perfil for e in efeitos),
        alteracoes=[],
        origem={"perfil": conteudo["profiles"][0]["id"], "codigo": "P1"},
    )
    return {linha["codigo"]: linha for linha in gesto.blocos([calculado], conteudo)[0]["linhas"]}


def test_o_arredondamento_da_reserva_se_diz_como_a_sugestao_do_quadro_o_diz():
    """`{}` é "não declarado", e não "declarado fora da lista" (FR-933)."""
    conteudo = _conteudo()
    ppi = conteudo["profiles"][0]["competitionModalities"][1]
    ppi["normativeRule"]["rounding"] = {"mode": "PARA_CIMA"}

    linha = _bloco(conteudo, "modalidade", alvo=ppi["id"])["P2"]

    assert linha["motivo"].startswith(
        "O arredondamento da reserva difere da origem (aqui: não declarado; na origem: a fração "
        "vira vaga), e não se corrige por Retificação."
    )


def test_o_corte_que_nasce_usa_as_palavras_do_nascimento():
    """O mesmo campo tem dois rótulos na tela: *"Quantos progridem"* muda de sentido ao nascer."""
    conteudo = _conteudo()
    _marco(conteudo, 2)["cutRule"] = None
    _marco(conteudo, 1)["cutRule"]["surplusCount"] = 1

    linhas = _bloco(conteudo, "corte", alvo=_id("c", 1))
    nasce = dict((rotulo, depois) for rotulo, _, depois in linhas["P2"]["mudancas"])
    muda = dict((rotulo, depois) for rotulo, _, depois in linhas["P3"]["mudancas"])

    assert nasce["Quantos progridem"] == "Quantas vagas o quadro publicar no recorte"
    assert "Alvo (só na quantidade fixa)" in nasce
    assert muda == {"Suplentes alcançados na mesma faixa": "1"}
