"""057 — o polish das telas de operação.

As medidas de tela — a linha da Lista, "Quem atuou", a média por evento da Auditoria, a largura da
Alocação — estão em `specs/057-polish-telas-de-operacao/verificacao.md`, tiradas na página
renderizada. O que fica aqui é o que as produz: a repartição das ações, a regra na folha e a
marcação no template. A lista de destinos de cada tela, antes e depois, está no mesmo diretório.
"""

import re
from pathlib import Path

import pytest
from django.urls import reverse

from processo_seletivo.interface import acoes, revisao
from processo_seletivo.interface.acoes import Acao
from processo_seletivo.interface.templatetags.interface_extras import contagem
from tests.interface.conftest import identificar
from tests.interface.folha import FOLHA_COMUM, FOLHA_DO_PORTAL, estilo_do_bloco
from tests.interface.test_acessibilidade import PORTAL, _estilo_proprio, sem_prosa
from tests.interface.test_acoes import homologado

RAIZ = Path(__file__).resolve().parents[2] / "processo_seletivo"
GESTAO = RAIZ / "interface/templates/interface"
FOLHA = sem_prosa(FOLHA_COMUM)


def regra(seletor, folha=FOLHA):
    """O corpo da regra cujo seletor é exatamente `seletor`, sem espaços, ou `None`."""
    achado = re.search(rf"(?:^|[}}\n])[ \t]*{re.escape(seletor)}\{{([^}}]*)\}}", folha)
    return achado.group(1).replace("\n", "").replace(" ", "") if achado else None


def da_pagina(template):
    """A folha própria de uma tela: as regras que só ela desenha não vão na folha comum."""
    return sem_prosa(_estilo_proprio(GESTAO / template))


def _acao(chave, motivo="", quantidade=None, estilo="secundario"):
    return Acao(
        chave, chave.capitalize(), f"/{chave}", estilo=estilo, motivo=motivo, quantidade=quantidade
    )


PUBLICADO = [
    _acao("retificar"),
    _acao("inscricoes", quantidade=7),
    _acao("recursos", quantidade=0),
    _acao("matriculas"),
    _acao("auditoria"),
    _acao("encerrar"),
    _acao("cancelar", estilo="perigoso"),
]


# --- T2 — a hierarquia no Detalhe do Edital (FR-1043 a FR-1047) --------------------------------


def test_a_hierarquia_reparte_sem_perder_acao():
    """FR-1064: nenhuma ação entra nem sai. Publicado, a do dia é "Inscrições recebidas"."""
    grupo = acoes.hierarquia(PUBLICADO)

    assert grupo.principal.chave == "inscricoes"
    assert [a.chave for a in grupo.terminais] == ["encerrar", "cancelar"]
    assert [a.chave for a in grupo.secundarias] == [
        "retificar",
        "recursos",
        "matriculas",
        "auditoria",
    ]
    juntas = [grupo.principal, *grupo.secundarias, *grupo.terminais]
    assert sorted(a.chave for a in juntas) == sorted(a.chave for a in PUBLICADO)


def test_o_ato_que_avanca_e_a_principal_e_o_retrocesso_nao():
    """Em revisão, "Homologar" — e não "Devolver", que é retrocesso, nem "Visualizar"."""
    em_revisao = [_acao("visualizar"), _acao("homologar"), _acao("devolver")]
    assert acoes.hierarquia(em_revisao).principal.chave == "homologar"
    assert acoes.hierarquia([_acao("visualizar"), _acao("devolver")]).principal is None


def test_a_preferida_impedida_nao_e_substituida():
    """FR-1045: "Publicar" impedido continua a principal, desabilitado; nada sobe no lugar dele."""
    homologado_ = [
        _acao("visualizar"),
        _acao("revogar-homologacao"),
        _acao("publicar", motivo="Publicar exige outra pessoa autorizada."),
    ]
    grupo = acoes.hierarquia(homologado_)
    assert grupo.principal.chave == "publicar" and not grupo.principal.disponivel
    assert [a.chave for a in grupo.secundarias] == ["visualizar", "revogar-homologacao"]


def test_sem_acao_o_grupo_e_vazio():
    """FR-1046: a frase de ausência depende de o grupo ser falso."""
    assert not acoes.hierarquia([])


def test_o_detalhe_desenha_as_terminais_por_ultimo_e_so_contornadas():
    detalhe = (GESTAO / "detalhe.html").read_text()
    principal = detalhe.index("grupo.principal %}{% include")
    terminais = detalhe.index('class="lista-acoes em-linha terminais"')
    assert principal < terminais, "as que encerram ou interrompem vêm por último"
    assert "Nenhum ato disponível para seus papéis nesta situação." in detalhe
    assert '<div class="colunas ao-topo">' in detalhe

    folha = da_pagina("detalhe.html")
    assert "flex-direction:row" in regra(".lista-acoes.em-linha", folha)
    # O filete só existe quando há grupo acima dele: sem a lista, não há o que separar.
    assert "border-top:1px" in regra(".lista-acoes+.terminais", folha)
    contorno = regra(".terminais .botao", folha)
    assert "background:var(--branco)" in contorno and "color:var(--vermelho)" in contorno
    assert "align-items:flex-start" in regra(".colunas.ao-topo", folha)
    for seletor in (".lista-acoes.em-linha", ".terminais .botao", ".colunas.ao-topo"):
        assert regra(seletor) is None, f"{seletor} é desta tela, e não da folha comum"


@pytest.mark.usefixtures("de_antes_da_217")
@pytest.mark.django_db(transaction=True)
@pytest.mark.integration
def test_o_homologado_tem_publicar_como_unica_cheia(
    client, seletor_ligado, api_client, manager_headers, process_payload
):
    """SC-398 na tela: uma ação cheia, e Cancelar no grupo de baixo, contornado."""
    alvo = homologado(api_client, manager_headers, process_payload)
    identificar(client, "pub", ["publicador", "gestor"])

    corpo = client.get(reverse("interface:detalhe", args=[alvo.id])).content.decode()

    # Depois do `href`, a ação irreversível traz a marca como descrição (090, `FR-2060`).
    cheias = [
        rotulo
        for classes, rotulo in re.findall(r'<a class="([^"]*)" href="[^"]*"[^>]*>([^<]+)<', corpo)
        if classes.split() == ["botao"]
    ]
    assert cheias == ["Publicar"], cheias
    _, terminais = corpo.split('class="lista-acoes em-linha terminais"', 1)
    assert "Cancelar" in terminais.split("</ul>", 1)[0]


# --- T2 — a Condução do marco (FR-1048) --------------------------------------------------------


def test_a_conducao_destaca_so_o_primeiro_gesto():
    """Desde a `267`, a ação da vez é a do Centro (FR-17102), e esta é a tela de quando ele não
    responde (FR-17112). Lá, a principal é uma, dita por `principal`."""
    marco = (GESTAO / "marco.html").read_text()
    assert marco.count("principal=True") == 1
    gesto = (GESTAO / "_gesto_da_classificacao.html").read_text()
    assert gesto.count('class="botao{% if not principal %} secundario{% endif %}"') == 2
    marco = (GESTAO / "_marco_sem_andamento.html").read_text()
    assert 'class="botao{% if not forloop.first %} secundario{% endif %}"' in marco
    assert '<div class="gestos">' in marco
    # A regra mora no arquivo que o bloco da tela carrega (091).
    assert re.search(
        r"\.gestos\{display:flex;flex-wrap:wrap",
        estilo_do_bloco((GESTAO / "marco.html").read_text()),
    )


# --- T1 — a coluna da Lista (FR-1049, FR-1050) -------------------------------------------------
#
# Substituídos pela FR-4319 da 129: a coluna "O que posso fazer" saiu da Lista (variante V1), e com
# ela a ordem da linha e o contador esmaecido. O que fica é a garantia de que nada disso voltou.


def test_a_lista_nao_tem_mais_a_coluna_nem_o_contador_da_linha():
    lista = (GESTAO / "lista.html").read_text()
    assert "acoes terminais" not in lista
    assert "_acao_de_linha.html" not in lista
    assert not (GESTAO / "_acao_de_linha.html").exists()
    assert regra(".acao.zerada", da_pagina("lista.html")) is None
    assert not hasattr(acoes, "da_linha")


# --- D2 — o glossário recolhido (FR-1051 a FR-1053) --------------------------------------------

#: A condução saiu na `267`; a página da lista e as de quem avança, na `273`; a ocupação, na `277`
#: (FR-1051, revista): as
#: palavras que o bloco explicava deixaram de ser usadas.
# A convocação perdeu o glossário na 290: a tela diz as coisas sem os termos.
GLOSSARIOS = [
    "sorteio.html",
    "matriculas.html",
]


@pytest.mark.parametrize("template", GLOSSARIOS)
def test_o_glossario_fica_recolhido_e_a_garantia_a_vista(template):
    fonte = re.sub(
        r"\{%\s*comment\s*%\}.*?\{%\s*endcomment\s*%\}",
        "",
        (GESTAO / template).read_text(),
        flags=re.S,
    )
    recolhido = re.search(
        r'<details class="como-preencher">\s*<summary>Termos desta tela</summary>\s*'
        # O link ao passo a passo do Guia do GPS (203, FR-10730) é a única coisa que pode vir depois
        # do glossário, dentro do mesmo bloco.
        r'<p class="definicoes">.*?</p>\s*(?:\{% passo_a_passo %\}\s*)?</details>',
        fonte,
        re.S,
    )
    assert recolhido, f"{template}: o glossário fica num details fechado, no mesmo lugar"
    assert fonte.count('class="definicoes"') == 1
    # A garantia ao operador não é glossário: continua fora do details.
    for faixa in re.finditer(r'<p class="imutavel">', fonte):
        assert not (recolhido.start() < faixa.start() < recolhido.end())


def test_o_glossario_do_assistente_fica_como_esta():
    """FR-1053: `compor_perfis.html` é da 056 e não entra."""
    assert "Termos desta tela" not in (GESTAO / "compor_perfis.html").read_text()


# --- F8 — números, datas e plurais (FR-1058 a FR-1060) -----------------------------------------


def test_a_revisao_escreve_numeros_datas_e_plurais_como_gente():
    assert contagem(1, "vaga,vagas") == "1 vaga"
    assert contagem(2, "vaga imediata,vagas imediatas") == "2 vagas imediatas"
    assert contagem(0, "vaga imediata,vagas imediatas") == "0 vagas imediatas"
    assert revisao._versao("2014-06-09") == "09/06/2014"
    assert revisao._versao("2ª edição") == "2ª edição", "versão que não é data sai como está"
    fonte = (RAIZ / "interface/revisao.py").read_text()
    assert not re.findall(r'f"[^"\n]*\(s\)', fonte), "nenhum plural com parênteses na Revisão"


def test_o_plural_se_resolve_num_lugar_so():
    """Os quatro módulos que escreviam `vaga(s)` para a tela passam pelo mesmo `contagem`.

    No Retificar só o resumo do acréscimo é da tela: `objeto_legivel` alimenta o registro do gesto,
    e fica como está até alguém decidir sobre ele (FR-1060, `doc/achado-f8-...`).
    """
    for modulo in ("revisao", "supervisao", "conducao_do_marco", "retificacao"):
        fonte = (RAIZ / f"interface/{modulo}.py").read_text()
        assert "contagem(" in fonte, modulo
        if modulo != "retificacao":
            assert not re.findall(r"f\"[^\"\n]*\bvaga\(s\)", fonte), modulo
    resumo = (RAIZ / "interface/retificacao.py").read_text()
    assert '"depois": contagem(' in resumo


# --- T3 — sem caixa dentro de caixa (FR-1054 a FR-1057) ----------------------------------------


def test_a_atencao_e_lista_com_faixa_ambar():
    assert "border-left:4pxsolidvar(--amarelo)" in regra(".sinais")
    sinal = regra(".sinais .sinal")
    assert "border" not in sinal and "background" not in sinal, "sem moldura por sinal"
    assert "border-top:1px" in regra(".sinais .sinal+.sinal")
    assert "var(--verde)" not in (regra(".sinais") + sinal)


def test_o_evento_de_auditoria_nao_e_cartao():
    evento = regra(".auditoria li")
    assert (
        "background" not in evento and "border-left" not in evento and "border-radius" not in evento
    )
    assert "border-bottom:1px" in evento
    assert "flex-basis:100%" in regra(".auditoria .motivo")


def test_os_documentos_da_inscricao_seguem_a_mesa():
    detalhe = re.sub(
        r"\{%\s*comment\s*%\}.*?\{%\s*endcomment\s*%\}",
        "",
        (GESTAO / "inscricao_detalhe.html").read_text(),
        flags=re.S,
    )
    assert '<ul class="documentos">' in detalhe
    assert "requisitos-apresentados" not in detalhe
    for dado in (
        "SHA-256",
        ">Visualizar<",
        ">Baixar<",
        "Não apresentado.",
        "facultativo",
        "documento.razao",
        "nome_original",
        "documento.tamanho",
        "uploaded_at",
    ):
        assert dado in detalhe, dado
    # As regras dos cartões saíram com eles, e o resumo do arquivo foi para a página.
    assert regra(".requisitos-apresentados") is None and regra(".acoes-do-documento") is None
    assert regra(".resumo-do-arquivo") is None
    folha = da_pagina("inscricao_detalhe.html")
    assert regra(".resumo-do-arquivo", folha)
    # Três colunas, sem as células vazias que viravam faixas em branco abaixo de 34 rem.
    assert regra("ul.documentos", folha) == "grid-template-columns:minmax(0,1fr)autoauto"
    assert '<span class="modelo"></span>' not in detalhe and '<span class="leitura">' not in detalhe
    assert 'class="instrucao"' not in detalhe, "o arquivo não se veste de instrução do Edital"


def test_a_ficha_curta_tem_a_largura_do_conteudo():
    assert "width:fit-content" in regra(".ficha.curta")
    # A da distribuição saiu com a 293: os dois dados viraram frase e número.
    assert '<dl class="ficha curta">' in (GESTAO / "minha_etapa.html").read_text()
    assert '<dl class="ficha">' in (GESTAO / "mesa_inscricao.html").read_text(), "a da mesa fica"


# --- T4 — a matriz de Alocação (FR-1061, FR-1062, emendadas pela 250) ---------------------------


def test_a_matriz_fixa_o_cabecalho_e_os_nomes():
    """Desde a `250` a matriz é de um Edital por vez, e rola dentro da moldura (FR-15309)."""
    cabecalho = (GESTAO / "_equipe_matriz.html").read_text().split("</thead>")[0]
    for rotulo in ("Distribuir", "coluna_todos", "coluna_nenhum"):
        assert rotulo in cabecalho
    folha = da_pagina("equipe.html")
    assert "position:sticky;top:0" in regra(".equipe-matriz thead th", folha)
    assert "position:sticky;left:0" in regra(".equipe-matriz tbody th", folha)
    assert regra(".equipe-matriz thead th") is None, "regra só desta tela, fora da folha comum"


# --- D5 — o envio do portal (FR-1063) ----------------------------------------------------------


def test_o_envio_de_documento_e_uma_linha():
    documentos = (RAIZ / "portal/templates/portal/_documentos.html").read_text()
    escolher = re.search(r'<div class="escolher">(.*?)</div>', documentos, re.S).group(1)
    assert "data-arquivo" in escolher and "data-nome-do-arquivo" in escolher
    assert '<button type="submit" class="acao">Anexar</button>' in escolher
    assert '<div class="linha">' not in documentos
    # A folha do portal é arquivo desde a 092; o modelo base, sozinho, não tem regra a examinar.
    assert ".envio .linha{" not in FOLHA_DO_PORTAL + PORTAL.read_text()
