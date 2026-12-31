"""O número que manda fazer e a relação que ele abre são os mesmos (216, US4; SC-5905)."""

import re
from pathlib import Path

import pytest
from django.urls import reverse

from processo_seletivo.interface import andamento
from tests.fixtures import documentos_da_convocacao as d
from tests.fixtures.corte import MARCO
from tests.interface.conftest import identificar
from tests.interface.test_pagina_da_pessoa_convocada import ler, tres, vencida

__all__ = ["tres"]

GESTAO = Path(__file__).resolve().parents[2] / "processo_seletivo/interface"
#: As providências sobre pessoas convocadas.
DE_CONVOCADAS = (
    "Conferir os documentos de",
    "Registrar o não atendimento",
    "Decidir",
    "Confirmar",
)


def alcancadas(client, url, tres):
    """Quem a página aberta pelo link mostra: a relação do quadro, ou a pessoa."""
    pagina = ler(client, url.split("#")[0])
    if "confirmar-vagas" in url or url.split("?")[0].endswith("/vencidos"):
        # A conferência do lote (211, 251): quem ela alcança está na relação.
        pagina = pagina.split("<tbody>")[1].split("</tbody>")[0]
    elif 'id="chamadas"' in pagina:
        pagina = pagina.split('id="chamadas"')[1].split("</section>")[0]
    else:
        pagina = pagina.split("<h1>")[1].split("</h1>")[0]
    return {pessoa.nome for pessoa in tres.pessoas if pessoa.nome in pagina}


@pytest.fixture
def variadas(tres, gestor):
    """Uma com documento a conferir, uma pronta para o desfecho, e uma que nada enviou."""
    for n in (0, 1):
        d.apresentar(tres.pessoas[n], tres.chamadas[n], d.FICHA)
    d.conferir(gestor, tres.chamadas[1], d.FICHA, "CONFORME", chave="216-conforme")
    return tres


@pytest.mark.django_db(transaction=True)
@pytest.mark.parametrize("venceu", [False, True], ids=["em_curso", "vencida"])
def test_o_indice_leva_a_quem_ele_contou(client, seletor_ligado, variadas, venceu):
    """FR-12151."""
    identificar(client, "carlos", ["gestor"])
    base = reverse("interface:convocacao", args=[variadas.edital.id, MARCO])
    conferidos = 0
    with vencida() if venceu else pytest.MonkeyPatch.context():
        acoes = client.get(base).context["agora"].acoes
        for acao in acoes:
            numero = re.search(r"\d+", acao.titulo)
            assert acao.url and numero, acao
            assert len(alcancadas(client, acao.url, variadas)) == int(numero.group()), acao
            conferidos += 1
    assert conferidos >= (3 if venceu else 2), acoes


@pytest.mark.django_db(transaction=True)
@pytest.mark.parametrize("venceu", [False, True], ids=["em_curso", "vencida"])
def test_a_providencia_leva_a_quem_ela_contou(client, seletor_ligado, variadas, gestor, venceu):
    """FR-12150: "Minhas atividades" e o Centro leem as mesmas providências."""
    identificar(client, "carlos", ["gestor"])
    conferidas = set()
    with vencida() if venceu else pytest.MonkeyPatch.context():
        for p in andamento.do_edital(variadas.edital, gestor).providencias:
            if p.ato.startswith(DE_CONVOCADAS):
                assert len(alcancadas(client, p.url, variadas)) == (p.contagem or 1), (p.ato, p.url)
                conferidas.add(p.ato.split(" de ")[0].split(" d")[0])
    assert len(conferidas) >= (3 if venceu else 2), conferidas


def test_nenhum_endereco_aponta_para_o_cartao_que_saiu():
    """FR-12153, R-012: a âncora por pessoa e a por posição deixaram de existir na tela."""
    achados = [
        f"{caminho.relative_to(GESTAO)}: {trecho}"
        for caminho in GESTAO.rglob("*")
        if caminho.suffix in (".html", ".py", ".js")
        for trecho in re.findall(r"#(?:chamada-|convocacao-)[\w{%-]*", caminho.read_text("utf-8"))
    ]
    assert achados == []
