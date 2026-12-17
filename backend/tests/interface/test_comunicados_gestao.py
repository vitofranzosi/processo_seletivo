"""As telas dos comunicados na gestão: a jornada da página única e as superfícies (192).

Escrever, guardar e ver a prévia, publicar sem sair da página, voltar ao Centro com o retorno
(UX-1206); o cartão "Documentos publicados" com os três mais recentes e o total (FR-9466); a página
dos comunicados (FR-9467); o detalhe (FR-9468); e as telas no Edital encerrado e no cancelado.
"""

import re

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from processo_seletivo.comunicados.models import Comunicado, RascunhoDeComunicado
from processo_seletivo.processos.models import Edital
from tests.fixtures.autoridades import AUTORIDADE_DA_SUITE
from tests.fixtures.publicacao import publish_original
from tests.integration.comunicados.conftest import publicar_comunicado
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

AUTORIDADE = str(AUTORIDADE_DA_SUITE)


@pytest.fixture
def publicado(api_client, manager_headers, process_payload):
    return publish_original(api_client, manager_headers, process_payload)


@pytest.fixture
def quem_publica(client, seletor_ligado):
    identificar(client, "carla.publicadora", ["elaborador", "publicador"])
    return client


def _ambos():
    from tests.conftest import ator_institucional

    return ator_institucional("carla.publicadora", "comunicado:elaborar", "comunicado:publicar")


def _campo(html, nome):
    return re.search(rf'name="{nome}" value="([^"]*)"', html).group(1)


def test_a_jornada_da_pagina_unica(quem_publica, publicado):
    """Novo comunicado → guardar e ver a prévia → publicar, e o retorno no Centro (SC-3200)."""
    client = quem_publica
    centro = client.get(reverse("interface:detalhe", args=[publicado.id])).content.decode()
    assert "Novo comunicado" in centro
    chave = _campo(centro.split("comunicados/novo")[1], "chave")
    resposta = client.post(
        reverse("interface:comunicado-novo", args=[publicado.id]), {"chave": chave}
    )
    assert resposta.status_code == 302
    pagina = resposta["Location"]
    html = client.get(pagina).content.decode()
    # A orientação, revista pela 194 (FR-9690): o comunicado não interrompe; a suspensão é ato.
    assert "Um comunicado não interrompe as inscrições." in html
    assert "Qual é o caminho de cada alteração" in html

    texto = (
        "A aula será no dia 03/09.\n\n• Acesso: https://ava.cefor.ifes.edu.br\n• Dúvidas: a@b.br"
    )
    resposta = client.post(
        pagina,
        {
            "acao": "previa",
            "revisao": "1",
            "titulo": "Aula inaugural",
            "texto": texto,
            "autoridade": AUTORIDADE,
            "chave": "x",
        },
    )
    assert resposta.status_code == 302
    assert "previa=1" in resposta["Location"]
    html = client.get(resposta["Location"]).content.decode()
    assert "Comunicado nº 1 — Edital" in html
    assert 'href="https://ava.cefor.ifes.edu.br" rel="noopener noreferrer"' in html
    assert "Publicar o comunicado" in html
    assert "Declaro que este comunicado apenas informa" in html

    resposta = client.post(
        pagina,
        {
            "acao": "publicar",
            "revisao": _campo(html, "revisao"),
            "titulo": "Aula inaugural",
            "texto": texto,
            "autoridade": AUTORIDADE,
            "assinatura": _campo(html, "assinatura"),
            "declaracao": "1",
            "chave": _campo(html, "chave"),
        },
    )
    assert resposta.status_code == 302, resposta.content.decode()[:2000]
    assert resposta["Location"] == reverse("interface:detalhe", args=[publicado.id])
    centro = client.get(resposta["Location"]).content.decode()
    assert "Comunicado nº 1 publicado." in centro
    assert "Comunicado nº 1 — Aula inaugural" in centro
    assert Comunicado.objects.get().numero == 1


def test_texto_mudado_sem_script_nao_publica_o_texto_antigo(quem_publica, publicado):
    """Sem script, o botão não desabilita: o servidor grava o novo e pede outra prévia."""
    client = quem_publica
    rascunho = RascunhoDeComunicado.objects.create(
        edital=publicado,
        titulo="Aula inaugural",
        texto="Texto da prévia.",
        autoridade_id=AUTORIDADE,
        criado_por="x",
        criado_em=publicado.created_at,
        alterado_por="x",
        alterado_em=publicado.created_at,
    )
    pagina = reverse("interface:comunicado-rascunho", args=[publicado.id, rascunho.pk])
    html = client.get(pagina + "?previa=1").content.decode()

    resposta = client.post(
        pagina,
        {
            "acao": "publicar",
            "revisao": "1",
            "titulo": "Aula inaugural",
            "texto": "Texto mudado depois da prévia.",
            "autoridade": AUTORIDADE,
            "assinatura": _campo(html, "assinatura"),
            "declaracao": "1",
            "chave": "k-1",
        },
    )

    assert resposta.status_code == 409
    assert "O texto mudou depois da prévia" in resposta.content.decode()
    assert not Comunicado.objects.exists()
    assert RascunhoDeComunicado.objects.get().texto == "Texto mudado depois da prévia."


def test_o_cartao_mostra_tres_e_o_total(quem_publica, publicado):
    """FR-9466: o cartão não cresce; e o orçamento do Centro não cresce com os comunicados."""
    client = quem_publica
    url = reverse("interface:detalhe", args=[publicado.id])
    publicar_comunicado(_ambos(), publicado, titulo="Primeiro")
    with CaptureQueriesContext(connection) as com_um:
        client.get(url)
    for indice in range(2, 31):
        publicar_comunicado(_ambos(), publicado, titulo=f"Número {indice}")

    with CaptureQueriesContext(connection) as com_trinta:
        html = client.get(url).content.decode()

    assert len(com_trinta) == len(com_um)
    assert html.count("Comunicado nº 3") == 1
    assert "Comunicado nº 30 — Número 30" in html
    assert "Comunicado nº 27 —" not in html
    assert "Todos os comunicados (30)" in html


def test_a_pagina_dos_comunicados_lista_rascunhos_e_publicados(quem_publica, publicado):
    publicar_comunicado(_ambos(), publicado, titulo="Aula inaugural")
    RascunhoDeComunicado.objects.create(
        edital=publicado,
        titulo="Orientações aos remanejados",
        criado_por="ana.elaboradora",
        criado_em=publicado.created_at,
        alterado_por="ana.elaboradora",
        alterado_em=publicado.created_at,
    )

    html = quem_publica.get(reverse("interface:comunicados", args=[publicado.id])).content.decode()

    assert "Orientações aos remanejados" in html
    assert "alterado por ana.elaboradora" in html
    assert "Aula inaugural" in html
    assert 'aria-label="Publicado"' in html


def test_o_estado_vazio_diz_para_que_serve(quem_publica, publicado):
    html = quem_publica.get(reverse("interface:comunicados", args=[publicado.id])).content.decode()

    assert "Nenhum comunicado publicado neste Edital" in html
    assert "aula inaugural" in html


def test_o_detalhe_mostra_a_declaracao_e_quem_publicou(quem_publica, publicado):
    publicar_comunicado(_ambos(), publicado)

    html = quem_publica.get(
        reverse("interface:comunicado", args=[publicado.id, 1])
    ).content.decode()

    assert "Declaração registrada" in html
    assert "carla.publicadora" in html
    assert "Tornar sem efeito" in html


def test_no_edital_encerrado_o_cartao_e_as_telas_aparecem(quem_publica, publicado):
    Edital.objects.filter(pk=publicado.pk).update(status=Edital.Status.ENCERRADO)

    centro = quem_publica.get(reverse("interface:detalhe", args=[publicado.id])).content.decode()

    assert "Novo comunicado" in centro


def test_no_edital_cancelado_so_o_descarte(quem_publica, publicado):
    """FR-9433, FR-9457: os publicados continuam; nada de publicar; o rascunho só se descarta."""
    publicar_comunicado(_ambos(), publicado, titulo="Antes do cancelamento")
    rascunho = RascunhoDeComunicado.objects.create(
        edital=publicado,
        titulo="Deixado",
        criado_por="x",
        criado_em=publicado.created_at,
        alterado_por="x",
        alterado_em=publicado.created_at,
    )
    Edital.objects.filter(pk=publicado.pk).update(status=Edital.Status.CANCELADO)

    centro = quem_publica.get(reverse("interface:detalhe", args=[publicado.id])).content.decode()
    assert "Antes do cancelamento" in centro
    assert "Novo comunicado" not in centro
    assert "só podem ser descartados" in centro
    pagina = quem_publica.get(
        reverse("interface:comunicado-rascunho", args=[publicado.id, rascunho.pk])
    ).content.decode()
    assert "Publicar o comunicado" not in pagina
    assert "Guardar e ver a prévia" not in pagina
    assert "Descartar o rascunho" in pagina

    resposta = quem_publica.post(
        reverse("interface:comunicado-descartar", args=[publicado.id, rascunho.pk]),
        {"chave": "descarte-1"},
    )
    assert resposta.status_code == 302
    assert RascunhoDeComunicado.objects.get(pk=rascunho.pk).situacao == "DESCARTADO"


def test_a_previa_em_pdf_nao_vai_ao_cache(quem_publica, publicado):
    rascunho = RascunhoDeComunicado.objects.create(
        edital=publicado,
        titulo="Aula inaugural",
        texto="Texto.",
        autoridade_id=AUTORIDADE,
        criado_por="x",
        criado_em=publicado.created_at,
        alterado_por="x",
        alterado_em=publicado.created_at,
    )

    resposta = quem_publica.get(
        reverse("interface:comunicado-previa-pdf", args=[publicado.id, rascunho.pk])
    )

    assert resposta.status_code == 200
    assert resposta["Cache-Control"] == "no-store"
    assert resposta.content.startswith(b"%PDF")


def test_a_previa_em_pdf_com_caractere_sem_grafia_mostra_o_codigo(quem_publica, publicado):
    """Revisão de 16/12: o PDF da prévia dava 500; agora mostra `[U+2265]`, como o do Edital."""
    rascunho = RascunhoDeComunicado.objects.create(
        edital=publicado,
        titulo="Nota ≥ 7",
        texto="Texto.",
        autoridade_id=AUTORIDADE,
        criado_por="x",
        criado_em=publicado.created_at,
        alterado_por="x",
        alterado_em=publicado.created_at,
    )

    resposta = quem_publica.get(
        reverse("interface:comunicado-previa-pdf", args=[publicado.id, rascunho.pk])
    )

    assert resposta.status_code == 200
    assert resposta.content.startswith(b"%PDF")


def test_edital_cancelado_no_meio_da_publicacao_volta_a_pagina_do_rascunho(quem_publica, publicado):
    """Revisão de 16/12: a recusa de estado não toma o lugar da página, que oferece o descarte."""
    rascunho = RascunhoDeComunicado.objects.create(
        edital=publicado,
        titulo="Aula inaugural",
        texto="Texto.",
        autoridade_id=AUTORIDADE,
        criado_por="x",
        criado_em=publicado.created_at,
        alterado_por="x",
        alterado_em=publicado.created_at,
    )
    pagina = reverse("interface:comunicado-rascunho", args=[publicado.id, rascunho.pk])
    html = quem_publica.get(pagina + "?previa=1").content.decode()
    Edital.objects.filter(pk=publicado.pk).update(status=Edital.Status.CANCELADO)

    resposta = quem_publica.post(
        pagina,
        {
            "acao": "publicar",
            "revisao": "1",
            "titulo": "Aula inaugural",
            "texto": "Texto.",
            "autoridade": AUTORIDADE,
            "assinatura": _campo(html, "assinatura"),
            "declaracao": "1",
            "chave": "k-cancelado",
        },
    )

    corpo = resposta.content.decode()
    assert resposta.status_code == 409
    assert "Este Edital foi cancelado" in corpo
    assert "Descartar o rascunho" in corpo
    assert "Publicar o comunicado" not in corpo
