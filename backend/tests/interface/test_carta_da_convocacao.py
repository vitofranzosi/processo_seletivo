"""A carta da convocação (231): da conferência ao e-mail, e o painel no portal."""

import re

import pytest
from django.core import mail

from processo_seletivo.auditoria.models import IdempotencyRecord, RegistroAuditoria
from processo_seletivo.avisos.application.despacho import despachar
from processo_seletivo.avisos.models import Aviso
from processo_seletivo.convocacao.application import fluxo
from processo_seletivo.convocacao.application.avisar import carta_de
from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.convocacao.models import Convocacao, PublicacaoDeConvocados
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.portal.desfecho import titulo_do_painel
from processo_seletivo.publicacoes.domain.vocabulario_da_regra import (
    FORMA_POR_MENSAGEM_INDIVIDUAL,
)
from processo_seletivo.shared import correio
from tests.fixtures import jornada_do_convocado as jornada
from tests.fixtures.autoridades import AUTORIDADE_DO_RESULTADO
from tests.interface.conftest import identificar
from tests.interface.test_conferencia_da_convocacao_215 import (
    NO_GPS,
    abrir,
    confirmar,
    montar,  # noqa: F401 — a fixture desta tela
)
from tests.interface.test_portal_convocacao import _main

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

POLITICA = "Content-Security-Policy"
ASSINADA = {**NO_GPS, "autoridade": str(AUTORIDADE_DO_RESULTADO)}


def corpo_na_conferencia(resposta):
    achado = re.search(r'<pre class="texto-do-aviso">(.*?)</pre>', resposta.content.decode(), re.S)
    return achado.group(1)


# --- O e-mail -------------------------------------------------------------------------------------


def test_a_carta_sai_assinada_por_quem_assina_a_publicacao(client, montar):  # noqa: F811
    """US1, FR-13300 a FR-13303: e a conferência mostrou o texto que saiu (FR-13320)."""
    conferencia = abrir(client, montar(), **ASSINADA)
    lido = corpo_na_conferencia(conferencia)
    confirmar(client, _edital(), conferencia, **NO_GPS)

    ato, aviso = PublicacaoDeConvocados.objects.get(), Aviso.objects.get()
    pessoa = Inscricao.objects.get(id=Convocacao.objects.get().inscricao_id)
    primeiro, *sobrenome = pessoa.nome.split()
    assert aviso.corpo.startswith(f"{primeiro},\n\nParabéns!\n\n")
    assert f"\n{ato.signatario_nome}\n{ato.signatario_cargo}\n" in aviso.corpo
    assert pessoa.nome not in aviso.corpo and pessoa.protocolo not in aviso.corpo
    assert sobrenome, "sem sobrenome o caso não prova que ele fica de fora"

    # Só o que nasce com o ato, ou é de cada pessoa, difere do que se conferiu.
    def comum(texto):
        texto = re.sub(r"^.*?,\n", "", texto, count=1)
        texto = re.sub(r"https?://\S+", "‹link›", texto)
        return re.sub(r"A convocação oficial é [^\n]+", "", texto)

    assert comum(lido) == comum(aviso.corpo)

    despachar()
    (mensagem,) = mail.outbox
    ((html, _),) = mensagem.alternatives
    assert correio.ESTILOS["carta-titulo"] in html and ato.signatario_nome in html


def _edital():
    from processo_seletivo.processos.models import Edital

    return Edital.objects.get()


def test_por_mensagem_individual_a_carta_e_assinada_pela_unidade(client, montar):  # noqa: F811
    """EC-2, D-003."""
    conferencia = abrir(client, montar(FORMA_POR_MENSAGEM_INDIVIDUAL))
    confirmar(client, _edital(), conferencia)
    (mensagem,) = mail.outbox
    pessoa = Inscricao.objects.get(id=Convocacao.objects.get().inscricao_id)
    assert f"\n{pessoa.nome.split()[0]},\n\nParabéns!" in mensagem.body
    assert "Mais uma vez, parabéns.\n\nCefor/Ifes — Seleções\n" in mensagem.body


@pytest.mark.parametrize(
    ("especie", "seguinte"), [(nomes.VAGA_INICIAL, False), (nomes.SUPLENCIA, True)]
)
def test_a_especie_decide_a_carta_e_o_painel(especie, seguinte):
    carta = carta_de(especie, conteudo={}, nome="Ana Ribeiro", assina=None)
    assert carta.seguinte is seguinte
    comeco = "Chegou a sua vez, Ana!" if seguinte else "Parabéns, Ana!"
    assert titulo_do_painel(especie, nome="Ana Ribeiro") == f"{comeco} Você tem uma convocação."


def test_para_regularizar_nao_ha_carta_nem_painel():
    assert carta_de(nomes.PARA_REGULARIZAR, conteudo={}, nome="Ana", assina=None) is None
    assert titulo_do_painel(nomes.PARA_REGULARIZAR, nome="Ana") == ""


# --- A prévia -------------------------------------------------------------------------------------


@pytest.mark.parametrize("forma", ["PUBLICATION", FORMA_POR_MENSAGEM_INDIVIDUAL])
def test_o_email_como_ele_chega_nao_grava_nada(client, montar, forma):  # noqa: F811
    """FR-13321: só a mensagem, com a política dela, e o que estava preenchido."""
    edital = montar(forma)
    antes = (RegistroAuditoria.objects.count(), IdempotencyRecord.objects.count())
    pagina = abrir(client, edital, **ASSINADA)
    assert 'name="ver_o_email"' in pagina.content.decode()
    resposta = abrir(client, edital, **ASSINADA, ver_o_email="0")
    html = resposta.content.decode()

    assert resposta.status_code == 200 and "<form" not in html and "<script" not in html
    assert correio.ESTILOS["carta-titulo"] in html and "[primeiro nome]," in html
    assert "default-src 'none'" in resposta[POLITICA]
    assert "no-store" in resposta["Cache-Control"]
    assert "Content-Security-Policy" in pagina and "unsafe-inline" not in pagina[POLITICA]
    assert not Convocacao.objects.exists() and not Aviso.objects.exists() and not mail.outbox
    assert (RegistroAuditoria.objects.count(), IdempotencyRecord.objects.count()) == antes
    assert abrir(client, edital, ver_o_email="9").status_code == 404

    identificar(client, "x", ["elaborador"])
    assert abrir(client, edital, ver_o_email="0").status_code in (403, 404)


def test_com_os_avisos_desligados_nao_ha_email_para_ler(client, montar, settings):  # noqa: F811
    settings.AVISOS_AOS_CANDIDATOS = False
    assert "Ler o e-mail" not in abrir(client, montar(), **ASSINADA).content.decode()


def test_a_falha_da_previa_nao_impede_de_convocar(client, montar, monkeypatch):  # noqa: F811
    """O e-mail que não se compõe some da conferência, e a conferência continua."""
    monkeypatch.setattr(fluxo, "previa_dos_avisos", lambda **k: 1 / 0)
    pagina = abrir(client, montar(), **ASSINADA).content.decode()
    assert "Ler o e-mail" not in pagina and 'value="confirmar"' in pagina


# --- O painel ------------------------------------------------------------------------------------


@pytest.fixture
def fx(gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    return jornada.Montagem(gestor, api_client, manager_headers, process_payload)


def test_o_painel_abre_a_pagina_e_o_prazo_vem_logo_abaixo(client, fx):
    """FR-13310, FR-13312."""
    pagina = _main(client, jornada.montar("C1", fx))
    marcas = (
        "painel-da-convocacao",
        'id="titulo-da-chamada"',
        "motivo-da-chamada",
        "data-do-prazo",
    )
    posicoes = [pagina.index(marca) for marca in marcas]
    assert posicoes == sorted(posicoes) and pagina.count("<h1") == 1
    assert pagina.count('class="motivo-da-chamada"') == 1


@pytest.mark.parametrize("letra", ["F", "E", "G", "I2", "K"])
def test_sem_painel_depois_de_responder_vencida_com_resultado_ou_nao_comunicada(client, fx, letra):
    """FR-13311."""
    assert "painel-da-convocacao" not in _main(client, jornada.montar(letra, fx))


def test_a_convocacao_corrigida_nao_tem_painel(client, fx, gestor):
    from tests.integration.convocacao.test_correcao_da_convocacao import corrigir

    cenario = jornada.montar("A", fx)
    corrigir(cenario.edital, gestor, cenario.convocacao, chave="231-corrigida")
    assert "painel-da-convocacao" not in _main(client, cenario)


def test_a_vaga_confirmada_tem_painel_com_a_noticia(client, fx):
    """FR-14301 da `241`: é o resultado que a pessoa esperava, e o painel sumia nele."""
    pagina = _main(client, jornada.montar("I1", fx))
    assert "painel-da-convocacao" in pagina and pagina.count("<h1") == 1
    assert "Sua vaga está confirmada." in pagina
    assert pagina.count('class="motivo-da-chamada"') == 1
    assert "A comissão confirmou a sua vaga em" in pagina
    # Por que ela foi chamada continua na página, com os dados do ato (FR-6442 da `156`).
    assert "chamou você" in pagina.split('id="sobre-esta-convocacao"')[1]
