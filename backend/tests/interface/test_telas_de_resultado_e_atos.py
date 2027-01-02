"""As telas de resultado e dos atos depois da inscrição (084).

Nas onze telas que pendem do Edital — da Classificação à exportação para matrícula — a trilha mora
no cabeçalho de contexto, e só lá: é a do Edital, com os níveis que cada tela já tinha depois dele e
a tela no fim. Nada mais muda, e é por isso que metade deste arquivo prova o que ficou: são as telas
dos atos que não se desfazem, e nenhum botão delas muda de rótulo, de desenho ou de lugar. O desenho
em si é provado no navegador e pelo inventário visual refeito (quickstart).
"""

import re
from collections import Counter
from pathlib import Path

import pytest
from django.urls import reverse

from tests.fixtures.corte import MARCO
from tests.fixtures.recortes import MODALIDADE_PPI, montar_cenario_7_1_2
from tests.interface.conftest import identificar
from tests.interface.test_corte import _emitir_pela_tela, cliente_no_corte  # noqa: F401
from tests.interface.test_telas_da_presidencia import (
    ate_o_processo,
    comeca_pelo_titulo,
    niveis_em_ordem,
)
from tests.interface.test_telas_de_uso_diario import (
    trilha_unica_no_cabecalho,
)

GESTAO = Path(__file__).resolve().parents[2] / "processo_seletivo/interface/templates/interface"
TELAS = (
    "ordenacao.html",
    "ato_ordenacao.html",
    "sorteio.html",
    "corte.html",
    "corte_historico.html",
    "ocupacao.html",
    "ocupacao_historico.html",
    "convocacao.html",
    "convocacao_historico.html",
    "matriculas.html",
)
#: Onde moram, desde a 216, os botões que a tela da convocação tinha.
DO_ATENDIMENTO = (
    # As partes de `convocacao.html` desde a 263, uma por formulário.
    "_convocar_titulares.html",
    "_convocacoes_pendentes.html",
    "_aviso_de_pendencia_na_convocacao.html",
    "_fila_da_convocacao.html",
    "_regularizar_na_convocacao.html",
    "_quadro_do_atendimento.html",
    "_atos_da_convocacao.html",
    "nao_atendimento_conferir.html",
    "confirmar_vagas.html",
)
#: Onde moram, desde a 264, os da tela do sorteio.
#: As ações de cada lista da ocupação, desde a 277.
DA_OCUPACAO = ("_vagas_da_lista.html",)
#: E as da tela do sorteio.
DO_SORTEIO = (
    "_formulario_da_relacao.html",
    "_formulario_da_semente.html",
    "_formulario_do_sorteio.html",
    "_formulario_da_anulacao.html",
)


def ate_o_edital(edital):
    return [
        *ate_o_processo(edital.processo),
        f'<a href="{reverse("interface:detalhe", args=[edital.id])}">'
        f"Edital {edital.number}/{edital.year}</a> ›",
    ]


def confere(corpo, edital, *niveis, atual):
    """A trilha do Edital, os níveis da tela em ordem, a tela no fim e o conteúdo pelo título."""
    trilha = trilha_unica_no_cabecalho(corpo)
    niveis_em_ordem(trilha, [*ate_o_edital(edital), *niveis])
    assert trilha.rstrip().endswith(f'<span aria-current="page">{atual}</span>'), trilha
    assert comeca_pelo_titulo(corpo)
    # A seção é a do endereço: a barra e a trilha dizem a mesma coisa.
    assert f'<a href="{reverse("interface:lista")}" aria-current="true">' in corpo
    return trilha


# ---- a marcação, nas onze ----------------------------------------------------------------------


@pytest.mark.parametrize("tela", TELAS)
def test_a_trilha_mora_no_bloco_do_cabecalho(tela):
    """`FR-1880`, `FR-1881`, `FR-1882`: o bloco da `077`, o produto pelo parcial da `078`, a trilha
    do Edital no começo — e nenhuma trilha no conteúdo, que começa pelo título.

    É a única prova da conferência da emissão que não pede um envio, e a única do corte histórico e
    da exportação que não monta o certame inteiro: as demais estão abaixo, pela página renderizada.
    """
    fonte = (GESTAO / tela).read_text()
    bloco = re.search(r"\{% block caminho_do_contexto %\}(.*?)\{% endblock %\}", fonte).group(1)

    assert bloco.startswith(
        '<nav aria-label="Trilha de navegação" class="caminho-da-secao">'
        '{% include "interface/_produto_na_trilha.html" %} '
        '{% include "interface/_ate_o_edital_na_trilha.html" %} '
    )
    assert bloco.count('aria-current="page"') == 1
    corpo = fonte.split("{% block conteudo %}", 1)[1]
    assert "Trilha de navegação" not in corpo
    assert 'class="trilha"' not in corpo
    # O contêiner de escopo do piloto do design system (172) é moldura, sem texto.
    for moldura in ('<div class="piloto-ds">', '<div class="piloto-ds ocupacao-de-vagas">'):
        corpo = corpo.lstrip().removeprefix(moldura)
    assert corpo.lstrip().startswith("<h1>")


def test_os_niveis_do_edital_tem_uma_fonte_so():
    """`FR-1881`: os três níveis vêm de um parcial, como o produto (`078`), e nenhuma das onze os
    copia — a cópia letra a letra em onze telas é o que o parcial do produto existe para impedir."""
    parcial = (GESTAO / "_ate_o_edital_na_trilha.html").read_text()
    niveis = (
        "<a href=\"{% url 'interface:lista' %}\">Processos Seletivos</a> › "
        "<a href=\"{% url 'interface:processo-detalhe' edital.processo_id %}\">"
        "{{ edital.processo.institutional_code }}</a> › "
        "<a href=\"{% url 'interface:detalhe' edital.id %}\">"
        "Edital {{ edital.number }}/{{ edital.year }}</a> ›"
    )

    assert parcial.endswith("{% endcomment %}" + niveis), "sem quebra de linha: o HTML não muda"
    for tela in TELAS:
        assert "interface:processo-detalhe" not in (GESTAO / tela).read_text(), tela


# O que cada tela oferecia antes da 084, botão a botão — rótulo e desenho. Os atos que não se
# desfazem estão aqui com o peso que já tinham (D-004): uma mudança de desenho em qualquer um deles
# é decisão de governança, e tem de passar por este arquivo, à vista.
#
# **A U2 trocou rótulos, e não desenhos** (22/12/2026, decisão do usuário em
# `doc/decisao-um-nome-para-cada-ato-2026-12-22.md`): o ato tem o nome do Centro, lido de
# `conceitos.CONCEITOS` por `{% nome_do_ato %}`, e a mensagem de convocação, o nome do canal.
#: O desenho dos formulários do sorteio (264): o da ação só no lugar da vez.
_CONFORME_A_VEZ = "{% if principal %}botao{% else %}acao{% endif %}"

BOTOES = {
    # A página da lista confirma (273): o botão é o do ato, e não o que abria a conferência.
    "ordenacao.html": [
        (
            "botao",
            "{% if ato_vigente %}Refazer a classificação{% else %}"
            '{% nome_do_ato "ordem" %}{% endif %}',
        )
    ],
    "ato_ordenacao.html": [],
    # Desde a `264` os botões do sorteio moram nos formulários que a tela inclui, no lugar da ação
    # da vez ou no cartão da lista: um modelo só, com o peso conforme o lugar.
    "sorteio.html": [],
    "_formulario_da_relacao.html": [
        (_CONFORME_A_VEZ, "Publicar relação nova, sucedendo a atual"),
        (
            _CONFORME_A_VEZ,
            '{% nome_do_ato "relacao" %} desta lista, com {{ recorte.projetados }} '
            "participante{{ recorte.projetados|pluralize }}",
        ),
    ],
    "_formulario_da_semente.html": [
        (
            _CONFORME_A_VEZ,
            '{% nome_do_ato "semente" %}: extração {{ proxima_referencia }} na fonte',
        ),
    ],
    "_formulario_do_sorteio.html": [(_CONFORME_A_VEZ, "Realizar o sorteio desta lista")],
    "_formulario_da_anulacao.html": [("botao perigoso", "Anular e constituir o sucessor")],
    # Chamar mais pessoas abre a conferência (152, FR-5829); definir e refazer confirmam na própria
    # página, que desde a 273 é a conferência deles (FR-17723).
    "corte.html": [
        ("botao", "Conferir quem seria chamado"),
        # Recomendado aguardar, o principal é "Voltar sem definir", que é link (290, FR-19608).
        ("acao", "{% if geracao %}Refazer{% else %}Definir{% endif %} mesmo assim"),
        (
            "botao",
            '{% if geracao %}Refazer{% else %}{% nome_do_ato "corte" governa_etapa %}{% endif %}',
        ),
    ],
    "corte_historico.html": [],
    # Os dois daqui abrem a conferência de todas as listas (049; 277); os atos de cada lista
    # saíram para o parcial dela, com o desenho de antes.
    "ocupacao.html": [
        ("botao", "{{ vagas.acao.rotulo }}"),
        ("acao", "Conferir antes de definir"),
    ],
    "_vagas_da_lista.html": [
        # Definir e definir de novo são links: abrem a conferência da lista, que grava (277).
        ("botao", "Pedir mais pessoas da lista para estas vagas"),
        # A vaga acrescida e o desfazimento dela (097). `botao`, e não `botao perigoso`: os dois
        # abrem uma conferência, e o acréscimo se desfaz por outro ato.
        ("botao", "Conferir o desfazimento"),
        ("botao", "Conferir o acréscimo"),
    ],
    "ocupacao_historico.html": [],
    # **A mesma lista, noutra ordem** (143, FR-5008, D-001): as seções se agruparam em áreas —
    # convocar; acompanhar e conferir; fila, suplentes e regularização —, e nenhum botão mudou de
    # rótulo nem de desenho. As comunicações a emitir vieram para "Convocar", logo depois dos
    # titulares; a chamada individual e a regularização foram para depois das chamadas.
    # Desde a `263` a página só ordena as partes, e cada formulário mora no parcial dele.
    "convocacao.html": [],
    "_convocar_titulares.html": [
        # O gesto dos titulares abre a conferência, e o rótulo o diz (140, FR-4816): no C10 da
        # `134`, "Convocar as 3" praticou e enviou três mensagens num clique.
        (
            "botao",
            "Conferir antes de convocar "
            '{{ titulares.pessoas|length|plural:"a,as" }} {{ titulares.pessoas|length }}',
        ),
    ],
    # Os dois agem no clique, sem conferência: desde a `263`, o rótulo diz "agora" (UX-5202).
    "_convocacoes_pendentes.html": [
        # **Convocar e publicar num gesto só** (159, FR-6801, FR-6803): o registro da publicação
        # externa e o reenvio também publicam, e o rótulo o diz.
        (
            "botao",
            'Registrar agora a publicação {{ pendentes.linhas|length|plural:"da,das" }} '
            "{{ pendentes.linhas|length }} e divulgar no GPS",
        ),
        (
            "botao",
            "Enviar agora {{ pendentes.linhas|length }} "
            '{{ pendentes.linhas|length|plural:"mensagem de convocação,mensagens de convocação" }} '
            "e publicar a relação",
        ),
    ],
    # O aviso de pendência documental (134, FR-4603): grava avisos, e não muda a convocação. Cheio
    # só quando é a única ação (263, FR-16704); o verbo vem de `agora_na_convocacao`.
    "_aviso_de_pendencia_na_convocacao.html": [
        ("{% if unica %}botao{% else %}acao{% endif %}", "{{ acao.verbo }}"),
    ],
    # A chamada individual e a para regularizar abrem a conferência (152, FR-5822, UX-530).
    "_fila_da_convocacao.html": [("botao", "Conferir antes de convocar")],
    "_regularizar_na_convocacao.html": [("botao", "Conferir antes de convocar")],
    # O quadro do atendimento (216): a tela só filtra. O registro do não atendimento em lote saiu
    # dela, e mora na conferência.
    "_quadro_do_atendimento.html": [("acao", "Filtrar")],
    # Os atos do cartão, na página da pessoa (216), na ordem e com o desenho de antes.
    "_atos_da_convocacao.html": [
        ("botao", "Registrar desfecho"),
        # O indeferimento com o fundamento pré-redigido a partir das pendências de documento (115,
        # FR-3594). Mesmo desenho do "Registrar desfecho": é o mesmo ato, por outro caminho.
        ("botao", "Registrar indeferimento"),
        ("botao", "Registrar atestado"),
        # A palavra do canal (125, FR-4000): *"Registrar a publicação"* na publicação.
        ("acao", "{{ linha.canal.emitir_de_novo }}"),
        ("botao", "{{ linha.canal.emitir }}"),
    ],
    # **O botão que registra é o de perigo** (216, FR-12146): até a 211 ele era o de sempre, e o
    # ato não se desfaz pela tela. "Atualizar o texto" só mostra a prévia.
    "nao_atendimento_conferir.html": [
        ("acao", "Atualizar o texto"),
        (
            "botao perigoso",
            'Registrar o não atendimento {{ pessoas|length|plural:"da,das" }} {{ pessoas|length }}',
        ),
    ],
    # Confirma a vaga, e por isso não é o botão de perigo (251).
    "confirmar_vagas.html": [
        ("acao", "Atualizar o texto"),
        ("botao", "Confirmar as vagas marcadas"),
    ],
    "convocacao_historico.html": [],
    "matriculas.html": [("botao", "Ver o que sairá vazio"), ("botao", "Baixar o arquivo")],
}


@pytest.mark.parametrize("tela", TELAS + DO_ATENDIMENTO + DA_OCUPACAO + DO_SORTEIO)
def test_nenhum_botao_muda_de_rotulo_desenho_ou_lugar(tela):
    """`FR-1886`, D-004: os botões de envio, na ordem em que aparecem, com o desenho de antes."""
    fonte = (GESTAO / tela).read_text()
    achados = [
        (classe, " ".join(rotulo.split()))
        for classe, rotulo in re.findall(
            # Atributos depois da classe — o `name`/`value` que leva o veículo no botão (159) — não
            # tiram o botão da conferência.
            r'<button type="submit" class="([^"]+)"[^>]*>(.*?)</button>',
            fonte,
            re.S,
        )
    ]

    assert achados == BOTOES[tela]
    assert fonte.count('<button type="submit"') == len(BOTOES[tela])


def test_nenhuma_acao_que_nao_se_desfaz_ganhou_peso():
    """`FR-1886`: a contagem de desenhos nas onze, lida dos templates — duas de perigo, duas
    secundárias. Prova à parte da lista acima: quem mudar um desenho e emendar `BOTOES` no mesmo
    commit ainda reprova aqui."""
    desenhos = Counter(
        classe
        for tela in TELAS + DO_ATENDIMENTO + DA_OCUPACAO + DO_SORTEIO
        for classe in re.findall(
            r'<button type="submit" class="([^"]+)"', (GESTAO / tela).read_text()
        )
    )

    # Eram 20 `botao`; os dois da vaga acrescida (097) abrem conferência, e não praticam ato. O 23º
    # é o indeferimento pelas pendências de documento (115): o mesmo desenho do desfecho, que ele é.
    # O 24º é o aviso de pendência documental (134): não desfaz nada porque não muda ato nenhum — o
    # prazo, a lista e o desfecho ficam como estão —, e o despacho manda no máximo um por dia.
    # Os quatro do sorteio (264) são `botao` só no lugar da ação da vez, e `acao` no cartão da
    # lista: perdem peso, e não ganham.
    # A `216` tirou da tela o botão que abria a conferência do lote (é link) e deu ao registro do
    # lote o desenho de perigo, que ele não tinha; "Filtrar" e "Atualizar o texto" não são ato.
    # A `225` (FR-12766) deixou o vermelho só para o que retira, cancela ou encerra: classificar,
    # que faz o certame avançar, passou ao desenho comum.
    # O da `251` confirma vagas em lote: o mesmo desenho do aceite de um só, que ele é.
    assert desenhos == {
        # O aviso de pendência deixou o desenho fixo na `263`: secundário ao lado de outra ação.
        # A conferência separada da lista saiu na `273`: um botão a menos.
        # E a da ocupação, na `277`: ganhou dois, que abrem a conferência de todas as listas, e
        # perdeu os dois de cada lista, que gravavam no clique.
        "botao": 19,
        "{% if unica %}botao{% else %}acao{% endif %}": 1,
        _CONFORME_A_VEZ: 4,
        "botao perigoso": 2,
        # O sexto é "Definir mesmo assim" (290): com a recomendação de aguardar, perde peso.
        "acao": 6,
    }


# ---- pela página renderizada -------------------------------------------------------------------


@pytest.fixture
def certame(gestor, api_client, manager_headers, process_payload):
    """Edital 7/1/2, com a ordem da ampla emitida e os dois recortes reservados ainda sem a sua."""
    edital, _, _ = montar_cenario_7_1_2(
        gestor, api_client, manager_headers, process_payload, prefixo="telas-084"
    )
    return edital


def _abrir(client, rota, *args, lista=None):
    endereco = reverse(rota, args=args)
    resposta = client.get(f"{endereco}?lista={lista}" if lista else endereco)
    assert resposta.status_code == 200, rota
    return resposta.content.decode()


ATUAIS = {
    "interface:corte": "Definir quem avança",
    "interface:ocupacao": "Ocupação de vagas",
    "interface:convocacao": "Convocação",
}


@pytest.mark.django_db(transaction=True)
@pytest.mark.integration
def test_nas_telas_do_marco_a_trilha_e_a_do_edital_com_a_tela(client, seletor_ligado, certame):
    """`FR-1880`, `FR-1881`, `FR-1882`, `SC-742`, `SC-743`: GPS › Processos Seletivos › código ›
    Edital › tela, uma vez só, e o conteúdo começa pelo título."""
    identificar(client, "carlos", ["gestor"])

    corpo = _abrir(client, "interface:ordenacao", certame.id, MARCO)
    confere(corpo, certame, atual=re.search(r"<h1>(.*?)</h1>", corpo).group(1))

    for rota, atual in ATUAIS.items():
        confere(_abrir(client, rota, certame.id, MARCO), certame, atual=atual)


@pytest.mark.django_db(transaction=True)
@pytest.mark.integration
def test_nos_historicos_a_trilha_passa_pela_tela_de_origem_no_mesmo_recorte(
    client, seletor_ligado, certame
):
    """`FR-1881`: o histórico pende da tela de onde se abre, e a Convocação volta ao recorte."""
    identificar(client, "carlos", ["gestor"])
    ocupacao = reverse("interface:ocupacao", args=[certame.id, MARCO])
    convocacao = reverse("interface:convocacao", args=[certame.id, MARCO])

    corpo = _abrir(client, "interface:ocupacao-historico", certame.id, MARCO, lista=MODALIDADE_PPI)
    confere(corpo, certame, f'<a href="{ocupacao}">Ocupação de vagas</a> ›', atual="Histórico")

    corpo = _abrir(
        client, "interface:convocacao-historico", certame.id, MARCO, lista=MODALIDADE_PPI
    )
    confere(
        corpo,
        certame,
        f'<a href="{convocacao}?lista={MODALIDADE_PPI}">Convocação</a> ›',
        atual="Histórico",
    )


@pytest.mark.django_db(transaction=True)
@pytest.mark.integration
def test_o_ato_de_classificacao_ganha_o_edital_na_trilha(client, seletor_ligado, certame):
    """`FR-1881`, `SC-743`: a única das onze que pulava o Edital. O caminho até o ato é lido da
    própria Classificação, como o de quem chega lá."""
    identificar(client, "carlos", ["gestor"])
    ordenacao = reverse("interface:ordenacao", args=[certame.id, MARCO])
    pagina = _abrir(client, "interface:ordenacao", certame.id, MARCO)
    ato = re.search(r'href="([^"]+/atos/[^"]+)">Abrir o registro<', pagina).group(1)

    resposta = client.get(ato)
    assert resposta.status_code == 200
    ato_id = ato.rstrip("/").rsplit("/", 1)[1]
    confere(
        resposta.content.decode(),
        certame,
        f'<a href="{ordenacao}">Classificação</a> ›',
        atual=f"Ato {ato_id}",
    )


@pytest.mark.django_db(transaction=True)
@pytest.mark.integration
def test_quem_audita_le_a_mesma_trilha_de_quem_conduz(client, seletor_ligado, certame):
    """`FR-1883`: nenhum nível aparece, some ou deixa de ser link conforme quem lê."""
    trilhas = []
    for nome, papeis in (("carlos", ["gestor"]), ("auditora", ["auditor"])):
        identificar(client, nome, papeis)
        corpo = _abrir(client, "interface:ocupacao", certame.id, MARCO)
        trilhas.append(trilha_unica_no_cabecalho(corpo))

    assert trilhas[0] == trilhas[1]


@pytest.mark.django_db(transaction=True)
@pytest.mark.integration
def test_no_corte_historico_a_trilha_termina_na_emissao(cliente_no_corte):  # noqa: F811
    """`FR-1880`, `FR-1881`: abaixo do Edital, como antes — o corte histórico pende do Edital, e
    não do marco, e continua legível depois de a Retificação remover o marco."""
    from processo_seletivo.classificacao.models import Corte

    client, edital, marco = cliente_no_corte
    _emitir_pela_tela(client, edital, marco)
    corte = Corte.objects.get(edital=edital, marco_id=marco)

    corpo = _abrir(client, "interface:corte-historico", edital.id, corte.id)
    trilha = confere(corpo, edital, atual=re.search(r"Registro de [\d/]+ [\d:]+", corpo).group(0))
    assert trilha.count("<a href=") == 3, "Processos Seletivos, o Processo e o Edital"


@pytest.mark.django_db(transaction=True)
@pytest.mark.integration
def test_no_sorteio_a_trilha_e_a_do_edital(
    client, seletor_ligado, gestor, api_client, manager_headers, process_payload
):
    """`FR-1880`, `FR-1881`, `FR-1886`: a tela dos atos de sorteio, com os botões de antes."""
    from tests.fixtures.sorteio import certame_de_sorteio

    sorteio = certame_de_sorteio(gestor, api_client, manager_headers, process_payload)
    identificar(client, "maria", [])
    edital, marco = sorteio["edital"], sorteio["marco"]

    corpo = _abrir(client, "interface:sorteio", edital.id, marco)
    atual = re.search(r"<h1>(.*?)</h1>", corpo).group(1)
    confere(corpo, edital, atual=atual)


@pytest.mark.django_db
@pytest.mark.integration
def test_na_exportacao_a_trilha_e_a_do_edital(
    client, seletor_ligado, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos
):
    """`FR-1880`, `FR-1881`, `FR-1883`: a exportação abre para quem só exporta, com a mesma
    trilha."""
    from tests.fixtures.matriculas import montar_cenario_da_exportacao

    edital, _ = montar_cenario_da_exportacao(
        gestor, api_client, manager_headers, process_payload, prefixo="084-trilha", quantos=1
    )
    identificar(client, "exportadora", ["exportador"])

    corpo = _abrir(client, "interface:exportar-matriculas", edital.id)
    confere(corpo, edital, atual="Exportar para matrícula")
