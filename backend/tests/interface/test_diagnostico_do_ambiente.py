"""A página "Diagnóstico do ambiente", pela entrada institucional (223, contracts/tela.md).

A Administradora institucional entra pelo provedor simulado da `106`, como entraria pelo SSO; a
demonstração e os papéis de unidade são recusados em cada rota. Os casos percorrem o que só a tela
prova: o veredito em palavras, com o que pesa nomeado; as oito capacidades antes do detalhe; os
cinco degraus como sequência; os gestos, que são POST e têm resposta anunciada; e a confirmação da
mensagem de teste, sem campo nenhum.

Os estados são gravados como a `222` os gravaria (`tests/fixtures/diagnostico.py`); só o gesto
"Verificar tudo agora" roda a execução de verdade.
"""

import re
import uuid
from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.diagnostico.application import executar, verificacao_pedida
from processo_seletivo.diagnostico.domain import degraus, nomes
from processo_seletivo.diagnostico.models import ExecucaoDoDiagnostico, MensagemDeTeste
from processo_seletivo.interface import identidade
from processo_seletivo.seguranca.acessos import (
    ADMINISTRADOR_DE_ACESSOS,
    ESCOPO_INSTITUCIONAL,
)
from tests.fixtures import diagnostico as estado
from tests.fixtures import provedor_simulado
from tests.interface.conftest import identificar
from tests.seguranca.apoio import entrar, pessoa, vincular

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

PAGINA = reverse("interface:diagnostico-do-ambiente")
VERIFICAR = reverse("interface:diagnostico-do-ambiente-verificar")
MENSAGEM = reverse("interface:diagnostico-do-ambiente-mensagem")
RELATORIO = reverse("interface:diagnostico-do-ambiente-relatorio")

FALHA_DO_DESPACHO = (nomes.FALHA, "O despacho dos avisos não roda há 42 minutos.")
SEM_RESTAURACAO = (nomes.NAO_VERIFICADO, "Não há registro de teste de restauração.")


def _recebimento(mensagem_id):
    return reverse("interface:diagnostico-do-ambiente-recebimento", args=[mensagem_id])


def _rotas():
    """As cinco rotas, com o método de cada uma (contracts/tela.md, §1)."""
    return [
        ("get", PAGINA),
        ("post", VERIFICAR),
        ("get", MENSAGEM),
        ("post", MENSAGEM),
        ("post", _recebimento(uuid.uuid4())),
        ("post", RELATORIO),
    ]


@pytest.fixture
def provedor(settings):
    provedor_simulado.limpar()
    settings.GESTAO_PROVEDOR_INSTITUCIONAL = provedor_simulado.CAMINHO
    yield provedor_simulado
    provedor_simulado.limpar()


@pytest.fixture
def ines(provedor):
    return estado.administradora()


@pytest.fixture
def administradora(client, ines):
    """A Administradora institucional, com a sessão institucional aberta neste cliente."""
    resposta = entrar(client, "ines", nome="Inês Institucional", email="ines@exemplo.test")
    assert resposta.status_code == 302
    return client


def _texto(resposta):
    return resposta.content.decode()


def _da_trilha():
    """Os eventos desta feature. A própria entrada institucional grava o dela, que não conta."""
    return RegistroAuditoria.objects.filter(operation__startswith="ambiente.")


def _limpo(html):
    """O texto da página, sem marcação e com os espaços juntados — para conferir frases."""
    return " ".join(re.sub(r"<[^>]+>", " ", html).split())


def _secao(html, titulo):
    """O trecho da página que começa no título dado e vai até o título de seção seguinte."""
    inicio = html.index(f">{titulo}</h2>")
    fim = html.find("<h2", inicio)
    return html[inicio : fim if fim != -1 else len(html)]


# --- Quem chega (história 2) ---------------------------------------------------------------------


def test_sem_sessao_cada_rota_pede_a_identificacao(client, provedor):
    """A sessão expirada no meio: o pedido de identificação, e nenhum gesto praticado."""
    for metodo, rota in _rotas():
        resposta = getattr(client, metodo)(rota)
        assert resposta.status_code == 302, rota
        assert reverse("interface:identificar") in resposta["Location"], rota
    assert not ExecucaoDoDiagnostico.objects.exists()
    assert not _da_trilha().exists()


def test_a_demonstracao_e_recusada_em_cada_rota_e_nao_ve_o_item(client, settings):
    """FR-12503, FR-12504: o seletor continua, e não alcança a página."""
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    identificar(client, "ana.gestora", ["gestor"])

    assert PAGINA not in _texto(client.get(reverse("interface:lista")))
    for metodo, rota in _rotas():
        assert getattr(client, metodo)(rota).status_code == 403, rota
    assert not ExecucaoDoDiagnostico.objects.exists()
    assert not MensagemDeTeste.objects.exists()
    assert not _da_trilha().exists()


def test_a_demonstracao_com_a_permissao_ouve_que_a_pagina_e_da_entrada_institucional(
    client, settings, monkeypatch
):
    """FR-12503: mesmo que um papel da demonstração ganhasse a permissão, a recusa vem antes de
    qualquer leitura, com a explicação — é a segunda linha de defesa, na view."""
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    rotulo, permissoes = identidade.PAPEIS["gestor"]
    monkeypatch.setitem(
        identidade.PAPEIS, "gestor", (rotulo, [*permissoes, "ambiente:diagnosticar"])
    )
    identificar(client, "ana.gestora", ["gestor"], escopo=ESCOPO_INSTITUCIONAL)
    estado.gravar_execucao({"rotina-despacho-dos-avisos": FALHA_DO_DESPACHO})

    for metodo, rota in _rotas():
        resposta = getattr(client, metodo)(rota)
        assert resposta.status_code == 403, rota
        pagina = _limpo(_texto(resposta))
        assert "a demonstração não o alcança" in pagina, rota
        # Sem veredito, sem nome de verificação e sem endereço de serviço (FR-12505).
        assert "Ambiente comprometido" not in pagina
        assert "Despacho dos avisos" not in pagina
    assert ExecucaoDoDiagnostico.objects.count() == 1
    assert not _da_trilha().exists()


def test_o_papel_de_unidade_recebe_a_recusa_das_vizinhas_sem_conteudo(client, provedor):
    """FR-12505, SC-6105: nem o item, nem o veredito, nem gesto por envio montado à mão."""
    vincular(pessoa("bia"), "cefor", ADMINISTRADOR_DE_ACESSOS)
    entrar(client, "bia")
    estado.gravar_execucao({"rotina-despacho-dos-avisos": FALHA_DO_DESPACHO})

    assert PAGINA not in _texto(client.get(reverse("interface:lista")))
    for metodo, rota in _rotas():
        resposta = getattr(client, metodo)(rota)
        assert resposta.status_code == 403, rota
        assert "Ambiente comprometido" not in _texto(resposta)
        assert "Despacho dos avisos" not in _texto(resposta)
    assert ExecucaoDoDiagnostico.objects.count() == 1
    assert not MensagemDeTeste.objects.exists()


def test_a_administradora_ve_o_item_depois_de_assistente_do_edital(administradora):
    """FR-12504: ao lado de "Unidades" e de "Assistente do Edital", para quem tem a permissão."""
    barra = _texto(administradora.get(PAGINA))

    assistente = barra.index(reverse("interface:administracao-do-assistente"))
    assert barra.index(reverse("interface:unidades")) < assistente < barra.index(f'href="{PAGINA}"')
    assert "Diagnóstico do ambiente" in barra


# --- O veredito (história 1) ---------------------------------------------------------------------


def test_o_veredito_e_a_primeira_coisa_depois_do_titulo_com_o_que_pesa_nomeado(administradora):
    """FR-12512, FR-12513, UX-3800: em palavras, com ligação para a linha de cada verificação."""
    estado.gravar_execucao(
        {
            "rotina-despacho-dos-avisos": FALHA_DO_DESPACHO,
            "evidencia-restauracao": SEM_RESTAURACAO,
        }
    )

    html = _texto(administradora.get(PAGINA))
    pagina = _limpo(html)

    assert html.index("<h1>Diagnóstico do ambiente</h1>") < html.index('class="veredito invalido"')
    assert html.index('class="veredito invalido"') < html.index("O que o GPS consegue fazer agora")
    assert 'class="veredito invalido" role="status"' in html
    assert "Ambiente comprometido" in pagina
    assert (
        "Crítica em falha: Despacho dos avisos . O despacho dos avisos não roda há 42 minutos."
        in pagina
    )
    assert "Crítica sem evidência: Último teste de restauração ." in pagina
    assert pagina.index("Crítica em falha:") < pagina.index("Crítica sem evidência:")
    assert '<a href="#v-rotina-despacho-dos-avisos">Despacho dos avisos</a>' in html
    assert 'id="v-rotina-despacho-dos-avisos"' in html
    assert "As 24 verificações operacionais não mudam esse resultado." in pagina
    # A contagem é uma linha de texto, abaixo — e nunca a conclusão.
    contagem = "26 verificações: 24 operacionais, 1 em falha e 1 não verificada."
    assert contagem in pagina
    assert pagina.index("Ambiente comprometido") < pagina.index(contagem)


@pytest.mark.parametrize(
    ("situacoes", "titulo", "classe"),
    [
        ({}, "Ambiente pronto", "cabe"),
        ({"fila-dos-avisos": nomes.ATENCAO}, "Ambiente pronto, com ressalvas", "falta"),
        ({"evidencia-restauracao": SEM_RESTAURACAO}, "Prontidão não comprovada", "sem-evidencia"),
        ({"banco": nomes.FALHA}, "Ambiente comprometido", "invalido"),
    ],
)
def test_os_quatro_vereditos_pelo_nome(administradora, situacoes, titulo, classe):
    estado.gravar_execucao(situacoes)

    html = _texto(administradora.get(PAGINA))

    assert f'<p class="titulo-do-veredito">{titulo}</p>' in html
    assert f'class="veredito {classe}"' in html
    if not situacoes:
        assert "não mudam esse resultado" not in html
        assert "Crítica em falha" not in html and "Ressalva:" not in html


def test_sem_execucao_a_pagina_diz_o_que_falta_e_qual_e_o_primeiro_passo(administradora):
    """FR-12514, UX-3813: nada de tabela vazia."""
    html = _texto(administradora.get(PAGINA))
    pagina = _limpo(html)

    assert "Prontidão não comprovada" in pagina
    sem_execucao = (
        "Nenhuma verificação foi registrada neste ambiente. O primeiro passo é “Verificar tudo "
        "agora”."
    )
    assert sem_execucao in pagina
    assert html.count('<span class="situacao d-nao-verificado">Não comprovada</span>') == 8
    assert "Nenhuma evidência foi lida ainda." in pagina
    assert "Nenhuma verificação completa nem mensagem de teste nos últimos 90 dias." in pagina
    assert "Verificar tudo agora" in pagina
    assert '<table class="diagnostico"' not in html


def test_fora_de_producao_a_pagina_diz_que_o_veredito_nao_vale_como_prontidao(administradora):
    """FR-12510."""
    estado.gravar_execucao(ambiente=nomes.DESENVOLVIMENTO)
    aviso = "Este ambiente não é de produção. O veredito não vale como prontidão de produção."
    assert aviso in _limpo(_texto(administradora.get(PAGINA)))

    estado.gravar_execucao(ambiente=nomes.PRODUCAO)
    assert aviso not in _limpo(_texto(administradora.get(PAGINA)))


# --- A identificação -----------------------------------------------------------------------------


def test_a_identificacao_vem_antes_dos_numeros_na_hora_de_brasilia(administradora, ines):
    """FR-12509, UX-3812: ambiente com o endereço, versão, e as duas verificações com a origem."""
    ha_pouco = timezone.now() - timedelta(minutes=3)
    estado.gravar_execucao(conjunto=nomes.CONTINUA, origem=nomes.DA_ROTINA, quando=ha_pouco)
    estado.gravar_execucao(
        {"versao": (nomes.OPERACIONAL, "Versão 1a2b3c4d5e6f, construída em 2026-12-22T14:10.")},
        origem=nomes.DE_PESSOA,
        autor=ines,
        quando=ha_pouco,
    )

    html = _texto(administradora.get(PAGINA))
    pagina = _limpo(html)

    local = timezone.localtime(ha_pouco)
    assert "Ambiente Produção — testserver" in pagina
    assert "Versão Versão 1a2b3c4d5e6f, construída em 2026-12-22T14:10." in pagina
    assert f"Verificação contínua {local:%d/%m/%Y}, às {local:%H:%M} (há 3 minutos)." in pagina
    assert "O servidor a repete a cada 5 minutos." in pagina
    assert (
        f"Verificação completa {local:%d/%m/%Y}, às {local:%H:%M}, por Inês Institucional" in pagina
    )
    assert html.index('class="identificacao-do-ambiente"') < html.index("contagem-do-diagnostico")


def test_a_versao_nao_verificada_e_dita(administradora):
    """FR-12511."""
    motivo = "O arquivo de versão da release não foi encontrado."
    estado.gravar_execucao({"versao": (nomes.NAO_VERIFICADO, motivo)}, versao="deadbeef0000")

    pagina = _limpo(_texto(administradora.get(PAGINA)))

    assert f"Versão não verificada . {motivo}" in pagina
    assert "deadbeef0000" not in pagina


# --- As capacidades ------------------------------------------------------------------------------


def test_as_oito_capacidades_vem_antes_do_detalhe_com_a_declaracao(administradora):
    """FR-12515 a FR-12517, UX-3802: uma lista de oito cartões, e a ligação para a linha."""
    estado.gravar_execucao({"rotina-despacho-dos-avisos": FALHA_DO_DESPACHO})

    html = _texto(administradora.get(PAGINA))

    lista = html[
        html.index('<ul class="capacidades">') : html.index(
            "</ul>", html.index('<ul class="capacidades">')
        )
    ]
    assert lista.count("<li") == 8
    nomes_na_ordem = re.findall(r'<span class="nome-da-capacidade">([^<]+)</span>', lista)
    assert nomes_na_ordem == [
        "Inscrição de candidatos",
        "Acesso da equipe institucional",
        "Submissão de documentos",
        "Avaliação e classificação",
        "Geração de publicações",
        "Convocação e notificações",
        "Formalização",
        "Recuperação de dados",
    ]
    assert lista.count('<span class="situacao d-operacional">Operacional</span>') == 7
    assert '<li class="pede-acao">' in lista
    assert '<span class="situacao d-falha">Comprometida</span>' in lista
    assert '<a href="#v-rotina-despacho-dos-avisos">' in lista
    declaracao = (
        "A situação representa a evidência técnica disponível, e não a certificação de um fluxo "
        "funcional completo. Um certame inteiro se ensaia em homologação."
    )
    assert declaracao in _limpo(html)
    assert html.index('<ul class="capacidades">') < html.index('<table class="diagnostico"')


# --- O detalhe -----------------------------------------------------------------------------------


def test_o_detalhe_traz_os_grupos_na_ordem_do_comando_com_as_seis_situacoes_escritas(
    administradora,
):
    """FR-12518 a FR-12521, UX-3801, UX-3803, UX-3804, UX-3814."""
    estado.gravar_execucao(
        {
            "data-e-hora": (nomes.ATENCAO, "Aplicação e banco diferem em 4,20 s."),
            "rotina-despacho-dos-avisos": FALHA_DO_DESPACHO,
            "diretorio-institucional": nomes.NAO_CONFIGURADO,
            "fonte-do-sorteio": nomes.NAO_VERIFICADO,
            "rotina-eventos-de-conversao": nomes.NAO_SE_APLICA,
        }
    )

    html = _texto(administradora.get(PAGINA))

    titulos = re.findall(r'<h2 id="g-\d">([^<]+)</h2>', html)
    assert titulos == [
        "Ambiente",
        "Banco de dados",
        "Documentos e arquivos",
        "Correio",
        "Entrada da equipe",
        "Rotinas agendadas",
        "Sorteio",
    ]
    assert html.index(">Sorteio</h2>") < html.index(">Infraestrutura</h2>")
    for classe, palavra in (
        ("d-operacional", "Operacional"),
        ("d-atencao", "Atenção"),
        ("d-falha", "Falha"),
        ("d-nao-configurado", "Não configurado"),
        ("d-nao-verificado", "Não verificado"),
        ("d-nao-se-aplica", "Não se aplica"),
    ):
        assert f'<span class="situacao {classe}">{palavra}</span>' in html
    # A criticidade só quando é crítica: o relógio é importante, e o banco é crítico.
    assert '<th scope="row">Data e hora</th>' in html
    assert '<th scope="row">Leitura e gravação<span class="criticidade">crítica</span></th>' in html
    # O que depende, o que fazer e quem responde, só onde há o que fazer; o comando, como código.
    relogio = html[
        html.index('id="v-data-e-hora"') : html.index("</tr>", html.index('id="v-data-e-hora"'))
    ]
    assert "O que depende disso:" in relogio and "O que fazer:" in relogio
    assert "<code>timedatectl</code>" in relogio
    assert "Quem responde:</strong> infraestrutura." in relogio
    banco = html[html.index('id="v-banco"') : html.index("</tr>", html.index('id="v-banco"'))]
    assert "O que fazer:" not in banco and "O que depende disso:" not in banco
    # Toda tabela tem nome acessível e cabeçalho de coluna e de linha.
    assert html.count('<table class="diagnostico" aria-label="Verificações do grupo') == 7
    assert 'aria-label="Verificações do grupo Banco de dados"' in html
    assert html.count('<th scope="col">Verificação</th>') == 7


def test_o_resultado_vencido_aparece_como_nao_verificado_com_a_data_do_ultimo(administradora):
    """FR-12521, e o caso-limite "a verificação contínua parou"."""
    ha_dois_dias = timezone.now() - timedelta(days=2)
    estado.gravar_execucao(quando=ha_dois_dias)

    html = _texto(administradora.get(PAGINA))

    banco = html[html.index('id="v-banco"') : html.index("</tr>", html.index('id="v-banco"'))]
    assert '<span class="situacao d-nao-verificado">Não verificado</span>' in banco
    local = timezone.localtime(ha_dois_dias)
    assert f"último resultado em {local:%d/%m/%Y, %H:%M}" in banco
    assert "d-operacional" not in html[html.index('<table class="diagnostico"') :]


# --- Os cinco degraus ----------------------------------------------------------------------------


def test_os_cinco_degraus_sao_uma_lista_numerada_com_a_frase_antes(administradora, ines, settings):
    """FR-12532, FR-12533, FR-12536, FR-12549, UX-3806."""
    settings.EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
    estado.gravar_execucao(
        {"correio-conexao": (nomes.OPERACIONAL, "Conectou a smtp.exemplo.test:587.")}
    )
    mensagem = estado.gravar_mensagem(ines, ha=timedelta(hours=1))

    html = _texto(administradora.get(PAGINA))
    correio = _secao(html, "Correio")
    pagina = _limpo(correio)

    assert "A comunicação por e-mail tem cinco degraus. Um degrau não prova o seguinte." in pagina
    assert correio.index("Um degrau não prova o seguinte.") < correio.index('<ol class="degraus">')
    lista = correio[correio.index('<ol class="degraus">') : correio.index("</ol>")]
    assert len(re.findall(r"<li[ >]", lista)) == 5
    assert re.findall(r'<span class="nome-do-degrau">([^<]+)', lista) == [
        "Configurado",
        "Conexão e autenticação",
        "Mensagem aceita pelo servidor",
        "Recebimento confirmado",
        "Entrada do candidato concluída",
    ]
    assert lista.count('class="depende-de-pessoa"') == 2
    assert "Aceita pelo servidor não é entregue." in pagina
    assert "A caixa institucional não prova a entrega a outros provedores." in pagina
    assert "Estes dois degraus dependem de um gesto de pessoa e não entram no veredito." in pagina
    assert f"Referência do teste: {mensagem.referencia}" in pagina
    assert f'href="{MENSAGEM}"' in lista
    # Os degraus um, dois e cinco não se repetem na tabela do grupo; a fila dos avisos é linha.
    tabela = correio[correio.index("<table") :]
    assert "Fila dos avisos" in tabela
    assert "Correio: configuração" not in correio and "Entrada dos candidatos" not in correio


def test_as_tres_respostas_do_recebimento_so_para_quem_pediu(
    administradora, ines, settings, provedor
):
    """FR-12547: três botões num formulário de envio; para os outros, "aguarda quem pediu"."""
    settings.EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
    mensagem = estado.gravar_mensagem(ines)

    de_quem_pediu = _texto(administradora.get(PAGINA))

    assert f'action="{_recebimento(mensagem.id)}"' in de_quem_pediu
    for valor, rotulo in (
        ("caixa-de-entrada", "Chegou à caixa de entrada"),
        ("lixo-eletronico", "Chegou ao lixo eletrônico"),
        ("nao-chegou", "Não chegou"),
    ):
        assert f'name="recebimento" value="{valor}">{rotulo}</button>' in de_quem_pediu

    estado.administradora("bia", nome="Bia Institucional", email="bia@exemplo.test")
    administradora.logout()
    entrar(administradora, "bia", nome="Bia Institucional", email="bia@exemplo.test")
    de_outra = _texto(administradora.get(PAGINA))

    assert 'name="recebimento"' not in de_outra
    assert "Aguarda o recebimento de quem pediu." in de_outra


def test_a_falha_do_degrau_de_pessoa_e_dita_junto_do_veredito(administradora, ines, settings):
    """FR-12536, UX-3813: a ressalva que o veredito não considera."""
    settings.EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
    estado.gravar_execucao()
    estado.gravar_mensagem(ines, envio=degraus.NAO_ACEITA, recusa=degraus.REMETENTE)

    html = _texto(administradora.get(PAGINA))
    pagina = _limpo(html)

    assert '<p class="titulo-do-veredito">Ambiente pronto</p>' in html
    fora = (
        "Fora do veredito: Mensagem aceita pelo servidor: Não aceita: o servidor recusou o "
        "remetente."
    )
    assert fora in pagina
    assert (
        pagina.index("Ambiente pronto") < pagina.index(fora) < pagina.index("O que o GPS consegue")
    )


# --- A infraestrutura e o que a página não verifica ----------------------------------------------


def test_a_infraestrutura_fica_em_secao_propria_com_o_aviso_de_origem(administradora):
    """FR-12522, FR-12523, FR-12524, UX-3805: nenhuma ação é oferecida."""
    estado.gravar_execucao({"evidencia-restauracao": SEM_RESTAURACAO})

    html = _texto(administradora.get(PAGINA))
    secao = _secao(html, "Infraestrutura")

    assert secao.index('class="aviso-de-origem"') < secao.index("<table")
    assert "Fornecido pela infraestrutura." in secao
    assert "ele não executa backup, não restaura" in _limpo(secao)
    assert '<th scope="col">Quem responde</th>' in secao
    assert 'aria-label="Evidências fornecidas pela infraestrutura"' in secao
    assert len(re.findall(r"<tr id=", secao)) == 4
    restauracao = secao[secao.index('id="v-evidencia-restauracao"') :]
    assert '<span class="situacao d-nao-verificado">Não verificado</span>' in restauracao
    assert "Não há registro de teste de restauração." in restauracao
    assert "<form" not in secao and "<button" not in secao and "<a " not in secao

    nao_verifica = _limpo(_secao(html, "O que esta página não verifica"))
    for trecho in (
        "entrega de e-mail a todo provedor",
        "último dia de inscrições",
        "tamanho máximo de envio",
        "certame inteiro, que se ensaia em homologação",
    ):
        assert trecho in nao_verifica


# --- "Verificar tudo agora" (história 3) ---------------------------------------------------------


def test_a_nota_do_pedido_diz_o_que_a_verificacao_faz_e_quanto_demora(administradora):
    """FR-12526, UX-3809: antes do clique."""
    html = _texto(administradora.get(PAGINA))

    assert f'<form method="post" action="{VERIFICAR}">' in html
    assert 'aria-describedby="nota-do-pedido">Verificar tudo agora</button>' in html
    nota = (
        "Verificar tudo não envia mensagem nem grava dado de certame. Consulta o correio, o "
        "diretório e os documentos guardados, e leva até 30 segundos."
    )
    assert nota in _limpo(html)


def test_a_verificacao_so_acontece_por_gesto_e_o_resultado_novo_e_anunciado(
    administradora, ines, raiz_de_arquivos
):
    """FR-12525, FR-12530, FR-12531, UX-3808: POST, redirecionamento, e a resposta na página."""
    assert administradora.get(VERIFICAR).status_code == 405
    assert not ExecucaoDoDiagnostico.objects.exists()

    resposta = administradora.post(VERIFICAR)

    assert resposta.status_code == 302
    assert resposta["Location"] == f"{PAGINA}?feito=verificado"
    execucao = ExecucaoDoDiagnostico.objects.get()
    assert (execucao.origem, execucao.autor) == (nomes.DE_PESSOA, ines)
    html = _texto(administradora.get(resposta["Location"]))
    quando = timezone.localtime(execucao.iniciada_em)
    assert re.search(
        rf'<p class="sucesso" role="status">Verificação completa concluída às {quando:%H:%M}, em '
        r"\d+ segundos?\.</p>",
        html,
    )
    # Recarregar ou voltar não repete a verificação.
    for _ in range(3):
        administradora.get(resposta["Location"])
        administradora.get(PAGINA)
    assert ExecucaoDoDiagnostico.objects.count() == 1
    assert _da_trilha().count() == 1


def test_o_segundo_pedido_dentro_do_intervalo_volta_a_pagina_com_a_hora_do_proximo(
    administradora, ines
):
    """FR-12527, UX-3808: a recusa é anunciada, e nada é executado nem gravado."""
    ha_dois_minutos = timezone.now() - timedelta(minutes=2)
    estado.gravar_execucao(origem=nomes.DE_PESSOA, autor=ines, quando=ha_dois_minutos)

    resposta = administradora.post(VERIFICAR)

    assert resposta.status_code == 429
    html = _texto(resposta)
    pedida = timezone.localtime(ha_dois_minutos)
    proxima = pedida + timedelta(minutes=5)
    assert 'class="erro" role="alert"' in html
    assert (
        f"A última verificação pedida foi às {pedida:%H:%M}. A próxima pode ser pedida a partir "
        f"das {proxima:%H:%M}."
    ) in _limpo(html)
    assert "Ambiente pronto" in html, "a página continua mostrando o que já se sabia"
    assert ExecucaoDoDiagnostico.objects.count() == 1
    assert not _da_trilha().exists()


def test_em_curso_e_impossivel_sao_ditos_como_tal(administradora, monkeypatch):
    """FR-12528, FR-12530: o resultado anterior nunca é apresentado como novo."""
    estado.gravar_execucao()
    monkeypatch.setattr(verificacao_pedida, "_obter_a_trava", lambda: False)

    em_curso = administradora.post(VERIFICAR)

    assert em_curso.status_code == 409
    assert "Há uma verificação em curso." in _texto(em_curso)

    monkeypatch.setattr(verificacao_pedida, "_obter_a_trava", lambda: True)

    def impossivel(**_):
        raise executar.Impossivel("OperationalError")

    monkeypatch.setattr(executar, "executar", impossivel)
    resposta = administradora.post(VERIFICAR)

    assert resposta.status_code == 503
    html = _limpo(_texto(resposta))
    assert "A verificação não pôde ser executada" in html
    assert "é o anterior, e não um resultado novo" in html
    assert "Verificação completa concluída" not in html
    assert ExecucaoDoDiagnostico.objects.count() == 1


def test_o_endereco_forjado_nao_faz_a_pagina_anunciar_o_que_nao_houve(administradora, ines):
    """UX-3808: a frase do gesto é montada do registro, e não do parâmetro."""
    estado.gravar_execucao(origem=nomes.DO_COMANDO)

    for feito in ("verificado", "mensagem", "recebimento", "qualquer"):
        html = _texto(administradora.get(f"{PAGINA}?feito={feito}"))
        assert 'role="status">Verificação completa concluída' not in html
        assert "aceitou a mensagem de teste" not in html
        assert "Recebimento registrado." not in html


# --- A mensagem de teste (história 4) ------------------------------------------------------------


def test_a_confirmacao_mostra_a_consequencia_antes_do_botao_e_nao_tem_campo(
    administradora, correio_falso
):
    """FR-12537, FR-12541, UX-3807."""
    correio_falso()

    resposta = administradora.get(MENSAGEM)

    assert resposta.status_code == 200
    html = _texto(resposta)
    pagina = _limpo(html)
    assert "<h1>Enviar mensagem de teste</h1>" in html
    assert "Destinatário ines@exemplo.test. Não se envia a outro endereço." in pagina
    assert "Remetente selecao@exemplo.test" in pagina
    assert "Assunto [GPS] Mensagem de teste — testserver" in pagina
    assert "Limite 3 mensagens de teste por hora, para todo o sistema. Restam 3." in pagina
    for consequencia in (
        "Nenhum candidato recebe nada, e nenhum Edital é tocado.",
        "com o seu nome e o resultado.",
        "Aceita pelo servidor não é entregue.",
        "O teste vale por 7 dias.",
    ):
        assert consequencia in pagina
    assert html.index("O que vai acontecer") < html.index("Enviar a mensagem de teste</button>")
    assert f'<a class="acao" href="{PAGINA}">Voltar sem enviar</a>' in html
    # Nenhum campo: só a proteção contra requisição forjada.
    inicio = html.index('<form method="post" class="confirmar">')
    formulario = html[inicio : html.index("</form>", inicio)]
    campos = re.findall(r"<(input|textarea|select)[^>]*>", formulario)
    assert campos == ["input"] and 'name="csrfmiddlewaretoken"' in formulario
    assert not MensagemDeTeste.objects.exists()


def test_o_envio_ignora_endereco_que_chegue_na_requisicao_e_anuncia_o_desfecho(
    administradora, ines, correio_falso
):
    """FR-12537, FR-12544, SC-6104: a requisição adulterada não muda o destinatário."""
    servidor = correio_falso()

    resposta = administradora.post(
        MENSAGEM,
        {"destinatario": "terceiro@exemplo.test", "to": "terceiro@exemplo.test", "email": "x@y.z"},
    )

    assert resposta.status_code == 302 and resposta["Location"] == f"{PAGINA}?feito=mensagem"
    (recebida,) = servidor.mensagens
    assert recebida["para"] == ["ines@exemplo.test"]
    assert "terceiro@exemplo.test" not in recebida["conteudo"]
    html = _texto(administradora.get(resposta["Location"]))
    assert (
        '<p class="sucesso" role="status">O servidor de correio aceitou a mensagem de teste. '
        "Quando ela chegar, informe o recebimento.</p>"
    ) in html
    assert "Aceita pelo servidor em" in html
    assert MensagemDeTeste.objects.get().autor == ines


def test_a_mensagem_nao_aceita_e_anunciada_com_a_classe_da_recusa(administradora, correio_falso):
    """FR-12544, UX-3808: o desfecho é mostrado na hora, sem a resposta do servidor."""
    correio_falso(aceita_o_remetente=False)

    resposta = administradora.post(MENSAGEM)
    html = _texto(administradora.get(resposta["Location"]))

    assert (
        '<p class="aviso" role="status">O servidor de correio não aceitou a mensagem de teste: o '
        "servidor recusou o remetente.</p>"
    ) in html
    assert "gps-sentinela" not in html and "550" not in html


def test_as_tres_recusas_da_confirmacao_nao_oferecem_o_botao(
    administradora, ines, correio_falso, settings
):
    """FR-12538 a FR-12540: sem e-mail, sem correio que entregue, e no limite da hora."""
    # O correio da suíte não entrega mensagem a ninguém.
    sem_correio = administradora.get(MENSAGEM)
    assert sem_correio.status_code == 409
    assert "O correio deste ambiente não entrega mensagens." in _texto(sem_correio)
    assert "Enviar a mensagem de teste</button>" not in _texto(sem_correio)
    assert f'href="{PAGINA}">Voltar ao diagnóstico</a>' in _texto(sem_correio)
    assert administradora.post(MENSAGEM).status_code == 409

    correio_falso()
    for minutos in (50, 30, 10):
        estado.gravar_mensagem(ines, ha=timedelta(minutes=minutos))
    no_limite = administradora.get(MENSAGEM)
    assert no_limite.status_code == 429
    assert "As 3 mensagens de teste desta hora já foram enviadas." in _texto(no_limite)
    assert "Restam 0." in _limpo(_texto(no_limite))
    assert "Enviar a mensagem de teste</button>" not in _texto(no_limite)
    assert administradora.post(MENSAGEM).status_code == 429
    assert MensagemDeTeste.objects.count() == 3

    MensagemDeTeste.objects.all().delete()
    ines.email = ""
    ines.save(update_fields=["email"])
    sem_email = administradora.get(MENSAGEM)
    assert sem_email.status_code == 422
    assert "A sua entrada institucional não trouxe um endereço de e-mail." in _texto(sem_email)
    assert "Enviar a mensagem de teste</button>" not in _texto(sem_email)
    assert 'type="email"' not in _texto(sem_email) and '<input type="text"' not in _texto(sem_email)


def test_quem_pediu_informa_o_recebimento_e_a_pagina_anuncia(administradora, ines, settings):
    """FR-12547, FR-12548, UX-3808."""
    settings.EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
    mensagem = estado.gravar_mensagem(ines, ha=timedelta(hours=1))

    resposta = administradora.post(
        _recebimento(mensagem.id), {"recebimento": degraus.LIXO_ELETRONICO}
    )

    assert resposta.status_code == 302 and resposta["Location"] == f"{PAGINA}?feito=recebimento"
    html = _texto(administradora.get(resposta["Location"]))
    assert '<p class="sucesso" role="status">Recebimento registrado.</p>' in html
    assert "Quem pediu informou que a mensagem chegou ao lixo eletrônico" in html
    assert '<span class="situacao d-atencao">Atenção</span>' in _secao(html, "Correio")
    mensagem.refresh_from_db()
    assert mensagem.recebimento == degraus.LIXO_ELETRONICO


def test_as_recusas_do_recebimento(administradora, ines, provedor):
    """FR-12547: de outra pessoa é 403; a que não existe é 404; valor fora dos três, a página."""
    mensagem = estado.gravar_mensagem(ines)

    invalido = administradora.post(_recebimento(mensagem.id), {"recebimento": "talvez"})
    assert invalido.status_code == 422
    assert "Informe se a mensagem chegou" in _texto(invalido)
    assert (
        administradora.post(_recebimento(uuid.uuid4()), {"recebimento": "nao-chegou"}).status_code
        == 404
    )
    assert administradora.get(_recebimento(mensagem.id)).status_code == 405

    estado.administradora("bia", nome="Bia Institucional", email="bia@exemplo.test")
    administradora.logout()
    entrar(administradora, "bia", nome="Bia Institucional", email="bia@exemplo.test")
    de_outra = administradora.post(_recebimento(mensagem.id), {"recebimento": "caixa-de-entrada"})
    assert de_outra.status_code == 403
    mensagem.refresh_from_db()
    assert mensagem.recebimento == ""


# --- O relatório (história 5) --------------------------------------------------------------------


def test_o_relatorio_e_baixado_por_envio_como_anexo(administradora, ines):
    """FR-12551, FR-12555: POST, porque grava a emissão na trilha."""
    estado.gravar_execucao()
    html = _texto(administradora.get(PAGINA))
    assert f'<form method="post" action="{RELATORIO}">' in html
    assert "Baixar o relatório em PDF</button>" in html
    assert administradora.get(RELATORIO).status_code == 405

    resposta = administradora.post(RELATORIO)

    assert resposta.status_code == 200
    assert resposta["Content-Type"] == "application/pdf"
    assert re.fullmatch(
        r'attachment; filename="diagnostico-do-ambiente-\d{8}-\d{4}\.pdf"',
        resposta["Content-Disposition"],
    )
    assert resposta.content.startswith(b"%PDF-")
    assert "no-store" in resposta["Cache-Control"]
    evento = _da_trilha().get()
    assert evento.operation == "ambiente.relatorio_gerado"
    assert evento.actor_subject == ines.username


# --- O histórico (história 6) --------------------------------------------------------------------


def test_o_historico_diz_quando_o_que_quem_e_o_resultado(administradora, ines):
    """FR-12557, FR-12558, FR-12559: uma tabela curta, sem filtro nem exportação."""
    estado.gravar_execucao(origem=nomes.DO_COMANDO, quando=timezone.now() - timedelta(hours=3))
    estado.gravar_execucao(
        {"banco": nomes.FALHA},
        origem=nomes.DE_PESSOA,
        autor=ines,
        quando=timezone.now() - timedelta(hours=2),
    )
    estado.gravar_mensagem(ines, ha=timedelta(hours=1))

    html = _texto(administradora.get(PAGINA))
    secao = _secao(html, "Histórico")

    assert 'aria-label="Verificações completas, mudanças de veredito e mensagens de teste' in secao
    assert re.findall(r'<th scope="col">([^<]+)</th>', secao) == [
        "Quando",
        "O que",
        "Quem",
        "Resultado",
    ]
    linhas = [re.findall(r"<td>([^<]*)</td>", linha) for linha in secao.split("<tr>")[2:]]
    assert linhas == [
        ["Mensagem de teste", "Inês Institucional", "Aceita pelo servidor"],
        ["Verificação completa", "Inês Institucional", "Comprometido"],
        ["Verificação completa", "comando", "Pronto"],
    ]
    assert "<form" not in secao and "<select" not in secao and "exportar" not in secao.lower()


# --- A folha e a política de conteúdo ------------------------------------------------------------


def test_nada_de_estilo_nem_script_embutido_e_a_folha_e_a_da_tela(administradora, ines, settings):
    """UX-3811: a política de conteúdo recusa em silêncio o que vier embutido."""
    settings.EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
    estado.gravar_execucao({"rotina-despacho-dos-avisos": FALHA_DO_DESPACHO})
    estado.gravar_mensagem(ines)

    for rota in (PAGINA, MENSAGEM):
        html = _texto(administradora.get(rota))
        conteudo = html[html.index('<main id="conteudo"') :]
        assert "interface/telas/diagnostico-do-ambiente" in html
        assert " style=" not in conteudo and "<style" not in conteudo
        assert "<script" not in conteudo and " onclick=" not in conteudo
