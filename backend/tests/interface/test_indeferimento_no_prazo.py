"""A marca do indeferimento com o prazo em curso, na conferência do ato (152, história 2).

Uma marca só, e no lugar em que a `211` pôs a dos outros canais: todo desfecho passa pela
conferência do texto, e é ali que se lê de quem é o ato, o prazo dela e o que se declara.
"""

import re
from datetime import timedelta
from html import unescape

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.convocacao.models import DesfechoDaConvocacao
from tests.fixtures import documentos_da_convocacao as d
from tests.fixtures.atendimento import pagina_da_pessoa
from tests.fixtures.corte import MARCO
from tests.interface.conftest import identificar

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def abrir(gestor, api_client, manager_headers, process_payload, raiz_de_arquivos, settings, client):
    settings.INTERFACE_SELETOR_IDENTIDADE = True

    def _abrir(*, vencimento, comunicada=True):
        cenario = d.montar(
            gestor,
            api_client,
            manager_headers,
            process_payload,
            documentos=d.documentos_do_bolsista(),
            prefixo="152-tela",
        )
        _, convocacao = d.convocar_primeira(cenario, gestor, vencimento=vencimento)
        if comunicada:
            d.comunicar(cenario[0], gestor, convocacao)
        identificar(client, "carlos", ["gestor"])
        return cenario[0], convocacao

    return _abrir


def conferencia(client, convocacao):
    pagina = re.sub(r"\s+", " ", unescape(pagina_da_pessoa(client, convocacao)))
    trecho = pagina.split('aria-labelledby="titulo-conferir-o-texto"')[1].split("</section>")[0]
    return trecho, dict(re.findall(r'type="hidden" name="([^"]+)" value="([^"]*)"', trecho))


def test_a_conferencia_diz_o_prazo_e_pede_a_marca_uma_vez(client, abrir):
    """Cenários 1 a 4, FR-5803, FR-5805, FR-5807, UX-532: os dois formulários vêm para cá."""
    vencimento = timezone.now() + timedelta(days=5)
    edital, convocacao = abrir(vencimento=vencimento)
    url = reverse("interface:desfechar", args=[edital.id, MARCO, convocacao.id])
    fundamento = "Não atende ao Edital."

    client.post(
        url,
        {
            "pessoa": str(convocacao.id),
            "especie": nomes.INDEFERIMENTO,
            "fundamento": fundamento,
            "chave": "152-tela",
            "ciencia_do_prazo": "1",
        },
    )
    trecho, ocultos = conferencia(client, convocacao)
    quando = f"{timezone.localtime(vencimento):%d/%m/%Y às %H:%M}"
    assert f"O prazo vence em {quando}, e até lá a pessoa ainda pode enviar ou corrigir." in trecho
    assert f"Sei que o prazo vence em {quando}" in trecho
    assert len(re.findall(r'type="checkbox"[^>]* required>', trecho)) == 1, "uma marca só"
    assert " checked" not in trecho
    # Trazida como campo oculto, a marca confirmaria sozinha.
    assert "ciencia_do_prazo" not in ocultos

    # Sem a marca nada se grava, e o texto digitado continua na tela.
    confirmar = {**ocultos, "fundamento": fundamento, "etapa": "confirmar"}
    client.post(url, confirmar)
    assert not DesfechoDaConvocacao.objects.exists()
    trecho, _ = conferencia(client, convocacao)
    assert "Nada foi gravado. Confirme que sabe que a pessoa ainda pode atender." in trecho
    assert f">{fundamento}</textarea>" in trecho

    client.post(url, {**confirmar, "ciencia_do_prazo": "1"})
    assert DesfechoDaConvocacao.objects.get().especie == nomes.INDEFERIMENTO


@pytest.mark.parametrize(
    ("comunicada", "dito"),
    [
        (True, "Esta convocação não tem vencimento: a pessoa ainda pode enviar ou corrigir"),
        (False, "A pessoa ainda não foi comunicada desta convocação, e o prazo não começou."),
    ],
)
def test_sem_vencimento_e_sem_comunicacao_dizem_o_que_e(client, abrir, comunicada, dito):
    """FR-5804."""
    edital, convocacao = abrir(vencimento=None, comunicada=comunicada)
    client.post(
        reverse("interface:desfechar", args=[edital.id, MARCO, convocacao.id]),
        {
            "pessoa": str(convocacao.id),
            "especie": nomes.INDEFERIMENTO,
            "fundamento": "Não atende.",
            "chave": "152-sem",
        },
    )

    assert dito in conferencia(client, convocacao)[0]
