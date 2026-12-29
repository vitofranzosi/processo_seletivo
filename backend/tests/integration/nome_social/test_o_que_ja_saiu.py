"""O que saiu com um nome continua com ele, e o que sai depois traz o novo (243, FR-14505)."""

import pytest
from django.urls import reverse

from processo_seletivo.agendamento.application import leitura as agenda
from processo_seletivo.agendamento.models import AgendaDaEtapa
from processo_seletivo.sorteios.application.relacao import publicar_relacao
from processo_seletivo.sorteios.application.verificacao import CONFERIDO, _conferir_relacao
from processo_seletivo.sorteios.models import RelacaoDeHabilitados
from tests.fixtures.candidato import MARIA, identificar
from tests.fixtures.inscricoes_publicadas import inscrever_no, montar, publicar
from tests.fixtures.nome_social import LIA, informar
from tests.fixtures.sorteio import certame_de_sorteio, presidente

pytestmark = [pytest.mark.integration, pytest.mark.django_db(transaction=True)]
NA_LISTA = LIA.upper()


def _publicar_relacao(certame, chave, motivo=""):
    declarado = publicar_relacao(
        actor=presidente(),
        processo_id=certame["processo"].id,
        edital_id=certame["edital"].id,
        perfil_id=certame["perfil"],
        marco_id=certame["marco"],
        lista_id=None,
        idempotency_key=chave,
        correlation_id="teste-243",
        motivo=motivo,
    )
    return RelacaoDeHabilitados.objects.get(pk=declarado["relacao"])


def test_a_relacao_do_sorteio_continua_conferindo(
    gestor, api_client, manager_headers, process_payload, client
):
    certame = certame_de_sorteio(gestor, api_client, manager_headers, process_payload)
    antes = _publicar_relacao(certame, "antes")
    alvo = antes.participantes.order_by("numero_publico").first().inscricao
    civil = alvo.nome_civil.upper()
    pagina = reverse("portal:relacao-de-habilitados", args=[antes.id])
    publicada = client.get(pagina).content

    informar(alvo)

    assert _conferir_relacao(antes)["situacao"] == CONFERIDO
    assert client.get(pagina).content == publicada
    depois = _publicar_relacao(certame, "depois", "Inclusão do nome social.")
    corpo = client.get(reverse("portal:relacao-de-habilitados", args=[depois.id])).content.decode()
    assert NA_LISTA in corpo and civil not in corpo
    assert _conferir_relacao(depois)["situacao"] == CONFERIDO


def test_a_relacao_de_antes_da_feature_le_o_nome_civil(
    gestor, api_client, manager_headers, process_payload
):
    """A linha gravada antes da `243` não tem o nome publicado, e então só havia o civil."""
    from processo_seletivo.sorteios.models import ParticipanteHabilitado

    certame = certame_de_sorteio(gestor, api_client, manager_headers, process_payload)
    relacao = _publicar_relacao(certame, "acervo")
    alvo = relacao.participantes.first()
    antiga = ParticipanteHabilitado(relacao=relacao, inscricao=informar(alvo.inscricao))
    assert antiga.nome == alvo.inscricao.nome_civil


def test_a_lista_de_inscritos_publicada_nao_muda(gestor, api_client, manager_headers, client):
    cenario = montar(gestor, api_client, manager_headers, seed=2430, codigo="2430")
    alvo = inscrever_no(cenario, 2, primeiro=2431)[0]
    primeira = publicar(cenario, "RECEBIDAS", chave="p1")
    pagina = reverse("portal:publicacao-das-inscricoes", args=[primeira.id])
    antes = client.get(pagina).content

    informar(alvo)

    assert client.get(pagina).content == antes


def test_a_lista_publicada_depois_traz_so_o_social(gestor, api_client, manager_headers, client):
    cenario = montar(gestor, api_client, manager_headers, seed=2440, codigo="2440")
    alvo = informar(inscrever_no(cenario, 2, primeiro=2441)[0])
    publicada = publicar(cenario, "RECEBIDAS", chave="p1")
    corpo = client.get(
        reverse("portal:publicacao-das-inscricoes", args=[publicada.id])
    ).content.decode()
    assert NA_LISTA in corpo
    assert alvo.nome_civil.upper() not in corpo


def test_a_pagina_da_agenda_continua_a_que_o_pdf_publicou(
    gestor, edital_a, etapa_a2, etapa_a1, client
):
    from tests.fixtures.agenda_da_etapa import montar_completa, publicar_agenda
    from tests.fixtures.comissao import inscrever

    alvo = inscrever(edital_a, 3)[0]
    montar_completa(gestor, edital_a, etapa_a2)
    publicar_agenda(gestor, edital_a, etapa_a2)
    identidade = AgendaDaEtapa.objects.get(edital=edital_a).id
    antes = agenda.agenda_publica(identidade)["dias"]
    assert antes

    informar(alvo)

    assert agenda.agenda_publica(identidade)["dias"] == antes
    assert agenda.agenda_publica(identidade, busca=LIA)["achados"] == 0


def test_o_comprovante_e_o_do_dia_do_envio(inscricao_enviada, client):
    """O resumo que a página mostra é o do arquivo: o nome informado depois não o muda."""
    identificar(client, MARIA)
    pdf = reverse("portal:comprovante-pdf", args=[inscricao_enviada.id])
    antes = client.get(pdf).content
    informar(inscricao_enviada)
    assert client.get(pdf).content == antes
    pagina = client.get(reverse("portal:comprovante", args=[inscricao_enviada.id])).content.decode()
    assert f"<dt>Nome social</dt><dd>{LIA}</dd>" in pagina
    assert "continua com o nome daquele dia" in pagina
