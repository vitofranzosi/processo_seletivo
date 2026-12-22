"""O campo do CPF com máscara, do lado do servidor.

O comportamento da máscara é do navegador (`tests/navegador/test_campo_do_cpf.py`). Aqui fica o que
o servidor promete ao script — onde o liga e onde não — e que, sem ele, a recusa continua a mesma. A
010 apagou a máscara da 009 junto com a tela antiga, e nenhum teste percebeu.
"""

import re

import pytest
from django.contrib.staticfiles import finders
from django.urls import reverse

from processo_seletivo.identidade.application import associacao
from processo_seletivo.identidade.application import credenciais as nucleo

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

SCRIPT = "portal/cpf.js"


@pytest.fixture
def nova(client):
    identidade = associacao.criar_identidade_com("cpf@exemplo.test", "cpf@exemplo.test")
    sessao = client.session
    sessao["portal_identidade"] = str(identidade.pk)
    sessao.save()
    return identidade


def _campo(corpo):
    return re.search(r'<input[^>]*id="cpf"[^>]*>', corpo).group()


def test_seus_dados_liga_a_mascara(client, nova):
    corpo = client.get(reverse("portal:meus-dados")).content.decode()

    assert "data-cpf" in _campo(corpo)
    assert SCRIPT in corpo


def test_o_cpf_congelado_nao_tem_mascara(client, nova, monkeypatch):
    monkeypatch.setattr(nucleo, "cpf_congelado", lambda identidade: True)

    corpo = client.get(reverse("portal:meus-dados")).content.decode()

    assert "readonly" in _campo(corpo)
    assert "data-cpf" not in _campo(corpo)
    assert SCRIPT not in corpo


@pytest.mark.parametrize("cpf", ["²2345678909", "١٢٣٤٥٦٧٨٩٠٩"])
def test_algarismo_que_nao_e_de_0_a_9_e_recusado_e_nao_derruba_a_tela(client, nova, cpf):
    """O primeiro respondia 500; o segundo era gravado, e não coincidiria com o CPF comum."""
    resposta = client.post(
        reverse("portal:meus-dados"),
        {"nome": "Maria Silva", "cpf": cpf, "data_nascimento": "01/01/2000"},
    )

    assert resposta.status_code == 200
    assert "Informe um CPF com 11 dígitos." in resposta.content.decode()
    nova.refresh_from_db()
    assert nova.cpf_normalizado == ""


def test_as_mensagens_do_script_sao_as_do_servidor():
    """Duas frases para a mesma recusa ensinariam à pessoa duas regras."""
    with open(finders.find(SCRIPT), encoding="utf-8") as arquivo:
        codigo = arquivo.read()

    for cpf in ("123", "11111111111"):
        recusa = nucleo.recusas({"nome": "", "cpf": cpf}, cpf_editavel=True)["cpf"]
        assert f'"{recusa}"' in codigo


def test_o_script_nao_guarda_nem_envia_o_cpf():
    with open(finders.find(SCRIPT), encoding="utf-8") as arquivo:
        codigo = arquivo.read()

    for proibido in ("localStorage", "sessionStorage", "document.cookie", "fetch(", "XMLHttp"):
        assert proibido not in codigo
