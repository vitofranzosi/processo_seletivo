"""A providência leva ao lugar do ato na tela de destino (139, FR-4760 a FR-4767).

O estudo de continuidade operacional (10/11) mediu a passagem do Centro às telas dos atos: a
providência abria a tela no topo, e o ato estava a 1.681 px no sorteio e a 2.151 px na
convocação. O endereço ganha um fragmento, e nada mais: a situação, o ato e o responsável são os
de antes. Aqui, as regras sem banco; nos cenários da `134`, em
`tests/integration/treinamento/test_chegada_e_volta_nos_cenarios.py`.
"""

from uuid import uuid4

import pytest

from processo_seletivo.interface import andamento as a
from processo_seletivo.interface import providencias as p
from processo_seletivo.interface.templatetags.interface_extras import ancora_do_recorte
from tests.unit.interface.test_providencias import prov

LISTA = "6f1c1b7e-0000-4000-8000-000000000001"


# --- as âncoras -------------------------------------------------------------------------------


def test_o_recorte_da_ampla_tem_ancora_propria_e_o_da_lista_leva_o_id():
    """FR-4762: a ampla não tem identificador de lista; a lista é um UUID, e não colide com ela."""
    assert a.ancora_do_recorte(None) == a.ancora_do_recorte("") == "recorte-ampla"
    assert a.ancora_do_recorte(LISTA) == f"recorte-{LISTA}"


def test_a_tela_le_a_mesma_ancora_que_a_derivacao():
    """FR-4762: o filtro da tela do sorteio é a mesma função, e não uma segunda redação."""
    for lista in (None, "", LISTA):
        assert ancora_do_recorte(lista) == a.ancora_do_recorte(lista)


def test_sem_endereco_o_fragmento_nao_cria_link():
    assert a.com_ancora("", "chamadas") == ""
    assert a.com_ancora("/c", "") == "/c"
    assert a.com_ancora("/c?lista=1", "chamadas") == "/c?lista=1#chamadas"


@pytest.mark.parametrize(
    ("uma", "outra", "comum"),
    [
        ("chamadas", "chamadas", "chamadas"),
        ("recorte-ampla", f"recorte-{LISTA}", "titulo-recortes"),
        # A terceira lista de um marco com cotas se junta a uma juntada que já leva aos recortes.
        ("titulo-recortes", f"recorte-{LISTA}", "titulo-recortes"),
        ("titulares", "pendentes", ""),
        ("recorte-ampla", "titulo-ocorrencia", ""),
        ("", "chamadas", ""),
    ],
)
def test_a_ancora_comum_de_duas_providencias_da_mesma_tela(uma, outra, comum):
    """FR-4766."""
    assert a.ancora_comum(uma, outra) == comum


# --- o caminho comum de duas listas (FR-4766) ------------------------------------------------


def test_duas_listas_do_sorteio_juntadas_chegam_aos_recortes_e_nao_a_conducao():
    """O caminho comum da `127` comparava o endereço inteiro: com o fragmento de cada recorte, as
    duas listas iriam para a condução do marco, e não para a tela delas."""
    itens = [
        prov(
            "Congelar a relação",
            sua=True,
            lista="Ampla",
            url="/sorteio#recorte-ampla",
            url_do_marco="/m",
        ),
        prov(
            "Congelar a relação",
            sua=True,
            lista="PPP",
            url=f"/sorteio?lista={LISTA}#recorte-{LISTA}",
            url_do_marco="/m",
        ),
    ]
    [item] = p.Nivel1(itens).itens
    assert item.url == "/sorteio#titulo-recortes"
    assert item.listas == ("Ampla", "PPP")


def test_telas_diferentes_continuam_indo_a_conducao_do_marco():
    itens = [
        prov("Publicar o resultado", sua=True, lista="Ampla", url="/a#x", url_do_marco="/m"),
        prov("Publicar o resultado", sua=True, lista="PPP", url="/b#x", url_do_marco="/m"),
    ]
    assert p.Nivel1(itens).itens[0].url == "/m"


def test_a_mesma_pessoa_ou_relacao_em_duas_listas_leva_a_primeira():
    """216, FR-12150: "Registrar a renúncia à vaga" em duas listas são duas páginas de pessoa, e a
    linha juntada caía na condução do marco. O ato com número não se junta."""
    ampla, ppi = str(uuid4()), str(uuid4())
    itens = [
        prov("Registrar", sua=True, lista="Ampla", url=f"/m/convocacao/{ampla}?passo=renuncia"),
        prov(
            "Registrar",
            sua=True,
            lista="PPI",
            url=f"/m/convocacao/{ppi}?lista=2&passo=renuncia",
            url_do_marco="/m",
        ),
    ]
    assert p.Nivel1(itens).itens[0].url == f"/m/convocacao/{ampla}?passo=renuncia"


def test_a_mesma_secao_em_duas_listas_se_mantem():
    itens = [
        prov("Conferir", sua=True, lista="Ampla", url="/c#chamadas"),
        prov("Conferir", sua=True, lista="PPP", url="/c?lista=2#chamadas"),
    ]
    assert p.Nivel1(itens).itens[0].url == "/c#chamadas"


# --- a convocação (FR-4763 a FR-4765, FR-4767) -----------------------------------------------


def convocacao(**fatos):
    """As relações vêm prontas do leitor (216): aqui, uma por contagem, com o nome dela."""
    base = {
        "apuracao": a.Celula(a.FEITO),
        "url": "/convocacao?lista=1",
        "relacoes": {
            chave: f"/convocacao?lista=1&{chave}"
            for chave in ("renuncias", "conferir", "decidir", "individuais", "vencidos", "em_curso")
        },
    }
    base.update(fatos)
    return a.situacoes_da_convocacao(base)


def _urls(providencias):
    return {c.ato: c.url for c in providencias}


def test_cada_providencia_da_convocacao_leva_a_secao_do_seu_ato():
    _, providencias = convocacao(
        pendentes=1,
        vencidos=1,
        decidir=2,
        conferir=1,
        titulares=2,
        em_curso=1,
        individuais=2,
    )
    assert _urls(providencias) == {
        "Enviar 1 mensagem de convocação": "/convocacao?lista=1#pendentes",
        "Registrar o não atendimento de 1 convocação vencida sem nenhum envio": (
            "/convocacao?lista=1&vencidos"
        ),
        "Confirmar 2 vagas": "/convocacao?lista=1&decidir",
        "Conferir os documentos de 1 convocação": "/convocacao?lista=1&conferir",
        "Decidir, uma a uma, 2 convocações vencidas": "/convocacao?lista=1&individuais",
        "Convocar 2 titulares": "/convocacao?lista=1#titulares",
        "Resposta de 1 convocação": "/convocacao?lista=1&em_curso",
    }


def test_chamar_da_fila_leva_a_fila():
    _, [chamar] = convocacao(faltando=1, fila=2)
    assert chamar.url == "/convocacao?lista=1#fila"


def test_sem_consulta_nenhuma_providencia_ganha_endereco():
    """Quem não tem consulta continua sem link: o fragmento não cria um."""
    _, providencias = convocacao(url="", relacoes={}, pendentes=1, decidir=1, titulares=1)
    assert {c.url for c in providencias} == {""}


def test_o_fragmento_nao_muda_situacao_ato_responsavel_nem_ordem():
    """FR-4767: tirado o fragmento, as providências são as de um endereço sem ele."""
    fatos = {"pendentes": 1, "vencidos": 2, "decidir": 1, "titulares": 1}
    resumo, providencias = convocacao(**fatos)

    def sem_fragmento(c):
        return (
            c.situacao,
            c.ato,
            c.responsavel,
            c.razao,
            c.contagem,
            c.url.split("#")[0].split("&")[0],
        )

    assert [sem_fragmento(c) for c in providencias] == [
        (
            a.PENDENTE,
            "Enviar 1 mensagem de convocação",
            a.CONDUZ,
            "o prazo não começou a correr",
            1,
            "/convocacao?lista=1",
        ),
        (
            a.PENDENTE,
            "Confirmar 1 vaga",
            a.CONDUZ,
            "o que foi pedido pelo sistema está recebido e conferido",
            1,
            "/convocacao?lista=1",
        ),
        (
            a.PENDENTE,
            "Registrar o não atendimento de 2 convocações vencidas sem nenhum envio",
            a.CONDUZ,
            "",
            2,
            "/convocacao?lista=1",
        ),
        (a.PENDENTE, "Convocar 1 titular", a.CONDUZ, "", 1, "/convocacao?lista=1"),
    ]
    assert resumo.ato == "Enviar 1 mensagem de convocação"


def test_o_impedimento_e_o_feito_ficam_sem_fragmento():
    resumo, _ = convocacao(
        impedimento={"codigo": "forma_de_comunicacao_nao_declarada", "detalhe": "Falta a forma."}
    )
    assert resumo.url == "/convocacao?lista=1"
    feito, providencias = convocacao(convocadas=2, desfechadas=2)
    assert (feito.situacao, feito.url, providencias) == (a.FEITO, "/convocacao?lista=1", [])


# --- as telas que mostram uma lista por vez ---------------------------------------------------


@pytest.mark.parametrize("natureza", [a.ORDEM, a.CORTE])
def test_em_varias_listas_classificar_e_definir_quem_avanca_levam_a_tela_de_todas(natureza):
    """Sem a lista, o endereço abre a ampla. Com ela pronta e as cotas por fazer, o Centro mandava
    à única lista em que não havia o que fazer, e de volta ao mesmo lugar."""
    itens = [
        prov("X", sua=True, natureza=natureza, lista=nome, url=f"/x?lista={n}", url_do_marco="/m")
        for n, nome in enumerate(("EP", "PCD", "PPP"), 1)
    ]
    [item] = p.Nivel1(itens).itens
    assert item.url == "/m" and item.listas == ("EP", "PCD", "PPP")


@pytest.mark.parametrize("natureza", [a.ORDEM, a.CORTE, a.CONVOCACAO])
def test_sem_a_tela_de_todas_leva_a_primeira_lista_que_falta(natureza):
    """A convocação não tem tela de todas as listas; e quem pratica o que não é seu não recebe o
    endereço da condução. A primeira que falta, e nunca a ampla já pronta."""
    itens = [
        prov("X", sua=True, natureza=natureza, lista="EP", url="/x?lista=1#agir"),
        prov("X", sua=True, natureza=natureza, lista="PPP", url="/x?lista=2#agir"),
    ]
    assert p.Nivel1(itens).itens[0].url == "/x?lista=1#agir"


def test_uma_lista_so_continua_indo_a_tela_dela():
    itens = [prov("X", sua=True, natureza=a.ORDEM, lista="EP", url="/x?lista=1", url_do_marco="/m")]
    assert p.Nivel1(itens).itens[0].url == "/x?lista=1"
