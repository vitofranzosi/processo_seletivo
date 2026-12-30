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


def test_os_lugares_da_etapa_vem_logo_abaixo_do_titulo(client, seletor_ligado, cenario):
    """`FR-1785`, `SC-693`: a faixa antes da ficha, com os mesmos quatro links, na mesma ordem,
    no mesmo desenho."""
    identificar(client, "maria", [])
    edital, etapa = cenario["edital"], cenario["etapa"]
    pagina = conteudo(abrir(client, "interface:distribuicao", edital.id, etapa))

    assert pagina.count('<p class="acoes-do-painel">') == 1
    inicio = pagina.index('<p class="acoes-do-painel">')
    faixa = pagina[inicio : pagina.index("</p>", inicio)]
    assert pagina.index('<p class="sub">') < inicio < pagina.index('<dl class="ficha curta">')
    rotas = (
        "interface:impedimentos",
        "interface:registrar-ocorrencia",
        "interface:resultados-da-etapa",
        "interface:trilha-da-avaliacao",
    )
    esperados = [
        f'<a class="acao" href="{reverse(rota, args=[edital.id, etapa])}">{rotulo}</a>'
        for rota, rotulo in zip(rotas, LUGARES, strict=True)
    ]
    niveis_em_ordem(faixa, esperados)


def test_as_mensagens_do_ultimo_envio_vem_antes_da_faixa():
    """`FR-1785`: título, o que acabou de acontecer, e então os lugares — a ordem da Comissão e da
    Alocação."""
    texto = (TEMPLATES / "distribuicao.html").read_text()
    corpo = texto.split("{% block conteudo %}")[1]

    marcos = ["<h1>", "{% if erro %}", "{% if resultado %}", '<p class="acoes-do-painel">']
    niveis_em_ordem(corpo, marcos)


def test_nenhuma_acao_da_distribuicao_sai_do_lugar():
    """`FR-1786`: os avisos, os desfechos e as ações continuam na ordem de antes da 079, cada um ao
    lado do número ou da frase a que responde — e a faixa vem antes de todos."""
    corpo = (TEMPLATES / "distribuicao.html").read_text().split("{% block conteudo %}")[1]

    marcos = [
        '<p class="acoes-do-painel">',
        '<dl class="ficha curta">',
        'aria-label="Filtrar por cobertura"',
        "{% if bloqueio_da_etapa %}",
        "{% if inscricoes_em_curso %}",
        "{% if consolidacao %}",
        'aria-label="Filtrar por prontidão para consolidar"',
        '<input type="hidden" name="alcance" value="prontas">',
        '<h2 id="carga">',
        '<h2 id="avaliacoes-paradas">',
        "conclusões\n  preservadas</a>",
        '<h2 id="rodizio">',
        "Confirmar esta distribuição",
        "Propor distribuição",
        '<h2 id="inscricoes">',
        "<dfn>Consolidar</dfn> é transformar",
        # Os botões, e não o rótulo solto: um comentário do template cita o segundo deles.
        '<button type="submit" class="botao">Distribuir as selecionadas</button>',
        "formaction=\"{% url 'interface:consolidar-resultados' edital.id etapa.id %}\"",
        '<button type="submit" class="acao perigoso">Retirar as selecionadas</button>',
    ]
    niveis_em_ordem(corpo, marcos)
    assert corpo.count('<p class="acoes-do-painel">') == 1
    # A retirada continua contornada de perigo. As cheias eram seis até a 081, que tirou o desenho
    # cheio das duas consolidações — a da seleção e a das prontas —, porque o ato não se desfaz
    # (`FR-1820` e `FR-1828` da 081); as outras quatro não mudaram.
    assert '<button type="submit" class="acao perigoso">Retirar as selecionadas</button>' in corpo
    assert corpo.count('class="botao"') == 4


# ---- a Alocação ------------------------------------------------------------------------------
