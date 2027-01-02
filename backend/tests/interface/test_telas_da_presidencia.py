"""As telas da presidência da comissão, terceiro incremento (079).

Na Comissão, na conferência da inclusão, na Alocação e na Distribuição a trilha mora no cabeçalho
de contexto, e só lá; na Distribuição, os lugares da Etapa vêm logo abaixo do título, e nenhuma ação
sai do lugar; a Comissão tem título para os membros e estado vazio que leva à inclusão; a Alocação
salva "alocação". O desenho em si é provado no navegador e pelo inventário visual refeito
(quickstart): aqui fica o que a marcação garante.
"""

import re

import pytest
from django.urls import reverse

from tests.fixtures.mesa import montar_cenario_da_presidencia
from tests.interface.conftest import identificar
from tests.interface.test_shell_da_gestao import barra
from tests.interface.test_telas_de_uso_diario import (
    TEMPLATES,
    conteudo,
    trilha_unica_no_cabecalho,
)

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


@pytest.fixture
def cenario(gestor, api_client, manager_headers, raiz_de_arquivos):
    """O da `012`, declarado aqui e não importado de lá (081, FR-1823)."""
    return montar_cenario_da_presidencia(gestor, api_client, manager_headers)


def comeca_pelo_titulo(corpo):
    resto = conteudo(corpo).split(">", 1)[1].lstrip()
    # O contêiner de escopo do piloto do design system (172) é moldura, sem texto: o título continua
    # sendo a primeira coisa que se lê.
    if resto.startswith('<div class="piloto-ds'):
        resto = resto.split(">", 1)[1].lstrip()
    if resto.startswith("<header"):
        resto = resto.split(">", 1)[1].lstrip()
    return resto.startswith("<h1>")


def niveis_em_ordem(trilha, niveis):
    posicoes = [trilha.index(nivel) for nivel in niveis]
    assert posicoes == sorted(posicoes)


def ate_o_processo(processo):
    return [
        f'<a href="{reverse("interface:lista")}">Processos Seletivos</a> ›',
        f'<a href="{reverse("interface:processo-detalhe", args=[processo.id])}">'
        f"{processo.institutional_code}</a> ›",
    ]


def abrir(client, rota, *args):
    resposta = client.get(reverse(rota, args=args))
    assert resposta.status_code == 200, rota
    return resposta.content.decode()


# ---- a trilha no cabeçalho -------------------------------------------------------------------


def test_na_comissao_a_trilha_sobe_ao_cabecalho(client, seletor_ligado, cenario):
    """`FR-1780`, `FR-1781`, `SC-692`: GPS › Processos Seletivos › código › Equipe."""
    identificar(client, "maria", [])
    processo = cenario["processo"]
    corpo = abrir(client, "interface:comissao", processo.id)

    trilha = trilha_unica_no_cabecalho(corpo)
    niveis_em_ordem(trilha, ate_o_processo(processo))
    assert trilha.rstrip().endswith('<span aria-current="page">Equipe</span>')
    assert comeca_pelo_titulo(corpo)
    # A matriz é larga: a barra fica no topo em qualquer largura (`FR-1784`, DP-4 da 076).
    assert '<div class="shell shell-barra-no-topo">' in corpo and "shell.js" not in corpo
    # A seção é a do endereço: a barra e a trilha dizem a mesma coisa.
    assert f'<a href="{reverse("interface:lista")}" aria-current="true">' in barra(corpo)


def test_na_distribuicao_a_trilha_passa_pelo_edital(client, seletor_ligado, cenario):
    """`FR-1780`, `FR-1781`: a trilha no cabeçalho, uma vez só. Desde a `198` (D-007, FR-10012) ela
    passa pelo Edital, e não pela Alocação por Etapa: a Distribuição morava fora do Edital, e quem
    chegava pelo Centro não voltava por onde veio (B5 da auditoria de 17/12)."""
    identificar(client, "maria", [])
    edital, etapa, processo = cenario["edital"], cenario["etapa"], cenario["processo"]
    corpo = abrir(client, "interface:distribuicao", edital.id, etapa)

    trilha = trilha_unica_no_cabecalho(corpo)
    detalhe = reverse("interface:detalhe", args=[edital.id])
    niveis_em_ordem(
        trilha,
        [
            *ate_o_processo(processo),
            f'<a href="{detalhe}">Edital {edital.number}/{edital.year}</a> ›',
        ],
    )
    assert "Alocação por Etapa" not in trilha
    nome = re.search(r"<h1>(.*?)</h1>", corpo).group(1)
    assert trilha.rstrip().endswith(f'<span aria-current="page">{nome}</span>')
    assert comeca_pelo_titulo(corpo)


# As filhas da Distribuição tinham aqui o guardião da `FR-1782`, com o cabeçalho da 076 e a trilha
# no conteúdo. A 080 as levou ao cabeçalho (`FR-1800` da 080), e o guardião mudou para lá:
# `test_telas_filhas_da_distribuicao.py`. A Auditoria do Edital, que ficou de fora até a 083, também
# tem a trilha no cabeçalho (`test_telas_do_edital.py`).


# ---- os lugares da Etapa, na Distribuição ----------------------------------------------------

LUGARES = ("Impedimentos", "Registrar ocorrência", "Resultados", "Trilha")


def test_os_lugares_da_etapa_ficam_entre_as_outras_acoes(client, seletor_ligado, cenario):
    """`FR-1785`, `SC-693`, revistas pela 293: os mesmos lugares, cada um uma vez, depois do que
    fazer agora — a faixa de botões no alto competia com a ação da vez."""
    identificar(client, "maria", [])
    edital, etapa = cenario["edital"], cenario["etapa"]
    pagina = conteudo(abrir(client, "interface:distribuicao", edital.id, etapa))

    rotas = (
        "interface:registrar-ocorrencia",
        "interface:impedimentos",
        "interface:resultados-da-etapa",
        "interface:trilha-da-avaliacao",
    )
    bloco = pagina[pagina.index('<ul class="outros-lugares">') :]
    niveis_em_ordem(bloco, [f'href="{reverse(rota, args=[edital.id, etapa])}"' for rota in rotas])
    for rotulo in LUGARES:
        assert pagina.count(f">{rotulo}</a>") == 1, rotulo
    assert pagina.index("frase-da-situacao") < pagina.index('<ul class="outros-lugares">')


def test_as_mensagens_do_ultimo_envio_vem_antes_da_situacao():
    """`FR-1785`: título, o que acabou de acontecer, e então em que pé a Etapa está."""
    texto = (TEMPLATES / "distribuicao.html").read_text()
    corpo = texto.split("{% block conteudo %}")[1]

    marcos = ["<h1>", "{% if erro %}", "{% if resultado %}", '<p class="frase-da-situacao">']
    niveis_em_ordem(corpo, marcos)


def test_a_ordem_da_distribuicao():
    """`FR-1786`, revista pela 293: a situação e a ação, os números, quem avalia, a lista com os
    atos dela e as outras ações — e cada ato ao lado da frase que o explica."""
    corpo = (TEMPLATES / "distribuicao.html").read_text().split("{% block conteudo %}")[1]

    marcos = [
        "{% if consolidacao %}",
        "Confirmar esta distribuição",
        '<p class="frase-da-situacao">',
        'aria-label="As inscrições desta Etapa, em números"',
        '<h2 id="agenda-da-etapa-titulo">',
        '<h2 id="avaliacoes-paradas">',
        '<h2 id="carga">',
        '<section id="inscricoes"',
        # Depois da lista, o que fazer com as selecionadas: o que se desfaz antes do que não se
        # desfaz. Os botões, e não o rótulo solto: um comentário do template cita o terceiro.
        '<button type="submit" class="botao">Distribuir as selecionadas</button>',
        "Retirar as selecionadas</button>",
        "<dfn>Consolidar</dfn> é transformar",
        "formaction=\"{% url 'interface:consolidar-resultados' edital.id etapa.id %}\"",
        '<ul class="outros-lugares">',
    ]
    niveis_em_ordem(corpo, marcos)


# ---- a Alocação ------------------------------------------------------------------------------
