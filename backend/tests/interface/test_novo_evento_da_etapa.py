"""O Evento da Etapa criado no próprio cartão (199, US3, FR-10120 a FR-10125, FR-10145).

O mecanismo é o das publicações próprias da `185`: o Evento nasce só na gravação que dá certo, na
posição da data, com a descrição composta do nome da Etapa, e não sai do Cronograma quando o
vínculo cai. O que esta feature acrescenta, e é o que mais se prende aqui, é que regravar não
duplica (SC-3910).
"""

import pytest

from processo_seletivo.editais.models.cronograma import EventoCronograma
from processo_seletivo.editais.models.etapas import EtapaAvaliacao
from processo_seletivo.publicacoes.application.publish_edital import edital_snapshot
from tests.interface.conftest import compor_rascunho, identificar
from tests.interface.test_compor import etapa, eventos, perfis

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

ETAPA = "aaaaaaaa-0000-4000-8000-000000199101"


@pytest.fixture
def elaborando(client, seletor_ligado, edital):
    identificar(client, "ana.elaboradora", ["elaborador"])
    compor_rascunho(client, edital, perfis(), eventos())
    edital.refresh_from_db()
    return edital


def entrevista(evento="novo", inicio="2027-02-02T08:00", fim="2027-02-04T18:00", **extras):
    return {
        "etapa-0-id": ETAPA,
        "etapa-0-order": "1",
        "etapa-0-name": "Entrevista",
        "etapa-0-forma": "PONTUADA",
        "etapa-0-maximumScore": "100",
        "etapa-0-caraterPorForma": "1",
        "etapa-0-classificatory": "on",
        "etapa-0-alcance": "TODAS",
        "etapa-0-scheduleEventId": evento,
        "etapa-0-evento-inicio": inicio,
        "etapa-0-evento-fim": fim,
        **extras,
    }


def _gravar(client, edital, dados):
    edital.refresh_from_db()
    return client.post(etapa(edital, "etapas"), dados)


def _criados():
    return list(EventoCronograma.objects.filter(type="Avaliação"))


def test_o_seletor_oferece_novo_evento_em_toda_etapa(client, elaborando):
    """FR-10120: no cartão em branco, como no de modelo."""
    corpo = client.get(etapa(elaborando, "etapas")).content.decode()
    _gravar(client, elaborando, entrevista(evento=""))
    corpo = client.get(etapa(elaborando, "etapas")).content.decode()
    assert '<option value="novo"' in corpo
    assert 'name="etapa-0-evento-inicio"' in corpo


def test_criar_pelo_cartao_vincula_a_etapa_e_poe_o_evento_na_posicao_da_data(client, elaborando):
    """FR-10121: tipo «Avaliação», descrição com o nome da Etapa, depois das inscrições."""
    resposta = _gravar(client, elaborando, entrevista())
    assert resposta.status_code == 302, resposta.content.decode()[:3000]
    [criado] = _criados()
    assert criado.description == "Avaliação — Entrevista"
    assert criado.end_at is not None
    assert EtapaAvaliacao.objects.get(pk=ETAPA).evento_id == criado.id
    ordem = list(EventoCronograma.objects.order_by("order").values_list("type", flat=True))
    assert ordem == ["INSCRICAO", "Avaliação"]


def test_regravar_voltar_de_recusa_e_gravar_outro_passo_nao_duplicam(client, elaborando):
    """FR-10145, SC-3910: um Evento novo, uma linha no documento."""
    _gravar(client, elaborando, entrevista())
    [criado] = _criados()
    # A tela seguinte mostra o Evento criado selecionado; regravá-la três vezes não cria outro.
    for _ in range(3):
        _gravar(client, elaborando, entrevista(evento=str(criado.id), inicio="", fim=""))
    # Uma recusa (o nome em branco) não cria nada.
    recusa = _gravar(client, elaborando, entrevista(**{"etapa-0-name": ""}))
    assert recusa.status_code == 200
    elaborando.refresh_from_db()
    client.post(
        etapa(elaborando, "cronograma"),
        {
            **eventos(),
            "evento-1-id": str(criado.id),
            "evento-1-type": criado.type,
            "evento-1-description": criado.description,
            "evento-1-startAt": "2027-02-02T08:00",
            "evento-1-endAt": "2027-02-04T18:00",
            "evento-1-order": "2",
        },
    )
    assert len(_criados()) == 1
    agenda = [e for e in edital_snapshot(elaborando)["schedule"] if e["type"] == "Avaliação"]
    assert len(agenda) == 1 and agenda[0]["shownInPdf"] is True


def test_sem_inicio_ou_terminando_antes_e_recusado_sem_criar(client, elaborando):
    """FR-10122: a recusa nomeia a Etapa, e o digitado volta."""
    resposta = _gravar(client, elaborando, entrevista(inicio=""))
    assert resposta.status_code == 200
    corpo = resposta.content.decode()
    assert "Informe o início do novo Evento da Etapa Entrevista" in corpo
    assert '<option value="novo" selected' in corpo
    resposta = _gravar(
        client, elaborando, entrevista(inicio="2027-02-04T08:00", fim="2027-02-02T08:00")
    )
    assert "termina antes de começar" in resposta.content.decode()
    assert _criados() == []


def test_renomear_a_etapa_acompanha_a_descricao_composta(client, elaborando):
    """FR-10124."""
    _gravar(client, elaborando, entrevista())
    [criado] = _criados()
    _gravar(
        client,
        elaborando,
        entrevista(evento=str(criado.id), **{"etapa-0-name": "Entrevista online"}),
    )
    criado.refresh_from_db()
    assert criado.description == "Avaliação — Entrevista online"


def test_remover_a_etapa_deixa_o_evento_no_cronograma(client, elaborando):
    """FR-10123."""
    _gravar(client, elaborando, entrevista())
    _gravar(
        client,
        elaborando,
        {
            "etapa-0-id": "aaaaaaaa-0000-4000-8000-000000199102",
            "etapa-0-order": "1",
            "etapa-0-name": "Outra",
            "etapa-0-forma": "PONTUADA",
            "etapa-0-caraterPorForma": "1",
            "etapa-0-alcance": "TODAS",
            "etapa-0-scheduleEventId": "",
        },
    )
    assert len(_criados()) == 1


def test_o_seletor_mostra_o_periodo_e_nao_repete_o_tipo(client, elaborando):
    """Oportunidade 6 do teste visual: quem criou "de 2 a 4 de fevereiro" confere o que criou."""
    _gravar(client, elaborando, entrevista())
    [criado] = _criados()
    corpo = client.get(etapa(elaborando, "etapas")).content.decode()
    opcao = next(linha for linha in corpo.split("<option") if f'value="{criado.id}"' in linha)
    assert "Avaliação · 02/02/2027 08:00 a 04/02/2027 18:00 — Entrevista" in opcao
    assert "Avaliação — Entrevista" not in opcao
