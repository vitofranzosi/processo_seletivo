"""A situação da lista e as ações de quem abriu a convocação, sem banco (263).

O que se prova aqui é a frase: que ela separa vagas, convocadas e confirmadas, e que só diz a causa
de uma vaga disponível quando os registros a comprovam.
"""

from datetime import timedelta
from types import SimpleNamespace

import pytest

from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.convocacao.domain import vocabulario_do_canal as canal
from processo_seletivo.interface import agora_na_convocacao as agora
from processo_seletivo.interface import andamento as a
from processo_seletivo.interface.conducao_da_convocacao import Pergunta
from tests.unit.interface.test_conducao_da_convocacao import AGORA, _linha, desfecho

ENDERECOS = {
    "ocupacao": "/ocupacao",
    "confirmar": "/confirmar",
    "nao_atendimento": "/vencidos",
    "retificar": "/retificar",
}
ESTELA = {"id": "i5", "protocolo": "INS-5", "nome": "Estela"}
EM_CURSO, DESFECHADO = nomes.CONVOCADO_PRAZO_EM_CURSO, nomes.DESFECHADO


def chamada(estado=EM_CURSO, *, n=1, especie=nomes.VAGA_INICIAL, fim=None, dias=None):
    """Uma convocação vigente; `fim` é a espécie do desfecho."""
    linha = _linha(
        DESFECHADO if fim else estado, n=n, desfecho_=desfecho(fim) if fim else None, apto=fim == OK
    )
    linha["convocacao"] = SimpleNamespace(
        id=f"c{n}", especie=especie, vencimento=AGORA + timedelta(days=dias) if dias else None
    )
    return linha


OK, SAIU, FALTOU = "ACEITE", nomes.DESISTENCIA_EXPRESSA, nomes.NAO_ATENDIMENTO


def leitura(linhas=(), *, estado="CURRENT", faltando=0, fila=(), corte="vigente", **mais):
    return {
        "linhas": list(linhas),
        "ocupacao": {"estado": estado, "faltando": faltando},
        "fila": list(fila),
        "esgotou": not fila,
        "corte": corte,
        "ocupando": set(),
        "reabilitados": set(),
        "canal": canal.MENSAGEM,
        **mais,
    }


def situacao(lida, **opcoes):
    padrao = {"vagas": 1, "sem_chamada": 0, "sem_inscrito": False, "titulares": None}
    dita = agora.situacao(leitura=lida, **padrao | opcoes)
    return f"{dita.frase} {dita.complemento}".strip()


# --- A situação (FR-16700 a FR-16703) -----------------------------------------------------------


@pytest.mark.parametrize(
    ("lida", "opcoes", "esperado"),
    [
        (
            leitura(),
            {"vagas": 3, "titulares": {"pessoas": [1, 2, 3]}},
            "3 vagas disponíveis. Nenhuma pessoa foi convocada até o momento.",
        ),
        (
            leitura(faltando=1),
            {"vagas": 3, "titulares": {"pessoas": [1, 2]}},
            "3 vagas disponíveis. Nenhuma pessoa foi convocada até o momento. "
            "Há 1 vaga sem titular definido.",
        ),
        (
            leitura([chamada(n=n) for n in (1, 2, 3)]),
            {"vagas": 3},
            "3 pessoas convocadas para 3 vagas. Todas aguardam resposta, sem data de vencimento.",
        ),
        (
            leitura([chamada(dias=9), chamada(n=2, dias=3)]),
            {"vagas": 2},
            "2 pessoas convocadas para 2 vagas. Todas estão no prazo de resposta; o primeiro prazo "
            "termina em 13/11/2026 às 12:00.",
        ),
        (
            leitura([chamada(dias=3)]),
            {},
            "1 pessoa convocada para 1 vaga. Ela está no prazo de resposta, até 13/11/2026 às "
            "12:00.",
        ),
        (
            leitura([chamada(fim=OK), chamada(n=2), chamada(n=3)]),
            {"vagas": 3},
            "3 pessoas convocadas para 3 vagas. 1 vaga confirmada. "
            "Outras 2 pessoas aguardam resposta, sem data de vencimento.",
        ),
        (leitura([chamada(fim=OK)]), {}, "A vaga está confirmada."),
        (
            leitura([chamada(fim=OK), chamada(n=2, fim=OK)]),
            {"vagas": 2},
            "As 2 vagas estão confirmadas.",
        ),
        (
            leitura(estado="NOT_APPRAISED"),
            {"vagas": 0},
            "Ainda não foi definido quem ocupa as vagas.",
        ),
        (
            leitura([chamada()], estado="OBSOLETE"),
            {},
            "A definição das vagas precisa ser atualizada. "
            "1 pessoa convocada aguarda resposta, sem data de vencimento.",
        ),
        (
            leitura(estado="NO_VACANCY_TABLE"),
            {"vagas": 0},
            "Este Edital não publicou quadro de vagas para esta lista.",
        ),
        (leitura(), {"vagas": 0}, "Nenhuma vaga a ocupar nesta lista."),
        (
            leitura(),
            {"vagas": 0, "nao_preenchidas": 2},
            "Nenhuma vaga a ocupar nesta lista. 2 vagas foram declaradas não preenchidas.",
        ),
        (
            leitura([chamada(fim=OK)]),
            {"nao_preenchidas": 1},
            "A vaga está confirmada. 1 vaga foi declarada não preenchida.",
        ),
        (
            leitura([chamada(fim=OK, especie=nomes.PARA_REGULARIZAR), chamada(n=2)]),
            {"vagas": 2},
            "2 pessoas convocadas para 2 vagas. 1 vaga confirmada. "
            "Outra pessoa aguarda resposta, sem data de vencimento.",
        ),
        (
            leitura(),
            {"sem_inscrito": True},
            "Não se aplica. Ninguém concorre por esta lista: não há vaga a ocupar nem quem "
            "convocar.",
        ),
    ],
)
def test_a_situacao_em_uma_frase(lida, opcoes, esperado):
    assert situacao(lida, **opcoes) == esperado


def test_a_vaga_disponivel_diz_a_causa_so_quando_ela_esta_comprovada():
    """FR-16702: toda vaga teve titular convocado, e ninguém saiu por outro motivo."""
    fila = {"fila": [ESTELA], "faltando": 1}
    desistiu = [chamada(fim=SAIU)]
    assert situacao(leitura(desistiu, **fila), sem_chamada=1) == (
        "Há 1 vaga disponível após desistência. Há suplente na fila."
    )
    outros = {
        "outro desfecho": ([chamada(fim=FALTOU)], 1, 1),
        "os dois": ([chamada(fim=SAIU), chamada(n=2, fim=FALTOU)], 2, 2),
        "uma vaga nunca teve titular": ([chamada(fim=SAIU)], 2, 1),
        "mais vagas do que desistências": ([chamada(fim=SAIU), chamada(n=2, fim=OK)], 2, 2),
    }
    for caso, (linhas, vagas, sem_chamada) in outros.items():
        dita = situacao(leitura(linhas, **fila), vagas=vagas, sem_chamada=sem_chamada)
        assert "após desistência" not in dita, caso
        assert "para nova convocação." in dita, caso


def test_sem_ninguem_a_convocar_a_frase_nao_promete_fila():
    vazia = [chamada(fim=SAIU)]
    assert situacao(leitura(vazia, faltando=1), sem_chamada=1).endswith(
        "Não há mais quem convocar até o limite definido."
    )
    assert situacao(leitura(vazia, faltando=1, corte=None), sem_chamada=1).endswith(
        "Nenhum candidato a convocar nesta lista."
    )


@pytest.mark.parametrize(
    "mais",
    [
        {"ocupando": {"i5"}},
        {"reabilitados": {"i5"}},
        {"fila": [{**ESTELA, "noutra_lista": {"situacao": "com convocação em aberto"}}]},
        {"fila": []},
    ],
    ids=["titular", "posta à frente por recurso", "chamada por outra lista", "fila vazia"],
)
def test_suplente_so_quem_e_suplente(mais):
    """UX-5201."""
    assert agora.suplente_a_frente(leitura(fila=[ESTELA]))
    assert not agora.suplente_a_frente({**leitura(fila=[ESTELA]), **mais})


def test_a_frase_nao_atribui_a_suplente_o_prazo_de_outra():
    """ "Há suplente na fila. Ela está no prazo…" se lia como se a suplente já respondesse."""
    linhas = [chamada(fim=SAIU), chamada(n=2, dias=3)]
    dita = situacao(leitura(linhas, faltando=1, fila=[ESTELA]), vagas=2, sem_chamada=1)
    assert dita == (
        "Há 1 vaga disponível após desistência. Há suplente na fila. 1 pessoa convocada está no "
        "prazo de resposta, até 13/11/2026 às 12:00."
    )


def test_a_fila_so_com_quem_outra_lista_chamou_nao_promete_ninguem():
    parada = {**ESTELA, "noutra_lista": {"situacao": "com convocação em aberto"}}
    lida = leitura([chamada(fim=FALTOU)], faltando=1, fila=[parada])
    assert "foi convocado por outra lista do curso" in situacao(lida, sem_chamada=1)
    assert agora.nome_da_proxima(lida) == a.VAGA_COM_A_FILA_PARADA


def test_quem_encerrou_sem_ocupar_nao_conta_entre_as_convocadas():
    """Depois de chamado o suplente, "2 pessoas convocadas para 1 vaga" pareceria erro."""
    linhas = [chamada(fim=SAIU), chamada(n=2, especie=nomes.SUPLENCIA)]
    assert situacao(leitura(linhas, faltando=1)).startswith("1 pessoa convocada para 1 vaga.")


# --- As ações (FR-16704 a FR-16707) -------------------------------------------------------------


def pergunta(chave, quantas=1, **mais):
    return Pergunta(chave, quantas, chave, **{"trabalho": True, "ato": True, "url": "/x", **mais})


def ler(perguntas, lida=None, *, papeis=None, **mais):
    fatos = {
        "vagas": 1,
        "nao_preenchidas": 0,
        "sem_chamada": 0,
        "a_comunicar": 0,
        "a_avisar": 0,
        "aviso_a_explicar": False,
        "a_decidir": (0, "", False),
        "avisos_que_nao_sairam": (0, ""),
        "espera": lambda: "",
        "continuacao_admitida": True,
        "com_quadro": True,
        "vaga_sem_concorrente": None,
        "enderecos": ENDERECOS,
    }
    opcoes = {
        "titulares": mais.pop("titulares", None),
        "sem_inscrito": mais.pop("sem_inscrito", False),
        "pode_emitir": True,
        "confere": True,
        "pode_retificar": True,
        **(papeis or {}),
    }
    return agora.ler(
        leitura=lida or leitura([chamada()]),
        perguntas=perguntas,
        fatos=agora.Fatos(**fatos | mais),
        **opcoes,
    )


SO_LE = {"pode_emitir": False, "confere": False, "pode_retificar": False}


def chaves(lido):
    return [acao.chave for acao in lido.acoes]


def test_a_unica_acao_com_formulario_aqui_ocupa_o_lugar_principal():
    um = ler([pergunta("a_convocar", 3)])
    assert um.principal == "titulares" and um.acoes[0].titulo == "Convocar 3 titulares"
    dois = ler([pergunta("a_convocar", 3), pergunta("a_conferir")])
    assert dois.principal == "" and dois.secoes == {"titulares"}
    fora = ler([pergunta("a_conferir", 2)])
    assert fora.principal == "" and fora.acoes[0].url == "/x"


@pytest.mark.parametrize(
    "parado",
    [{"aviso_a_explicar": True}, {"titulares": {"impedimento": {"detalhe": "Falta a banca."}}}],
    ids=["aviso que não sai", "titular impedido"],
)
def test_o_formulario_nao_esconde_o_que_esta_parado(parado):
    """Com a lista no lugar do formulário, a razão tem onde aparecer."""
    lido = ler([pergunta("sem_comunicacao")], a_comunicar=1, **parado)
    assert chaves(lido) == ["sem_comunicacao"] and lido.principal == ""


def test_so_a_acao_que_age_no_clique_diz_agora():
    """UX-5202: as demais abrem uma tela que ainda não gravou nada."""
    todas = (
        "a_convocar",
        "sem_comunicacao",
        "renuncias",
        "vencidas",
        "vencidas_a_decidir",
        "a_conferir",
        "pendencia",
        "prontas",
        "a_rever",
    )
    lido = ler(
        [pergunta(c, 2) for c in todas], a_avisar=2, a_comunicar=2, a_decidir=(2, "/y", False)
    )
    acoes = {x.chave: x for x in lido.acoes}
    assert set(acoes) == set(todas)
    assert {c for c, x in acoes.items() if "agora" in x.verbo} == {"pendencia"}
    assert {c for c, x in acoes.items() if x.imediata} == {"pendencia"}
    assert acoes["pendencia"].verbo == "Enviar 2 avisos agora"
    abre = ("Conferir ", "Rever ", "Abrir ", "Ver ")
    assert all(x.verbo.startswith(abre) for c, x in acoes.items() if c != "pendencia")


def test_o_aviso_de_pendencia_e_o_do_gesto_e_nao_o_da_linha():
    """A pendência de anteontem, avisada ontem, pode ser avisada de novo hoje (134, FR-4605)."""
    ja_avisada = pergunta("pendencia", trabalho=False, ato=False)
    assert chaves(ler([ja_avisada], a_avisar=1)) == ["pendencia"]
    assert chaves(ler([pergunta("pendencia")], a_avisar=0)) == []


def test_a_emissao_indeterminada_nao_vira_ordem_de_enviar():
    """Reenviar sem conferir entregaria a mensagem duas vezes (050)."""
    [acao] = ler([pergunta("sem_comunicacao", 3)], a_comunicar=2).acoes
    assert acao.titulo == "Enviar 2 mensagens de convocação"
    assert ler([pergunta("sem_comunicacao")], a_comunicar=0).acoes == []


def test_quem_nao_pratica_le_com_quem_esta_o_ato():
    """FR-16706: a auditoria e quem só confere documentos."""
    pedidas = [
        pergunta("a_convocar", 3, trabalho=False),
        pergunta("a_conferir", trabalho=False),
        # Quem deve agir aqui é o candidato, e não a comissão.
        pergunta("aguardando_documentos", 2, trabalho=False),
        pergunta("com_desfecho", 2, trabalho=False, ato=False),
    ]
    lido = ler(pedidas, papeis=SO_LE)
    assert lido.acoes == [] and lido.com_outros == [
        (agora.CONDUZ, ["convocar 3 titulares"]),
        (agora.CONFERE, ["conferir os documentos de 1 convocação"]),
    ]
    assert chaves(ler(pedidas, papeis={**SO_LE, "confere": True})) == ["a_conferir"]
    obsoleta = ler([], leitura([chamada()], estado="OBSOLETE"), papeis=SO_LE)
    assert obsoleta.com_outros == [(agora.CONDUZ, ["atualizar quem ocupa cada vaga"])]


SEM_ATO = {"trabalho": False, "ato": False, "url": ""}


def vaga(**mais):
    base = {
        "disponivel": False,
        "reversao": False,
        "impedimentos": [],
        "ato": "Destinar",
        "frase": "F.",
    }
    return {**base, **mais}


@pytest.mark.parametrize(
    ("da_vaga", "opcoes", "titulos", "porque"),
    [
        (None, {}, [a.PROXIMA_FAIXA], ""),
        (None, {"continuacao_admitida": False}, [], "não prevê chamar além"),
        (None, {"com_quadro": False}, [], "Não há mais quem convocar"),
        (None, {"espera": lambda: "a Etapa ainda não está feita"}, [], "A Etapa ainda não"),
        (vaga(), {}, [], "Não há mais quem convocar"),
        (vaga(disponivel=True), {}, ["Destinar"], ""),
        (vaga(disponivel=True, silente=True), {}, ["Destinar", a.RETIFICAR_A_REVERSAO], ""),
        (vaga(reversao=True), {}, [], "F."),
        (vaga(impedimentos=[{"frase": "espera o definitivo"}]), {}, [], "Espera o definitivo."),
    ],
    ids=[
        "faixa",
        "sem continuação",
        "sem quadro",
        "Etapa governada em aberto",
        "ordem inteira lida",
        "ato da vaga",
        "Edital silente",
        "reversão pela apuração",
        "impedida",
    ],
)
def test_a_vaga_sem_ninguem_a_chamar_diz_o_ato_ou_por_que_nao_ha(da_vaga, opcoes, titulos, porque):
    """FR-16707: a tela dizia "Nenhum ato a praticar" e, no fim, mandava pedir a faixa."""
    lida = leitura([chamada(fim=FALTOU)], faltando=1)
    lido = ler([pergunta("vaga_sem_chamada", vaga=da_vaga, **SEM_ATO)], lida, **opcoes)
    assert [x.titulo for x in lido.acoes] == titulos
    assert porque in lido.porque and bool(lido.porque) != bool(titulos)


def test_a_lista_sem_concorrente_com_vaga_a_destinar_tem_o_que_fazer():
    """155, FR-6332: o Centro já cobrava, e a tela dizia "Nenhuma ação nesta lista"."""
    lido = ler([], leitura(), sem_inscrito=True, vaga_sem_concorrente=vaga(disponivel=True))
    assert [x.titulo for x in lido.acoes] == ["Destinar"]
    assert lido.situacao.frase == "Ninguém concorre por esta lista."


def test_cada_pessoa_e_cobrada_uma_vez():
    """A vencida com documento a conferir se confere, e não se decide ao mesmo tempo (211)."""
    pedidas = [pergunta("vencidas_a_decidir", 3), pergunta("a_conferir")]
    [decidir, _] = ler(pedidas, a_decidir=(2, "/decidir", False)).acoes
    assert (decidir.titulo, decidir.url) == (
        "Decidir, uma a uma, 2 convocações vencidas",
        "/decidir",
    )
    assert chaves(ler(pedidas)) == ["a_conferir"]


def test_a_apuracao_para_tras_vem_antes_de_tudo():
    lido = ler([pergunta("a_conferir")], leitura([chamada()], estado="OBSOLETE"))
    assert chaves(lido) == ["obsoleta", "a_conferir"]
