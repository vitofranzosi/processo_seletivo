"""A apresentação das mensagens de e-mail: a moldura comum, o estilo em linha e o que o HTML diz.

**A regra que importa é a última**: o HTML não diz nada que o texto puro não diga. Ele acrescenta só
a identificação institucional do cabeçalho e o rótulo do botão — e o endereço do botão vem, por
extenso, logo abaixo dele. É o que permite melhorar a apresentação sem mexer no que a mensagem
comunica, e é a regra que a convocação já cumpria frase a frase (SC-1159 da `121`).

Sem banco: as composições recebem a identificação pronta, e nenhum caso aqui envia mensagem.
"""

import html as html_lib
import re
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from processo_seletivo.avisos.domain import convocacao as da_convocacao
from processo_seletivo.avisos.domain import mensagem as aviso
from processo_seletivo.avisos.domain import pendencia
from processo_seletivo.avisos.domain.modelos_iniciais import MODELOS_INICIAIS
from processo_seletivo.convocacao.application import comunicar
from processo_seletivo.convocacao.domain.mensagem import (
    CARTA,
    CORRECAO,
    INICIAL,
    Citada,
    EscolhaDaMensagem,
)
from processo_seletivo.convocacao.domain.prazo_apresentado import apresentar
from processo_seletivo.identidade.application import mensagem as acesso
from processo_seletivo.identidade.models import DesafioDeAcesso
from processo_seletivo.inscricoes.application import mensagem as inscricao
from processo_seletivo.shared import correio
from processo_seletivo.unidades.application.identificacao import Identificacao

RAIZ = Path(__file__).resolve().parents[2] / "processo_seletivo"
FUSO = ZoneInfo("America/Sao_Paulo")
AGORA = datetime(2026, 11, 13, 10, 0, tzinfo=FUSO)
VENCIMENTO = datetime(2026, 11, 19, 17, 0, tzinfo=FUSO)
PORTAL = "https://selecoes.exemplo.test/selecoes/"
LINK = PORTAL + "inscricoes/7f3c0e2a-1b2c-4d5e-8f90-123456789abc/convocacao"
PUBLICACAO = PORTAL + "convocados/1f0c7a52-3b1e-4c7e-9d3b-0f7f6d9f0a11"
CANAL = "selecao@exemplo.test"
CEFOR = Identificacao(sigla="Cefor", atendimento=CANAL)
TITULO_LONGO = "Curso de Pós-Graduação Lato Sensu em Práticas Pedagógicas Inclusivas " * 3


# --- As mensagens, com dados fictícios ------------------------------------------------------------


def _comprovante(**trocas):
    return inscricao.compor_comprovante(
        {
            "protocolo": "2026-0042-7731",
            "verificacao": "K7Q2-9XPA",
            "selecao": "Especialização em Docência\nEdital 72/2026",
            "edital": "72/2026",
            "perfil": "Professores da rede pública",
            "modalidade": "Ampla concorrência",
            "quando": "13/11/2026 às 10:02",
            "documentos": [
                {"requisito": "Documento de identidade", "arquivo": "rg.pdf"},
                {"requisito": "Diploma", "arquivo": "diploma.pdf"},
            ],
            "endereco": PORTAL,
            "assinatura": "Cefor/Ifes",
            **trocas,
        }
    )


def _convocacao(
    variante="documento_e_requerimento",
    *,
    modelo=INICIAL,
    vencimento=VENCIMENTO,
    processo="Especialização em Docência",
    unidade="Cefor",
    assinatura="Cefor/Ifes",
    seguinte=False,
    **mais,
):
    citada = (
        Citada(enviado_em=AGORA - timedelta(days=2), vencimento=VENCIMENTO - timedelta(days=3))
        if modelo == CORRECAO
        else None
    )
    html, assunto, texto = comunicar._renderizar(
        *comunicar._modelos(modelo),
        {
            "edital": "Edital 72/2026",
            "processo": processo,
            "vencimento": vencimento,
            "enviado_em": AGORA,
            "link": LINK,
            "escolha": EscolhaDaMensagem(modelo, variante, citada=citada, seguinte=seguinte),
            "requerimento_exigido": True,
            "atendimento": CANAL,
            "assinatura": assinatura,
            "unidade": unidade,
            **mais,
        },
    )
    return correio.Mensagem(assunto, texto, html)


def _aviso_da_convocacao(**carta):
    """O aviso da convocação publicada, na forma de carta (231)."""
    assunto, corpo = da_convocacao.compor(
        instituicao="Ifes",
        assinatura="Cefor/Ifes",
        edital="Edital 72/2026",
        curso=TITULO_LONGO.strip(),
        processo="Processo Seletivo 2027/1",
        passo=da_convocacao.Passo("Entregar os documentos pessoalmente", ("Onde: Sala 12",)),
        prazo=apresentar(VENCIMENTO, AGORA, FUSO),
        link=LINK,
        oficial=f"A convocação oficial é a 1ª publicação de convocados: {PUBLICACAO}",
        atendimento=CANAL,
        carta=da_convocacao.Carta(primeiro_nome="Ana", **carta),
    )
    html = correio.html_do_aviso(assunto=assunto, corpo=corpo, e_convocacao=True)
    return correio.Mensagem(assunto, corpo, html)


def _aviso(indice=0, origem="RESULTADO"):
    _, assunto, corpo = MODELOS_INICIAIS[indice]
    congelado = aviso.congelar(
        assunto=assunto,
        corpo=corpo,
        valores={
            "data_da_publicacao": "13/11/2026",
            "natureza_do_resultado": "preliminar",
            "etapa": "Análise documental",
            "perfil": "Perfil Professores",
            "edital": "Edital 72/2026",
            "area_do_candidato": PORTAL + "inscricoes/",
        },
        origem=origem,
        destino=PORTAL + "editais/72-2026/",
        atendimento=CANAL,
        assinatura="Cefor/Ifes",
    )
    assunto, texto = aviso.para_a_pessoa(
        assunto=congelado[0], corpo=congelado[1], nome_do_candidato="Maria"
    )
    return correio.Mensagem(assunto, texto, correio.html_do_aviso(assunto=assunto, corpo=texto))


def _pendencia(prazo=True):
    assunto, texto = pendencia.compor(
        instituicao="Ifes",
        edital="Edital 72/2026",
        pendentes=[pendencia.Pendente("Comprovante", False), pendencia.Pendente("Laudo", True)],
        prazo=apresentar(VENCIMENTO, AGORA, FUSO) if prazo else None,
        link=LINK,
        atendimento=CANAL,
        assinatura="Cefor/Ifes",
    )
    assunto, texto = aviso.para_a_pessoa(assunto=assunto, corpo=texto, nome_do_candidato="Maria")
    return correio.Mensagem(
        assunto, texto, correio.html_do_aviso(assunto=assunto, corpo=texto, estado="pendencia")
    )


MENSAGENS = {
    "codigo": lambda: acesso.compor_codigo(codigo="482913", identificacao_da_implantacao=CEFOR),
    "codigo-so-o-ifes": lambda: acesso.compor_codigo(
        codigo="482913", identificacao_da_implantacao=Identificacao()
    ),
    "vinculo": lambda: acesso.compor_codigo(
        codigo="482913",
        identificacao_da_implantacao=CEFOR,
        finalidade=DesafioDeAcesso.Finalidade.ADICIONAR_CREDENCIAL,
    ),
    "mudanca": lambda: acesso.compor_mudanca(
        endereco="outra@exemplo.test",
        acao="adicionado",
        atendimento=CANAL,
        identificacao_da_implantacao=CEFOR,
    ),
    "comprovante": _comprovante,
    "comprovante-sem-documento-titulo-longo": lambda: _comprovante(
        documentos=[], selecao=f"{TITULO_LONGO}\nEdital 105/2026"
    ),
    "convocacao": _convocacao,
    "convocacao-sem-prazo-sem-unidade": lambda: _convocacao(
        "nenhum", vencimento=None, processo=TITULO_LONGO, unidade="", assinatura="Ifes"
    ),
    "correcao": lambda: _convocacao("so_documento", modelo=CORRECAO),
    "carta": lambda: _convocacao(modelo=CARTA, vaga="Pós em Docência", nome="Ana"),
    "carta-seguinte-sem-vaga": lambda: _convocacao(
        "nenhum", modelo=CARTA, seguinte=True, vencimento=None, processo=TITULO_LONGO
    ),
    "aviso-carta": lambda: _aviso_da_convocacao(assina=("Helena Prado", "Diretora-Geral")),
    "aviso-carta-seguinte": lambda: _aviso_da_convocacao(seguinte=True, requerimento=True),
    "aviso-resultado": _aviso,
    "aviso-chamada": lambda: _aviso(2, origem="CHAMADA"),
    "pendencia": _pendencia,
    "pendencia-sem-prazo": lambda: _pendencia(prazo=False),
}

ROTULOS_DE_BOTAO = {
    "Ver meu comprovante",
    "Acessar minha convocação",
    *correio.ROTULOS_DAS_ROTAS.values(),
}


def normalizar(texto):
    return " ".join(html_lib.unescape(texto).split())


def trechos_visiveis(html):
    """Cada trecho de texto entre marcas do corpo, sem o preheader, o cabeçalho e os botões."""
    corpo = re.search(r"<body>(.*)</body>", html, re.S).group(1)
    corpo = re.sub(r"<!--.*?-->", " ", corpo, flags=re.S)
    for trecho in re.split(r"<[^>]+>", corpo):
        trecho = normalizar(trecho)
        if trecho:
            yield trecho


# --- O HTML não diz nada que o texto não diga -----------------------------------------------------


@pytest.mark.parametrize("nome", MENSAGENS)
def test_o_html_nao_diz_nada_que_o_texto_nao_diga(nome):
    mensagem = MENSAGENS[nome]()
    texto = normalizar(mensagem.assunto + " " + mensagem.texto)
    moldura = {"Instituto Federal do Espírito Santo", "Seleções", "Cefor · Seleções"}

    sobrando = [
        trecho
        for trecho in trechos_visiveis(mensagem.html)
        if trecho not in texto and trecho not in moldura and trecho not in ROTULOS_DE_BOTAO
    ]

    assert sobrando == [], f"{nome}: o HTML diz o que o texto não diz"


@pytest.mark.parametrize("nome", MENSAGENS)
def test_a_mensagem_e_de_e_mail_e_nao_de_pagina(nome):
    """Estilo em linha, sem classe sobrando, sem script, imagem, folha ou fonte de fora."""
    html = MENSAGENS[nome]().html

    assert "class=" not in html, "classe que o cliente de e-mail ignoraria"
    assert 'style="' in html
    for proibido in ("<script", "<style", "<link", "<img", "src=", "@import", "javascript:"):
        assert proibido not in html.lower(), proibido
    assert '<meta name="viewport"' in html and 'lang="pt-BR"' in html
    assert "max-width:600px" in html, "o cartão é fluido até 600 px"
    assert '<!--[if mso]><table role="presentation" width="600"' in html


@pytest.mark.parametrize("nome", MENSAGENS)
def test_todo_endereco_e_do_portal_ou_o_canal(nome):
    """Nenhum rastreio, nenhum serviço de terceiro: só o portal, e o canal da comissão."""
    mensagem = MENSAGENS[nome]()
    for endereco in re.findall(r'href="([^"]+)"', mensagem.html):
        assert endereco.startswith(PORTAL) or endereco == f"mailto:{CANAL}", endereco
        assert endereco.replace("&amp;", "&") in mensagem.texto or endereco.startswith("mailto:")


@pytest.mark.parametrize("nome", MENSAGENS)
def test_o_texto_puro_termina_na_assinatura(nome):
    texto = MENSAGENS[nome]().texto
    assert texto.rstrip().endswith(
        "Esta mensagem é automática; não responda."
    ) or texto.rstrip().endswith(
        "Você a recebe porque tem uma convocação num processo seletivo em que se inscreveu."
    )


@pytest.mark.parametrize("nome", ["codigo", "codigo-so-o-ifes", "vinculo"])
def test_o_codigo_nao_leva_link_nem_vai_ao_preheader(nome):
    """P-001 da `010`: nenhum link autentica; e o código não aparece na notificação do celular."""
    mensagem = MENSAGENS[nome]()
    assert "href=" not in mensagem.html
    assert "http" not in mensagem.html + mensagem.texto
    preheader = re.search(r'<div style="display:none[^"]*">(.*?)</div>', mensagem.html, re.S)
    assert preheader and "482913" not in preheader.group(1)
    assert re.search(r"\b(\d{6})\b", mensagem.texto).group(1) == "482913"


def test_a_implantacao_com_varias_unidades_nao_escolhe_uma():
    mensagem = MENSAGENS["codigo-so-o-ifes"]()
    assert mensagem.assunto == "Seu código de acesso — Seleções Ifes"
    assert "Cefor" not in mensagem.html + mensagem.texto
    assert "\nIfes — Seleções\n" in mensagem.texto


def test_o_comprovante_escapa_o_que_a_pessoa_escreveu():
    """O nome do arquivo é da pessoa: no HTML ele é texto, e nunca marcação."""
    mensagem = _comprovante(
        documentos=[{"requisito": "RG", "arquivo": '<img src=x onerror=alert(1)> "a".pdf'}]
    )
    assert "<img" not in mensagem.html
    assert "&lt;img src=x onerror=alert(1)&gt;" in mensagem.html
    assert '<img src=x onerror=alert(1)> "a".pdf' in mensagem.texto


def test_o_comprovante_nao_leva_cpf_nem_telefone_e_guarda_o_que_os_testes_guardam():
    texto = _comprovante().texto
    for frase in (
        "Código de verificação:",
        "Perfil de vaga:",
        # A ressalva de que enviar não é ser aceito, sem a palavra do deferimento (181, FR-8354).
        "Enviada não quer dizer aceita",
        "código de acesso a cada entrada",
    ):
        assert frase in texto
    assert "CPF" not in texto


def test_o_comprovante_sem_modalidade_nao_anuncia_concorrencia_vazia():
    """No Edital sem cotas nada foi perguntado, e "Concorrência:" saía sem valor (181).

    A tela do comprovante e o PDF já omitiam a linha; o e-mail não.
    """
    sem = _comprovante(modalidade="")

    assert "Concorrência" not in sem.texto
    assert "Concorrência" not in sem.html
    assert "Perfil de vaga: Professores da rede pública\nEnviada em 13/11/2026" in sem.texto
    assert "Concorrência: Ampla concorrência\nEnviada em" in _comprovante().texto


def test_o_assunto_do_comprovante_diz_enviada_e_o_edital():
    """181, FR-8353: sem o Edital, o assunto não fica com um buraco."""
    assert _comprovante().assunto == "Sua inscrição foi enviada — Edital 72/2026"
    assert _comprovante(edital="").assunto == "Sua inscrição foi enviada"


def test_a_convocacao_tem_um_endereco_so_e_o_prazo_no_preheader():
    mensagem = _convocacao()
    assert re.findall(r'href="([^"]+)"', mensagem.html) == [LINK]
    preheader = re.search(r'<div style="display:none[^"]*">(.*?)</div>', mensagem.html, re.S)
    assert normalizar(preheader.group(1)) in normalizar(mensagem.texto)
    assert "19/11/2026" in preheader.group(1)


# --- O aviso: o texto congelado em blocos ---------------------------------------------------------


def test_o_aviso_da_pendencia_vira_lista_botao_e_nota():
    mensagem = _pendencia()
    assert "<ul" in mensagem.html and mensagem.html.count("<li") == 2
    assert ">Abrir minha convocação</a>" in mensagem.html
    assert re.findall(r'href="([^"]+)"', mensagem.html)[0] == LINK
    nota = "Este aviso não é a convocação e não altera o seu prazo."
    assert nota in mensagem.html
    assert "Cefor/Ifes — Seleções" in mensagem.html
    assert correio.ESTILOS["destaque-pendencia"] in mensagem.html


def test_o_endereco_fora_do_portal_nao_vira_botao():
    blocos = correio.blocos_do_aviso("Veja o Edital em https://www.ifes.edu.br/editais")["blocos"]
    assert [bloco.tipo for bloco in blocos] == ["texto"]


def test_o_endereco_no_meio_da_frase_nao_vira_botao():
    blocos = correio.blocos_do_aviso(f"Acesse {PORTAL}inscricoes/ e confira a situação.")
    assert [bloco.tipo for bloco in blocos["blocos"]] == ["texto"]


def test_o_texto_sem_rodape_nao_ganha_rodape():
    partes = correio.blocos_do_aviso("Olá.\n\nUm aviso sem a linha do rodapé.")
    assert partes["nota"] == [] and partes["assinatura"] == []
    assert len(partes["blocos"]) == 2


def test_o_rodape_do_aviso_de_resultado_fica_num_quadro():
    mensagem = _aviso()
    assert "Este aviso não substitui a publicação." in mensagem.html
    assert correio.ESTILOS["destaque-informacao"] in mensagem.html
    assert ">Entrar na área do candidato</a>" in mensagem.html


def test_o_preheader_pula_a_saudacao():
    blocos = correio.blocos_do_aviso(_aviso().texto)["blocos"]
    assert correio.resumo_para_o_preheader(blocos).startswith("Foi publicado em 13/11/2026")


@pytest.mark.parametrize(
    ("assinatura", "unidade"),
    [
        (["Cefor/Ifes — Seleções", "Esta mensagem é automática."], "Cefor"),
        (["O caminho até a sua vaga.", "Cefor/Ifes — Seleções"], "Cefor"),
        (["Ifes — Seleções"], ""),
        ([], ""),
    ],
)
def test_a_unidade_do_cabecalho_vem_da_assinatura(assinatura, unidade):
    assert correio.unidade_da_assinatura(assinatura) == unidade


# --- O estilo em linha ----------------------------------------------------------------------------


def test_classe_sem_estilo_e_erro_e_nao_silencio():
    with pytest.raises(ValueError, match="classe sem estilo"):
        correio.estilizar('<p class="texto inventada">x</p>')


def test_a_classe_vira_estilo_na_ordem_e_o_texto_escapado_fica_como_esta():
    saida = correio.estilizar('<p class="texto fim">a class=&quot;texto&quot; b</p>')
    assert saida.startswith('<p style="' + correio.ESTILOS["texto"] + correio.ESTILOS["fim"])
    assert "a class=&quot;texto&quot; b" in saida


def test_todo_estado_tem_destaque_com_contraste_de_borda():
    for estado in correio.ESTADOS:
        assert f"destaque-{estado}" in correio.ESTILOS


MODELOS_DE_MENSAGEM = sorted(
    [
        *RAIZ.glob("*/templates/*/mensagem/*.html"),
        *RAIZ.glob("shared/templates/correio/*.html"),
    ]
)


@pytest.mark.parametrize("modelo", MODELOS_DE_MENSAGEM, ids=lambda p: p.name)
def test_toda_classe_dos_modelos_tem_estilo(modelo):
    """O par da regra da gestão — classe citada exige regra na folha —, para o e-mail."""
    fonte = re.sub(r"\{% comment %\}.*?\{% endcomment %\}", "", modelo.read_text(), flags=re.S)
    for atributo in re.findall(r'\sclass="([^"]*)"', fonte):
        for classe in re.sub(r"\{\{.*?\}\}|\{%.*?%\}", " ", atributo).split():
            if classe.endswith("-"):
                continue  # "destaque-{{ estado }}": o estado é conferido acima
            assert classe in correio.ESTILOS, f"{modelo.name}: {classe}"


def test_os_modelos_cobrem_as_cinco_situacoes():
    nomes = {modelo.name for modelo in MODELOS_DE_MENSAGEM}
    assert {"codigo.html", "vinculo.html", "mudanca.html", "comprovante.html"} <= nomes
    assert {"inicial.html", "correcao.html", "aviso.html", "base.html"} <= nomes


@pytest.mark.parametrize("nome", ["convocacao", "correcao"])
def test_o_codigo_de_entrada_e_futuro_e_nao_ja_enviado(nome):
    """O código só sai quando a pessoa o pede (o quadro de segurança diz isso na mesma mensagem).

    "que enviamos numa mensagem separada" mandava procurar na caixa um código que ainda não existe —
    e quem procura e não acha desconfia da própria convocação. A FR-3883 da `121` fixa só *"numa
    mensagem separada"*; o tempo do verbo é o do fato.
    """
    mensagem = MENSAGENS[nome]()
    for parte in (mensagem.texto, mensagem.html):
        assert "código de seis dígitos que enviaremos numa mensagem separada." in parte
        assert "que enviamos numa mensagem separada" not in parte


#: As formas que diziam o gênero de quem lê. "área do candidato" fica: é o nome da área no portal.
MASCULINO_GENERICO = re.compile(r"\b(convocado|inscrito|aprovado|classificado|dele)\b", re.I)


@pytest.mark.parametrize("nome", MENSAGENS)
def test_a_mensagem_nao_presume_o_genero_de_quem_le(nome):
    """O e-mail vai a uma pessoa, e o sistema não sabe — nem precisa saber — o gênero dela.

    O título da convocação dizia *"Você foi convocado"*, o rodapé *"porque foi convocado"*, e o
    código de vínculo *"a conta dele"*. As formas novas não perdem sentido: *"Você tem uma
    convocação"* e *"entrar na própria conta"*.
    """
    mensagem = MENSAGENS[nome]()
    for parte in (mensagem.assunto, mensagem.texto, mensagem.html):
        assert not MASCULINO_GENERICO.findall(parte.replace("área do candidato", ""))
