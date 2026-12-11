"""A composição da publicação própria pela tela (185, revisão de 11/12/2026).

A opção só aparece na Etapa decisória restrita (FR-8700), e o vínculo com o Cronograma é do GPS:
quem elabora informa os períodos, e a gravação da Etapa cria, reaproveita ou remove os Eventos
marcados com ela (FR-8711, FR-8712, D-002). A divisão do trabalho é a do alcance da `163`: **a folha
esconde, o servidor descarta**.
"""

import re
from pathlib import Path

import pytest

from processo_seletivo.editais.models.cronograma import EventoCronograma
from processo_seletivo.editais.models.etapas import EtapaAvaliacao
from tests.interface.conftest import compor_rascunho, identificar
from tests.interface.test_compor import etapa, etapas_form, eventos, perfis

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

FOLHA = (
    Path(__file__).resolve().parents[2]
    / "processo_seletivo/interface/static/interface/gestao/telas.css"
)
PERIODOS = {
    "CONVOCACAO": ("2026-11-02T09:00", ""),
    "PRELIMINAR": ("2026-11-10T09:00", ""),
    "RECURSO": ("2026-11-11T09:00", "2026-11-12T18:00"),
    "DEFINITIVA": ("2026-11-16T09:00", ""),
}


@pytest.fixture
def elaborando(client, seletor_ligado, edital):
    identificar(client, "ana.elaboradora", ["elaborador"])
    compor_rascunho(client, edital, perfis(), eventos())
    edital.refresh_from_db()
    return edital


def verificacao(publica="1", periodos=None, **extras):
    """A Etapa 0 como verificação PcD: decisória, restrita, com os quatro períodos."""
    dados = {
        "etapa-0-name": "Verificação PcD",
        "etapa-0-forma": "DECISORIA",
        "etapa-0-rotuloFavoravel": "Confirmada",
        "etapa-0-rotuloDesfavoravel": "Não confirmada",
        "etapa-0-minimumScore": "",
        "etapa-0-weight": "",
        "etapa-0-classificatory": "",
        "etapa-0-alcance": "RESTRITA",
        "etapa-0-modalityCodes": ["PCD"],
        "etapa-0-publicaResultadoProprio": publica,
    }
    for papel, (inicio, fim) in (PERIODOS if periodos is None else periodos).items():
        dados[f"etapa-0-resultado-{papel}-inicio"] = inicio
        dados[f"etapa-0-resultado-{papel}-fim"] = fim
    return etapas_form(**{**dados, **extras})


def _vinculados():
    return {
        evento.papel_no_resultado: evento
        for evento in EventoCronograma.objects.filter(etapa_do_resultado__isnull=False)
    }


def _verificacao():
    return EtapaAvaliacao.objects.get(name="Verificação PcD")


def test_a_opcao_mora_no_bloco_da_etapa_decisoria_restrita(client, elaborando):
    """FR-8700, D-004: a opção e os períodos ficam no bloco que a folha esconde fora do recorte."""
    client.post(etapa(elaborando, "etapas"), etapas_form())
    corpo = client.get(etapa(elaborando, "etapas")).content.decode()
    bloco = corpo.split('<div class="campos dependentes so-decisoria so-restrita">')[1]

    assert 'name="etapa-0-publicaResultadoProprio"' in bloco.split("</div>")[0]
    assert 'class="opcoes so-resultado-proprio"' in bloco
    folha = FOLHA.read_text(encoding="utf-8")
    assert ".so-decisoria" in folha and ".so-restrita" in folha
    assert (
        'fieldset.etapa:has(select[name$="-publicaResultadoProprio"] option[value="0"]:checked)'
        " .so-resultado-proprio" in folha
    )


def test_sim_cria_os_quatro_eventos_vinculados_a_etapa(client, elaborando):
    """FR-8711: quem elabora só informa os períodos; o GPS cria e vincula os Eventos."""
    resposta = client.post(etapa(elaborando, "etapas"), verificacao())

    assert resposta.status_code == 302, resposta.content
    assert _verificacao().publica_resultado_proprio is True
    vinculados = _vinculados()
    assert set(vinculados) == {"CONVOCACAO", "PRELIMINAR", "RECURSO", "DEFINITIVA"}
    assert {evento.etapa_do_resultado_id for evento in vinculados.values()} == {_verificacao().id}
    recurso = vinculados["RECURSO"]
    assert recurso.description == "Período de recurso — Verificação PcD"
    assert recurso.end_at is not None
    # O Evento das inscrições continua lá, sem marca, e a ordem não tem buraco.
    assert EventoCronograma.objects.filter(etapa_do_resultado__isnull=True).count() == 1
    assert sorted(EventoCronograma.objects.values_list("order", flat=True)) == [1, 2, 3, 4, 5]


def test_gravar_de_novo_reaproveita_os_eventos_e_preserva_o_ajuste(client, elaborando):
    """D-002: o Evento vinculado é o mesmo; só as datas mudam, e o local digitado fica."""
    client.post(etapa(elaborando, "etapas"), verificacao())
    antes = _vinculados()
    EventoCronograma.objects.filter(pk=antes["RECURSO"].pk).update(location="Sala 3")
    novos = {**PERIODOS, "RECURSO": ("2026-11-11T09:00", "2026-11-13T18:00")}

    resposta = client.post(etapa(elaborando, "etapas"), verificacao(periodos=novos))

    assert resposta.status_code == 302, resposta.content
    depois = _vinculados()
    assert {p: e.pk for p, e in depois.items()} == {p: e.pk for p, e in antes.items()}
    assert depois["RECURSO"].location == "Sala 3"
    assert depois["RECURSO"].end_at > antes["RECURSO"].end_at


def test_nao_remove_os_eventos_vinculados(client, elaborando):
    """FR-8712: o Não leva embora os Eventos da Etapa, e nada mais."""
    client.post(etapa(elaborando, "etapas"), verificacao())

    resposta = client.post(etapa(elaborando, "etapas"), verificacao(publica="0"))

    assert resposta.status_code == 302, resposta.content
    assert _verificacao().publica_resultado_proprio is False
    assert _vinculados() == {}
    assert EventoCronograma.objects.count() == 1


def test_o_sim_fora_do_recorte_e_descartado(client, elaborando):
    """D-004: a Etapa que alcança todas as inscrições não grava Sim nem ganha Eventos."""
    resposta = client.post(etapa(elaborando, "etapas"), verificacao(**{"etapa-0-alcance": "TODAS"}))

    assert resposta.status_code == 302, resposta.content
    assert _verificacao().publica_resultado_proprio is False
    assert _vinculados() == {}


def test_o_periodo_sem_inicio_e_recusado_junto_do_campo(client, elaborando):
    """D-002: sem o início do recurso não há Evento, e a recusa aparece no período que falta."""
    sem_recurso = {**PERIODOS, "RECURSO": ("", "")}

    resposta = client.post(etapa(elaborando, "etapas"), verificacao(periodos=sem_recurso))

    corpo = resposta.content.decode()
    assert resposta.status_code == 200
    assert "Informe o início de «Período de recurso» da Etapa Verificação PcD" in corpo
    assert 'id="recusa-etapa-0-RECURSO"' in corpo
    assert not EtapaAvaliacao.objects.filter(name="Verificação PcD").exists()
    assert _vinculados() == {}


def test_gravar_outra_etapa_do_assistente_preserva_o_vinculo(client, elaborando):
    """D-002: `eventos_persistidos` reenvia a marca, e gravar os Perfis não a apaga."""
    client.post(etapa(elaborando, "etapas"), verificacao())

    compor_rascunho(client, elaborando, perfis())

    assert set(_vinculados()) == {"CONVOCACAO", "PRELIMINAR", "RECURSO", "DEFINITIVA"}
    assert _verificacao().publica_resultado_proprio is True


def test_o_cronograma_mostra_o_vinculo_e_nao_oferece_remover(client, elaborando):
    """FR-8712: o cartão do Evento vinculado diz a que Etapa pertence e não tem lixeira."""
    client.post(etapa(elaborando, "etapas"), verificacao())

    corpo = client.get(etapa(elaborando, "cronograma")).content.decode()

    assert "Período de recurso da Etapa Verificação PcD" in corpo
    cartoes = re.findall(r'<fieldset class="linha evento.*?</fieldset>', corpo, flags=re.S)
    vinculados = [cartao for cartao in cartoes if "da Etapa Verificação PcD" in cartao]
    assert len(vinculados) == 4
    assert all("Remover este Evento" not in cartao for cartao in vinculados)
    livres = [cartao for cartao in cartoes if "da Etapa Verificação PcD" not in cartao]
    assert livres and all("Remover este Evento" in cartao for cartao in livres)


def test_a_recusa_no_cronograma_reexibe_o_vinculo_sem_lixeira(client, elaborando):
    """FR-8712: reexibido o que foi digitado, o Evento vinculado continua sem o botão de remover."""
    from processo_seletivo.interface import forms

    client.post(etapa(elaborando, "etapas"), verificacao())
    dados = {}
    for indice, evento in enumerate(forms.eventos_do_edital(elaborando)):
        for campo in ("id", "type", "description", "startAt", "endAt", "order", "location"):
            dados[f"evento-{indice}-{campo}"] = evento[campo]
    # O Evento livre termina antes de começar: a gravação é recusada e a tela volta do digitado.
    dados["evento-0-endAt"] = "2026-09-01T09:00"

    resposta = client.post(etapa(elaborando, "cronograma"), dados)

    corpo = resposta.content.decode()
    assert resposta.status_code == 200
    cartoes = re.findall(r'<fieldset class="linha evento.*?</fieldset>', corpo, flags=re.S)
    vinculados = [cartao for cartao in cartoes if "da Etapa Verificação PcD" in cartao]
    assert len(vinculados) == 4
    assert all("Remover este Evento" not in cartao for cartao in vinculados)


def test_renomear_a_etapa_renomeia_a_descricao_composta_pelo_gps(client, elaborando):
    """A descrição que o GPS compôs acompanha o nome; a reescrita no Cronograma fica (D-002)."""
    client.post(etapa(elaborando, "etapas"), verificacao())
    reescrita = _vinculados()["DEFINITIVA"]
    EventoCronograma.objects.filter(pk=reescrita.pk).update(description="Lista final da PcD")

    client.post(etapa(elaborando, "etapas"), verificacao(**{"etapa-0-name": "Banca PcD"}))

    vinculados = _vinculados()
    assert vinculados["RECURSO"].description == "Período de recurso — Banca PcD"
    assert vinculados["DEFINITIVA"].description == "Lista final da PcD"


def test_a_etapa_acrescentada_ja_traz_os_quatro_periodos(client, elaborando):
    """D-002: o cartão novo, vindo do fragmento, tem os campos dos períodos para o Sim preencher."""
    from django.urls import reverse

    corpo = client.get(reverse("interface:fragmento-etapa", args=[elaborando.id])).content.decode()

    for papel in ("CONVOCACAO", "PRELIMINAR", "RECURSO", "DEFINITIVA"):
        assert re.search(rf'name="etapa-[^"]+-resultado-{papel}-inicio"', corpo), papel


def test_o_evento_da_etapa_nao_oferece_os_eventos_da_publicacao_propria(client, elaborando):
    """D-002: os quatro Eventos vinculados são da publicação, e não o Evento da verificação.

    O seletor do Evento da Etapa os oferecia, e escolher "Resultado preliminar" como o Evento da
    entrevista era configuração que nada recusava. Eles saem do seletor, no cartão gravado e no
    acrescentado; o Evento comum continua lá.
    """
    from django.urls import reverse

    client.post(etapa(elaborando, "etapas"), verificacao())
    vinculados = {str(evento.pk) for evento in _vinculados().values()}
    comum = str(EventoCronograma.objects.get(etapa_do_resultado__isnull=True).pk)

    for corpo in (
        client.get(etapa(elaborando, "etapas")).content.decode(),
        client.get(reverse("interface:fragmento-etapa", args=[elaborando.id])).content.decode(),
    ):
        seletor = re.search(r'<select id="etapa-[^"]+-scheduleEventId".*?</select>', corpo, re.S)
        oferecidos = set(re.findall(r'<option value="([^"]+)"', seletor.group(0)))
        assert comum in oferecidos
        assert not oferecidos & vinculados
