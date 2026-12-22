"""O instante do sorteio por data e hora na composição (202).

O campo "Quando a extração acontece" era texto em RFC 3339 com fuso, e é o achado E-22 da
descoberta do rito do sorteio. Estes casos olham as quatro coisas que a troca do campo mexe: o que
a página desenha, o que a gravação grava, o que reabrir e regravar preservam, e o que o "Conferir
na Caixa" e a recusa dizem.
"""

import re

import pytest
from django.urls import reverse

from processo_seletivo.editais.models.perfis import MarcoClassificatorio
from processo_seletivo.processos.models import Edital
from tests.interface.test_compor import PERFIL
from tests.interface.test_compor_classificacao import MARCO, marco_form
from tests.interface.test_metodo_do_marco import (
    METODO_COMUM_NO_FORMULARIO,
    METODO_NO_FORMULARIO,
)

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

COMUM = "edital-draw"
DO_MARCO = f"marco-{PERFIL}-0-draw"
POR_SORTEIO = {f"marco-{PERFIL}-0-orderProduction": "POR_SORTEIO"}


def _url(edital):
    return reverse("interface:compor-etapa", args=[edital.id, "classificacao"])


def _gravar(client, edital, **campos):
    resposta = client.post(_url(edital), marco_form(**POR_SORTEIO, **campos))
    assert resposta.status_code == 302, resposta.content.decode()[:2000]
    return resposta


def _pagina(client, edital):
    return client.get(_url(edital)).content.decode()


def _comum(**campos):
    return {**METODO_COMUM_NO_FORMULARIO, **campos}


def _do_marco(**campos):
    return {**METODO_NO_FORMULARIO, **campos}


def _campo(corpo, prefixo):
    """O `<input>` do instante, pelo `id`."""
    achado = re.search(rf'<input[^>]*id="{prefixo}-occurrenceAt"[^>]*>', corpo, re.S)
    assert achado, f"o campo {prefixo}-occurrenceAt não está na página"
    return achado.group(0)


def _oculto(corpo, prefixo):
    achado = re.search(
        rf'<input type="hidden" name="{prefixo}-occurrenceAtGravado" value="([^"]*)">', corpo
    )
    return achado.group(1) if achado else None


def _gravado_comum(edital):
    return Edital.objects.get(pk=edital.pk).metodo_de_sorteio_comum["occurrenceAt"]


def _gravado_do_marco():
    return MarcoClassificatorio.objects.get(pk=MARCO).metodo_de_sorteio["occurrenceAt"]


# --- US1: data e hora, sem formato (FR-10500 a FR-10502) ----------------------------------------


def test_os_dois_metodos_pedem_data_e_hora_sem_formato(client, com_etapas):
    _gravar(client, com_etapas)
    corpo = _pagina(client, com_etapas)

    for prefixo in (COMUM, DO_MARCO):
        campo = _campo(corpo, prefixo)
        assert 'type="datetime-local"' in campo
        assert "placeholder" not in campo
    assert "T20:00:00-03:00" not in corpo
    assert "RFC 3339" not in corpo
    assert "Com fuso" not in corpo


def test_o_metodo_comum_grava_o_informado_no_fuso_institucional(client, com_etapas):
    _gravar(client, com_etapas, **_comum(**{f"{COMUM}-occurrenceAt": "2026-11-20T20:00"}))

    assert _gravado_comum(com_etapas) == "2026-11-20T20:00:00-03:00"


def test_o_metodo_do_marco_grava_o_informado_no_fuso_institucional(client, com_etapas):
    _gravar(client, com_etapas, **_do_marco(**{f"{DO_MARCO}-occurrenceAt": "2026-11-20T20:00"}))

    assert _gravado_do_marco() == "2026-11-20T20:00:00-03:00"


def test_o_metodo_comum_ganha_a_ajuda_acessivel(client, com_etapas):
    corpo = _pagina(client, com_etapas)

    assert 'aria-describedby="ajuda-edital-draw-occurrenceAt ' in _campo(corpo, COMUM)
    assert 'id="ajuda-edital-draw-occurrenceAt"' in corpo


# --- US2: reabrir mostra o gravado; regravar sem tocar preserva (FR-10503 a FR-10506) --------


@pytest.mark.parametrize(
    "gravado",
    ["2026-11-20T20:00:00-03:00", "2026-11-20T21:00:00-02:00", "2026-11-20T20:00:30-03:00"],
)
def test_reabrir_e_regravar_sem_tocar_preserva_o_texto(client, com_etapas, gravado):
    """SC-4302: o formulário reenviado é o que a página desenhou, campo e oculto."""
    _gravar(client, com_etapas, **_comum(**{f"{COMUM}-occurrenceAt": gravado}))
    assert _gravado_comum(com_etapas) == gravado

    corpo = _pagina(client, com_etapas)
    assert 'value="2026-11-20T20:00"' in _campo(corpo, COMUM)
    assert _oculto(corpo, COMUM) == gravado

    _gravar(
        client,
        com_etapas,
        **_comum(
            **{
                f"{COMUM}-occurrenceAt": "2026-11-20T20:00",
                f"{COMUM}-occurrenceAtGravado": _oculto(corpo, COMUM),
            }
        ),
    )
    assert _gravado_comum(com_etapas) == gravado


def test_mudar_o_minuto_grava_o_novo_no_fuso_institucional(client, com_etapas):
    _gravar(client, com_etapas, **_comum(**{f"{COMUM}-occurrenceAt": "2026-11-20T21:00:00-02:00"}))

    _gravar(
        client,
        com_etapas,
        **_comum(
            **{
                f"{COMUM}-occurrenceAt": "2026-11-21T19:00",
                f"{COMUM}-occurrenceAtGravado": "2026-11-20T21:00:00-02:00",
            }
        ),
    )

    assert _gravado_comum(com_etapas) == "2026-11-21T19:00:00-03:00"


def test_o_metodo_do_marco_tambem_mostra_e_preserva(client, com_etapas):
    _gravar(
        client,
        com_etapas,
        **_do_marco(**{f"{DO_MARCO}-occurrenceAt": "2026-11-20T21:00:00-02:00"}),
    )

    corpo = _pagina(client, com_etapas)
    assert 'value="2026-11-20T20:00"' in _campo(corpo, DO_MARCO)
    assert _oculto(corpo, DO_MARCO) == "2026-11-20T21:00:00-02:00"


def test_o_metodo_que_espera_a_extracao_continua_gravando_vazio(client, com_etapas):
    _gravar(
        client,
        com_etapas,
        **_do_marco(**{f"{DO_MARCO}-occurrence": "", f"{DO_MARCO}-occurrenceAt": ""}),
    )

    assert _gravado_do_marco() == ""
    corpo = _pagina(client, com_etapas)
    assert 'value=""' in _campo(corpo, DO_MARCO)
    assert _oculto(corpo, DO_MARCO) is None


def test_o_ilegivel_volta_com_o_campo_vazio_e_a_recusa_nova(client, com_etapas):
    """FR-10506: só chega por fora da tela; a recusa diz o campo e o que fazer (FR-10509)."""
    resposta = client.post(
        _url(com_etapas),
        marco_form(**POR_SORTEIO, **_comum(**{f"{COMUM}-occurrenceAt": "amanhã à noite"})),
    )
    corpo = resposta.content.decode()

    assert resposta.status_code == 200
    assert "não é uma data e hora válida" in corpo
    assert 'value=""' in _campo(corpo, COMUM)


def test_somente_leitura_mostra_o_gravado_desabilitado(client, com_etapas):
    """FR-10508: o Edital que saiu da elaboração mostra o instante, sem deixar mudá-lo."""
    _gravar(client, com_etapas, **_comum(**{f"{COMUM}-occurrenceAt": "2026-11-20T20:00"}))
    Edital.objects.filter(pk=com_etapas.pk).update(status=Edital.Status.EM_REVISAO)

    campo = _campo(_pagina(client, com_etapas), COMUM)

    assert "disabled" in campo
    assert 'value="2026-11-20T20:00"' in campo


# --- US3: o "Conferir na Caixa" lê o instante da tela (FR-10507) --------------------------------


def _conferir(client, edital, **campos):
    return client.get(
        reverse("interface:fragmento-conferir-referencia"),
        {
            "edital": str(edital.id),
            "prefixo": COMUM,
            f"{COMUM}-source": "Loteria Federal",
            f"{COMUM}-occurrence": "6200",
            **campos,
        },
    ).content.decode()


def test_conferir_considera_o_campo_de_data_e_hora(client, com_etapas, caixa):
    texto = _conferir(client, com_etapas, **{f"{COMUM}-occurrenceAt": "2027-02-06T19:00"})

    assert "06/02/2027" in texto


def test_conferir_considera_o_evento_quando_o_campo_esta_vazio(client, com_etapas, caixa):
    texto = _conferir(
        client,
        com_etapas,
        **{f"{COMUM}-occurrenceAt": "", f"{COMUM}-occurrenceEvent": "2027-02-06T19:00:00-03:00"},
    )

    assert "06/02/2027" in texto


def test_conferir_com_os_dois_vale_o_campo(client, com_etapas, caixa):
    texto = _conferir(
        client,
        com_etapas,
        **{
            f"{COMUM}-occurrenceAt": "2027-02-10T19:00",
            f"{COMUM}-occurrenceEvent": "2027-02-06T19:00:00-03:00",
        },
    )

    assert "10/02/2027" in texto
    assert "06/02/2027" not in texto


def test_o_botao_envia_o_evento_escolhido(client, com_etapas):
    _gravar(client, com_etapas)
    corpo = _pagina(client, com_etapas)

    for prefixo in (COMUM, DO_MARCO):
        assert f"#{prefixo}-occurrenceAt, #{prefixo}-occurrenceEvent" in corpo


# --- US4: a recusa diz o campo e o que fazer (FR-10509) -----------------------------------------


def test_gravar_sem_instante_mostra_a_recusa_pelo_rotulo(client, com_etapas):
    resposta = client.post(
        _url(com_etapas),
        marco_form(**POR_SORTEIO, **_comum(**{f"{COMUM}-occurrenceAt": ""})),
    )
    corpo = resposta.content.decode()

    assert resposta.status_code == 200
    assert "informe a data e a hora da extração" in corpo
    assert "occurrenceAt`" not in corpo
