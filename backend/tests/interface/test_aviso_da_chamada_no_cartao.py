"""A chamada sem resultado vigente, no cartão e em "Avisos aos candidatos" (198, decisão de 21/12).

O usuário preservou o critério do cartão — resultado publicado vigente **ou** chamada comunicada
por publicação — e mandou corrigir a página de destino: *"Corrijam a página de destino para
oferecer também o acesso ao aviso da chamada [...] verificando que o link permite chegar à prévia
correta."* Os casos montam a chamada pela fixture da `066`, que convoca e publica sem publicar
resultado nenhum: é exatamente o estado que a revisão do #661 achou alcançável.
"""

import pytest
from django.urls import reverse

from processo_seletivo.divulgacao.models import PublicacaoResultado
from tests.fixtures.corte import MARCO
from tests.integration.avisos.test_aviso_da_chamada import (  # noqa: F401 — fixture
    chamada_publicada,
)
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.integration, pytest.mark.django_db]


@pytest.fixture
def sem_resultado(chamada_publicada, seletor_ligado):  # noqa: F811
    edital, _, _, ancora = chamada_publicada
    # A pré-condição do caso: chamada comunicada, e nenhum resultado vigente.
    assert not PublicacaoResultado.objects.filter(edital=edital, sucessoras__isnull=True).exists()
    return edital, ancora


def _abrir(client, url):
    resposta = client.get(url)
    assert resposta.status_code == 200, (url, resposta.status_code)
    return resposta.content.decode()


def _cartao(html):
    return html.split('id="outra-coisa"', 1)[1].split("</section>", 1)[0]


def test_sem_resultado_a_chamada_da_o_aviso_a_quem_conduz(client, sem_resultado):
    edital, _ = sem_resultado
    identificar(client, "gestora", ["gestor"])

    html = _abrir(client, reverse("interface:detalhe", args=[edital.id]))

    avisos = reverse("interface:avisos-do-edital", args=[edital.id])
    assert f'<a href="{avisos}">Avisos por e-mail aos candidatos</a>' in _cartao(html)


def test_a_pagina_dos_avisos_leva_a_previa_da_chamada_certa(client, sem_resultado):
    """A página lista a chamada, sem "Nenhum resultado foi publicado", e o link chega à seção do
    aviso na convocação do marco, de onde a prévia abre para a publicação certa."""
    edital, ancora = sem_resultado
    identificar(client, "gestora", ["gestor"])

    pagina = _abrir(client, reverse("interface:avisos-do-edital", args=[edital.id]))

    assert "Nenhum resultado foi publicado" not in pagina
    chamadas = pagina.split('id="titulo-chamadas"', 1)[1].split("</section>", 1)[0]
    convocacao = reverse("interface:convocacao", args=[edital.id, MARCO])
    destino = f"{convocacao}#avisos-das-chamadas"
    assert f'href="{destino}"' in chamadas

    tela = _abrir(client, convocacao)
    secao = tela.split('id="avisos-das-chamadas"', 1)[1].split("</section>", 1)[0]
    previa = (
        reverse("interface:aviso-da-chamada", args=[edital.id, MARCO]) + f"?comunicacao={ancora.id}"
    )
    assert f'href="{previa}"' in secao
    assert "Avisar candidatos" in _abrir(client, previa)


def test_o_publicador_que_nao_conduz_nao_recebe_a_chamada(client, sem_resultado):
    """A base da chamada é a gestão da comissão (`base_do_aviso`): quem só publica resultado envia
    aviso de resultado, e não vê a chamada — nem na página, nem como linha do cartão."""
    edital, _ = sem_resultado
    identificar(client, "publicadora", ["publicador"])

    html = _abrir(client, reverse("interface:detalhe", args=[edital.id]))
    pagina = _abrir(client, reverse("interface:avisos-do-edital", args=[edital.id]))

    assert "Aviso aos candidatos" not in (_cartao(html) if 'id="outra-coisa"' in html else "")
    assert 'id="titulo-chamadas"' not in pagina
    # As telas de aviso de antes continuam: sem resultado, a frase de sempre.
    assert "Nenhum resultado foi publicado neste Edital ainda." in pagina


def test_o_custo_da_lista_das_chamadas_na_pagina_dos_avisos(client, sem_resultado, monkeypatch):
    """Medido em 21/12: listar as chamadas custa à página o agrupamento por recorte e a leitura da
    versão vigente, para os nomes do marco e da lista — e só para quem conduz."""
    from django.db import connection
    from django.test.utils import CaptureQueriesContext

    from processo_seletivo.interface import avisos

    edital, _ = sem_resultado
    identificar(client, "gestora", ["gestor"])
    url = reverse("interface:avisos-do-edital", args=[edital.id])
    client.get(url)

    with CaptureQueriesContext(connection) as com_a_lista:
        client.get(url)
    monkeypatch.setattr(avisos, "_chamadas_a_avisar", lambda ator, edital: [])
    with CaptureQueriesContext(connection) as sem_a_lista:
        client.get(url)

    assert len(com_a_lista) - len(sem_a_lista) == CUSTO_DA_LISTA, [
        q["sql"][:120] for q in com_a_lista.captured_queries
    ]


#: Três consultas, medidas em 21/12/2026: o agrupamento das chamadas por recorte e a leitura da
#: versão vigente, para os nomes. Sem chamada, só o agrupamento, que não acha nada.
CUSTO_DA_LISTA = 3


# ---------------------------------------------------------------------------------------------
# Dois Perfis com o mesmo nome de marco (revisão do #661): a repartição, sem banco
# ---------------------------------------------------------------------------------------------

PERFIL_A, PERFIL_B = "00000000-0000-0000-0000-00000000aa01", "00000000-0000-0000-0000-00000000bb01"
MARCO_A, MARCO_B = "00000000-0000-0000-0000-00000000aa02", "00000000-0000-0000-0000-00000000bb02"


def _dois_perfis(recortes):
    """Os itens de dois Perfis, cada um com a sua "Classificação final", sem banco."""
    from types import SimpleNamespace
    from uuid import UUID, uuid4

    from processo_seletivo.interface import avisos

    conteudo = {
        "profiles": [
            {
                "id": perfil,
                "name": nome,
                "classificationMilestones": [{"id": marco, "name": "Classificação final"}],
            }
            for perfil, nome, marco in (
                (PERFIL_A, "Professor de Informática", MARCO_A),
                (PERFIL_B, "Professor de Matemática", MARCO_B),
            )
        ]
    }
    edital = SimpleNamespace(id=uuid4())
    linhas = [(UUID(perfil), UUID(marco), None) for perfil, marco in recortes]
    return edital, avisos._itens_das_chamadas(edital, linhas, conteudo)


def test_dois_perfis_com_o_mesmo_marco_dao_duas_linhas_distintas():
    edital, itens = _dois_perfis([(PERFIL_A, MARCO_A), (PERFIL_B, MARCO_B)])

    assert [(i["perfil"], i["marco"]) for i in itens] == [
        ("Professor de Informática", "Classificação final"),
        ("Professor de Matemática", "Classificação final"),
    ]
    assert [i["url"].split("#")[0] for i in itens] == [
        reverse("interface:convocacao", args=[edital.id, MARCO_A]),
        reverse("interface:convocacao", args=[edital.id, MARCO_B]),
    ]


def test_a_ordem_nao_depende_da_ordem_das_linhas_no_banco():
    _, na_ordem = _dois_perfis([(PERFIL_A, MARCO_A), (PERFIL_B, MARCO_B)])
    _, invertida = _dois_perfis([(PERFIL_B, MARCO_B), (PERFIL_A, MARCO_A)])

    assert [i["chave"] for i in na_ordem] == [i["chave"] for i in invertida]


def test_com_o_envio_desligado_a_chamada_nao_e_link(client, sem_resultado, settings):
    """O padrão da seção dos resultados, ao lado: sem envio, o texto, e não o caminho."""
    edital, _ = sem_resultado
    settings.AVISOS_AOS_CANDIDATOS = False
    identificar(client, "gestora", ["gestor"])

    pagina = _abrir(client, reverse("interface:avisos-do-edital", args=[edital.id]))

    chamadas = pagina.split('id="titulo-chamadas"', 1)[1].split("</section>", 1)[0]
    assert "envio de avisos desabilitado nesta instalação" in chamadas
    assert reverse("interface:convocacao", args=[edital.id, MARCO]) not in chamadas
