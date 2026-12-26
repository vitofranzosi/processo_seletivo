"""O pedido de código guarda se o correio aceitou a mensagem (222, FR-12429, D-012).

**Nada muda para a pessoa.** A mensagem da tela é a mesma nos dois desfechos, como a `010` exige:
quem lê o campo novo é o diagnóstico do ambiente.
"""

import pytest
from django.core import mail
from django.urls import reverse

from processo_seletivo.identidade.application import desafio
from processo_seletivo.identidade.application import mensagem as correio_da_identidade
from processo_seletivo.identidade.models import DesafioDeAcesso

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

ENDERECO = "candidata@exemplo.test"


def _pedir(client):
    return client.post(reverse("portal:acesso"), {"email": ENDERECO})


def test_o_recibo_carrega_o_pedido_sem_mudar_o_que_a_tela_compara():
    recibo, codigo = desafio.solicitar(
        email_canonico=ENDERECO, finalidade=DesafioDeAcesso.Finalidade.ENTRAR
    )
    assert codigo and recibo.desafio_id == DesafioDeAcesso.objects.get().id
    # Igual a qualquer outro recibo, e sem o identificador na representação.
    assert recibo == desafio.Recibo()
    assert str(recibo.desafio_id) not in repr(recibo)


def test_o_codigo_aceito_pelo_correio_fica_registrado(client):
    _pedir(client)
    assert len(mail.outbox) == 1
    assert DesafioDeAcesso.objects.get().envio == DesafioDeAcesso.Envio.ACEITO


def test_o_codigo_que_nao_saiu_fica_registrado_e_a_tela_e_a_mesma(client, monkeypatch):
    """A resposta ao candidato não revela o desfecho (FR-12429; a neutralidade é da `010`)."""
    aceito = _pedir(client)
    DesafioDeAcesso.objects.all().delete()
    client.session.flush()

    def correio_fora_do_ar(**opcoes):
        raise ConnectionRefusedError("servidor de correio fora do ar")

    monkeypatch.setattr(correio_da_identidade, "entregar", correio_fora_do_ar)
    nao_enviado = _pedir(client)

    assert DesafioDeAcesso.objects.get().envio == DesafioDeAcesso.Envio.NAO_ENVIADO
    assert (nao_enviado.status_code, nao_enviado.get("Location")) == (
        aceito.status_code,
        aceito.get("Location"),
    )


def test_o_pedido_recusado_por_limite_nao_tem_desfecho_de_envio(client):
    """Nenhum código foi gerado: o campo fica vazio, e o pedido não entra na conta."""
    _pedir(client)
    _pedir(client)  # dentro da espera de reenvio
    assert DesafioDeAcesso.objects.count() == 1
    recibo, codigo = desafio.solicitar(
        email_canonico=ENDERECO, finalidade=DesafioDeAcesso.Finalidade.ENTRAR
    )
    assert codigo == "" and recibo.desafio_id is None
    desafio.registrar_envio(recibo, True)  # não levanta, e não grava nada


def test_a_falha_ao_gravar_o_desfecho_nao_se_propaga(monkeypatch):
    recibo, _ = desafio.solicitar(
        email_canonico=ENDERECO, finalidade=DesafioDeAcesso.Finalidade.ENTRAR
    )

    def sem_banco(*args, **kwargs):
        raise ConnectionError(f"não gravou {ENDERECO}")

    monkeypatch.setattr(DesafioDeAcesso.objects, "filter", sem_banco)
    desafio.registrar_envio(recibo, True)


def test_enviar_codigo_devolve_o_desfecho(monkeypatch):
    assert correio_da_identidade.enviar_codigo(para=ENDERECO, codigo="123456") is True
    assert correio_da_identidade.enviar_codigo(para=ENDERECO, codigo="") is False
    monkeypatch.setattr(
        correio_da_identidade, "entregar", lambda **o: (_ for _ in ()).throw(OSError("fora"))
    )
    assert correio_da_identidade.enviar_codigo(para=ENDERECO, codigo="123456") is False
