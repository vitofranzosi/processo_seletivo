"""Quem elabora responde onde se publica e como se atende, uma vez (217, US3, US4)."""

import html
import re

import pytest
from django.urls import reverse

from processo_seletivo.editais.models.perfis import PerfilVaga
from processo_seletivo.interface import revisao
from tests.fixtures.snapshot import EVENTO
from tests.interface.test_aplicar_a_todos import _impressao, _perfis_no_formulario, _texto, _url
from tests.unit.editais.test_atendimento_da_convocacao import documento, edital

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


def um_evento(alvo):
    from processo_seletivo.editais.models.cronograma import Cronograma, EventoCronograma

    cronograma, _ = Cronograma.objects.get_or_create(edital=alvo)
    return EventoCronograma.objects.create(
        cronograma=cronograma,
        type="Matrícula",
        description="Entrega de documentos",
        start_at="2026-12-28T12:00:00+00:00",
        end_at="2026-12-30T20:00:00+00:00",
        order=1,
        location="Campus Serra",
    )


def enviar(client, alvo, **campos):
    return client.post(_url(alvo, "perfis"), {**_perfis_no_formulario(), **campos})


def test_as_duas_perguntas_ficam_juntas_e_nada_vem_marcado(client, tres_perfis):
    """FR-12003, UX-3600, UX-3601: cada opção diz a consequência, e nenhuma é o valor inicial."""
    corpo = client.get(_url(tres_perfis, "perfis")).content.decode()
    do_perfil = re.search(r'<select id="perfil-0-callAttendance".*?</select>', corpo, re.S).group()
    assert "selected" not in do_perfil and "Nada a fazer — valem os documentos" in do_perfil
    assert "o portal mostra a lista e não recebe arquivo" in do_perfil
    assert corpo.index("perfil-0-callForm") < corpo.index("perfil-0-callAttendance")
    assert 'id="lugar-da-convocacao"' in corpo


def test_o_lugar_e_do_edital_e_sobrevive_as_outras_etapas(client, tres_perfis):
    """FR-12006: gravar outra etapa não o apaga; a que o pergunta o muda."""
    assert (
        enviar(
            client,
            tres_perfis,
            **{"edital-callVenue": "OTHER", "edital-callVenueAddress": "https://x.ifes.edu.br"},
        ).status_code
        == 302
    )
    tres_perfis.refresh_from_db()
    assert tres_perfis.lugar_da_convocacao == "OTHER"
    client.post(_url(tres_perfis, "conteudo"), {})
    tres_perfis.refresh_from_db()
    assert tres_perfis.endereco_da_convocacao == "https://x.ifes.edu.br"
    enviar(client, tres_perfis, **{"edital-callVenue": "GPS", "edital-callVenueAddress": "sobra"})
    tres_perfis.refresh_from_db()
    assert (tres_perfis.lugar_da_convocacao, tres_perfis.endereco_da_convocacao) == ("GPS", "")


def test_a_resposta_do_perfil_volta_a_tela_e_o_evento_so_acompanha_quem_atende_fora(
    client, tres_perfis
):
    evento = str(um_evento(tres_perfis).id)
    enviar(
        client,
        tres_perfis,
        **{
            "perfil-0-callAttendance": "IN_PERSON",
            "perfil-0-callAttendanceEventId": evento,
            "perfil-1-callAttendance": "NOTHING",
            "perfil-1-callAttendanceEventId": evento,
        },
    )
    lidos = {
        p.code: (p.atendimento_da_convocacao, str(p.evento_do_atendimento or ""))
        for p in PerfilVaga.objects.filter(edital=tres_perfis)
    }
    assert lidos["LP01"] == ("IN_PERSON", evento) and lidos["LP02"] == ("NOTHING", "")
    assert lidos["LP03"] == ("", "")
    corpo = client.get(_url(tres_perfis, "perfis")).content.decode()
    assert re.search(rf'<option value="{evento}" selected>', corpo)
    client.post(_url(tres_perfis, "conteudo"), {})
    assert PerfilVaga.objects.get(code="LP01").atendimento_da_convocacao == "IN_PERSON"


def aplicar(client, alvo, campo, valor, formulario):
    dados = {**formulario, f"edital-{campo}": valor}
    previa = client.post(_url(alvo, "perfis"), {**dados, "aplicar": f"edital:{campo}"})
    return previa, client.post(
        _url(alvo, "perfis"),
        {
            **dados,
            "confirmar_aplicacao": f"edital:{campo}",
            "aplicar_destino": ["0", "1", "2"],
            "aplicar_impressao": _impressao(previa.content.decode()),
        },
    )


def test_declarada_uma_vez_vai_a_todos_e_o_evento_tambem(client, tres_perfis):
    """FR-12007, SC-5803: forma, lugar, atendimento e Evento são quatro respostas."""
    previa, resposta = aplicar(
        client, tres_perfis, "callAttendance", "IN_PERSON", _perfis_no_formulario()
    )
    assert "3 nascem" in _texto(previa) and "Pessoalmente" in _texto(previa)
    assert resposta.status_code == 302, resposta.content
    evento = um_evento(tres_perfis)
    com_a_forma = _perfis_no_formulario(
        **{f"perfil-{i}-callAttendance": "IN_PERSON" for i in range(3)}
    )
    previa, resposta = aplicar(
        client, tres_perfis, "callAttendanceEventId", str(evento.id), com_a_forma
    )
    assert "Entrega de documentos" in _texto(previa)
    assert resposta.status_code == 302, resposta.content
    assert set(PerfilVaga.objects.values_list("evento_do_atendimento", flat=True)) == {evento.id}


def test_o_evento_nao_alcanca_quem_nao_atende_fora(client, tres_perfis):
    evento = str(um_evento(tres_perfis).id)
    previa = enviar(
        client,
        tres_perfis,
        **{"edital-callAttendanceEventId": evento, "aplicar": "edital:callAttendanceEventId"},
    )
    assert "3 ficam fora do alcance" in _texto(previa)


def test_o_perfil_novo_nasce_com_a_resposta_que_todos_dao(client, tres_perfis):
    PerfilVaga.objects.update(atendimento_da_convocacao="NOTHING")
    corpo = client.get(
        reverse("interface:fragmento-perfil") + f"?edital={tres_perfis.id}"
    ).content.decode()
    assert re.search(r'<option value="NOTHING" selected>', corpo)


# --- A Revisão põe a página ao lado do texto (FR-12008) -------------------------------------------


def bloco(conteudo):
    achado = [b for b in revisao.blocos(conteudo) if b["titulo"] == "O que a pessoa convocada lerá"]
    return html.unescape(" | ".join(achado[0]["itens"][0]["linhas"])) if achado else ""


def test_a_revisao_diz_o_que_a_pessoa_lera_e_o_texto_do_edital():
    conteudo = edital("IN_PERSON", evento=EVENTO["B"], documentos=[documento()])
    conteudo["schedule"][1].update(location="Campus Serra", endAt="2026-10-05T20:00:00+00:00")
    conteudo["sections"] = [
        {
            "id": "s",
            "key": "matricula",
            "title": "Matrícula",
            "order": 1,
            "type": "TEXTUAL",
            "content": "Compareça ao campus com os originais.",
        }
    ]
    lido = bloco(conteudo)
    assert "Entregar os documentos pessoalmente. Quando: De 01/10/2026" in lido
    assert "Onde: Campus Serra." in lido
    assert "O texto do Edital em «Matrícula»: Compareça ao campus" in lido
    assert "Onde a convocação é publicada: Na página desta seleção, no GPS" in lido


@pytest.mark.parametrize(
    "forma, dito",
    [
        ("NOTHING", "Você não precisa fazer nada."),
        ("VIA_GPS", "Enviar pela área do candidato: Histórico escolar."),
        ("STATED_IN_CALL", "O que a comissão escrever em cada convocação."),
        ("OTHER_CHANNEL", "Atender por outro canal."),
    ],
)
def test_a_previa_de_cada_resposta(forma, dito):
    documentos = [] if forma == "NOTHING" else [documento()]
    assert dito in bloco(edital(forma, documentos=documentos))


def test_perfis_que_diferem_sao_nomeados():
    conteudo = edital("NOTHING")
    conteudo["profiles"][0]["callAttendance"] = "STATED_IN_CALL"
    lido = bloco(conteudo)
    assert "A pessoa convocada lerá (P1)" in lido and "(P2, P3)" in lido


def test_sem_resposta_a_revisao_nao_inventa():
    """FR-12001: o texto manda comparecer, e nada se deduz dele."""
    conteudo = edital(None, callVenue=None)
    assert "A pessoa convocada lerá" not in bloco(conteudo)
    assert "não declarado neste Edital" in bloco(conteudo)
