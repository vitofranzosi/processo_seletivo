"""A composição do Centro de Controle (136) — as regras puras, sem banco.

**Por que aqui, e não nos cenários.** As regras de agregação e do destaque valem para toda família
de classificação, e os cenários de treinamento da `134` não têm todas: nenhum tem dois Perfis no
mesmo Edital, nenhum termina com a seleção concluída. Montar o `Andamento` à mão é o que deixa
provar as regras nesses casos — como a `127` prova as sete situações.
"""

import re
from dataclasses import replace
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

from processo_seletivo.interface import andamento as a
from processo_seletivo.interface import centro as cc
from processo_seletivo.interface import conceitos as c
from processo_seletivo.interface.providencias import Providencia

AMPLA, PPP = "ampla", "ppp"
LISTAS = [(AMPLA, "Ampla concorrência (linha geral do quadro)"), (PPP, "Pessoas pretas (PPP)")]
MARCO_SORTEIO = {"id": "m1", "name": "Sorteio", "orderProduction": "POR_SORTEIO", "drawMethod": {}}
MARCO_NOTAS = {"id": "m2", "name": "Classificação", "orderProduction": "POR_PONTUACAO"}
EDITAL = SimpleNamespace(status="PUBLICADO")


def cel(situacao, natureza="", **campos):
    return a.Celula(situacao, natureza=natureza, **campos)


def ponto(tipo, titulo, grupo, situacoes, *, marco=None, etapa=None, natureza=None, listas=LISTAS):
    """Um ponto com uma célula por lista; `situacoes` é uma situação só ou uma por lista."""
    if isinstance(situacoes, str):
        situacoes = [situacoes] * len(listas)
    novo = a.Ponto(tipo, titulo, grupo, marco=marco, etapa=etapa)
    for (lista, _), situacao in zip(listas, situacoes, strict=True):
        novo.celulas[a._chave(lista)] = cel(situacao, natureza or tipo)
    return novo


def perfil(pontos, *, pid="p1", nome="Técnico em Informática", listas=LISTAS):
    return a.PerfilNoAndamento(
        perfil={"id": pid, "name": nome},
        forma="por sorteio",
        listas=listas,
        pontos=pontos,
        inscritos=10,
    )


def prov(
    natureza, *, situacao=a.PENDENTE, sua=True, chave=None, perfil_id="p1", ato=None, ate=None
):
    return Providencia(
        natureza=natureza,
        chave=chave or (natureza, perfil_id),
        onde="Técnico",
        ato=ato or f"Praticar {natureza}",
        situacao=situacao,
        responsavel=a.CONDUZ,
        sua=sua,
        url=f"/ato/{natureza}/" if sua else "",
        perfil_id=perfil_id,
        ate=ate,
    )


def andamento(perfis, providencias, *, inscricoes=None, ve_a_matriz=True):
    from processo_seletivo.inscricoes.domain import periodo

    return a.Andamento(
        perfis=perfis,
        providencias=providencias,
        atencoes=[],
        inscricoes=inscricoes or {"estado": periodo.ENCERRADO, "enviadas": 10},
        ve_a_matriz=ve_a_matriz,
    )


def etapa_titulos(situacao=a.PENDENTE):
    return ponto(
        a.ETAPA,
        "Análise de títulos",
        a.GRUPO_DAS_ETAPAS,
        situacao,
        etapa={"id": "e1", "name": "Análise de títulos"},
        natureza=a.DISTRIBUIR,
    )


def sorteio_antes_do_congelamento():
    """O C06 em miniatura: relação a congelar, a Etapa de títulos que o sorteio não lê."""
    pontos = [
        etapa_titulos(),
        ponto(a.RELACAO, "Relação", a.GRUPO_DO_SORTEIO, a.PENDENTE, marco=MARCO_SORTEIO),
        ponto(a.SEMENTE, "Semente", a.GRUPO_DO_SORTEIO, a.DEPOIS, marco=MARCO_SORTEIO),
        ponto(a.SORTEIO, "Sorteio", a.GRUPO_DO_SORTEIO, a.DEPOIS, marco=MARCO_SORTEIO),
        ponto(a.APURACAO, "Apuração", a.GRUPO_DO_SORTEIO, a.DEPOIS, marco=MARCO_SORTEIO),
        ponto(a.RESULTADO, "Resultado", a.GRUPO_DO_SORTEIO, a.DEPOIS, marco=MARCO_SORTEIO),
        ponto(a.CONVOCACAO, "Convocação", a.GRUPO_DO_SORTEIO, a.DEPOIS, marco=MARCO_SORTEIO),
    ]
    providencias = [
        prov(a.RELACAO, chave=("relacao", "m1")),
        prov(a.DISTRIBUIR, chave=("etapa", "e1"), perfil_id="", ato="Distribuir 10 inscrições"),
    ]
    return andamento([perfil(pontos)], providencias)


def compor(dados, **opcoes):
    return cc.compor(opcoes.pop("edital", EDITAL), dados, **opcoes)


# ---------------------------------------------------------------------------------------------
# A primeira leitura: o andamento (FR-4710, FR-4711)
# ---------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("situacoes", "esperado"),
    [
        ([a.FEITO, a.FEITO], c.CONCLUIDA),
        ([a.FEITO, a.NAO_SE_APLICA], c.CONCLUIDA),
        ([a.NAO_SE_APLICA, a.NAO_SE_APLICA], c.NAO_SE_APLICA),
        ([a.DEPOIS, a.DEPOIS], c.NAO_INICIADA),
        ([a.DEPOIS, a.NAO_SE_APLICA], c.NAO_INICIADA),
        ([a.FEITO, a.DEPOIS], c.EM_CURSO),
        ([a.PENDENTE, a.DEPOIS], c.EM_CURSO),
        ([a.OBSOLETO, a.FEITO], c.EM_CURSO),
        ([a.AGUARDA], c.EM_CURSO),
        ([a.IMPEDIDO], c.EM_CURSO),
    ],
)
def test_agregar_segue_a_tabela(situacoes, esperado):
    assert cc.agregar([cel(s) for s in situacoes]) == esperado


def test_agregar_sem_celula_e_nada():
    assert cc.agregar([]) is None
    assert cc.agregar([None]) is None


@pytest.mark.parametrize(
    "situacoes", [list(t) for t in __import__("itertools").product(a.SITUACOES, repeat=2)]
)
def test_concluida_se_e_so_se_tudo_feito_ou_nao_se_aplica_com_algum_feito(situacoes):
    """FR-4710, SC-1473: o "se, e só se", em todas as combinações de duas listas."""
    concluida = cc.agregar([cel(s) for s in situacoes]) == c.CONCLUIDA
    assert concluida == (
        all(s in (a.FEITO, a.NAO_SE_APLICA) for s in situacoes) and a.FEITO in situacoes
    )


@pytest.mark.parametrize(
    ("andamentos", "esperado"),
    [
        ([c.CONCLUIDA, c.CONCLUIDA], c.CONCLUIDA),
        ([c.CONCLUIDA, c.NAO_SE_APLICA], c.CONCLUIDA),
        ([c.NAO_INICIADA, c.NAO_INICIADA], c.NAO_INICIADA),
        ([c.CONCLUIDA, c.NAO_INICIADA], c.EM_CURSO),
        ([c.EM_CURSO, c.CONCLUIDA], c.EM_CURSO),
        ([c.NAO_SE_APLICA, c.NAO_SE_APLICA], c.NAO_SE_APLICA),
        ([None, c.NAO_SE_APLICA], c.NAO_SE_APLICA),
        ([], None),
    ],
)
def test_juntar_segue_a_tabela(andamentos, esperado):
    assert cc.juntar(andamentos) == esperado


# ---------------------------------------------------------------------------------------------
# Onde cada ponto e cada providência mora (FR-4709, FR-4716)
# ---------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("tipo", "grupo", "fase"),
    [
        (a.RELACAO, a.GRUPO_DO_SORTEIO, c.CLASSIFICACAO),
        (a.SEMENTE, a.GRUPO_DO_SORTEIO, c.CLASSIFICACAO),
        (a.SORTEIO, a.GRUPO_DO_SORTEIO, c.CLASSIFICACAO),
        (a.ORDEM, a.GRUPO_DA_PONTUACAO, c.CLASSIFICACAO),
        (a.CORTE, a.GRUPO_DA_PONTUACAO, c.VAGAS),
        (a.APURACAO, a.GRUPO_DA_PONTUACAO, c.VAGAS),
        (a.RESULTADO, a.GRUPO_DA_PONTUACAO, c.RESULTADO),
        (a.CONVOCACAO, a.GRUPO_DA_PONTUACAO, c.CONVOCACAO),
        (a.ETAPA, a.GRUPO_DAS_ETAPAS, c.AVALIACAO),
        (a.ETAPA, a.GRUPO_SEM_EFEITO, c.AVALIACAO),
        (a.ETAPA, a.GRUPO_DA_GOVERNADA, c.VAGAS),
    ],
)
def test_cada_ponto_tem_a_sua_fase(tipo, grupo, fase):
    assert cc.fase_do_ponto(a.Ponto(tipo, "x", grupo)) == fase


def test_toda_natureza_da_127_tem_fase_propria():
    """Nenhuma natureza cai no padrão: uma nova na `127` reprova aqui antes de sumir na tela."""
    naturezas = {
        a.RELACAO, a.SEMENTE, a.SORTEIO, a.ORDEM, a.CORTE, a.APURACAO, a.RESULTADO,
        a.CONVOCACAO, a.DISTRIBUIR, a.AVALIAR, a.CONSOLIDAR, a.REAVALIAR, a.CONFERIR,
        a.RECURSO, a.ETAPA, a.AVISAR, a.AGENDA,
    }  # fmt: skip
    assert naturezas <= cc.NATUREZAS_CONHECIDAS


def test_a_providencia_da_etapa_governada_e_de_vagas_pelo_id_e_nao_pelo_nome():
    """D-004: duas Etapas homônimas; só a governada vai a Vagas."""
    governada = prov(a.DISTRIBUIR, chave=("etapa", "e-gov"))
    homonima = prov(a.DISTRIBUIR, chave=("etapa", "e-outra"))
    assert cc.fase_da_providencia(governada, {"e-gov"}) == c.VAGAS
    assert cc.fase_da_providencia(homonima, {"e-gov"}) == c.AVALIACAO
    assert cc.fase_da_providencia(prov(a.CONFERIR), set()) == c.CONVOCACAO
    assert cc.fase_da_providencia(prov(a.RECURSO), set()) == c.RESULTADO


# ---------------------------------------------------------------------------------------------
# A paralela ao sorteio (D-008)
# ---------------------------------------------------------------------------------------------


def test_a_etapa_que_o_sorteio_nao_le_e_paralela():
    dados = sorteio_antes_do_congelamento()
    assert cc.paralela(dados.perfis) == c.PARALELA


def test_com_etapa_de_habilitacao_nao_ha_paralela():
    marco = {**MARCO_SORTEIO, "drawMethod": {"qualifyingStageId": "e1"}}
    pontos = [etapa_titulos(), ponto(a.RELACAO, "Relação", "g", a.DEPOIS, marco=marco)]
    assert cc.paralela([perfil(pontos)]) == ""


def test_com_um_perfil_de_pontuacao_a_etapa_nao_e_paralela():
    """O protótipo olhava um Perfil só; um marco de pontuação noutro Perfil lê a Etapa."""
    sorteio = perfil(sorteio_antes_do_congelamento().perfis[0].pontos)
    notas = perfil(
        [etapa_titulos(), ponto(a.ORDEM, "Ordem", "g", a.DEPOIS, marco=MARCO_NOTAS)], pid="p2"
    )
    assert cc.paralela([sorteio, notas]) == ""


def test_sem_etapa_nao_ha_paralela():
    pontos = [ponto(a.RELACAO, "Relação", "g", a.PENDENTE, marco=MARCO_SORTEIO)]
    assert cc.paralela([perfil(pontos)]) == ""


# ---------------------------------------------------------------------------------------------
# O destaque (FR-4722 a FR-4725)
# ---------------------------------------------------------------------------------------------


def test_c06_destaca_fixar_os_participantes_e_diz_o_que_espera_por_ela():
    centro = compor(sorteio_antes_do_congelamento())

    assert centro.destaque is not None
    assert centro.destaque.item.titulo == "Congelar a relação"
    assert centro.destaque.item.no_gps == "Praticar relacao"
    assert centro.destaque.porque == c.PORQUE_DESTRAVA_UMA
    assert centro.destaque.destrava == ["Obter a semente pública", "Realizar o sorteio"]
    assert [i.p.natureza for i in centro.demais_suas] == [a.DISTRIBUIR]
    assert centro.demais_suas[0].paralela == c.PARALELA


def test_uma_acao_so_e_destacada_por_ser_a_unica():
    dados = sorteio_antes_do_congelamento()
    dados.providencias = dados.providencias[:1]
    centro = compor(dados)
    assert centro.destaque.porque == c.PORQUE_UNICA


def test_duas_acoes_independentes_nao_tem_destaque():
    """O C12 em miniatura: classificar uma lista e conferir documentos noutra."""
    pontos = [
        ponto(a.ORDEM, "Ordem", "g", [a.FEITO, a.PENDENTE], marco=MARCO_NOTAS),
        ponto(a.CONVOCACAO, "Convocação", "g", [a.PENDENTE, a.DEPOIS], marco=MARCO_NOTAS),
    ]
    dados = andamento([perfil(pontos)], [prov(a.ORDEM), prov(a.CONFERIR)])
    centro = compor(dados)

    assert centro.destaque is None
    assert centro.sem_destaque == c.SEM_DESTAQUE
    assert "em qualquer ordem" in centro.sem_destaque


def test_sem_acao_sua_nao_ha_destaque_nem_frase():
    dados = sorteio_antes_do_congelamento()
    dados.providencias = [prov(a.RELACAO, sua=False)]
    centro = compor(dados)
    assert centro.destaque is None and centro.sem_destaque == ""
    assert not centro.suas and len(centro.de_outros) == 1


def test_o_destaque_e_sempre_uma_providencia_sua():
    centro = compor(sorteio_antes_do_congelamento())
    assert centro.destaque.item.p.sua


# ---------------------------------------------------------------------------------------------
# A composição: as invariantes (data-model, SC-1473)
# ---------------------------------------------------------------------------------------------


def _invariantes(centro, dados):
    assert sum(len(f.providencias) for f in centro.fases) == dados.nivel_1.total
    for fase in centro.fases:
        assert bool(fase.suas) == any(i.p.grupo == "sua" for i in fase.providencias)


def test_cada_providencia_esta_numa_fase_so_e_a_marca_sua_segue_as_providencias():
    dados = sorteio_antes_do_congelamento()
    centro = compor(dados)
    _invariantes(centro, dados)
    fases = {f.chave: f for f in centro.fases}
    assert fases[c.CLASSIFICACAO].suas and fases[c.AVALIACAO].suas
    assert not fases[c.VAGAS].suas


def test_o_mapa_tem_oito_fases_em_tres_grupos():
    centro = compor(sorteio_antes_do_congelamento())
    assert [f.chave for f in centro.fases] == list(c.CHAVES)
    assert [(rotulo, [f.chave for f in fases]) for rotulo, fases in centro.grupos] == [
        ("Abertura", [c.PUBLICACAO, c.INSCRICOES]),
        ("Seleção", [c.AVALIACAO, c.CLASSIFICACAO, c.RESULTADO, c.VAGAS]),
        ("Ocupação", [c.CONVOCACAO, c.CONCLUSAO]),
    ]


def test_varias_fases_em_curso_ao_mesmo_tempo():
    centro = compor(sorteio_antes_do_congelamento())
    assert {f.chave for f in centro.em_curso} == {c.AVALIACAO, c.CLASSIFICACAO}


def test_o_roteiro_diz_por_que_o_passo_ainda_nao_comecou():
    dados = sorteio_antes_do_congelamento()
    semente = dados.perfis[0].pontos[2]
    for lista, _ in LISTAS:
        semente.celulas[a._chave(lista)] = cel(
            a.DEPOIS, a.SEMENTE, razao="nenhuma relação deste marco está congelada"
        )
    centro = compor(dados)
    [classificacao] = [f for f in centro.fases if f.chave == c.CLASSIFICACAO]
    roteiro = classificacao.perfis[0].roteiro
    assert [p.simples for p in roteiro] == [
        "Congelar a relação",
        "Obter a semente pública",
        "Realizar o sorteio",
    ]
    assert roteiro[0].tem_acao and roteiro[0].termo == "congelar a relação"
    assert roteiro[1].razao == "nenhuma relação deste marco está congelada"
    assert roteiro[1].unico and not roteiro[2].unico


def test_a_fase_em_curso_sem_providencia_diz_nada_a_fazer():
    """Vagas no C12: uma lista apurada, a outra esperando a ordem."""
    pontos = [
        ponto(a.ORDEM, "Ordem", "g", [a.FEITO, a.PENDENTE], marco=MARCO_NOTAS),
        ponto(a.APURACAO, "Apuração", "g", [a.FEITO, a.DEPOIS], marco=MARCO_NOTAS),
    ]
    centro = compor(andamento([perfil(pontos)], [prov(a.ORDEM)]))
    [vagas] = [f for f in centro.fases if f.chave == c.VAGAS]
    assert vagas.em_curso and vagas.parada
    assert vagas.resumo == "1 de 2 listas concluídas"


def test_a_retificacao_em_curso_poe_o_edital_em_curso():
    centro = compor(sorteio_antes_do_congelamento(), em_curso=[{"meu_ato": False}])
    edital = centro.fases[0]
    assert edital.andamento == c.EM_CURSO and edital.nota == c.RETIFICACAO_EM_CURSO


RETIFICACAO_SUA = {"meu_ato": "Homologar", "passo": {"papel": "quem homologa"}, "parada": ""}
RETIFICACAO_DE_OUTRO = {"meu_ato": "", "passo": {"papel": "quem publica"}, "parada": ""}


def test_a_retificacao_que_aguarda_a_pessoa_e_algo_em_aberto_e_dela():
    """Item 1 da revisão do PR #443: a regra da `104` (FR-2819, FR-2820) vale no Centro.

    Sem providência nenhuma, o Centro dizia "Nada em aberto", "Nenhuma ação é sua agora" e
    "nada a fazer agora" na fase Edital, ao lado de "Retificação em curso — aguarda você".
    """
    pontos = [ponto(a.ORDEM, "Ordem", "g", a.FEITO, marco=MARCO_NOTAS)]
    centro = compor(andamento([perfil(pontos)], []), em_curso=[RETIFICACAO_SUA])
    edital = centro.fases[0]

    assert centro.tem_algo and centro.tem_sua
    assert centro.retificacoes_suas == [RETIFICACAO_SUA]
    assert edital.em_curso and not edital.parada
    assert (edital.quantas_suas, edital.quantas_de_outros) == (1, 0)
    assert centro.onde == "Há algo em aberto em Edital."
    assert centro.onde_detalhe == "1 ação é sua."
    # Não se destaca a si mesma: tem a linha da `104`, e nenhuma frase de "o GPS não escolhe".
    assert centro.destaque is None and centro.sem_destaque == ""
    assert centro.quantas_suas == 1, "conta no subtítulo e no atalho (262)"


def test_a_retificacao_de_outro_papel_nao_e_sua_nem_parada():
    pontos = [ponto(a.ORDEM, "Ordem", "g", a.FEITO, marco=MARCO_NOTAS)]
    centro = compor(andamento([perfil(pontos)], []), em_curso=[RETIFICACAO_DE_OUTRO])
    edital = centro.fases[0]

    assert centro.tem_algo and not centro.tem_sua
    assert not edital.parada and (edital.quantas_suas, edital.quantas_de_outros) == (0, 1)
    assert centro.onde_detalhe == "1 está com outro papel."


def test_a_retificacao_parada_pelo_desfecho_nao_e_algo_em_aberto():
    parada = {**RETIFICACAO_SUA, "meu_ato": "", "parada": "cancelado"}
    pontos = [ponto(a.ORDEM, "Ordem", "g", a.FEITO, marco=MARCO_NOTAS)]
    centro = compor(andamento([perfil(pontos)], []), em_curso=[parada])
    assert not centro.tem_algo and not centro.tem_sua


def test_com_retificacao_sua_a_unica_providencia_nao_e_a_unica_acao():
    """A regra 1 do destaque mentiria ("É a única ação sua"), e a 2 também ("corre em paralelo")."""
    dados = sorteio_antes_do_congelamento()
    centro = compor(dados, em_curso=[RETIFICACAO_SUA])
    assert centro.destaque is None
    assert centro.sem_destaque == c.SEM_DESTAQUE and centro.quantas_suas == 3

    dados.providencias = dados.providencias[:1]
    centro = compor(dados, em_curso=[RETIFICACAO_SUA])
    assert centro.destaque is None and centro.sem_destaque == c.SEM_DESTAQUE
    assert centro.quantas_suas == 2


def test_o_rotulo_curto_e_o_do_nivel_1_e_nunca_none():
    """Item 2 da revisão: a Modalidade sem código mostrava "None", recortado do rótulo longo."""
    listas = [
        ("", "Ampla concorrência (linha geral do quadro)"),
        ("m-ppp", "Pessoas pretas (None)"),
    ]
    novo = perfil(
        [ponto(a.ORDEM, "Ordem", "g", a.PENDENTE, marco=MARCO_NOTAS, listas=listas)],
        listas=listas,
    )
    novo.perfil["competitionModalities"] = [{"id": "m-ppp", "name": "Pessoas pretas", "code": None}]
    centro = compor(andamento([novo], [prov(a.ORDEM)]))

    curtos = [lista.curto for lista in centro.perfis[0].listas]
    assert curtos == ["Ampla concorrência", "Pessoas pretas"]
    [classificacao] = [f for f in centro.fases if f.chave == c.CLASSIFICACAO]
    assert [lst.rotulo for lst in classificacao.perfis[0].listas] == curtos


def test_o_titulo_no_meio_da_frase_so_baixa_a_inicial():
    """Item 4 da revisão: o nome da Etapa e o código da lista ficam como o Edital os publica."""
    item = cc._item(
        prov(a.CONSOLIDAR, ato="Consolidar a Prova Prática da PPP", sua=False),
        set(),
        {c.AVALIACAO: cc.Macrofase(c.AVALIACAO, c.EM_CURSO)},
    )
    assert item.titulo_no_meio_da_frase == "consolidar a Prova Prática da PPP"


@pytest.mark.parametrize(
    "ato",
    [
        "Destinar à ampla concorrência",
        "Declarar a vaga não preenchida",
        "Retificar o Edital para declarar a reversão",
    ],
)
def test_o_ato_da_vaga_sem_ocupante_mantem_o_proprio_nome_e_a_propria_frase(ato):
    """Problema novo N-01 da reavaliação de 12/11/2026: os atos da 155 vêm com a natureza da
    apuração, e o Centro os anunciava como "Distribuir as vagas entre as listas", com a frase de
    quem apura."""
    item = cc._item(
        prov(a.APURACAO, ato=ato),
        set(),
        {c.VAGAS: cc.Macrofase(c.VAGAS, c.EM_CURSO)},
    )
    assert (item.titulo, item.no_gps) == (ato, "")
    assert item.conceito is c.CONCEITOS_DE_ATO[ato]
    assert item.conceito["curta"] != c.CONCEITOS[a.APURACAO]["curta"]
    # A apuração continua traduzida: o nome próprio é do ato, e não da natureza.
    assert c.ato_simples(a.APURACAO, "Apurar a ocupação") == c.CONCEITOS[a.APURACAO]["simples"]


@pytest.mark.parametrize(
    ("ato", "simples"),
    [
        ("Registrar a renúncia à vaga", "Registrar a renúncia à vaga"),
        ("Registrar 3 renúncias à vaga", "Registrar a renúncia à vaga"),
        ("Registrar o desfecho de 2 convocações prontas", "Registrar o desfecho"),
        ("Decidir 1 convocação vencida", "Registrar o desfecho"),
        ("Decidir, uma a uma, 4 convocações vencidas", "Registrar o desfecho"),
        (
            "Registrar o não atendimento de 1 convocação vencida sem nenhum envio",
            "Registrar o não atendimento",
        ),
    ],
)
def test_o_ato_que_encerra_a_chamada_nao_se_explica_como_chamar(ato, simples):
    """Achado 25 do estudo de 11/11/2026, que voltou na renúncia (AC-12 de 23/12/2026)."""
    dados = c.conceito_da_providencia(a.CONVOCACAO, ato)
    assert dados["simples"] == simples
    assert dados["curta"] != c.CONCEITOS[a.CONVOCACAO]["curta"]
    # O título continua o da derivação, com a contagem.
    assert c.ato_simples(a.CONVOCACAO, ato) == ato


@pytest.mark.parametrize("ato", ["Decidir recursos (1)", "Decidir 2 recursos"])
def test_decidir_recursos_nao_se_explica_como_desfecho_de_convocacao(ato):
    """ "Decidir" também começa o desfecho, e o julgador lia a explicação da convocação."""
    assert c.conceito_da_providencia(a.RECURSO, ato) is c.CONCEITOS[a.RECURSO]


@pytest.mark.parametrize("ato", ["Convocar 3 titulares", "Chamar a próxima da fila"])
def test_o_ato_que_chama_continua_com_o_conceito_da_convocacao(ato):
    assert c.conceito_da_providencia(a.CONVOCACAO, ato) is c.CONCEITOS[a.CONVOCACAO]


def test_o_conceito_de_ato_tem_as_mesmas_cinco_frases_da_natureza():
    de_ato = {**c.CONCEITOS_DE_ATO, **{d["simples"]: d for _, d in c.CONCEITOS_POR_COMECO}}
    for ato, dados in de_ato.items():
        assert set(dados) == {"simples", "termo", "curta", "porque", "ao_confirmar"}, ato
        assert all(texto.strip() for texto in dados.values()), ato


def test_o_ato_em_jargao_se_traduz_num_lugar_so():
    """Item 7 da revisão: a providência, a tabela da fase e a linha da lista leem a mesma função."""
    assert c.ato_simples(a.ORDEM, "Emitir a ordem") == c.CONCEITOS[a.ORDEM]["simples"]
    assert c.ato_simples(a.CONFERIR, "Conferir 3 documentos") == "Conferir 3 documentos"
    pontos = [ponto(a.ORDEM, "Ordem", "g", a.PENDENTE, marco=MARCO_NOTAS)]
    centro = compor(andamento([perfil(pontos)], [prov(a.ORDEM, ato="Emitir a ordem")]))
    simples = c.CONCEITOS[a.ORDEM]["simples"]
    [item] = centro.itens
    assert (item.titulo, item.no_gps) == (simples, "Emitir a ordem")
    [classificacao] = [f for f in centro.fases if f.chave == c.CLASSIFICACAO]
    assert classificacao.perfis[0].listas[0].celulas[0].ato == simples


def test_a_conclusao_nunca_diz_que_o_edital_pode_ser_encerrado():
    pontos = [ponto(a.ORDEM, "Ordem", "g", a.FEITO, marco=MARCO_NOTAS)]
    centro = compor(andamento([perfil(pontos)], []))
    conclusao = centro.fases[-1]
    assert conclusao.andamento == c.EM_CURSO
    assert conclusao.resumo == c.CONCLUSAO_PRONTA
    assert not conclusao.providencias


def test_selecao_concluida_por_fixture():
    """Nenhum cenário da `134` termina assim: a seleção concluída é montada à mão."""
    pontos = [
        ponto(a.ORDEM, "Ordem", "g", a.FEITO, marco=MARCO_NOTAS),
        ponto(a.APURACAO, "Apuração", "g", a.FEITO, marco=MARCO_NOTAS),
        ponto(a.RESULTADO, "Resultado", "g", a.FEITO, marco=MARCO_NOTAS),
        ponto(a.CONVOCACAO, "Convocação", "g", a.FEITO, marco=MARCO_NOTAS),
    ]
    dados = andamento([perfil(pontos)], [])
    centro = compor(dados, edital=SimpleNamespace(status="ENCERRADO"))
    assert {f.andamento for f in centro.fases[2:]} <= {c.CONCLUIDA, c.NAO_SE_APLICA}
    assert centro.fases[-1].andamento == c.CONCLUIDA
    assert centro.onde == "Seleção concluída. Nada em aberto."
    assert centro.total == 0 and centro.destaque is None


def test_dois_perfis_no_mesmo_edital_por_fixture():
    """Nenhum cenário da `134` tem dois Perfis; o detalhe da fase separa os dois, e o destaque
    olha só o roteiro do Perfil da providência (R-006)."""
    primeiro = perfil(sorteio_antes_do_congelamento().perfis[0].pontos, pid="p1", nome="Técnico")
    segundo = perfil(
        [
            ponto(a.RELACAO, "Relação", "g", a.FEITO, marco={**MARCO_SORTEIO, "id": "m9"}),
            ponto(a.SEMENTE, "Semente", "g", a.FEITO, marco={**MARCO_SORTEIO, "id": "m9"}),
            ponto(a.SORTEIO, "Sorteio", "g", a.PENDENTE, marco={**MARCO_SORTEIO, "id": "m9"}),
        ],
        pid="p2",
        nome="Licenciatura",
    )
    providencias = [prov(a.RELACAO, chave=("relacao", "m1"), perfil_id="p1")]
    centro = compor(andamento([primeiro, segundo], providencias))

    [classificacao] = [f for f in centro.fases if f.chave == c.CLASSIFICACAO]
    assert [fp.perfil.nome for fp in classificacao.perfis] == ["Técnico", "Licenciatura"]
    assert [pf.nome for pf in centro.perfis] == ["Técnico", "Licenciatura"]
    assert centro.destaque.destrava == ["Obter a semente pública", "Realizar o sorteio"]


# ---------------------------------------------------------------------------------------------
# "Onde estamos" e o papel (FR-4718 a FR-4721)
# ---------------------------------------------------------------------------------------------


def test_onde_estamos_nomeia_as_fases_e_diz_de_quem_e():
    ate = datetime(2026, 11, 14, 15, tzinfo=UTC)
    dados = sorteio_antes_do_congelamento()
    dados.providencias = [
        *dados.providencias,
        prov(a.RESULTADO, situacao=a.AGUARDA, sua=False, ate=ate, chave=("r",)),
        prov(a.CONVOCACAO, sua=False, chave=("cv",)),
    ]
    centro = compor(dados)
    assert centro.onde == (
        "Há algo em aberto em avaliação, classificação, resultado e recursos e convocação."
    )
    assert centro.onde_detalhe == (
        "2 ações são suas, 1 está com outro papel e 1 aguarda prazo ou resposta "
        "(a primeira até 14/11)."
    )


def test_nada_em_aberto_diz_o_que_esta_em_curso():
    pontos = [ponto(a.ORDEM, "Ordem", "g", [a.FEITO, a.DEPOIS], marco=MARCO_NOTAS)]
    centro = compor(andamento([perfil(pontos)], []))
    assert centro.onde == "Nada em aberto agora. Em curso: classificação."


@pytest.mark.parametrize(
    ("campos", "esperado"),
    [
        ({"conduz": True, "consulta": True}, "Você conduz a seleção."),
        # O Gestor onde há presidência ativa (196, Q-MA-1): a condução é dela, e ele pode intervir.
        (
            {"conduz": True, "consulta": True, "responde_pela_conducao": False},
            "Você acompanha a seleção e pode intervir na condução, que é da presidência.",
        ),
        (
            {
                "conduz": True,
                "consulta": True,
                "responde_pela_conducao": False,
                "publica": True,
                "julga": True,
            },
            "Você acompanha a seleção, publica resultados, julga recursos e pode intervir na "
            "condução, que é da presidência.",
        ),
        (
            {
                "conduz": True,
                "consulta": True,
                "responde_pela_conducao": False,
                "ativo": False,
            },
            "Você acompanha a seleção — mas o Processo está encerrado, e nenhum ato é seu.",
        ),
        ({"consulta": True, "publica": True}, "Você acompanha a seleção e publica resultados."),
        ({}, "Você acompanha este Edital sem ato a praticar nele."),
        (
            {"conduz": True, "consulta": True, "ativo": False},
            "Você conduz a seleção — mas o Processo está encerrado, e nenhum ato é seu.",
        ),
    ],
)
def test_o_papel_em_palavras(campos, esperado):
    base = dict.fromkeys(("conduz", "consulta", "publica", "julga", "retifica"), False)
    assert cc.papel(a.Alcance(**{**base, **campos})) == esperado


# ---------------------------------------------------------------------------------------------
# A fase consultada (FR-4730)
# ---------------------------------------------------------------------------------------------


def test_so_ha_fase_consultada_quando_a_pessoa_escolhe_uma():
    """262, FR-16602: sem escolha, o detalhe repetia as ações do cartão ao lado."""
    centro = compor(sorteio_antes_do_congelamento())
    assert cc.fase_consultada(centro, "vagas").chave == c.VAGAS
    assert cc.fase_consultada(centro, "inexistente") is None
    assert cc.fase_consultada(centro) is None


# ---------------------------------------------------------------------------------------------
# As ações da pessoa (262, FR-16600, FR-16601)
# ---------------------------------------------------------------------------------------------


def _itens(*providencias):
    """Os itens do Centro para estas providências, na ordem dada."""
    dados = andamento([perfil([ponto(a.ORDEM, "Ordem", "g", a.FEITO, marco=MARCO_NOTAS)])], [])
    por_chave = {fase.chave: fase for fase in compor(dados).fases}
    return [cc._item(prov_, set(), por_chave) for prov_ in providencias]


def _designar(onde, *, url="/equipe/", ate=None, nota="0 de 1 consolidadas"):
    base = prov(a.ALOCAR, chave=(a.ALOCAR, onde), ato="Designar avaliadores", ate=ate)
    return replace(base, onde=onde, lugar=onde, url=url, nota=nota)


def test_o_mesmo_ato_para_a_mesma_tela_e_uma_linha_que_diz_quantas_sao():
    itens = _itens(_designar("Prova objetiva"), _designar("Análise de títulos"))
    [(fase, [linha])] = cc.acoes_por_fase(itens)
    assert (fase, linha.quantas, linha.verbo) == (c.NOMES[c.AVALIACAO], 2, "Designar")
    assert linha.onde == "Prova objetiva e Análise de títulos · 0 de 1 consolidadas"


def test_prazo_ou_destino_diferente_nao_se_junta():
    """FR-16601: juntar esconderia um prazo, ou levaria à tela errada."""
    ate = datetime(2027, 1, 7, 23, 59, tzinfo=UTC)
    for outra in (_designar("Títulos", ate=ate), _designar("Títulos", url="/outra/")):
        [(_, linhas)] = cc.acoes_por_fase(_itens(_designar("Prova"), outra))
        assert [linha.quantas for linha in linhas] == [1, 1]


def test_a_nota_que_difere_fica_com_o_lugar_dela():
    itens = _itens(_designar("Prova", nota="3 de 4"), _designar("Títulos", nota="0 de 4"))
    [(_, [linha])] = cc.acoes_por_fase(itens)
    assert linha.onde == "Prova (3 de 4) e Títulos (0 de 4)"


def test_o_ato_que_se_repete_em_muitas_telas_e_uma_linha_com_os_lugares():
    """SC-9602: num Edital de 24 vagas, "Classificar a lista" ocupava dezoito linhas iguais."""
    poucas = _itens(*(_designar(f"V{i}", url=f"/{i}/") for i in range(cc.MUITOS)))
    [(_, linhas)] = cc.acoes_por_fase(poucas)
    assert [type(linha) for linha in linhas] == [cc.AcaoDaPessoa] * cc.MUITOS

    muitas = _itens(*(_designar(f"V{i}", url=f"/{i}/") for i in range(cc.MUITOS + 1)))
    [(_, [junta])] = cc.acoes_por_fase(muitas)
    assert isinstance(junta, cc.MesmoAto) and junta.quantas == cc.MUITOS + 1
    assert [linha.primeira.p.url for linha in junta.linhas] == [f"/{i}/" for i in range(4)]


def test_fazer_e_refazer_nao_se_juntam_ainda_que_tenham_o_mesmo_nome():
    """O corte e a geração sucessora dele são "Definir até onde se chama": o termo os separa."""
    atos = ["Emitir o corte"] * 4 + ["Emitir a geração sucessora do corte"] * 4
    itens = _itens(
        *(replace(prov(a.CORTE, chave=(i,), ato=ato), url=f"/{i}/") for i, ato in enumerate(atos))
    )
    assert len({item.titulo for item in itens}) == 1, "o nome é o mesmo"
    [(_, linhas)] = cc.acoes_por_fase(itens)
    assert [(linha.quantas, linha.primeira.no_gps) for linha in linhas] == [
        (4, "Emitir o corte"),
        (4, "Emitir a geração sucessora do corte"),
    ]


def test_a_nota_de_um_lugar_sai_uma_vez_por_fase_e_nunca_pela_metade():
    outra = replace(_designar("Prova"), ato="Consolidar 1 inscrição pronta", url="/mesa/")
    [(_, [primeira, segunda])] = cc.acoes_por_fase(_itens(_designar("Prova"), outra))
    assert primeira.onde == "Prova · 0 de 1 consolidadas" and segunda.onde == "Prova"

    juntas = _itens(outra, _designar("Prova"), _designar("Títulos", nota="3 de 4"))
    [(_, [_, duas])] = cc.acoes_por_fase(juntas)
    assert duas.onde == "Prova (0 de 1 consolidadas) e Títulos (3 de 4)"


def test_as_linhas_somam_o_numero_do_topo_e_do_mapa():
    """FR-16600: juntar linhas não muda a conta, que é a mesma nos três lugares."""
    itens = _itens(
        *(_designar(f"V{i}", url=f"/{i}/") for i in range(6)),
        _designar("Prova"),
        _designar("Títulos"),
        prov(a.CONFERIR, chave=("cf",)),
    )
    assert sum(ln.quantas for _, linhas in cc.acoes_por_fase(itens) for ln in linhas) == len(itens)


def test_cada_explicacao_aparece_uma_vez_com_os_atos_dela():
    """O mesmo texto vinha uma vez por ação: cinco vezes no C18 (auditoria de 31/12/2026)."""
    itens = _itens(_designar("Prova"), _designar("Títulos"), prov(a.CONFERIR, chave=("cf",)))
    explicadas = cc.explicacoes(itens)
    assert [titulos for titulos, _ in explicadas] == [["Designar avaliadores"], [itens[2].titulo]]


# ---------------------------------------------------------------------------------------------
# A próxima data (262, FR-16604)
# ---------------------------------------------------------------------------------------------


def _espera(origem, dia, ato="Publicar o resultado definitivo"):
    base = prov(
        a.RESULTADO,
        situacao=a.AGUARDA,
        sua=False,
        chave=(origem, dia),
        ato=ato,
        ate=datetime(2027, 1, dia, 2, 59, tzinfo=UTC),
    )
    return replace(base, origem=origem)


def _com_esperas(*esperas):
    pontos = [ponto(a.RESULTADO, "Resultado", "g", a.AGUARDA, marco=MARCO_NOTAS)]
    return compor(andamento([perfil(pontos)], list(esperas)))


def test_a_proxima_data_diz_o_acontecimento_e_nunca_o_ato_que_espera():
    """O fim do prazo de recurso não é a publicação do definitivo: ela ainda depende dos recursos e
    de alguém publicar. O protótipo dizia "05/01/2027, para publicar o resultado definitivo"."""
    centro = _com_esperas(_espera(a.ORIGEM_PRAZO_RECURSAL, 6))
    quando, acontecimento = centro.proxima_data
    assert (quando, acontecimento) == ("05/01/2027 às 23:59", "fim do prazo de recurso")
    assert "ublicar" not in acontecimento


def test_a_proxima_data_e_a_mais_cedo_das_esperas():
    centro = _com_esperas(
        _espera(a.ORIGEM_PRAZO_DO_CANDIDATO, 30),
        _espera(a.ORIGEM_EXTRACAO, 9, ato="Observar a extração"),
        _espera(a.ORIGEM_PRAZO_RECURSAL, 20),
    )
    assert centro.proxima_data == ("08/01/2027 às 23:59", "extração declarada para o sorteio")


def test_o_impedimento_com_prazo_tambem_e_a_proxima_data():
    impedida = replace(_espera(a.ORIGEM_IMPEDIMENTO_DA_VAGA, 6), situacao=a.IMPEDIDO)
    centro = _com_esperas(_espera(a.ORIGEM_PRAZO_RECURSAL, 11), impedida)
    assert centro.proxima_data == ("05/01/2027 às 23:59", "fim do prazo que segura a vaga")


def test_quem_resolve_o_impedimento_nao_le_que_nada_depende_dele():
    """No C21, quem elabora Retificações tem no Centro o único caminho até a extração a corrigir."""
    impedida = replace(_espera(a.ORIGEM_EXTRACAO, 6), situacao=a.IMPEDIDO, ate=None)
    assert _com_esperas(impedida).a_resolver == []
    centro = _com_esperas(replace(impedida, pode_resolver=True))
    assert len(centro.a_resolver) == 1 and not centro.tem_sua
    assert centro.o_que_resolver == "Um impedimento deste Edital depende de você."


def test_o_que_o_sistema_aceita_pede_atencao_e_nao_e_dito_impedimento():
    """A linha dizia "Atenção", e a frase acima dela, "impedimento" (revisão do #833)."""
    impedida = replace(
        _espera(a.ORIGEM_EXTRACAO, 6), situacao=a.IMPEDIDO, ate=None, pode_resolver=True
    )
    atencao = replace(impedida, chave=("atencao",), advertencia=True)
    assert _com_esperas(atencao).o_que_resolver == (
        "Um ponto de atenção deste Edital depende de você."
    )
    assert _com_esperas(impedida, atencao).o_que_resolver == (
        "Um impedimento e um ponto de atenção deste Edital dependem de você."
    )
    duas = _com_esperas(impedida, replace(impedida, chave=("outra",)))
    assert duas.o_que_resolver == "2 impedimentos deste Edital dependem de você."


def test_a_pagina_so_promete_o_caminho_que_existe():
    """O impedimento que outro ato da condução desfaz não tem link em "Quem resolve"."""
    sem_link = replace(
        _espera(a.ORIGEM_EXTRACAO, 6), situacao=a.IMPEDIDO, ate=None, pode_resolver=True
    )
    com_link = replace(sem_link, chave=("retificar",), url_da_saida="/retificar/")
    assert _com_esperas(com_link).ha_caminho_para_resolver
    assert not _com_esperas(sem_link).ha_caminho_para_resolver
    assert not _com_esperas(sem_link, com_link).ha_caminho_para_resolver


def test_sem_espera_datada_nao_ha_proxima_data():
    sem_data = replace(_espera(a.ORIGEM_PRAZO_RECURSAL, 6), ate=None)
    assert _com_esperas(sem_data).proxima_data is None
    assert _com_esperas().proxima_data is None


def test_toda_origem_de_data_tem_o_acontecimento_dela():
    """Origem nova sem frase sumiria de "Próxima data" em silêncio."""
    assert set(a.ACONTECIMENTOS) == set(a.FRASES_DA_ORIGEM)
    verbos = re.compile(r"\b(publicar|emitir|convocar|classificar|definir)\b", re.I)
    assert [frase for frase in a.ACONTECIMENTOS.values() if verbos.search(frase)] == []


# ---------------------------------------------------------------------------------------------
# Onde cada lista está (262, FR-16603, FR-16607)
# ---------------------------------------------------------------------------------------------


def test_a_celula_da_fase_diz_se_ha_o_que_fazer_ou_o_que_esperar():
    pontos = [
        ponto(a.ORDEM, "Ordem", "g", [a.FEITO, a.PENDENTE], marco=MARCO_NOTAS),
        ponto(a.CORTE, "Corte", "g", [a.AGUARDA, a.DEPOIS], marco=MARCO_NOTAS),
        ponto(a.APURACAO, "Apuração", "g", [a.PENDENTE, a.DEPOIS], marco=MARCO_NOTAS),
    ]
    [primeira, segunda] = compor(andamento([perfil(pontos)], [])).perfis[0].listas
    da = {fase.chave: fase for fase in primeira.fases}
    assert da[c.CLASSIFICACAO].agora is None
    assert da[c.VAGAS].a_praticar, "a que se pratica vence a que espera, na mesma fase"
    assert {f.chave for f in segunda.fases if f.a_praticar} == {c.CLASSIFICACAO}


def test_a_impedida_vence_a_espera_e_a_data_mais_cedo_vence_a_outra():
    def datada(dia):
        return cel(a.AGUARDA, ate=datetime(2027, 1, dia, tzinfo=UTC))

    impedida, a_praticar = cel(a.IMPEDIDO), cel(a.PENDENTE)
    olhar = cc.a_que_manda_olhar
    assert olhar([datada(9), impedida, a_praticar]) is a_praticar
    assert olhar([datada(9), impedida]) is impedida, "esconderia o que não anda sozinho"
    assert olhar([cel(a.AGUARDA), datada(9), datada(5)]).ate.day == 5
    assert olhar([cel(a.FEITO), None, cel(a.DEPOIS)]) is None


def test_as_listas_que_dizem_o_mesmo_viram_uma_linha_e_as_de_destino_diferente_nao():
    pontos = [ponto(a.ORDEM, "Ordem", "g", a.PENDENTE, marco=MARCO_NOTAS)]

    def linhas():
        fases = compor(andamento([perfil(pontos)], [])).fases
        return next(f for f in fases if f.chave == c.CLASSIFICACAO).perfis[0].linhas

    assert [linha.rotulo for linha in linhas()] == [f"Todas as listas ({len(LISTAS)})"]
    chave = next(iter(pontos[0].celulas))
    pontos[0].celulas[chave] = replace(pontos[0].celulas[chave], url="/so-desta/")
    assert len(linhas()) == len(LISTAS), "cada lista leva a um lugar"


def test_com_muitas_vagas_o_resumo_diz_o_que_ha_em_cada_uma():
    pontos = [ponto(a.ORDEM, "Ordem", "g", [a.FEITO, a.PENDENTE], marco=MARCO_NOTAS)]
    perfis = [perfil(pontos, pid=f"p{i}", nome=f"Vaga {i}") for i in range(cc.MUITOS + 1)]
    assert not compor(andamento(perfis[: cc.MUITOS], [])).muitas_vagas
    centro = compor(andamento(perfis, []))
    assert centro.muitas_vagas
    [(nome, fase)] = centro.perfis[0].agora
    assert nome == c.NOMES[c.CLASSIFICACAO] and fase.a_praticar


# ---------------------------------------------------------------------------------------------
# Os conceitos (FR-4742, FR-4743, R-002)
# ---------------------------------------------------------------------------------------------


def test_todo_tipo_de_ponto_tem_conceito_completo():
    for tipo in (a.RELACAO, a.SEMENTE, a.SORTEIO, a.ORDEM, a.CORTE, a.APURACAO, a.RESULTADO,
                 a.CONVOCACAO, a.ETAPA, a.CONFERIR, a.RECURSO):  # fmt: skip
        dados = c.CONCEITOS[tipo]
        assert set(dados) == {"simples", "termo", "curta", "porque", "ao_confirmar"}, tipo
        assert all(texto.strip() for texto in dados.values()), tipo


def test_nenhum_texto_dos_conceitos_usa_termo_que_a_tela_nao_define():
    """A varredura de vocabulário lê o template; o texto que chega por variável escaparia dela."""
    import inspect

    fonte = inspect.getsource(c)
    textos = re.findall(r'"([^"]*)"', fonte.split('"""', 2)[2])
    proibidos = re.compile(r"\b(recorte|faixa|gera[cç])", re.I)
    assert [t for t in textos if proibidos.search(t)] == []


def test_os_conceitos_deixaram_de_ser_provisorios():
    """138, FR-4869: os textos valem como estão, por decisão do usuário em 10/11."""
    assert "provisóri" not in c.__doc__.lower()


@pytest.mark.parametrize(
    ("inscricoes", "andamento_"),
    [
        ({"estado": "encerrado", "enviadas": 1}, c.CONCLUIDA),
        ({"estado": "aberto", "enviadas": 3}, c.EM_CURSO),
        ({"estado": "futuro", "enviadas": 0}, c.NAO_INICIADA),
        ({"estado": "encerrado", "cancelado": True, "enviadas": 2}, c.CONCLUIDA),
        ({"cancelado": True, "enviadas": 2}, c.CONCLUIDA),
        ({"enviadas": 0}, c.NAO_INICIADA),
    ],
)
def test_a_fase_inscricoes_segue_o_periodo(inscricoes, andamento_):
    """FR-4713: o período que o andamento já lê — e o resumo é a linha da `127`, e não outra.

    A primeira versão tinha uma ramificação própria, com outro texto para o mesmo estado, e a
    página mostrava os dois (item 5 da revisão do PR #443).
    """
    from processo_seletivo.inscricoes.domain import periodo

    estado = {
        "encerrado": periodo.ENCERRADO,
        "aberto": periodo.ABERTO,
        "futuro": periodo.FUTURO,
    }.get(inscricoes.get("estado"), periodo.NAO_DESIGNADO)
    dados = {**inscricoes, "estado": estado}
    fase = cc._fase_inscricoes(dados)
    assert (fase.andamento, fase.resumo) == (andamento_, a.linha_das_inscricoes(dados))


def test_o_impedimento_fica_na_espera_com_quem_resolve():
    """Caso-limite: a providência impedida não é ação de ninguém, e diz quem a resolve."""
    from dataclasses import replace

    dados = sorteio_antes_do_congelamento()
    impedida = replace(
        prov(a.ORDEM, situacao=a.IMPEDIDO, sua=False, chave=("o",)), quem_resolve=a.RETIFICA
    )
    dados.providencias = [impedida]
    centro = compor(dados)
    assert [i.p for i in centro.impedidas] == [impedida]
    assert not centro.suas and not centro.de_outros
    assert centro.onde_detalhe == "1 está impedida."
    assert centro.impedidas[0].p.texto_de_quem_resolve == a.PAPEIS[a.RETIFICA]
    [classificacao] = [f for f in centro.fases if f.chave == c.CLASSIFICACAO]
    assert classificacao.impedidas
