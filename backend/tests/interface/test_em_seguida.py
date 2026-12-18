"""O "Em seguida" depois de um ato, nas telas da Etapa (198, FR-10002 a FR-10005, FR-10012).

O cenário é o da presidência (`012`): a Etapa distribuída, e a pessoa que preside (FR-10013). O
resultado do ato vai para a sessão, como a view o deixa antes de redirecionar, e a tela é lida de
novo — o mesmo caminho de `test_andamento_transicoes.py` para o bloco do marco.
"""

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from processo_seletivo.interface import continuidade
from processo_seletivo.interface.em_aberto import ProvidenciaAberta
from tests.fixtures.mesa import montar_cenario_da_presidencia
from tests.interface.conftest import identificar

pytestmark = pytest.mark.django_db

EM_SEGUIDA = '<p class="proximo-nesta-lista">'
RETORNO = '<p class="retorno-ao-centro">'


@pytest.fixture
def cenario(gestor, api_client, manager_headers, raiz_de_arquivos, seletor_ligado):
    return montar_cenario_da_presidencia(gestor, api_client, manager_headers)


def _com_resultado(client, chave, valor):
    sessao = client.session
    sessao[chave] = valor
    sessao.save()


def _bloco(corpo):
    return corpo[corpo.index(EM_SEGUIDA) : corpo.index("</p>", corpo.index(RETORNO))]


def test_abrir_a_distribuicao_nao_mostra_o_bloco_nem_paga_a_derivacao(client, cenario):
    """FR-10002, SC-3806: o bloco é do retorno do ato, e abrir a tela não o deriva."""
    identificar(client, "maria", [])
    url = reverse("interface:distribuicao", args=[cenario["edital"].id, cenario["etapa"]])
    corpo = client.get(url).content.decode()
    assert EM_SEGUIDA not in corpo
    assert "Voltar ao Centro de Controle do Edital" not in corpo


def test_depois_de_distribuir_o_bloco_diz_o_que_vem_e_volta_ao_edital(client, cenario):
    """FR-10002, FR-10005, FR-10013: o que o Centro mostra em aberto, com o papel, e a volta."""
    edital = cenario["edital"]
    identificar(client, "maria", [])
    _com_resultado(
        client,
        "resultado_da_distribuicao",
        {"feitas": 1, "recusadas": 0, "verbo": "atribuída", "agrupados": []},
    )
    corpo = client.get(
        reverse("interface:distribuicao", args=[edital.id, cenario["etapa"]])
    ).content.decode()
    bloco = _bloco(corpo)
    assert "Em seguida, neste Edital:" in bloco or "Nada mais em aberto neste Edital." in bloco
    centro = reverse("interface:detalhe", args=[edital.id])
    assert f'<a href="{centro}">Voltar ao Centro de Controle do Edital</a>' in bloco
    # A frase do gravado vem antes do bloco.
    assert corpo.index("1</strong> atribuída") < corpo.index(EM_SEGUIDA)


@pytest.mark.parametrize(
    ("rota", "chave", "valor"),
    [
        ("interface:impedimentos", "resultado_do_impedimento", {"inativadas": 0}),
        (
            "interface:registrar-ocorrencia",
            "resultado_da_ocorrencia",
            {"feitas": 1, "recusadas": 0, "verbo": "registrada", "agrupados": []},
        ),
        ("interface:conclusoes-preservadas", "resultado_da_reabertura", "Avaliação reaberta."),
    ],
)
def test_as_telas_da_etapa_respondem_com_o_bloco(client, cenario, rota, chave, valor):
    """FR-10013: impedimento, ocorrência e reabertura, como a Distribuição."""
    identificar(client, "maria", [])
    _com_resultado(client, chave, valor)
    corpo = client.get(reverse(rota, args=[cenario["edital"].id, cenario["etapa"]])).content
    assert RETORNO in corpo.decode()


def test_a_trilha_da_etapa_passa_pelo_edital(client, cenario):
    """FR-10012, D-007: Processos › código › Edital › Etapa, e não a Alocação por Etapa."""
    edital = cenario["edital"]
    identificar(client, "maria", [])
    corpo = client.get(
        reverse("interface:distribuicao", args=[edital.id, cenario["etapa"]])
    ).content.decode()
    trilha = corpo[corpo.index('aria-label="Trilha de navegação"') :]
    trilha = trilha[: trilha.index("</nav>")]
    centro = reverse("interface:detalhe", args=[edital.id])
    assert f'<a href="{centro}">Edital {edital.number}/{edital.year}</a>' in trilha
    assert "Alocação por Etapa" not in trilha


# --- o Retorno, sem a tela ---------------------------------------------------------------------


def _providencias(n):
    return tuple(ProvidenciaAberta(f"Ato {i}", "Cefor", "sua", f"/ato/{i}") for i in range(n))


def test_no_maximo_tres_e_o_resto_no_centro(monkeypatch, cenario):
    """FR-10003: três, e "E mais N no Centro"."""
    monkeypatch.setattr(
        "processo_seletivo.interface.em_aberto.do_edital", lambda *a, **k: _providencias(5)
    )
    retorno = continuidade.em_seguida(cenario["edital"], None)()
    assert [item.titulo for item in retorno.itens] == ["Ato 0", "Ato 1", "Ato 2"]
    assert retorno.mais == 2
    assert retorno.centro == reverse("interface:detalhe", args=[cenario["edital"].id])


def test_o_recorte_chega_a_derivacao_e_o_vazio_diz_a_frente(monkeypatch, cenario):
    """FR-10003, FR-10004: o recorte é o de quem chama, e sem nada não se inventa passo."""
    pedido = {}

    def do_edital(edital, ator, naturezas=None):
        pedido["naturezas"] = naturezas
        return ()

    monkeypatch.setattr("processo_seletivo.interface.em_aberto.do_edital", do_edital)
    retorno = continuidade.em_seguida(
        cenario["edital"], None, naturezas=("recurso",), frente="sobre recursos"
    )()
    assert pedido["naturezas"] == ("recurso",)
    assert retorno.itens == () and retorno.mais == 0
    from django.template.loader import render_to_string

    html = render_to_string("interface/_em_seguida.html", {"em_seguida": retorno})
    assert "Nada mais em aberto sobre recursos neste Edital." in html
    assert "Voltar ao Centro de Controle do Edital" in html


def test_a_leitura_so_acontece_quando_o_modelo_a_le(cenario):
    """SC-3806: o callable não consulta nada até ser lido; sem ato, `depois_do_ato` é `None`."""
    with CaptureQueriesContext(connection) as consultas:
        leitura = continuidade.em_seguida(cenario["edital"], None)
    assert len(consultas) == 0
    assert callable(leitura)
    assert continuidade.depois_do_ato(None, cenario["edital"], None) is None


def test_o_lote_recusado_por_inteiro_nao_tem_o_bloco(client, cenario):
    """Edge Cases da `198`: o ato que falha não tem "Em seguida" — o lote todo recusado é recusa."""
    identificar(client, "maria", [])
    _com_resultado(
        client,
        "resultado_da_distribuicao",
        {"feitas": 0, "recusadas": 2, "verbo": "atribuída", "agrupados": []},
    )
    corpo = client.get(
        reverse("interface:distribuicao", args=[cenario["edital"].id, cenario["etapa"]])
    ).content.decode()
    assert "recusada" in corpo
    assert EM_SEGUIDA not in corpo
    assert RETORNO not in corpo
