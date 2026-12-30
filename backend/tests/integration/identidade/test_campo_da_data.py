"""O campo de data de nascimento com máscara e calendário, do lado do servidor (191, US4 e US5).

O comportamento da máscara e do calendário é do navegador (`tests/navegador/test_campo_da_data.py`).
Aqui fica o que o servidor promete ao script: os atributos que o ligam, os limites que ele respeita,
a ausência dele quando a data está congelada — e que, sem script, nada muda (FR-9348).
"""

from datetime import date

import pytest
from django.contrib.staticfiles import finders
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.identidade.application import associacao
from processo_seletivo.identidade.models import CandidateIdentity
from processo_seletivo.inscricoes.domain.pessoais import (
    DataDeNascimentoRecusada,
    ler_data_de_nascimento,
    limites_da_data_de_nascimento,
)
from processo_seletivo.inscricoes.models import Inscricao
from tests.fixtures.candidato import PERFIL_DOCENTE

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

SCRIPT = "portal/data.js"


@pytest.fixture
def nova(client):
    identidade = associacao.criar_identidade_com("data@exemplo.test", "data@exemplo.test")
    sessao = client.session
    sessao["portal_identidade"] = str(identidade.pk)
    sessao.save()
    return identidade


def _campo(corpo):
    inicio = corpo.index('id="data_nascimento"')
    return corpo[corpo.rindex("<input", 0, inicio) : corpo.index(">", inicio)]


def test_o_campo_editavel_liga_mascara_e_calendario_com_os_limites(client, nova):
    """FR-9340, FR-9343, FR-9346: os atributos que o script lê, na data de Brasília."""
    minima, maxima = limites_da_data_de_nascimento(timezone.localdate())

    corpo = client.get(reverse("portal:meus-dados")).content.decode()
    campo = _campo(corpo)

    assert "data-data" in campo
    assert "data-calendario" in campo
    assert f'data-minima="{minima:%Y-%m-%d}"' in campo
    assert f'data-maxima="{maxima:%Y-%m-%d}"' in campo
    assert SCRIPT in corpo


def test_sem_script_o_campo_e_o_da_180(client, nova):
    """FR-9348: o que o navegador sem script vê é o campo de texto, a dica e o preenchimento."""
    corpo = client.get(reverse("portal:meus-dados")).content.decode()
    campo = _campo(corpo)

    assert 'type="text"' in campo
    assert 'inputmode="numeric"' in campo
    assert 'autocomplete="bday"' in campo
    assert "Dia/mês/ano, por exemplo 07/03/1998." in corpo
    # O botão e o diálogo são criados pelo script: sem ele, não há botão que não funcione.
    assert "Escolher no calendário" not in corpo


def test_a_data_congelada_nao_tem_calendario(client, nova, selecao):
    """FR-9348: somente leitura, sem máscara, sem calendário e sem o script."""
    CandidateIdentity.objects.filter(pk=nova.pk).update(
        nome_civil="Maria Silva", cpf_normalizado="12345678909", data_nascimento=date(1998, 3, 7)
    )
    agora = timezone.now()
    versao = selecao.versoes_consolidadas.latest("materialized_at")
    Inscricao.objects.create(
        identity_subject=nova.subject,
        edital=selecao,
        profile_id=PERFIL_DOCENTE,
        status=Inscricao.Status.SUBMETIDA,
        nome_civil="Maria Silva",
        cpf="123.456.789-09",
        cpf_normalizado="12345678909",
        data_nascimento=date(1998, 3, 7),
        email="data@exemplo.test",
        versao_reconhecida=versao,
        versao_aceita=versao,
        declaracoes_aceitas_em=agora,
        submitted_at=agora,
        protocolo="INS-2026-DATA0191",
        created_at=agora,
    )

    corpo = client.get(reverse("portal:meus-dados")).content.decode()
    campo = _campo(corpo)

    assert "readonly" in campo
    assert "data-calendario" not in campo
    assert "data-data" not in campo
    assert SCRIPT not in corpo


def test_a_data_que_o_calendario_preenche_e_aceita(client, nova):
    """FR-9345, FR-9347: o calendário escreve `dd/mm/aaaa`, e o servidor continua decidindo."""
    resposta = client.post(
        reverse("portal:meus-dados"),
        {"nome": "Joana Lima", "cpf": "123.456.789-09", "data_nascimento": "07/03/1985"},
    )

    nova.refresh_from_db()
    assert resposta.status_code == 302
    assert nova.data_nascimento == date(1985, 3, 7)


def test_o_script_existe_e_nao_guarda_nada_no_aparelho():
    """FR-9348: a data não vai para o armazenamento do navegador."""
    caminho = finders.find(SCRIPT)
    assert caminho
    with open(caminho, encoding="utf-8") as arquivo:
        codigo = arquivo.read()
    assert "localStorage" not in codigo
    assert "sessionStorage" not in codigo
    assert "document.cookie" not in codigo
    assert "fetch(" not in codigo
    assert "XMLHttpRequest" not in codigo


@pytest.mark.parametrize(
    ("hoje", "minima", "maxima"),
    [
        (date(2026, 12, 16), date(1905, 12, 17), date(2026, 12, 15)),
        (date(2026, 1, 1), date(1905, 1, 2), date(2025, 12, 31)),
        # 29/02 sem correspondente 121 anos antes: o primeiro dia aceito é 01/03.
        (date(2028, 2, 29), date(1907, 3, 1), date(2028, 2, 28)),
    ],
)
def test_os_limites_sao_os_da_regra_do_servidor(hoje, minima, maxima):
    """FR-9346: o primeiro e o último dia que `ler_data_de_nascimento` aceita, e não um a mais."""
    assert limites_da_data_de_nascimento(hoje) == (minima, maxima)
    assert ler_data_de_nascimento(f"{minima:%d/%m/%Y}", hoje) == minima
    assert ler_data_de_nascimento(f"{maxima:%d/%m/%Y}", hoje) == maxima
    for fora in (minima.toordinal() - 1, maxima.toordinal() + 1):
        with pytest.raises(DataDeNascimentoRecusada):
            ler_data_de_nascimento(f"{date.fromordinal(fora):%d/%m/%Y}", hoje)
