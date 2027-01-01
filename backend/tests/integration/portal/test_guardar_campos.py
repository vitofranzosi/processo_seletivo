"""O que se responde em "Sua inscrição" se guarda ao sair do campo, e nada além disso (275)."""

import re
from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.inscricoes.application import rascunho
from processo_seletivo.inscricoes.models import Inscricao
from tests.fixtures.candidato import JOAO, MARIA, TELEFONE, identificar
from tests.fixtures.grupos import GRUPO_2, publicar_selecao_com_grupos
from tests.fixtures.residencia import SERRA, abrir, publicar_perguntando

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


@pytest.fixture
def titular(client):
    identificar(client, MARIA)
    return client


def guardar(client, inscricao, **campos):
    campos = {nome.replace("__", "-"): valor for nome, valor in campos.items()}
    return client.post(reverse("portal:guardar-campos", args=[inscricao.pk]), campos)


def relida(inscricao):
    return Inscricao.objects.get(pk=inscricao.pk)


def test_o_telefone_se_guarda_numa_forma_so(titular, inscricao_de_maria):
    resposta = guardar(titular, inscricao_de_maria, telefone="27999990000")
    assert resposta.json() == {"guardado": True, "superados": {}}
    assert (
        resposta["Cache-Control"].startswith("private") or "no-store" in resposta["Cache-Control"]
    )
    assert relida(inscricao_de_maria).telefone == "(27) 99999-0000"


def test_o_telefone_pela_metade_nao_apaga_o_que_havia(titular, inscricao_de_maria):
    guardar(titular, inscricao_de_maria, telefone=TELEFONE)
    resposta = guardar(titular, inscricao_de_maria, telefone="27 999")
    assert resposta.status_code == 422
    assert relida(inscricao_de_maria).telefone == TELEFONE


def test_guardar_um_campo_nao_toca_nos_outros_nem_confirma_a_tela(titular, inscricao_de_maria):
    """Nem a modalidade que vier junto, nem a Retificação por reconhecer, que se confirmam."""
    Inscricao.objects.filter(pk=inscricao_de_maria.pk).update(versao_reconhecida=None)
    antes = relida(inscricao_de_maria)
    resposta = guardar(
        titular, inscricao_de_maria, telefone=TELEFONE, modalidade="qualquer", nome="Outra"
    )
    depois = relida(inscricao_de_maria)
    assert resposta.status_code == 200
    assert depois.versao_reconhecida is None
    assert (depois.modality_id, depois.nome_civil, depois.cpf) == (
        antes.modality_id,
        antes.nome_civil,
        antes.cpf,
    )
    with pytest.raises(TypeError, match="modality_id"):
        rascunho.guardar_campos(
            identidade=MARIA, inscricao=antes, dados={"modality_id": "qualquer"}
        )


def test_a_trilha_registra_so_o_que_mudou(titular, inscricao_de_maria):
    def gravacoes():
        return RegistroAuditoria.objects.filter(
            aggregate_id=inscricao_de_maria.pk, operation="GRAVAR"
        ).count()

    for telefone in (TELEFONE, TELEFONE, "27999990000"):
        guardar(titular, inscricao_de_maria, telefone=telefone)
    assert gravacoes() == 1


def test_de_outra_pessoa_ou_sem_sessao_nada_se_guarda(client, inscricao_de_maria):
    assert guardar(client, inscricao_de_maria, telefone=TELEFONE).status_code in (302, 401, 404)
    identificar(client, JOAO)
    assert guardar(client, inscricao_de_maria, telefone=TELEFONE).status_code == 404
    assert relida(inscricao_de_maria).telefone == ""


def test_encerrado_o_prazo_diz_por_que_nao_guardou(titular, inscricao_de_maria, monkeypatch):
    monkeypatch.setattr(rascunho, "recebe_inscricoes", lambda **_: False)
    resposta = guardar(titular, inscricao_de_maria, telefone=TELEFONE)
    assert resposta.status_code == 409 and resposta.json()["motivo"]
    assert relida(inscricao_de_maria).telefone == ""


def test_o_grupo_se_guarda(titular, raiz_de_arquivos, api_client, manager_headers, process_payload):
    inscricao = abrir(publicar_selecao_com_grupos(api_client, manager_headers, process_payload))
    assert guardar(titular, inscricao, grupo=GRUPO_2).status_code == 200
    assert str(relida(inscricao).grupo_id) == GRUPO_2
    assert guardar(titular, inscricao, grupo="inventado").status_code == 409
    assert str(relida(inscricao).grupo_id) == GRUPO_2


def test_onde_mora_se_guarda_inteiro_ou_nao_se_guarda(
    titular, raiz_de_arquivos, api_client, manager_headers, process_payload
):
    inscricao = abrir(publicar_perguntando(api_client, manager_headers, process_payload))
    so_o_estado = guardar(titular, inscricao, residencia__estado="ES", residencia__municipio="")
    assert so_o_estado.status_code == 422
    resposta = guardar(titular, inscricao, residencia__estado="ES", residencia__municipio="Serra")
    assert resposta.status_code == 200
    html = titular.get(reverse("portal:inscricao", args=[inscricao.pk])).content.decode()
    assert re.search(r'name="residencia-municipio" value="Serra"', html), SERRA


def test_com_o_prazo_fechado_a_pagina_nao_leva_os_scripts(titular, inscricao_de_maria, monkeypatch):
    def pagina():
        endereco = reverse("portal:inscricao", args=[inscricao_de_maria.pk])
        return titular.get(endereco).content.decode()

    assert "portal/anexar.js" in pagina() and "portal/guardar.js" in pagina()
    agora = timezone.now()
    monkeypatch.setattr("django.utils.timezone.now", lambda: agora + timedelta(days=11))
    fechada = pagina()
    assert "portal/anexar.js" not in fechada and "portal/guardar.js" not in fechada


def test_o_pedido_atrasado_nao_vence_e_diz_o_que_ficou(
    titular, raiz_de_arquivos, api_client, manager_headers, process_payload
):
    """Campo a campo: o telefone atrasado fica para trás, e o grupo que veio junto se guarda."""
    inscricao = abrir(publicar_selecao_com_grupos(api_client, manager_headers, process_payload))
    novo = {"telefone": "27988881111", "antes-telefone": ["", "27999990000"]}
    guardar(titular, inscricao, **novo)
    atrasado = guardar(
        titular,
        inscricao,
        **{"telefone": "27999990000", "antes-telefone": [""], "grupo": GRUPO_2, "antes-grupo": ""},
    )
    assert atrasado.json() == {"guardado": True, "superados": {"telefone": "(27) 98888-1111"}}
    assert relida(inscricao).telefone == "(27) 98888-1111"
    assert str(relida(inscricao).grupo_id) == GRUPO_2
    # Sabendo o que está guardado, a resposta mais nova vale — também a de outra aba.
    guardar(titular, inscricao, **{"telefone": "2733330000", "antes-telefone": "27988881111"})
    assert relida(inscricao).telefone == "(27) 3333-0000"


def test_guardar_nao_escreve_na_sessao(titular, inscricao_de_maria):
    """A sessão é regravada inteira: escrevê-la aqui desfazia o "Sair" tocado logo em seguida."""
    from django.contrib.sessions.models import Session

    antes = list(Session.objects.values_list("session_key", "session_data", "expire_date"))
    resposta = guardar(titular, inscricao_de_maria, telefone=TELEFONE)
    assert resposta.status_code == 200 and "sessionid" not in resposta.cookies
    assert list(Session.objects.values_list("session_key", "session_data", "expire_date")) == antes
