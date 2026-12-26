"""O PDF do alto da página não se chama completo quando falta nele uma Retificação (225, FR-12752).

Os dois cenários são os do achado de 12/10
(`doc/achado-documento-ligado-nao-contem-a-versao-vigente.md`), pelo fluxo real, já montados para a
fonte de consulta do assistente (`070`).
"""

import re
from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.publicacoes.models_retificacao import VersaoConsolidada
from tests.fixtures.corpus import publicar_do_corpus
from tests.fixtures.publicacao import create_retification, publish_retification
from tests.integration.duvidas.test_documento_de_origem_incompleto import (
    _cenario_mesma_base,
    _cenario_vigencia_futura,
    _evento_de_inscricao,
    _mudar,
)

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


def _pagina(client, edital):
    resposta = client.get(reverse("portal:selecao", args=[edital.id]))
    assert resposta.status_code == 200
    return resposta.content.decode()


@pytest.mark.parametrize("montar", [_cenario_mesma_base, _cenario_vigencia_futura])
def test_a_pagina_diz_o_que_o_pdf_contem_e_leva_ao_que_falta(
    montar, api_client, client, monkeypatch
):
    edital, instante, r1, r2 = montar(api_client, "parcial")
    monkeypatch.setattr(timezone, "now", lambda: instante)
    corpo = _pagina(client, edital)

    assert "Edital completo" not in corpo
    assert "Ler o Edital (PDF)" in corpo
    parcial = re.search(r'<div class="documento-parcial">.*?</div>', corpo, re.DOTALL)[0]
    # Contém a segunda Retificação, que é a dele, e leva à primeira, que ele não traz.
    assert timezone.localtime(r2.publication.published_at).strftime("%Hh%M") in parcial
    assert reverse("public-document", args=[r1.publication_id]) in parcial
    assert reverse("public-document", args=[r2.publication_id]) not in parcial


def test_antes_da_vigencia_futura_o_documento_ainda_contem_tudo(api_client, client):
    """A Retificação que ainda não vigora não falta no documento de hoje."""
    edital, *_ = _cenario_vigencia_futura(api_client, "ainda-nao")
    corpo = _pagina(client, edital)
    assert "Ler o Edital completo (PDF)" in corpo
    assert "documento-parcial" not in corpo


def test_o_pdf_que_antecipa_uma_retificacao_futura_nao_e_completo(api_client, client, monkeypatch):
    """R1 só vale em dez dias; R2, imediata, foi composta sobre a versão que já tem R1.

    Nada falta no PDF de R2, mas ele traz a regra de R1, que ainda não vigora.
    """
    edital, _ = publicar_do_corpus(api_client, "91", ate=1, chave="antecipa")
    evento = _evento_de_inscricao(VersaoConsolidada.objects.get(edital=edital))
    futuro = timezone.now() + timedelta(days=10)
    r1 = create_retification(
        api_client,
        edital,
        _mudar(evento, "description", "Descrição de R1"),
        effective_at=futuro.isoformat(),
        suffix="antecipa-r1",
    )
    publish_retification(api_client, r1, suffix="antecipa-r1")
    com_r1 = VersaoConsolidada.objects.filter(edital=edital).latest("valid_from")
    r2 = create_retification(
        api_client,
        edital,
        _mudar(evento, "location", "Local de R2"),
        base=com_r1,
        suffix="antecipa-r2",
    )
    publish_retification(api_client, r2, suffix="antecipa-r2")

    corpo = _pagina(client, edital)
    assert "Descrição de R1" not in corpo.split('id="documentos-titulo"')[0]
    assert "Edital completo" not in corpo
    parcial = re.search(r'<div class="documento-parcial">.*?</div>', corpo, re.DOTALL)[0]
    assert "só vale a partir de " + timezone.localtime(futuro).strftime("%d/%m/%Y") in parcial
    assert "Também em vigor" not in parcial

    # Chegada a vigência, o mesmo PDF contém tudo e nada antecipa.
    monkeypatch.setattr(timezone, "now", lambda: futuro + timedelta(days=1))
    assert "Ler o Edital completo (PDF)" in _pagina(client, edital)


@pytest.mark.parametrize("ate", [0, 1, None])
def test_no_caso_comum_nada_muda(ate, api_client, client):
    """Sem Retificação, com uma, ou com várias encadeadas: o último documento contém tudo."""
    argumentos = {} if ate is None else {"ate": ate}
    edital, _ = publicar_do_corpus(api_client, "91", chave=f"comum-{ate}", **argumentos)
    corpo = _pagina(client, edital)
    assert "Ler o Edital completo (PDF)" in corpo
    assert "documento-parcial" not in corpo
