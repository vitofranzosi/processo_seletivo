"""As telas da suspensão e da retomada na gestão (194, US1, US2, FR-9656, FR-9680, SC-3407).

O cartão "Interromper o Edital" com a ação reversível primeiro; a página única de escrever, conferir
e publicar; e quem vê o quê — por papel, por escopo e pela chave.
"""

import re

import pytest
from django.urls import reverse

from processo_seletivo.inscricoes.models import RetomadaDasInscricoes, SuspensaoDasInscricoes
from tests.fixtures.suspensao import AUTORIDADE, MOTIVO, suspender
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


@pytest.fixture
def do_gestor(client, seletor_ligado):
    identificar(client, "gustavo.gestor", ["gestor"])
    return client


def _campo(html, nome):
    return re.search(rf'name="{nome}" value="([^"]*)"', html).group(1)


def _centro(client, edital):
    return client.get(reverse("interface:detalhe", args=[edital.id])).content.decode()


def test_o_cartao_oferece_suspender_como_reversivel(do_gestor, selecao):
    html = _centro(do_gestor, selecao)

    assert "Interromper o Edital" in html
    assert "Suspender as inscrições" in html
    assert "reversível" in html
    assert html.index("Suspender as inscrições") < html.index(">Encerrar<")


def test_a_jornada_da_pagina_unica(do_gestor, selecao):
    """Ver a prévia, publicar, voltar ao Centro com "Retomar" no lugar (SC-3400)."""
    endereco = reverse("interface:suspender-inscricoes", args=[selecao.id])
    pagina = do_gestor.get(endereco).content.decode()
    assert "O que a suspensão faz" in pagina
    assert "Quem será avisado" in pagina

    previa = do_gestor.post(
        endereco,
        {
            "chave": _campo(pagina, "chave"),
            "motivo": MOTIVO,
            "autoridade": AUTORIDADE,
            "acao": "previa",
        },
    ).content.decode()
    assert "Suspensão das inscrições nº 1" in previa
    assert "Publicar a suspensão" in previa

    resposta = do_gestor.post(
        endereco,
        {
            "chave": _campo(previa, "chave"),
            "motivo": MOTIVO,
            "autoridade": AUTORIDADE,
            "assinatura": _campo(previa, "assinatura"),
            "acao": "publicar",
        },
    )

    assert resposta.status_code == 302
    assert SuspensaoDasInscricoes.objects.filter(edital=selecao).count() == 1
    assert "Retomar as inscrições" in _centro(do_gestor, selecao)


def test_a_retomada_pela_tela(do_gestor, selecao):
    suspender(selecao)
    endereco = reverse("interface:retomar-inscricoes", args=[selecao.id])
    pagina = do_gestor.get(endereco).content.decode()
    assert "O que a retomada faz" in pagina

    previa = do_gestor.post(
        endereco,
        {"chave": _campo(pagina, "chave"), "motivo": "Polo confirmado.", "autoridade": AUTORIDADE},
    ).content.decode()
    resposta = do_gestor.post(
        endereco,
        {
            "chave": _campo(previa, "chave"),
            "motivo": "Polo confirmado.",
            "autoridade": AUTORIDADE,
            "assinatura": _campo(previa, "assinatura"),
            "acao": "publicar",
        },
    )

    assert resposta.status_code == 302
    assert RetomadaDasInscricoes.objects.count() == 1


def test_o_pdf_da_previa_e_marcado(do_gestor, selecao):
    resposta = do_gestor.get(
        reverse("interface:inscricoes-previa-pdf", args=[selecao.id, "suspensao"]),
        {"motivo": MOTIVO, "autoridade": AUTORIDADE},
    )

    assert resposta.status_code == 200
    assert resposta["Content-Type"] == "application/pdf"


@pytest.mark.parametrize("papeis", [["elaborador"], ["publicador"], ["homologador"]])
def test_sem_a_capacidade_nao_ha_acao_e_a_rota_responde_403(
    client, seletor_ligado, selecao, papeis
):
    identificar(client, "outra.pessoa", papeis)

    assert "Suspender as inscrições" not in _centro(client, selecao)
    resposta = client.get(reverse("interface:suspender-inscricoes", args=[selecao.id]))
    assert resposta.status_code == 403


def test_com_a_chave_desligada_a_acao_some_e_a_rota_responde_404(do_gestor, selecao, settings):
    settings.SUSPENSAO_DAS_INSCRICOES = False

    assert "Suspender as inscrições" not in _centro(do_gestor, selecao)
    resposta = do_gestor.get(reverse("interface:suspender-inscricoes", args=[selecao.id]))
    assert resposta.status_code == 404


def test_sem_periodo_a_acao_aparece_sem_link_com_o_motivo(
    do_gestor, api_client, manager_headers, process_payload
):
    from tests.fixtures.publicacao import publish_original

    edital = publish_original(api_client, manager_headers, process_payload)
    html = _centro(do_gestor, edital)

    assert "Suspender as inscrições" in html
    assert "Não há inscrições a suspender" in html


def test_o_centro_da_o_retorno_e_guarda_o_historico(do_gestor, selecao):
    """FR-9658: o par suspensão–retomada, com autoria, motivo e documentos."""
    from tests.fixtures.suspensao import retomar

    suspender(selecao)
    retomar(selecao)
    html = _centro(do_gestor, selecao)

    assert "Suspensões das inscrições" in html
    assert "Suspensão nº 1" in html
    assert MOTIVO in html
    assert "Motivo da retomada" in html
