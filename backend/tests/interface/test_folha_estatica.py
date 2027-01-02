"""A folha comum da gestão em arquivo estático, sem mudar regra nenhuma (089).

Até a 089 a folha comum era o `<style>` do `interface/base.html`: 53 KB de regras em toda
resposta HTML da gestão, sem cache, e o obstáculo maior a uma política de segurança de conteúdo.
Ela saiu para `interface/static/interface/gestao.css`, e os tokens para
`shared/static/shared/tokens.css`. Na 091 a folha comum se dividiu por área, nos arquivos de
`FOLHAS_DA_GESTAO` (`interface/gestao/`), e o estilo de cada tela saiu para `interface/telas/` e
`interface/grupos/`.

A equivalência das regras é provada uma vez, pelos scripts do inventário (`depois-da-089/` e
`depois-da-091/`, em `doc/inventario-visual-da-gestao-2026-10-16/`), contra a folha de antes. Aqui
fica o que tem de continuar verdade daqui em diante.
"""

import re
from pathlib import Path

import pytest
from django.contrib.staticfiles import finders
from django.core.exceptions import ImproperlyConfigured
from django.template import Context, Template
from django.urls import reverse

from processo_seletivo.shared import estaticos
from tests.interface.conftest import identificar
from tests.interface.folha import (
    ARQUIVOS_DA_FOLHA_COMUM,
    TOKENS,
    TOKENS_CSS,
    folha_aplicada,
    sem_comentarios,
)

RAIZ = Path(__file__).resolve().parents[2] / "processo_seletivo"
BASE = RAIZ / "interface/templates/interface/base.html"


def cabeca(corpo):
    corpo = corpo.decode() if isinstance(corpo, bytes) else corpo
    return corpo[: corpo.index("</head>")]


def ordem_das_folhas(corpo):
    """As folhas do `<head>`, na ordem: o caminho de cada `<link>`, e `<style>` para cada bloco."""
    return [
        achado.group(1).split("?")[0] if achado.group(1) else "<style>"
        for achado in re.finditer(r'<link rel="stylesheet" href="([^"]+)">|<style>', cabeca(corpo))
    ]


# ---- o endereço versionado (FR-2034, FR-2035) --------------------------------------------------


def renderizar(caminho):
    return Template("{% load estaticos %}{% estatico caminho %}").render(
        Context({"caminho": caminho})
    )


def test_os_arquivos_sao_achados_pelos_finders():
    """`FR-2035`: o runserver e o guia de produção servem o que os *finders* acham. Os tokens moram
    em `shared/`, que não é app, e só são achados porque `STATICFILES_DIRS` os declara. Desde a 091
    a folha comum são os arquivos de `FOLHAS_DA_GESTAO`, e o `gestao.css` de um arquivo só saiu."""
    assert [Path(finders.find(c)) for c in estaticos.FOLHAS_DA_GESTAO] == ARQUIVOS_DA_FOLHA_COMUM
    assert Path(finders.find("shared/tokens.css")) == TOKENS_CSS
    assert finders.find("interface/gestao.css") is None


def test_o_endereco_leva_o_resumo_do_conteudo():
    endereco = renderizar("interface/gestao/base.css")

    assert re.fullmatch(r"/static/interface/gestao/base\.css\?v=[0-9a-f]{12}", endereco), endereco
    assert renderizar("interface/gestao/base.css") == endereco


def test_o_endereco_muda_quando_o_arquivo_muda(tmp_path, monkeypatch):
    """`FR-2034`: a folha editada ganha endereço novo na página seguinte, sem reiniciar o servidor —
    e o navegador não serve a velha do cache (a armadilha da `053`, com a `shell.js`). Desfeita a
    edição, o endereço volta: é o conteúdo que decide, e não a data."""
    folha = tmp_path / "gestao.css"
    monkeypatch.setattr(estaticos.finders, "find", lambda caminho: str(folha))

    folha.write_text("a{color:red}")
    primeiro = renderizar("interface/gestao/base.css")
    folha.write_text("a{color:blue}")
    segundo = renderizar("interface/gestao/base.css")
    folha.write_text("a{color:red}")
    terceiro = renderizar("interface/gestao/base.css")

    assert primeiro != segundo
    assert terceiro == primeiro


def test_a_folha_so_e_relida_quando_muda(tmp_path, monkeypatch):
    """O resumo fica memorizado pelo arquivo, pela data e pelo tamanho: as páginas pagam um `stat`,
    e não a leitura de 106 KB a cada pedido."""
    folha = tmp_path / "gestao.css"
    monkeypatch.setattr(estaticos.finders, "find", lambda caminho: str(folha))
    folha.write_text("a{color:red}")

    leituras = estaticos._resumo_do_arquivo.cache_info().misses
    renderizar("interface/gestao/base.css")
    renderizar("interface/gestao/base.css")
    assert estaticos._resumo_do_arquivo.cache_info().misses == leituras + 1

    folha.write_text("a{color:blue}")
    renderizar("interface/gestao/base.css")
    assert estaticos._resumo_do_arquivo.cache_info().misses == leituras + 2


def test_estatico_inexistente_e_erro_e_nao_link_quebrado():
    """Uma folha que não carrega deixa a página sem estilo, e ninguém vê o 404 do estático."""
    with pytest.raises(ImproperlyConfigured, match="estático inexistente"):
        renderizar("interface/nao-existe.css")


def test_a_verificacao_de_sistema_acusa_a_folha_que_falta(monkeypatch):
    """O `check` (e o `migrate` da implantação) recusa subir sem as folhas, em vez de cada página
    virar 500 — a de erro inclusive, que também carrega os tokens."""
    assert estaticos.verificar_folhas() == []

    monkeypatch.setattr(estaticos.finders, "find", lambda caminho: None)
    erros = estaticos.verificar_folhas()

    # As folhas das bases e, desde a 091, toda folha que um modelo cita pela tag.
    exigidas = dict.fromkeys(estaticos.FOLHAS) | estaticos.folhas_citadas()
    assert [erro.id for erro in erros] == ["estaticos.E001"] * len(exigidas)
    assert set(estaticos.FOLHAS) == {
        "shared/tokens.css",
        *estaticos.FOLHAS_DA_GESTAO,
        "shared/erro.css",
        # As regras do bloco "Sua situação", comuns ao portal e ao Apoio (247).
        "shared/situacao.css",
        "portal/portal.css",
    }
    assert "interface/telas/visao-geral.css" in exigidas


@pytest.mark.django_db
def test_a_gestao_carrega_tokens_folha_comum_e_so_entao_o_estilo_da_pagina(client, seletor_ligado):
    """`FR-2031`: a ordem do documento é a da cascata de antes — no mesmo `<style>`, os tokens,
    as regras comuns e o bloco da página, nessa ordem. Com a mesma especificidade, vence quem vem
    depois."""
    identificar(client, "carlos", ["gestor"])
    corpo = client.get(reverse("interface:lista")).content

    # Desde a 091 a folha comum são os arquivos de `FOLHAS_DA_GESTAO`, e o estilo da página é o
    # arquivo da tela, por último; nenhum `<style>`.
    assert ordem_das_folhas(corpo) == [
        "/static/shared/tokens.css",
        *(f"/static/{caminho}" for caminho in estaticos.FOLHAS_DA_GESTAO),
        "/static/interface/telas/lista.css",
        # A Lista é tela do piloto do design system (172): a folha dele vem depois da da tela.
        "/static/interface/grupos/piloto-ds.css",
    ]


@pytest.mark.django_db
@pytest.mark.parametrize(
    "pagina",
    ["acesso da gestão", "vitrine do portal", "página de erro"],
)
def test_as_outras_bases_carregam_os_tokens_antes_de_qualquer_regra(client, seletor_ligado, pagina):
    """`FR-2032`: a página de acesso, o portal e a página de erro dividem os tokens com a gestão, e
    os carregam do mesmo arquivo, antes do estilo próprio."""
    caminho = {
        "acesso da gestão": reverse("interface:identificar"),
        "vitrine do portal": reverse("portal:vitrine"),
        "página de erro": "/selecoes/nao-existe",
    }[pagina]
    resposta = client.get(caminho)

    assert resposta.status_code == (404 if pagina == "página de erro" else 200)
    # O portal teve a folha no documento até a 092 (`FR-2130`); a página de acesso e a de erro, até
    # a 091.
    assert ordem_das_folhas(resposta.content) == [
        "/static/shared/tokens.css",
        *{
            "acesso da gestão": ["/static/interface/grupos/acesso.css"],
            "vitrine do portal": ["/static/shared/situacao.css", "/static/portal/portal.css"],
            "página de erro": ["/static/shared/erro.css"],
        }[pagina],
    ]
    assert "--verde:" in folha_aplicada(resposta.content)


def test_o_modelo_da_gestao_nao_tem_regra_da_folha_comum():
    """`SC-795`: de 1.471 linhas de estilo para nenhuma regra comum. No modelo resta o ponto de
    extensão do estilo por página, com o comentário que o explica — e, desde a 091, nem o `<style>`
    em volta dele: o bloco carrega `<link>`."""
    modelo = sem_comentarios(BASE.read_text())
    assert "{% block estilo_da_pagina %}{% endblock %}" in modelo
    assert "<style" not in modelo


def test_os_tokens_tem_um_lugar_so():
    """`FR-2032`, D-001: o parcial de tokens saiu, e o arquivo estático é a fonte única. Duas cópias
    da paleta divergiriam na primeira mudança de cor — foi para impedir isso que ela se juntou.

    Todos os nomes, e não um representante: uma tela que redeclarasse `--pagina` no próprio
    `<style>` devolveria as medidas a duas fontes, com a paleta intacta.
    """
    assert not (RAIZ / "shared/templates/shared/_tokens.css.html").exists()
    nomes = set(re.findall(r"(--[\w-]+)\s*:", sem_comentarios(TOKENS)))
    assert {"--verde", "--texto", "--leitura", "--pagina"} <= nomes

    redeclarados = {
        (str(caminho.relative_to(RAIZ)), nome)
        for caminho in sorted(RAIZ.rglob("*"))
        if caminho.suffix in {".html", ".css"} and caminho != TOKENS_CSS
        for nome in re.findall(r"(--[\w-]+)\s*:", sem_comentarios(caminho.read_text()))
        if nome in nomes
    }
    assert redeclarados == set(), sorted(redeclarados)


def test_a_folha_aplicada_le_o_link_escrito_de_qualquer_jeito():
    """O apoio dos guardiões lê toda folha do `<head>`, com os atributos em qualquer ordem: um
    padrão preso à grafia de hoje deixaria de fora a primeira folha escrita de outro jeito, e o
    guardião aprovaria uma regra que não leu."""
    cabeca_ = (
        "<head>"
        '<link href="/static/shared/tokens.css?v=1" rel="stylesheet">'
        "<link rel='stylesheet' media=\"print\" href='/static/interface/gestao/tabelas.css'>"
        '<link rel="icon" href="/favicon.ico">'
        '<style media="screen">.da-pagina{color:red}</style>'
        "</head><body><style>.do-corpo{}</style></body>"
    )
    folha = folha_aplicada(cabeca_)

    assert folha.index("--verde:") < folha.index(".tabela-rolavel{") < folha.index(".da-pagina{")
    assert ".do-corpo" not in folha
    assert "/*" not in folha.split(".da-pagina")[0]


# ---- o estilo de cada tela em arquivo (091) ----------------------------------------------------

MODELOS = RAIZ / "interface/templates/interface"

# Quem carrega cada arquivo de `telas/` e de `grupos/`. Escrito à mão, e não derivado dos modelos: é
# a afirmação que o teste confere — "o estilo de uma tela não viaja nas outras" (040, FR-2096).
QUEM_CARREGA = {
    # A conferência da consolidação (204): a coluna do grupo de prioridade comprovado.
    "interface/telas/consolidacao.css": {"consolidacao_confirmar.html"},
    # O Guia do GPS (203): a busca e os tutoriais recolhíveis.
    "interface/telas/guia-do-gps.css": {"guia_do_gps.html"},
    "interface/telas/coincidencias.css": {
        "coincidencias/detalhe.html",
        "coincidencias/fila.html",
    },
    # A agenda da Etapa (167): configurar e montar, com o medidor e as larguras de Minhas etapas; e,
    # na entrega B, a conferência e a agenda publicada.
    "interface/telas/agenda-da-etapa.css": {
        "agenda_configurar.html",
        "agenda_montar.html",
        "agenda_conferir.html",
        "agenda_publicada.html",
        "agenda_remarcar.html",
        "agenda_avisar_avaliadores.html",
        "agenda_cancelar.html",
    },
    "interface/telas/minhas-etapas.css": {
        "minhas_etapas.html",
        "agenda_configurar.html",
        "agenda_montar.html",
        "agenda_publicada.html",
    },
    "interface/grupos/acesso.css": {
        "base_de_acesso.html",
        "entrar_institucional.html",
        "identificar.html",
        "identificar_demonstracao.html",
        "sem_autenticacao.html",
        # Quem entrou pelo provedor e não tem acesso vigente (107): a moldura da página de acesso.
        "sem_acesso.html",
    },
    "interface/grupos/assistente.css": {"assistente.html", "duvidas.html"},
    # O visualizador do documento (157): a Mesa, a conferência da convocação e a recusa no painel.
    "interface/grupos/visualizador.css": {
        "_recusa_no_painel.html",
        "convocacao_documentos.html",
        "mesa_inscricao.html",
        # A página da pessoa para o setor da formalização (218): o mesmo leitor ao lado.
        "formalizacao_pessoa.html",
    },
    "interface/grupos/aviso.css": {
        "aviso.html",
        "aviso_previa.html",
        "modelo_de_aviso.html",
        # A mensagem da convocação, conferida antes de sair, na moldura da prévia dos avisos (140).
        "convocacao_conferir.html",
        # A conferência da agenda da Etapa (167), na mesma moldura: a mensagem de exemplo.
        "agenda_avisar_avaliadores.html",
        "agenda_conferir.html",
    },
    # Onde a convocação será publicada e quem assina (215): a conferência, a correção no cartão e a
    # página de publicação da `149`.
    "interface/grupos/lugar-da-publicacao.css": {
        "convocacao.html",
        "convocacao_pessoa.html",
        "convocacao_conferir.html",
        "publicacao_de_convocados.html",
    },
    # O serviço de IA e a página do assistente, que o conduz (252).
    "interface/grupos/servico-de-ia.css": {
        "habilitacao_do_assistente.html",
        "servico_de_ia_chave.html",
        "servico_de_ia_conexao.html",
        "servico_de_ia_conferencia.html",
        "servico_de_ia_limites.html",
        "servico_de_ia_modelo.html",
        # A experimentação (253) usa os cartões e as pílulas dele.
        "experimentar.html",
        "experimentar_compatibilidade.html",
        "experimento.html",
    },
    # O painel do candidato: a página pública, e a experimentação que o mostra igual (253).
    "interface/telas/prototipo-do-assistente.css": {
        "experimento.html",
        "prototipo_do_assistente.html",
    },
    "interface/grupos/experimentar.css": {
        "experimentar.html",
        "experimentar_compatibilidade.html",
        "experimento.html",
    },
    "interface/grupos/lista-exigida.css": {"inscricao_detalhe.html", "mesa_inscricao.html"},
    # A coluna das três telas que conduzem um recorte (polimento de 11/11).
    "interface/grupos/conducao-do-recorte.css": {
        "convocacao.html",
        # A página da pessoa e a conferência do lote (216), na mesma coluna.
        "convocacao_pessoa.html",
        "nao_atendimento_conferir.html",
        "confirmar_vagas.html",
        "ordenacao.html",
        # Quem avança, que passou a ser a conferência dela (273).
        "corte.html",
        "corte_confirmar.html",
    },
    # O porquê da ordem (228): a lista, o ato e as duas conferências antes de classificar.
    "interface/grupos/porque-da-ordem.css": {
        "ordenacao.html",
        "ato_ordenacao.html",
        "marco_conferir.html",
        "percurso.html",
        "corte.html",
        "corte_confirmar.html",
    },
    # A conferência com conteúdo (270): a de todas as listas e a prévia de publicar uma só.
    # E a página de uma lista, que é a conferência dela (273).
    "interface/telas/conferencia-do-marco.css": {
        "ocupacao_conferir.html",
        "ordenacao.html",
        "marco_conferir.html",
        "previa_de_publicacao.html",
        "corte.html",
        "corte_confirmar.html",
    },
    # O percurso da 230, e a linha do tempo e o resumo do Apoio ao atendimento (236).
    "interface/telas/percurso.css": {
        "percurso.html",
        "apoio/pessoa.html",
        "apoio/endereco.html",
        "apoio/codigo.html",
    },
    # O Apoio ao atendimento (236).
    "interface/telas/apoio.css": {
        "apoio/procura.html",
        "apoio/recuperar.html",
        "apoio/pessoa.html",
        "apoio/endereco.html",
        "apoio/equipe.html",
        "apoio/codigo.html",
    },
    # A ficha do barema (146): na Mesa, resumida nas conclusões preservadas, e no julgamento.
    "interface/grupos/ficha-do-barema.css": {
        "mesa_inscricao.html",
        "conclusoes.html",
        "recurso.html",
    },
    "interface/grupos/serie.css": {"processo_detalhe.html", "supervisao.html"},
    # O piloto do design system (172, D-003): a folha só viaja nas cinco telas dele, e toda regra
    # dela fica sob a classe de escopo `.piloto-ds`.
    "interface/grupos/piloto-ds.css": {
        "confirmar.html",
        "ocupacao.html",
        "ocupacao_acrescimo.html",
        "ocupacao_nao_preenchida.html",
        "lista.html",
        # As três conferências da sequência de convocação (184), na mesma família da ocupação.
        "ocupacao_sequencia.html",
        "ocupacao_acrescimo_no_perfil.html",
        "ocupacao_chamada_externa.html",
        # O texto da comissão para depois da vaga confirmada (241), um formulário da mesma família.
        "depois_da_vaga.html",
    },
    "interface/grupos/terminais.css": {
        # O Centro de Controle (136) desenha Encerrar e Cancelar como o detalhe os desenha.
        "centro_do_edital.html",
        "detalhe.html",
        # A página reduzida do Edital não publicado (112) põe as ações na mesma linha do detalhe.
        "edital_sem_leitura.html",
        "processo_detalhe.html",
        "retificacao_detalhe.html",
    },
    "interface/grupos/vista.css": {"compor_classificacao.html", "compor_perfis.html"},
    # O ponto do mapa do certame e a marca dos modelos de Etapa, que o sorteio reusa (207).
    "interface/grupos/mapa-do-certame.css": {"compor_classificacao.html", "compor_revisao.html"},
    "interface/grupos/marca-do-modelo.css": {"compor_classificacao.html", "compor_etapas.html"},
    "interface/telas/compor-classificacao.css": {"compor_classificacao.html"},
    # O relatório consolidado (100): a escolha do conjunto e a camada executiva dividem a folha.
    "interface/telas/relatorio-consolidado.css": {
        "relatorio_consolidado.html",
        "relatorio_consolidado_escolha.html",
    },
    # A gestão de acessos (107): a lista, a busca e a confirmação dividem a folha.
    "interface/telas/acessos.css": {
        "acessos.html",
        "acessos_conceder.html",
        "acessos_confirmar.html",
        # A suspensão e a reativação, do incremento 2.
        "acessos_pessoas.html",
        "acessos_suspensao.html",
        # A pessoa na unidade, e a suspensão só nela (249).
        "acessos_da_pessoa.html",
        "acessos_suspensao_na_unidade.html",
        "apoio/recuperar.html",
        # Os Editais da formalização (117), ao lado dos vínculos da unidade.
        "acessos_formalizacao.html",
        # Os papéis de uma pessoa, de uma vez (254).
        "acessos_papeis.html",
        "acessos_papeis_conferir.html",
        # A escolha do Processo e quem tem papel nele (259).
        "acessos_processos.html",
        "acessos_do_processo.html",
    },
    # A entrega documental à formalização (117): a lista, a página do Edital, a verificação, as
    # recusas da exportação e a definição na condução dividem a folha.
    "interface/telas/formalizacao.css": {
        "formalizacao_lista.html",
        "formalizacao_edital.html",
        "formalizacao_pessoa.html",
        "formalizacao_verificacao.html",
        "formalizacao_recusa.html",
        "formalizacao_definicao.html",
    },
    # O que os visitantes perguntaram ao assistente (258).
    "interface/telas/duvidas-dos-visitantes.css": {"duvidas_dos_visitantes.html"},
    # O diagnóstico do ambiente (224): a página e a confirmação da mensagem de teste.
    "interface/telas/diagnostico-do-ambiente.css": {
        "diagnostico_do_ambiente.html",
        "diagnostico_do_ambiente_mensagem.html",
    },
    # O registro de Unidades (110): a lista, a ficha, o formulário, a conferência e a situação.
    "interface/telas/unidades.css": {
        "unidades.html",
        "unidades_ficha.html",
        "unidades_formulario.html",
        "unidades_conferencia.html",
        "unidades_situacao.html",
    },
    # A prévia da classificação (094): o painel só existe na etapa Classificação.
    "interface/telas/previa-da-classificacao.css": {"compor_classificacao.html"},
    # O andamento da seleção (127): as providências e a matriz, só no detalhe do Edital.
    # O Centro de Controle (136) lê as situações da 127 e a moldura das tabelas desta folha, e tem a
    # sua por cima. A tela do sorteio (142) mostra as mesmas situações em cada passo, com as mesmas
    # classes: a cor de cada situação não pode divergir entre o Centro e a tela do ato.
    # "Minhas atividades" (160) lê o nível 1 do Centro entre Editais, com as mesmas regras.
    "interface/telas/andamento.css": {
        "centro_do_edital.html",
        "detalhe.html",
        # A condução (267): a célula de cada lista leva a situação do Centro.
        "marco.html",
        "minhas_etapas.html",
        "sorteio.html",
    },
    # A página do Processo (147) usa o topo, a grade e a administração do Centro — o mesmo desenho
    # nas duas páginas é requisito (UX-441) —, e a faixa de trabalho e a marca da Retificação da
    # Lista. A folha dela só acrescenta o que é do Processo.
    "interface/telas/centro.css": {
        "centro_do_edital.html",
        "processo_detalhe.html",
        "sorteio.html",
        # A convocação de uma lista (263): a situação, as ações e as outras operações, como lá.
        "convocacao.html",
    },
    "interface/telas/lista.css": {"lista.html", "processo_detalhe.html"},
    "interface/telas/processo.css": {"processo_detalhe.html"},
    # A publicação das convocações no GPS (149): a prévia, a escolha dos recortes e o que já saiu.
    "interface/telas/publicacao-de-convocados.css": {"publicacao_de_convocados.html"},
    # A validade do processo seletivo (187): a divulgação progressiva do ato externo e a correção.
    "interface/telas/validade.css": {"validade_do_processo_seletivo.html"},
    # Os comunicados do Edital (192): a listagem, a página do rascunho, o detalhe e o sem efeito.
    # A suspensão e a retomada das inscrições (194): uma página só, para os dois atos.
    "interface/telas/suspensao.css": {"suspensao_das_inscricoes.html"},
    "interface/telas/comunicados.css": {
        "comunicados.html",
        "comunicado_rascunho.html",
        "comunicado_detalhe.html",
        "comunicado_sem_efeito.html",
    },
    **{
        f"interface/telas/{tela}.css": {f"{tela.replace('-', '_')}.html"}
        for tela in (
            "agenda",
            "assistente",
            "compor-anexos",
            "compor-conteudo",
            "compor-cronograma",
            # A seção Barema do cartão da Etapa (146).
            "compor-etapas",
            "compor-revisao",
            # A confirmação de vagas em lote (251).
            "confirmar-vagas",
            # Comissão e Alocação por Etapa viraram uma página (250).
            "equipe",
            "duvidas",
            "inscricao-detalhe",
            # O kit de divulgação (111).
            "kit-de-divulgacao",
            "marco",
            # As Novidades do GPS (168).
            "novidades",
            "relatorio-do-edital",
            "retificar",
            "sorteio",
            # A trilha da unidade (108).
            "trilha-da-unidade",
            "visao-geral",
        )
    },
    # A conferência do não atendimento em lote (216), que a confirmação de vagas também usa (251).
    "interface/telas/nao-atendimento-conferir.css": {
        "nao_atendimento_conferir.html",
        "confirmar_vagas.html",
    },
    # A da agenda da Etapa (167), na moldura que era também a de convocar; a de convocar tem a dela
    # desde a 215.
    "interface/telas/convocacao-conferir.css": {"agenda_conferir.html"},
    "interface/telas/conferencia-da-convocacao.css": {"convocacao_conferir.html"},
    # A convocação pelas perguntas de quem conduz (143): o passo da chamada e o aviso da pendência
    # são os mesmos na convocação e nos documentos de uma convocação, e a folha também.
    "interface/telas/convocacao.css": {
        "convocacao.html",
        "convocacao_documentos.html",
        "convocacao_pessoa.html",
        "nao_atendimento_conferir.html",
        "confirmar_vagas.html",
    },
    # Os documentos de uma convocação (115), que a página da pessoa também mostra (216).
    "interface/telas/convocacao-documentos.css": {
        "convocacao_documentos.html",
        "convocacao_pessoa.html",
    },
    # O quadro do atendimento (216): os grupos, as relações e os sinais dos itens.
    "interface/telas/quadro-do-atendimento.css": {
        "convocacao.html",
        "convocacao_pessoa.html",
        "nao_atendimento_conferir.html",
        "confirmar_vagas.html",
        # O quadro do setor da formalização (218) usa os mesmos grupos, relação e sinais.
        "formalizacao_edital.html",
        "formalizacao_pessoa.html",
    },
    # A etapa Perfis (217): o cartão das duas perguntas sobre a convocação.
    "interface/telas/compor-perfis.css": {"compor_perfis.html"},
    # O corte e a progressão numa coluna só (polish da 014); a conferência do corte (152) é a mesma
    # coluna, com a mesma faixa em números.
    "interface/telas/corte.css": {
        "ocupacao_conferir.html",
        "corte.html",
        "corte_confirmar.html",
        "marco_conferir.html",
    },
    # As publicações das inscrições (148): a escolha do ato e a conferência dos nomes.
    "interface/telas/publicacoes-das-inscricoes.css": {"publicacoes_das_inscricoes.html"},
    # A importação por arquivo (183): escolher, conferir e a orientação sobre o arquivo.
    # Desde a `255`, também a tela de exportar, que usa a ficha e as listas da conferência.
    "interface/telas/importacao.css": {
        "importar.html",
        "importar_conferencia.html",
        "arquivo_de_configuracao.html",
        "exportar_edital.html",
    },
    # A ocupação de vagas (277): a situação, os números e a tabela por lista. A distribuição (293)
    # usa as mesmas peças.
    "interface/telas/ocupacao.css": {"ocupacao.html", "distribuicao.html"},
    "interface/telas/distribuicao.css": {"distribuicao.html"},
    # A reprogramação do Cronograma (244): uma tela só.
    "interface/telas/reprogramacao.css": {"reprogramar.html"},
    # A biblioteca de Modelos de Edital (188): a lista, o detalhe e o formulário da curadoria; e o
    # detalhe do modelo do GPS (201).
    "interface/telas/modelos-de-edital.css": {
        "modelos_de_edital.html",
        "modelo_de_edital.html",
        "modelo_de_edital_formulario.html",
        "modelo_de_referencia.html",
    },
}


def test_cada_folha_de_tela_e_carregada_so_por_quem_a_usa():
    """`FR-2096`, `SC-815`: nenhum arquivo de tela viaja numa tela que não o usa, e nenhuma tela
    que tinha estilo deixa de carregá-lo. A base nunca cita arquivo de tela, que iria em todas."""
    citacoes = {}
    for modelo in sorted(MODELOS.rglob("*.html")):
        for caminho in re.findall(
            r"""\{%\s*estatico\s+'(interface/(?:telas|grupos)/[^']+)'""", modelo.read_text()
        ):
            citacoes.setdefault(caminho, set()).add(modelo.relative_to(MODELOS).as_posix())

    assert citacoes == QUEM_CARREGA
    arquivos = {
        str(p.relative_to(RAIZ / "interface/static"))
        for p in (RAIZ / "interface/static/interface").glob("*/*.css")
        if p.parent.name in ("telas", "grupos")
    }
    assert arquivos == set(QUEM_CARREGA), "arquivo de tela que ninguém carrega, ou o contrário"
    assert "base.html" not in set().union(*QUEM_CARREGA.values())


def test_os_parciais_de_estilo_sairam():
    """`FR-2095`: os cinco parciais viraram arquivos de `grupos/`; o `include` não tem mais alvo."""
    assert list(MODELOS.glob("_estilo_*.html")) == []


@pytest.mark.django_db
def test_a_pagina_da_tela_carrega_o_grupo_antes_do_proprio(client, seletor_ligado):
    """`FR-2096`: na ordem de antes — o parcial vinha antes das regras próprias no bloco."""
    identificar(client, "carlos", ["gestor", "participante-piloto-assistente"])
    corpo = client.get(reverse("interface:visao-geral")).content
    folhas = ordem_das_folhas(corpo)

    assert folhas[: 1 + len(estaticos.FOLHAS_DA_GESTAO)] == [
        "/static/shared/tokens.css",
        *(f"/static/{c}" for c in estaticos.FOLHAS_DA_GESTAO),
    ]
    assert folhas[-1] == "/static/interface/telas/visao-geral.css"


def test_o_fragmento_do_prototipo_carrega_a_folha_dele():
    """`FR-2099`: no corpo da página pública, por `<link>`, e sem `<style>`."""
    modelo = sem_comentarios((MODELOS / "prototipo_do_assistente.html").read_text())

    assert "{% estatico 'interface/telas/prototipo-do-assistente.css' %}" in modelo
    assert "<style" not in modelo


@pytest.mark.parametrize("pagina", ["404.html", "500.html"])
def test_a_pagina_de_erro_carrega_a_folha_dela(pagina):
    """`FR-2100`: o estilo das páginas de erro em `shared/erro.css`, como os tokens."""
    modelo = sem_comentarios((RAIZ / "shared/templates" / pagina).read_text())

    assert "{% estatico 'shared/erro.css' %}" in modelo
    assert "<style" not in modelo
    assert finders.find("shared/erro.css")


def test_a_base_do_portal_carrega_a_folha_dele():
    """`FR-2130`, `FR-2133`, `FR-2134`: a folha do portal saiu do `<style>` do `base.html` na 092,
    para um arquivo achado pelos finders e conferido pela verificação de sistema."""
    modelo = sem_comentarios((RAIZ / "portal/templates/portal/base.html").read_text())

    assert "{% estatico 'portal/portal.css' %}" in modelo
    assert "<style" not in modelo
    assert finders.find("portal/portal.css")
    assert "portal/portal.css" in estaticos.FOLHAS
