"""A página pública da seleção com as inscrições suspensas (194, FR-9640, FR-9650, FR-9693).

O cabeçalho diz "suspensas", sem "Faltam N dias"; "Edital e documentos" lista os dois documentos;
nada diz "prorrogado"; e desligar a chave não muda nada do que o público vê.
"""

import pytest
from django.urls import reverse

from tests.fixtures.suspensao import retomar, suspender

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


def _pagina(client, edital):
    return client.get(reverse("portal:selecao", args=[edital.id])).content.decode()


def test_o_cabecalho_diz_suspensas_e_nao_conta_dias(client, selecao):
    assert "Faltam" in _pagina(client, selecao)

    suspender(selecao)
    html = _pagina(client, selecao)

    assert "Inscrições suspensas desde" in html
    assert "Suspensa" in html
    assert "Faltam" not in html
    assert "Inscrições abertas" not in html
    assert "Suspensão das inscrições nº 1" in html


def test_o_documento_e_servido_pelos_bytes_gravados(client, selecao):
    suspender(selecao)
    from processo_seletivo.inscricoes.models import SuspensaoDasInscricoes

    resposta = client.get(reverse("portal:suspensao-documento", args=[selecao.id, 1]))

    assert resposta.status_code == 200
    assert resposta.content == bytes(SuspensaoDasInscricoes.objects.get().documento)
    # O nome do arquivo vai cru no cabeçalho: sem acento, como os vizinhos.
    # Abre no navegador, como o Edital e as Retificações da mesma lista; o nome, sem acento.
    assert resposta["Content-Disposition"] == 'inline; filename="Suspensao-das-inscricoes-1.pdf"'
    assert (
        client.get(reverse("portal:suspensao-documento", args=[selecao.id, 2])).status_code == 404
    )


def test_retomadas_a_pagina_volta_e_nada_diz_prorrogado(client, selecao):
    """FR-9654: a prorrogação compara conteúdos, e a retomada não muda conteúdo."""
    suspender(selecao)
    retomar(selecao)
    html = _pagina(client, selecao)

    assert "Inscrições abertas" in html
    assert "Faltam" in html
    assert "prorrogad" not in html.lower()
    assert "Retomada das inscrições nº 1" in html
    retomada = client.get(reverse("portal:retomada-documento", args=[selecao.id, 1]))
    assert retomada["Content-Disposition"].endswith('filename="Retomada-das-inscricoes-1.pdf"')


def test_a_vitrine_mostra_o_cartao_suspenso(client, selecao):
    suspender(selecao)

    html = client.get(reverse("portal:vitrine")).content.decode()

    assert "Suspensa" in html


def test_com_a_chave_desligada_a_pagina_continua_suspensa(client, selecao, settings):
    """FR-9693: a chave esconde as ações da gestão, e não o ato."""
    suspender(selecao)
    settings.SUSPENSAO_DAS_INSCRICOES = False

    assert "Inscrições suspensas desde" in _pagina(client, selecao)


def test_o_cronograma_nao_diz_acontecendo_agora_no_periodo_suspenso(client, selecao):
    """FR-9651, no essencial: a linha do período diz "Suspenso desde", e não "Acontecendo agora"."""
    suspender(selecao)
    html = _pagina(client, selecao)

    assert "Suspenso desde" in html
    linha_do_periodo = html.split('class="marco suspenso"')[1].split("</li>")[0]
    assert "Acontecendo agora" not in linha_do_periodo


def test_o_cabecalho_e_a_vitrine_dizem_a_hora(client, selecao):
    """FR-9650: quem tentou enviar no dia precisa saber se chegou antes da suspensão."""
    import re

    suspender(selecao)

    pagina = _pagina(client, selecao)
    vitrine = client.get(reverse("portal:vitrine")).content.decode()

    frase = r"Inscrições suspensas desde \d\d/\d\d/\d{4} às \d\dh\d\d\."
    assert re.search(frase, pagina)
    assert re.search(frase, vitrine)


def test_na_lista_o_documento_abre_como_os_vizinhos(client, selecao):
    """O item da lista leva ao mesmo arquivo que "Veja o documento", e abre (FR-039)."""
    suspender(selecao)
    endereco = reverse("portal:suspensao-documento", args=[selecao.id, 1])

    html = _pagina(client, selecao)

    assert f'<a href="{endereco}">Suspensão das inscrições nº 1' in html
    assert f'<a href="{endereco}" download' not in html
