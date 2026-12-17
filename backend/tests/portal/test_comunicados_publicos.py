"""Os comunicados na página pública (192, FR-9416, FR-9447, FR-9465, FR-9470 a FR-9472, FR-9479).

A lista "Edital e documentos", a página de cada comunicado e o PDF pelos bytes gravados, com o
orçamento de consultas constante no número de comunicados (T-009, T-019).
"""

import hashlib

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from processo_seletivo.comunicados.application import publicar as publicacao
from processo_seletivo.comunicados.models import Comunicado, RascunhoDeComunicado
from processo_seletivo.processos.models import Edital
from tests.conftest import ator_institucional
from tests.fixtures.publicacao import publish_original
from tests.integration.comunicados.conftest import AUTORIDADE, chave, publicar_comunicado

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

TEXTO = (
    "A aula inaugural será no dia 03/09/2026.\n\n"
    "• Canal: https://www.youtube.com/@cefor\n"
    "• Dúvidas: coordenacao@cefor.ifes.edu.br\n\n"
    "<script>alert(1)</script> javascript:alert(1)"
)


@pytest.fixture
def ambos():
    return ator_institucional("carla.publicadora", "comunicado:elaborar", "comunicado:publicar")


@pytest.fixture
def publicado(api_client, manager_headers, process_payload):
    return publish_original(api_client, manager_headers, process_payload)


def _selecao(client, edital):
    return client.get(reverse("portal:selecao", args=[edital.id])).content.decode()


def _tornar_sem_efeito(ator, edital, numero, motivo="O texto citava a data errada."):
    previa = publicacao.previa_do_sem_efeito(
        actor=ator, edital_id=edital.id, numero=numero, motivo=motivo, autoridade_id=AUTORIDADE
    )
    return publicacao.publicar_sem_efeito(
        actor=ator,
        edital_id=edital.id,
        numero=numero,
        motivo=motivo,
        assinatura_da_previa=previa.assinatura,
        declaracao_marcada=True,
        autoridade_id=AUTORIDADE,
        idempotency_key=chave(),
    )


def test_a_secao_aparece_com_um_unico_ato_normativo_se_houver_comunicado(client, publicado, ambos):
    """A emenda à FR-133 da 024 (FR-9470): sem comunicado, a seção segue o critério de antes."""
    assert "Edital e documentos" not in _selecao(client, publicado)

    publicar_comunicado(ambos, publicado, titulo="Aula inaugural", texto=TEXTO)

    html = _selecao(client, publicado)
    assert "Edital e documentos" in html
    assert "Comunicado nº 1 — Aula inaugural" in html


def test_a_lista_vai_do_mais_novo_ao_mais_antigo(client, publicado, ambos):
    for titulo in ("Primeiro", "Segundo", "Terceiro"):
        publicar_comunicado(ambos, publicado, titulo=titulo)

    html = _selecao(client, publicado)

    assert (
        html.index("nº 3 — Terceiro") < html.index("nº 2 — Segundo") < html.index("nº 1 — Primeiro")
    )


def test_a_pagina_do_comunicado_tem_os_blocos_e_os_links_seguros(client, publicado, ambos):
    publicar_comunicado(ambos, publicado, titulo="Aula inaugural", texto=TEXTO)

    html = client.get(reverse("portal:comunicado", args=[publicado.id, 1])).content.decode()

    assert "<h1>Comunicado nº 1 — Aula inaugural</h1>" in html
    assert (
        '<ul class="itens-do-comunicado"><li>Canal: '
        '<a href="https://www.youtube.com/@cefor" rel="noopener noreferrer"' in html
    )
    assert 'href="mailto:coordenacao@cefor.ifes.edu.br" rel="noopener noreferrer"' in html
    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html
    assert 'href="javascript:' not in html
    assert "caráter exclusivamente informativo" in html
    assert "Autoridade responsável:" in html
    assert "Baixar o PDF do Comunicado nº 1" in html


def test_nem_a_lista_nem_a_pagina_mostram_quem_publicou(client, publicado, ambos):
    """FR-9465: a autoridade responsável, e não a pessoa da operação."""
    publicar_comunicado(ambos, publicado)

    for html in (
        _selecao(client, publicado),
        client.get(reverse("portal:comunicado", args=[publicado.id, 1])).content.decode(),
    ):
        assert "carla.publicadora" not in html


def test_o_pdf_sao_os_bytes_gravados_com_etag(client, publicado, ambos):
    publicar_comunicado(ambos, publicado)
    ato = Comunicado.objects.get()

    resposta = client.get(reverse("portal:comunicado-documento", args=[publicado.id, 1]))

    assert resposta.status_code == 200
    assert resposta.content == bytes(ato.documento)
    assert hashlib.sha256(resposta.content).hexdigest() == ato.documento_hash
    assert resposta["ETag"] == f'"{ato.documento_hash}"'


def test_numero_inexistente_e_rascunho_sao_404(client, publicado, ambos):
    """FR-9416: nenhuma rota pública lê rascunho; o identificador dele não é número."""
    publicar_comunicado(ambos, publicado)
    rascunho = RascunhoDeComunicado.objects.get()

    assert client.get(reverse("portal:comunicado", args=[publicado.id, 2])).status_code == 404
    assert client.get(f"/selecoes/{publicado.id}/comunicados/{rascunho.pk}/").status_code == 404
    assert (
        client.get(reverse("portal:comunicado-documento", args=[publicado.id, 7])).status_code
        == 404
    )


def test_o_sem_efeito_fica_no_mesmo_lugar_com_a_marca(client, publicado, ambos):
    """FR-9447, FR-9448, SC-3204: a marca em texto, e os bytes do nº 1 não mudam."""
    publicar_comunicado(ambos, publicado, titulo="Manutenção")
    antes = client.get(reverse("portal:comunicado-documento", args=[publicado.id, 1])).content

    _tornar_sem_efeito(ambos, publicado, 1)

    lista = _selecao(client, publicado)
    assert "Comunicado nº 1 — Manutenção" in lista
    assert "Sem efeito desde" in lista
    assert "veja o <a" in lista
    pagina = client.get(reverse("portal:comunicado", args=[publicado.id, 1])).content.decode()
    assert pagina.index("Sem efeito</strong> desde") < pagina.index("<h1>")
    assert "documento original, sem efeito" in pagina
    depois = client.get(reverse("portal:comunicado-documento", args=[publicado.id, 1])).content
    assert depois == antes


def test_o_orcamento_da_pagina_da_selecao_e_constante(client, publicado, ambos):
    """T-009: uma consulta a mais, e constante em 1, 5 e 30 comunicados."""
    medidas = []
    for alvo in (1, 5, 30):
        while Comunicado.objects.count() < alvo:
            publicar_comunicado(ambos, publicado, titulo=f"Nº {Comunicado.objects.count() + 1}")
        with CaptureQueriesContext(connection) as consultas:
            client.get(reverse("portal:selecao", args=[publicado.id]))
        medidas.append(len(consultas))

    assert medidas[0] == medidas[1] == medidas[2]


def test_o_cabecalho_e_o_cronograma_nao_mudam(client, publicado, ambos):
    """FR-9401 na página: tudo o que havia antes continua igual, e o comunicado só acrescenta."""
    import re

    def _sem_a_secao(html):
        html = re.sub(r'<section class="documentos-da-selecao".*?</section>', "", html, flags=re.S)
        html = re.sub(r'name="csrfmiddlewaretoken" value="[^"]*"', "", html)
        return re.sub(r"\s+", " ", html)

    antes = _sem_a_secao(_selecao(client, publicado))
    publicar_comunicado(ambos, publicado)

    assert _sem_a_secao(_selecao(client, publicado)) == antes


def test_a_pagina_continua_com_o_edital_cancelado(client, publicado, ambos):
    """FR-9479."""
    publicar_comunicado(ambos, publicado, titulo="Antes do cancelamento")
    Edital.objects.filter(pk=publicado.pk).update(status=Edital.Status.CANCELADO)

    assert client.get(reverse("portal:comunicado", args=[publicado.id, 1])).status_code == 200
    assert "Antes do cancelamento" in _selecao(client, publicado)
