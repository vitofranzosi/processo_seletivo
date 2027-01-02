"""As passagens entre as telas da gestão (290) — as regras puras, sem banco.

**Só leitura e desenho.** O que se prova aqui é a ordem em que as ações são lidas, o próximo passo
que cada tela diz e a palavra que ela usa: nenhuma ação deixa de existir por isso.
"""

from dataclasses import replace
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.interface import andamento as a
from processo_seletivo.interface import conceitos as c
from processo_seletivo.interface import providencias as p
from processo_seletivo.interface import quadro_da_convocacao as quadro
from processo_seletivo.interface import quem_faz_o_que as qf
from processo_seletivo.interface import responsaveis as r
from tests.unit.interface.test_centro_composicao import (
    AMPLA,
    MARCO_NOTAS,
    PPP,
    andamento,
    compor,
    etapa_titulos,
    perfil,
    ponto,
    prov,
)


def condicional(**campos):
    return replace(
        prov(a.CONVOCACAO, ato="Convocar o próximo suplente", **campos), condicional=True
    )


# --- a ação condicional vem depois, e continua oferecida (FR-19600, FR-19601) --------------------


def test_a_condicional_vem_depois_da_necessaria_mesmo_lida_antes():
    suplente, titulares = condicional(chave=("s",)), prov(a.CONVOCACAO, ato="Convocar 4 titulares")
    assert p.ordenar([suplente, titulares]) == [titulares, suplente]


def test_a_condicional_com_data_nao_passa_a_frente_da_necessaria_sem_data():
    com_data = condicional(chave=("s",), ate=datetime(2027, 1, 6, tzinfo=UTC))
    sem_data = prov(a.CONVOCACAO, ato="Convocar 4 titulares")
    assert p.ordenar([com_data, sem_data])[0] is sem_data


def test_a_condicional_de_outro_papel_vem_depois_dentro_do_papel_dela():
    suplente = condicional(sua=False, chave=("s",))
    titulares = prov(a.CONVOCACAO, ato="Convocar 4 titulares", sua=False)
    publicar = replace(prov(a.RESULTADO, sua=False), responsavel=a.PUBLICA)
    ordem = p.ordenar([suplente, publicar, titulares])
    assert ordem.index(titulares) < ordem.index(suplente) and len(ordem) == 3


def convocacao_em(*situacoes):
    return perfil([ponto(a.CONVOCACAO, "Convocação", "g", list(situacoes), marco=MARCO_NOTAS)])


def test_o_centro_destaca_a_necessaria_e_mantem_a_condicional_com_o_link():
    suplente = condicional(chave=("s",))
    centro = compor(
        andamento(
            [convocacao_em(a.PENDENTE, a.PENDENTE)],
            [suplente, prov(a.CONVOCACAO, ato="Convocar 4 titulares")],
        )
    )
    assert centro.destaque.item.titulo == "Convocar 4 titulares"
    assert centro.destaque.porque == c.PORQUE_UNICA_NECESSARIA
    assert [i.p.url for i in centro.se_preciso] == [suplente.url] and suplente.url
    # A conta do alto não muda: as duas são da pessoa.
    assert centro.quantas_suas == 2 and centro.quantas_necessarias == 1
    assert not centro.acoes and len(centro.acoes_se_preciso) == 1


def test_so_a_condicional_ela_e_o_destaque():
    centro = compor(andamento([convocacao_em(a.PENDENTE, a.FEITO)], [condicional(chave=("s",))]))
    assert centro.destaque.item.p.condicional and not centro.se_preciso


def test_duas_condicionais_nao_dizem_que_ha_acao_a_escolher():
    centro = compor(
        andamento(
            [convocacao_em(a.PENDENTE, a.PENDENTE)],
            [condicional(chave=("s",)), condicional(chave=("t",))],
        )
    )
    assert centro.destaque is None and centro.sem_destaque == "" and len(centro.se_preciso) == 2


# --- o próximo passo (FR-19602, FR-19603) --------------------------------------------------------


def convocada_a_ampla():
    """A ampla convocada, a reservada por convocar, e o definitivo por publicar nas duas."""
    resultado = ponto(a.RESULTADO, "Resultado", "g", a.PENDENTE, marco=MARCO_NOTAS)
    resultado.celulas = {
        lista: replace(celula, responsavel=a.PUBLICA, ato="Publicar o resultado")
        for lista, celula in resultado.celulas.items()
    }
    convocacao = ponto(a.CONVOCACAO, "Convocação", "g", [a.AGUARDA, a.PENDENTE], marco=MARCO_NOTAS)
    convocacao.celulas = {
        AMPLA: replace(convocacao.celulas[AMPLA], ato="Resposta de 12", responsavel=a.CONDUZ),
        PPP: replace(convocacao.celulas[PPP], ato="Convocar 4 titulares", responsavel=a.CONDUZ),
    }
    return andamento([perfil([resultado, convocacao])], [])


def de_quem_conduz(celula, _perfil):
    return celula.responsavel == a.CONDUZ and celula.situacao in a.A_PRATICAR


def test_depois_de_convocar_a_lista_espera_a_resposta_e_a_outra_pede_a_convocacao():
    desta, outras, _ = a.da_lista(
        convocada_a_ampla(), "m2", AMPLA, preferir=de_quem_conduz, depois_de=a.CONVOCACAO
    )
    assert desta.ato == "Resposta de 12"
    assert [celula.ato for _, celula in outras] == ["Convocar 4 titulares"]


def test_para_quem_nao_convoca_as_outras_listas_dizem_o_primeiro_que_se_pratica():
    _, outras, _ = a.da_lista(convocada_a_ampla(), "m2", AMPLA)
    assert [celula.ato for _, celula in outras] == ["Publicar o resultado"]


# --- a fase Avaliação (FR-19605) -----------------------------------------------------------------


def com_a_etapa_de_quem_avancou(situacao):
    governada = ponto(
        a.ETAPA,
        "Análise documental",
        a.GRUPO_DA_GOVERNADA,
        situacao,
        etapa={"id": "e2", "name": "Análise documental"},
    )
    return compor(andamento([perfil([etapa_titulos(a.FEITO), governada])], []))


@pytest.mark.parametrize(
    ("situacao", "quando"),
    [
        (a.DEPOIS, "depois de definir quem avança"),
        (a.PENDENTE, "de quem avançou"),
        (a.AGUARDA, "de quem avançou"),
    ],
)
def test_a_avaliacao_nao_fecha_com_a_etapa_de_quem_avancou_por_fazer(situacao, quando):
    centro = com_a_etapa_de_quem_avancou(situacao)
    fase = next(f for f in centro.fases if f.chave == c.AVALIACAO)
    assert fase.andamento == c.EM_CURSO
    assert fase.resumo == f"Falta Análise documental, {quando}"
    for lista in centro.perfis[0].listas:
        assert next(f for f in lista.fases if f.chave == c.AVALIACAO).valor == c.EM_CURSO


@pytest.mark.parametrize("situacao", [a.FEITO, a.NAO_SE_APLICA])
def test_feita_a_etapa_de_quem_avancou_a_avaliacao_fecha(situacao):
    centro = com_a_etapa_de_quem_avancou(situacao)
    assert next(f for f in centro.fases if f.chave == c.AVALIACAO).andamento == c.CONCLUIDA


# --- com quem está (FR-19606) --------------------------------------------------------------------


def quem(*pessoas):
    return [r.Quem(r.Pessoa(n, n), ("papel",)) for n in pessoas]


def test_ate_dois_nomes_por_extenso_e_o_resto_em_numero():
    assert qf.em_palavras(quem("Paula", "João")) == "Paula e João"
    assert qf.em_palavras(quem("Paula", "João", "Ana", "Rui")) == "Paula, João e mais 2"


def test_quem_nao_ve_a_matriz_nao_le_nomes_nem_paga_a_leitura(monkeypatch):
    monkeypatch.setattr(r, "ler", lambda edital: pytest.fail("leu as bases"))
    ler = qf.leitor(SimpleNamespace(), SimpleNamespace(ve_a_matriz=False))
    assert ler(a.PUBLICA) == ("", "")


def test_as_bases_se_leem_uma_vez_e_a_falta_diz_o_vinculo(monkeypatch):
    leituras = []
    monkeypatch.setattr(r, "ler", lambda edital: leituras.append(1) or r.Bases())
    ler = qf.leitor(SimpleNamespace(), SimpleNamespace(ve_a_matriz=True))
    assert ler(a.PUBLICA) == ("", "nenhum vínculo de Publicador registrado na unidade")
    # A condução sem presidência não está parada: quem responde é dito, como no Centro.
    assert ler(a.CONDUZ)[1].startswith("comissão sem presidência; por enquanto, os Gestores")
    assert leituras == [1]


# --- "A enviar" (FR-19609) ---------------------------------------------------------------------


@pytest.mark.parametrize(
    ("estado", "codigo"),
    [
        (nomes.CONVOCADO_PRAZO_EM_CURSO, quadro.A_ENVIAR),
        (nomes.CONVOCADO_PRAZO_NAO_INICIADO, quadro.A_ENVIAR),
        (nomes.CONVOCADO_VENCIMENTO_DECORRIDO, quadro.NAO_ENVIADO),
    ],
)
def test_o_que_nao_chegou_so_e_falta_depois_do_prazo(estado, codigo):
    sinal = quadro._no_prazo(quadro.SINAIS[quadro.NAO_ENVIADO], {"estado": estado})
    assert sinal.codigo == codigo


def test_o_prazo_so_muda_o_sinal_do_que_nao_chegou():
    for codigo, sinal in quadro.SINAIS.items():
        if codigo != quadro.NAO_ENVIADO:
            assert quadro._no_prazo(sinal, {"estado": nomes.CONVOCADO_PRAZO_EM_CURSO}) is sinal


# --- a lista que só tem o condicional (FR-19607) -------------------------------------------------


@pytest.mark.parametrize(
    ("chaves", "esperado"),
    [((), True), (("vaga_sem_chamada",), True), (("faixa",), True), (("prontas",), False)],
)
def test_a_lista_sem_ato_necessario_olha_para_as_outras(chaves, esperado):
    from processo_seletivo.interface import agora_na_convocacao as agora

    acoes = [agora.Acao(chave, "", "") for chave in chaves]
    assert agora.Agora(agora.Situacao(""), acoes=acoes).nada_necessario is esperado


# --- o que a revisão independente achou ----------------------------------------------------------


def test_quem_acumula_papeis_le_as_convocacoes_antes_da_publicacao_que_tambem_e_dele():
    desta, outras, _ = a.da_lista(
        convocada_a_ampla(),
        "m2",
        AMPLA,
        preferir=lambda celula, _perfil: celula.situacao in a.A_PRATICAR,
        depois_de=a.CONVOCACAO,
    )
    assert desta.ato == "Resposta de 12"
    assert [celula.ato for _, celula in outras] == ["Convocar 4 titulares"]


def test_de_quem_renunciou_nao_se_diz_que_ainda_pode_enviar():
    linha = {"estado": nomes.CONVOCADO_PRAZO_EM_CURSO, "renuncia": object()}
    falta = quadro.SINAIS[quadro.NAO_ENVIADO]
    assert quadro._no_prazo(falta, linha) is falta


def test_com_ato_na_etapa_de_quem_avancou_a_avaliacao_nao_diz_nada_a_fazer():
    fase = next(f for f in com_a_etapa_de_quem_avancou(a.PENDENTE).fases if f.chave == c.AVALIACAO)
    assert fase.em_curso and not fase.parada


def test_a_avaliacao_de_antes_nao_destrava_a_de_quem_avancou():
    governada = ponto(
        a.ETAPA,
        "Verificação",
        a.GRUPO_DA_GOVERNADA,
        a.DEPOIS,
        etapa={"id": "e2", "name": "Verificação"},
    )
    distribuir = prov(a.DISTRIBUIR, chave=("etapa", "e1"), perfil_id="", ato="Distribuir 10")
    centro = compor(andamento([perfil([etapa_titulos(), governada])], [distribuir]))
    assert centro.destaque.destrava == []


def test_a_recomendacao_vale_para_todas_tambem_quando_as_razoes_diferem():
    from processo_seletivo.interface.views import _alcanca_todas

    assert _alcanca_todas([[]], 2) and _alcanca_todas([["Ampla"], ["PPP"]], 2)
    assert not _alcanca_todas([["PPP"]], 2) and not _alcanca_todas([], 2)


# --- as palavras (FR-19611) ----------------------------------------------------------------------


def test_a_ampla_perde_o_complemento_e_o_guarda_quando_desambigua():
    from processo_seletivo.editais.domain import recortes

    ampla = (None, recortes.ROTULO_DA_AMPLA)
    assert recortes.com_o_nome_curto([ampla, ("p", "PPP")]) == [
        (None, "Ampla concorrência"),
        ("p", "PPP"),
    ]
    homonima = ("a", "Ampla concorrência (AC)")
    assert recortes.com_o_nome_curto([ampla, homonima]) == [ampla, homonima]


def test_refazer_as_vagas_tem_um_nome_so():
    assert c.ato_simples(a.APURACAO, a.SUCEDER_APURACAO) == "Atualizar quem ocupa cada vaga"


def test_a_ampla_so_guarda_o_complemento_quando_outra_lista_tem_o_nome_dela():
    """FR-19611, também com outra grafia de maiúsculas."""
    from processo_seletivo.editais.domain.recortes import ROTULO_DA_AMPLA, com_o_nome_curto

    ampla = (None, ROTULO_DA_AMPLA)
    assert com_o_nome_curto([ampla, ("p", "PPP")])[0] == (None, "Ampla concorrência")
    for homonima in ("Ampla concorrência (AC)", "Ampla Concorrência (AC)"):
        assert com_o_nome_curto([ampla, ("x", homonima)])[0] == ampla


def test_com_indeferidos_a_tela_nao_diz_que_todos_ja_foram_chamados():
    """A fila vazia não prova que todos foram chamados: quem foi indeferido está fora dela."""
    from types import SimpleNamespace

    from processo_seletivo.interface import agora_na_convocacao as agora

    fatos = SimpleNamespace(
        com_quadro=True,
        continuacao_admitida=True,
        espera=lambda: "",
        enderecos={"ocupacao": "/o/"},
    )
    leitura = {"esgotou": True, "corte": {"id": "c"}, "fila": []}
    [acao], _ = agora._sem_ninguem_a_chamar(leitura, None, fatos)
    assert "não há mais quem convocar até o limite definido" in acao.sub
