"""O quadro do atendimento na tela da convocação (216, US1, US4, US5)."""

import re
from datetime import timedelta
from html import unescape

import pytest
from django.urls import reverse
from django.utils import timezone

from tests.fixtures import documentos_da_convocacao as d
from tests.fixtures.atendimento import (
    documentos_na_convocacao,
    pagina_da_pessoa,
    semear_comunicadas,
)
from tests.fixtures.corte import MARCO
from tests.fixtures.jornada_do_convocado import encerrar_o_processo
from tests.interface.conftest import identificar
from tests.interface.test_pagina_da_pessoa_convocada import ler, tres, vencida

__all__ = ["tres"]

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def pedindo(gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    def _montar(quantos):
        return d.montar(
            gestor,
            api_client,
            manager_headers,
            process_payload,
            documentos=documentos_na_convocacao(quantos),
            prefixo="216-quadro",
        )[0]

    return _montar


def tela(client, edital, consulta=""):
    return ler(client, reverse("interface:convocacao", args=[edital.id, MARCO]) + consulta)


def quadro(pagina):
    return pagina.split('id="chamadas"')[1].split("</section>")[0]


def grupos(pagina):
    """`{título: quantas}` dos cartões, que são os dos grupos com gente (263)."""
    corpo = quadro(pagina)
    lista = corpo.split('class="grupos-do-quadro seis-grupos"')[1].split("</ul>")[0]
    return {
        titulo: int(n)
        for n, titulo in re.findall(
            r'<strong>(\d+)</strong> <span class="titulo-do-grupo">([^<]+)</span>', lista
        )
    }


def test_cada_pessoa_esta_em_um_grupo_e_a_soma_e_a_das_convocadas(client, seletor_ligado, tres):
    """SC-5901, FR-12100, FR-12103: e a vencida que respondeu vem aberta."""
    d.apresentar(tres.pessoas[0], tres.chamadas[0], d.FICHA)
    identificar(client, "carlos", ["gestor"])

    com_prazo = tela(client, tres.edital)
    with vencida():
        depois = tela(client, tres.edital)

    assert 'class="grupos-do-quadro' not in quadro(com_prazo), "um grupo só: o título já o diz"
    assert "Prazo em curso</h3>" in com_prazo and "<strong>3 pessoas</strong>" in com_prazo
    assert grupos(depois) == {"Decidir uma a uma": 1, "Sem nenhum envio": 2}
    assert "Decidir uma a uma</h3>" in depois
    assert tres.pessoas[0].nome in quadro(depois)
    assert tres.pessoas[1].nome not in quadro(depois)


def test_a_matriz_diz_o_que_cada_uma_enviou_e_o_que_se_faz(client, seletor_ligado, tres):
    """FR-12110, FR-12111, FR-12113, FR-12115."""
    d.apresentar(tres.pessoas[0], tres.chamadas[0], d.FICHA)
    identificar(client, "carlos", ["gestor"])

    linhas = quadro(tela(client, tres.edital)).split("<tbody>")[1].split("</tr>")

    assert "sinal-enviado" in linhas[0] and "sinal-nao_enviado" not in linhas[0]
    # No prazo, o que não chegou é "A enviar", e não falta (290, FR-19609).
    assert "sinal-a_enviar" in linhas[1] and "sinal-enviado" not in linhas[1]
    assert "sinal-nao_enviado" not in "".join(linhas)
    documentos = reverse(
        "interface:documentos-da-convocacao", args=[tres.edital.id, MARCO, tres.chamadas[0].id]
    )
    assert documentos in linhas[0]
    assert "sinal-conforme" not in "".join(linhas), "chegar não é ser aceito"


def test_sem_consulta_as_ancoras_antigas_levam_ao_quadro(client, seletor_ligado, tres):
    """FR-12152."""
    identificar(client, "carlos", ["gestor"])

    pagina = tela(client, tres.edital)

    for ancora in ("chamadas", "vencidos", "vencidas-uma-a-uma"):
        assert pagina.count(f'id="{ancora}"') == 1, ancora


def test_filtrar_volta_ao_quadro_e_nao_ao_topo(client, seletor_ligado, tres):
    identificar(client, "carlos", ["gestor"])
    base = reverse("interface:convocacao", args=[tres.edital.id, MARCO])

    assert f'<form method="get" action="{base}#chamadas"' in tela(client, tres.edital)


def test_filtro_que_nao_existe_e_dito_e_nao_vira_tela_vazia(client, seletor_ligado, tres):
    identificar(client, "carlos", ["gestor"])

    pagina = tela(client, tres.edital, "?grupo=qualquer&passo=nenhum")

    assert "não existe, e foi ignorado" in pagina
    assert "Prazo em curso</h3>" in pagina and "<strong>3 pessoas</strong>" in pagina


def test_o_filtro_diz_quantas_de_quantas_e_nao_muda_o_lote(client, seletor_ligado, tres):
    """FR-12122, FR-12123: filtrada a relação, o ato continua sendo o do grupo inteiro."""
    identificar(client, "carlos", ["gestor"])
    consulta = f"?grupo=sem_envio&q={tres.pessoas[1].protocolo}"

    with vencida():
        pagina = quadro(tela(client, tres.edital, consulta))

    assert "1 de 3 pessoa" in re.sub(r"<[^>]+>", "", pagina)
    assert tres.pessoas[0].nome not in pagina
    assert "Conferir o não atendimento das 3" in pagina
    assert "Ela alcança o grupo inteiro, e não só as pessoas mostradas." in pagina


def test_vinte_e_cinco_por_pagina_e_a_ordem_continua(client, seletor_ligado, pedindo):
    """FR-12119, FR-12118."""
    edital = pedindo(2)
    semear_comunicadas(edital, 30, vencimento=timezone.now() + timedelta(days=3))
    identificar(client, "carlos", ["gestor"])

    primeira, segunda = (tela(client, edital, f"?pagina={n}") for n in (1, 2))

    nomes = [
        re.findall(r"Candidata \d+", quadro(p).split("<tbody>")[1]) for p in (primeira, segunda)
    ]
    assert [len(set(pagina)) for pagina in nomes] == [25, 5]
    assert not set(nomes[0]) & set(nomes[1])
    assert "Página 1 de 2" in primeira
    assert "Página 2 de 2" in tela(client, edital, "?pagina=99"), "a última, e não uma vazia"


@pytest.mark.parametrize(("quantos", "matriz"), [(7, True), (8, False)])
def test_acima_de_sete_itens_a_relacao_diz_o_que_falta(
    client, seletor_ligado, pedindo, quantos, matriz
):
    """FR-12112."""
    edital = pedindo(quantos)
    semear_comunicadas(edital, 1, vencimento=timezone.now() + timedelta(days=3))
    identificar(client, "carlos", ["gestor"])

    pagina = quadro(tela(client, edital))

    assert ("item-da-matriz" in pagina) is matriz
    assert ("O que falta ou está pendente" in pagina) is not matriz
    assert "Comprovante número 1 de quitação" in pagina


def test_quem_so_consulta_le_tudo_e_nao_recebe_ato(client, seletor_ligado, tres):
    """US5, FR-12160: nem no quadro, nem na página da pessoa."""
    d.apresentar(tres.pessoas[0], tres.chamadas[0], d.FICHA)
    identificar(client, "alba", ["auditor"])

    with vencida():
        relacao = quadro(tela(client, tres.edital))
        lote = quadro(tela(client, tres.edital, "?grupo=sem_envio"))
        pessoa = pagina_da_pessoa(client, tres.chamadas[0])

    assert tres.pessoas[0].nome in relacao and "sinal-enviado" in relacao
    documentos = reverse(
        "interface:documentos-da-convocacao", args=[tres.edital.id, MARCO, tres.chamadas[0].id]
    )
    assert documentos not in relacao + pessoa
    assert 'class="botao"' not in lote
    assert '<form method="post"' not in pessoa.split("<main")[1]


def test_com_o_processo_encerrado_o_quadro_se_le(client, seletor_ligado, tres):
    encerrar_o_processo(tres.edital)
    identificar(client, "carlos", ["gestor"])

    pagina = quadro(tela(client, tres.edital))

    assert all(pessoa.nome in unescape(pagina) for pessoa in tres.pessoas)


def test_a_linha_diz_quando_nao_ha_vencimento_e_nao_traz_contato_nem_motivo(
    client, seletor_ligado, pedindo, gestor
):
    """FR-12162: o motivo da pendência mora na página da pessoa; o contato, em nenhuma."""
    edital = pedindo(1)
    [chamada] = semear_comunicadas(edital, 1, vencimento=None)
    requisito = chamada.itens_da_lista.get().requisito_id
    d.apresentar(chamada.inscricao, chamada, requisito)
    d.conferir(gestor, chamada, requisito, "PENDENTE", chave="216-p", motivo="Falta a página 2.")
    identificar(client, "carlos", ["gestor"])

    pagina = quadro(tela(client, edital))

    assert "sem data de vencimento" in pagina
    assert "sinal-pendente" in pagina and "Falta a página 2." not in pagina
    assert "@exemplo.test" not in pagina
    assert "Falta a página 2." in pagina_da_pessoa(client, chamada)


def test_a_emissao_indeterminada_se_diz_na_linha(client, seletor_ligado, tres, monkeypatch):
    """O prazo não corre, e o reenvio às cegas entregaria a mensagem duas vezes."""
    from processo_seletivo.convocacao.application import fluxo

    identificar(client, "carlos", ["gestor"])
    monkeypatch.setattr(fluxo.selectors, "envio_de", lambda convocacao: None)
    monkeypatch.setattr(fluxo, "_com_emissao_indeterminada", lambda ids: set(ids))

    pagina = quadro(tela(client, tres.edital))

    assert "Prazo não iniciado</h3>" in pagina and "<strong>3 pessoas</strong>" in pagina
    assert pagina.count("A emissão anterior ficou em estado indeterminado") == 3


def test_a_outra_lista_se_abre_no_mesmo_grupo_e_passo(
    client, seletor_ligado, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos
):
    """FR-12150: a navegação entre listas mantém grupo e passo, e não os filtros."""
    from tests.fixtures.recortes import montar_cenario_7_1_2

    edital, _, _ = montar_cenario_7_1_2(
        gestor, api_client, manager_headers, process_payload, prefixo="216-listas"
    )
    identificar(client, "carlos", ["gestor"])

    pagina = tela(client, edital, "?grupo=em_curso&passo=conferir&q=Ana&pagina=3")

    listas = pagina.split('aria-label="Listas desta classificação"')[1].split("</nav>")[0]
    enderecos = re.findall(r'href="([^"]+)"', listas)
    assert enderecos
    assert all(e.endswith("grupo=em_curso&passo=conferir") for e in enderecos), enderecos
