"""O texto do aviso da convocação publicada (214, FR-11837 a FR-11840; CA-C6, CA-C7, CA-C9)."""

import re
from datetime import UTC, datetime
from html import unescape
from zoneinfo import ZoneInfo

import pytest

from processo_seletivo.avisos.domain import convocacao as texto
from processo_seletivo.convocacao.domain.prazo_apresentado import apresentar
from processo_seletivo.shared import correio

FUSO = ZoneInfo("America/Sao_Paulo")
AGORA = datetime(2026, 12, 23, 12, tzinfo=UTC)
LINK = "https://selecao.test/selecoes/inscricoes/0a4c1a52-0b0e-4b7e-9d3b-0f7f6d9f0a11/convocacao"
PASSO = texto.Passo("Enviar documentos", ("Ela pede documentos, que você envia por lá.",))
NADA = texto.Passo("Você não precisa fazer nada", ("A comissão registra.",), nada=True)


def prazo(dia=28):
    return apresentar(datetime(2026, 12, dia, 20, tzinfo=UTC), AGORA, FUSO)


def compor(**mudado):
    argumentos = {
        "instituicao": "Ifes",
        "assinatura": "Cefor/Ifes",
        "edital": "Edital 01/2026",
        "curso": "Pós em Informática",
        "processo": "Processo Seletivo 2026",
        "passo": PASSO,
        "prazo": prazo(),
        "link": LINK,
        "oficial": "A convocação oficial está publicada em site do Cefor, 23/12/2026.",
        "atendimento": "selecao@exemplo.test",
    }
    return texto.compor(**{**argumentos, **mudado})


def test_o_inicial_diz_o_que_fazer_ate_quando_e_onde():
    assunto, corpo = compor()
    assert assunto == "Ifes · Convocação no Edital 01/2026: prazo até 28/12"
    partes = [
        "Você tem uma convocação no Edital 01/2026, para Pós em Informática.",
        "Seu próximo passo: Enviar documentos.",
        "Prazo para atender: até segunda-feira, 28/12/2026, às 17h00.",
        LINK,
        "código de seis dígitos",
        "A convocação oficial está publicada em site do Cefor",
        "Este aviso não a substitui.",
        "fale com selecao@exemplo.test.",
    ]
    assert [corpo.index(p) for p in partes] == sorted(corpo.index(p) for p in partes)


def test_sem_canal_a_linha_do_atendimento_nao_aparece():
    """FR-6416 da `156`."""
    _, corpo = compor(atendimento="")
    assert "Em caso de dúvida" not in corpo and "\n\nCefor/Ifes — Seleções" in corpo


def test_nao_diz_de_onde_o_prazo_se_conta():
    """FR-11839, CA-C7."""
    _, corpo = compor()
    assert "contado" not in corpo and "a partir d" not in corpo


@pytest.mark.parametrize("correcao", [None, texto.Correcao("A mensagem enviada ontem", prazo(26))])
def test_nada_a_fazer_nao_fala_de_prazo(correcao):
    assunto, corpo = compor(passo=NADA, correcao=correcao)
    assert "prazo" not in (assunto + corpo).lower() and "28/12" not in assunto + corpo


def test_sem_vencimento_remete_ao_edital():
    assunto, corpo = compor(prazo=None)
    assert "prazo" not in assunto and "O prazo para atender é o que o Edital publica." in corpo


def test_a_correcao_diz_o_que_caiu_e_o_que_vale():
    """FR-11840."""
    correcao = texto.Correcao("A informação publicada em site do Cefor", prazo(26), ja_enviou=True)
    assunto, corpo = compor(correcao=correcao)
    assert assunto == "Ifes · Convocação corrigida no Edital 01/2026: prazo válido até 28/12"
    for frase in (
        "foi corrigida. Vale o que está nesta mensagem.",
        "A informação publicada em site do Cefor não vale mais.",
        "O prazo anterior era até 26/12/2026, às 17h00.",
        "O que você já enviou continua valendo.",
        "Prazo válido para atender: até segunda-feira",
    ):
        assert frase in corpo


def test_a_correcao_com_documento_devolvido_manda_apresentar_de_novo():
    """213: "continua valendo", sozinho, deixaria parado quem teve documento recusado."""
    correcao = texto.Correcao("A mensagem enviada ontem", ja_enviou=True, devolvido=True)
    _, corpo = compor(correcao=correcao)
    assert "menos o que a comissão devolveu: esse precisa ser apresentado de novo" in corpo
    assert texto.O_JA_ENVIADO_VALE not in corpo


def test_chave_no_texto_da_comissao_nao_vira_variavel():
    """O despacho resolve variáveis no envio: a orientação com chave sairia trocada."""
    from processo_seletivo.avisos.domain.mensagem import para_a_pessoa

    assunto, corpo = compor(passo=texto.Passo("Levar {nome_do_candidato}", ()))
    _, enviado = para_a_pessoa(assunto=assunto, corpo=corpo, nome_do_candidato="Marina")
    assert "Levar {nome_do_candidato}." in enviado and "Marina" not in enviado


def test_o_html_diz_o_mesmo_e_destaca_o_prazo():
    """CA-C9: nenhuma linha do texto falta no HTML, e o link vira o botão da convocação."""
    assunto, corpo = compor()
    html = correio.html_do_aviso(assunto=assunto, corpo=corpo)
    sem_links = re.sub(r"</?a\b[^>]*>", "", html)
    lido = re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", " ", sem_links)))
    for linha in corpo.split("\n"):
        if linha.strip() and linha != "—" and LINK not in linha:
            assert re.sub(r"\s+", " ", linha) in lido, linha
    assert "Abrir minha convocação" in lido and LINK in html
    assert re.search(r"<strong>até segunda-feira, 28/12/2026, às 17h00\.</strong>", html)
