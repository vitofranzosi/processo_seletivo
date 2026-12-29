"""O que o Apoio diz de quem foi convocada é o que o portal diz a ela (236, FR-13824)."""

from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.apoio.application import possibilidades, resposta
from processo_seletivo.convocacao.models import Convocacao
from processo_seletivo.inscricoes.models import Inscricao
from tests.fixtures import documentos_da_convocacao as cenarios
from tests.fixtures.candidato import identificar
from tests.fixtures.renuncia import identidade_de

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


@pytest.fixture
def convocada(raiz_de_arquivos, gestor, api_client, manager_headers, process_payload):
    """A primeira da fila, convocada com um documento a enviar pelo portal."""
    cenario = cenarios.montar(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        documentos=cenarios.documentos_do_bolsista(),
    )
    edital = cenario[0]
    inscricao, chamada = cenarios.convocar_primeira(
        cenario, gestor, vencimento=timezone.now() + timedelta(days=5)
    )
    cenarios.comunicar(edital, gestor, chamada)
    return inscricao, chamada


def _ler(inscricao, agora=None):
    registro = Inscricao.objects.select_related("edital__processo").get(pk=inscricao.pk)
    (situacao,) = possibilidades.ler([registro], agora=agora)
    frase = next(item for item in situacao.itens if item.ato == "convocacao")
    return situacao, frase, resposta.da_inscricao(situacao)


def _portal(client, inscricao):
    identificar(client, identidade_de(inscricao.pk))
    return client.get(reverse("portal:convocacao", args=[inscricao.pk])).content.decode()


def test_com_documento_a_enviar_diz_o_proximo_passo_do_portal(client, convocada):
    inscricao, _ = convocada
    situacao, item, texto = _ler(inscricao)
    assert item.pode
    assert "Próximo passo: enviar 1 documento." in item.frase
    assert "O próximo passo é enviar 1 documento." in texto
    assert item.prazo in [p.prazo for p in situacao.prazos]
    assert "Enviar 1 documento" in _portal(client, inscricao)


def test_quem_ja_entregou_tudo_aguarda_a_comissao(client, convocada):
    """Antes, o resumo e a resposta mandavam atender até o prazo quem nada mais tinha a fazer."""
    inscricao, chamada = convocada
    cenarios.apresentar(inscricao, chamada, cenarios.FICHA)
    situacao, item, texto = _ler(inscricao)
    assert not item.pode
    assert "nada depende dela agora" in item.frase
    assert "convocacao" not in [prazo.ato for prazo in situacao.prazos]
    assert "Aguarde a análise da comissão" in texto
    assert "o prazo para atender" not in texto
    assert "Aguardar a análise da comissão" in _portal(client, inscricao)


def test_o_documento_devolvido_e_dito_no_resumo_e_na_resposta(client, gestor, convocada):
    inscricao, chamada = convocada
    cenarios.apresentar(inscricao, chamada, cenarios.FICHA)
    cenarios.conferir(
        gestor,
        chamada,
        cenarios.FICHA,
        "PENDENTE",
        chave="devolver-236",
        motivo="Falta a assinatura na segunda página.",
    )
    situacao, item, texto = _ler(inscricao)
    devolvido = (
        "Ficha de Cadastramento e Termo de Compromisso do Bolsista "
        "(Falta a assinatura na segunda página)."
    )
    assert item.pode
    assert f"A comissão devolveu: {devolvido}" in item.frase
    assert f"A comissão pediu correção: {devolvido}" in texto
    assert "Corrigir 1 documento" in _portal(client, inscricao)
    # Uma vez só: a linha dos documentos repetia o nome e o motivo logo abaixo.
    assert sum("Falta a assinatura" in lido.frase for lido in situacao.itens) == 1
    # Vencido o prazo, a convocação não diz os devolvidos, e a dos documentos os diz.
    vencida, item, _ = _ler(inscricao, agora=chamada_vencida(chamada))
    assert "Falta a assinatura" not in item.frase
    assert sum("Falta a assinatura" in lido.frase for lido in vencida.itens) == 1


def chamada_vencida(chamada):
    return Convocacao.objects.get(pk=chamada.pk).vencimento + timedelta(days=1)


@pytest.mark.parametrize("entregou", [True, False])
def test_depois_do_prazo_so_quem_entregou_tudo_aguarda(convocada, entregou):
    inscricao, chamada = convocada
    if entregou:
        cenarios.apresentar(inscricao, chamada, cenarios.FICHA)
    vencimento = Convocacao.objects.get(pk=chamada.pk).vencimento
    _, item, texto = _ler(inscricao, agora=vencimento + timedelta(days=1))
    assert not item.pode
    assert ("nada depende dela agora" in item.frase) is entregou
    assert ("o prazo terminou em" in item.frase) is not entregou
    assert ("Aguarde a análise" in texto) is entregou


def test_com_o_processo_encerrado_ninguem_e_mandado_atender(convocada):
    inscricao, _ = convocada
    registro = Inscricao.objects.select_related("edital__processo").get(pk=inscricao.pk)
    registro.edital.processo.status = "ENCERRADO"
    (situacao,) = possibilidades.ler([registro])
    item = next(i for i in situacao.itens if i.ato == "convocacao")
    assert not item.pode and "não há mais o que atender" in item.frase
    assert "Há uma convocação" not in resposta.da_inscricao(situacao)
