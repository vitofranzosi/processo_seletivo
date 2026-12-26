"""O pedido do e-mail do resultado, na conferência e no lote, e o estado dele na página (156)."""

import re
from datetime import timedelta
from html import unescape

import pytest
from django.core import mail
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.avisos.application.despacho import despachar
from processo_seletivo.avisos.domain import nomes as avisos
from processo_seletivo.avisos.models import Aviso
from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.convocacao.models import DesfechoDaConvocacao
from tests.fixtures import documentos_da_convocacao as d
from tests.fixtures.atendimento import pagina_da_pessoa
from tests.fixtures.corte import MARCO
from tests.interface.conftest import identificar

pytestmark = pytest.mark.django_db(transaction=True)

AJUDA = "O e-mail diz só que há resultado registrado, sem dizer qual."


@pytest.fixture
def cenario(
    client, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos, settings
):
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    montado = d.montar(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        documentos=d.documentos_do_bolsista(),
        prefixo="156-tela",
    )
    _, convocacao = d.convocar_primeira(
        montado, gestor, vencimento=timezone.now() + timedelta(days=5)
    )
    d.comunicar(montado[0], gestor, convocacao)
    identificar(client, "carlos", ["gestor"])
    mail.outbox.clear()
    return montado[0], convocacao


def pagina(client, convocacao):
    return re.sub(r"\s+", " ", unescape(pagina_da_pessoa(client, convocacao)))


def conferir(client, edital, convocacao, **extra):
    """Pede a conferência de uma desistência, e devolve o endereço, os campos e o trecho dela."""
    url = reverse("interface:desfechar", args=[edital.id, MARCO, convocacao.id])
    dados = {
        "pessoa": str(convocacao.id),
        "especie": nomes.DESISTENCIA_EXPRESSA,
        "fundamento": "Desistiu por escrito.",
        "chave": "156-tela",
        **extra,
    }
    client.post(url, dados)
    lida = pagina(client, convocacao)
    trecho = lida.split('aria-labelledby="titulo-conferir-o-texto"')[1].split("</section>")[0]
    ocultos = dict(re.findall(r'type="hidden" name="([^"]+)" value="([^"]*)"', trecho))
    return url, {**ocultos, "fundamento": dados["fundamento"]}, trecho


def caixa(trecho):
    return re.search(r'<input type="checkbox" id="avisar-do-resultado"[^>]*>', trecho)[0]


def test_a_opcao_vem_desmarcada_e_o_estado_passa_de_solicitado_a_enviado(client, cenario):
    """FR-6430, FR-6445, UX-623."""
    edital, convocacao = cenario
    url, campos, trecho = conferir(client, edital, convocacao)

    assert " checked" not in caixa(trecho) and " disabled" not in caixa(trecho)
    assert "Avisar a pessoa por e-mail" in trecho and AJUDA in trecho
    assert "avisar" not in campos

    client.post(url, {**campos, "etapa": "confirmar", "avisar": "1"})
    depois = pagina(client, convocacao)
    assert "Desfecho registrado." in depois and "Aviso solicitado." in depois
    assert "Aviso do resultado por e-mail:</strong> solicitado em" in depois
    assert not mail.outbox

    despachar()
    assert len(mail.outbox) == 1
    assert "Aviso do resultado por e-mail:</strong> enviado em" in pagina(client, convocacao)
    aviso = Aviso.objects.get(origem=avisos.DESFECHO)
    detalhe = client.get(reverse("interface:aviso", args=[aviso.id])).content.decode()
    assert "Resultado da convocação de uma pessoa" in detalhe
    assert "Tentar de novo" not in detalhe


def test_a_marca_se_conserva_quando_o_texto_volta(client, cenario):
    edital, convocacao = cenario

    _, campos, trecho = conferir(client, edital, convocacao, avisar="1")

    assert " checked" in caixa(trecho)
    assert "avisar" not in campos, "como campo oculto, desmarcar não adiantaria"


def test_sem_endereco_a_opcao_fica_desabilitada_com_a_razao(client, cenario, monkeypatch):
    """FR-6436."""
    monkeypatch.setattr(
        "processo_seletivo.identidade.application.endereco.enderecos_das_inscricoes",
        lambda inscricoes: {inscricao.id: "" for inscricao in inscricoes},
    )
    edital, convocacao = cenario

    _, _, trecho = conferir(client, edital, convocacao)

    assert " disabled" in caixa(trecho)
    assert "Sem endereço de e-mail cadastrado." in trecho


def test_com_a_chave_desligada_a_opcao_some_e_o_pedido_e_recusado(client, cenario, settings):
    """FR-6438, SC-2125."""
    settings.AVISOS_DE_DESFECHO = False
    edital, convocacao = cenario
    url, campos, trecho = conferir(client, edital, convocacao)
    assert "avisar-do-resultado" not in trecho

    client.post(url, {**campos, "etapa": "confirmar", "avisar": "1"})

    assert not DesfechoDaConvocacao.objects.exists()
    assert "O aviso do resultado por e-mail está desligado" in pagina(client, convocacao)


def test_o_lote_oferece_a_mesma_opcao(client, cenario, settings):
    from unittest import mock

    edital, _ = cenario
    url = reverse("interface:nao-atendimento-dos-vencidos", args=[edital.id, MARCO])
    depois = timezone.now() + timedelta(days=9)
    with mock.patch("django.utils.timezone.now", return_value=depois):
        identificar(client, "carlos", ["gestor"])
        lida = unescape(client.get(url).content.decode())
        assert "Avisar as pessoas por e-mail" in lida and " checked" not in caixa(lida)
        assert "Nenhum e-mail sai se você não marcar" in lida
        campos = dict(re.findall(r'type="hidden" name="([^"]+)" value="([^"]*)"', lida))
        volta = client.post(url, {**campos, "etapa": "confirmar", "avisar": "1"})
        assert "Aviso solicitado." in client.get(volta["Location"]).content.decode()
        assert Aviso.objects.filter(origem=avisos.DESFECHO).count() == 1

        settings.AVISOS_DE_DESFECHO = False
        assert "avisar-do-resultado" not in client.get(url).content.decode()
