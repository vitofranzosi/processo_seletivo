"""Reenviada a convocação, as duas telas dizem também o primeiro envio (225, FR-12740).

Cada uma mostrava só o último, e o reenvio parecia o começo do prazo — que é a data informada, e não
muda (`tests/integration/convocacao/test_reenvio_nao_reinicia_prazo.py`).
"""

import re
from datetime import timedelta
from html import unescape

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.convocacao.models import ComunicacaoEmitida
from tests.fixtures import documentos_da_convocacao as d
from tests.fixtures.atendimento import pagina_da_pessoa
from tests.interface.conftest import identificar
from tests.interface.test_portal_convocacao import entrar_como

pytestmark = pytest.mark.django_db(transaction=True)


def _texto(html):
    return " ".join(re.sub(r"<[^>]+>", " ", unescape(html)).split())


def test_a_gestao_e_o_portal_dizem_o_primeiro_envio(
    client, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos, settings
):
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    cenario = d.montar(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        documentos=d.documentos_do_bolsista(),
        prefixo="225-reenvio",
    )
    vencimento = timezone.now() + timedelta(days=5)
    pessoa, convocacao = d.convocar_primeira(cenario, gestor, vencimento=vencimento)
    d.comunicar(cenario[0], gestor, convocacao, chave="225-1")
    primeiro = timezone.localtime(ComunicacaoEmitida.objects.get().enviado_em)

    def telas():
        identificar(client, "carlos", ["gestor"])
        gestao = _texto(pagina_da_pessoa(client, convocacao))
        entrar_como(client, pessoa)
        portal = client.get(reverse("portal:convocacao", args=[pessoa.id])).content.decode()
        return gestao, _texto(portal)

    gestao, portal = telas()
    assert "O primeiro envio foi em" not in gestao
    assert "A primeira mensagem foi enviada em" not in portal

    d.comunicar(cenario[0], gestor, convocacao, chave="225-2")

    gestao, portal = telas()
    assert f"O primeiro envio foi em {primeiro:%d/%m/%Y %H:%M}, e o prazo é o mesmo" in gestao
    assert f"A primeira mensagem foi enviada em {primeiro:%d/%m/%Y}" in portal
    assert "e o prazo é o mesmo" in portal
