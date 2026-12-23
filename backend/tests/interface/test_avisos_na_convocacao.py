"""Quem será avisado, a situação de cada aviso e o reenvio, na tela (214, US2 e US5)."""

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.avisos.domain import nomes as avisos
from processo_seletivo.avisos.models import Aviso
from processo_seletivo.convocacao.application import avisar
from processo_seletivo.convocacao.models import Convocacao
from tests.fixtures.corte import MARCO
from tests.integration.avisos.test_aviso_da_convocacao import responder
from tests.interface.conftest import identificar
from tests.interface.test_conferencia_da_convocacao_215 import (  # noqa: F401
    NO_GPS,
    abrir,
    confirmar,
    montar,
    texto,
)

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


def tela(client, edital):
    return client.get(reverse("interface:convocacao", args=[edital.id, MARCO]))


def publicada(client, edital):
    confirmar(client, edital, abrir(client, edital), **NO_GPS)
    return Convocacao.objects.get()


def reenviar(client, edital, convocacao, **dados):
    rota = reverse("interface:reenviar-aviso-da-convocacao", args=[edital.id, MARCO, convocacao.id])
    return client.post(rota, {"chave": "r1", **dados})


def test_a_conferencia_diz_quem_nao_tem_endereco(client, montar, monkeypatch):  # noqa: F811
    """FR-11831, CA-C5: e não oferece deixar de avisar."""
    from processo_seletivo.convocacao.application import fluxo

    previsao = {"ligado": True, "com_endereco": 5, "sem_endereco": ["Marina Souza"]}
    monkeypatch.setattr(fluxo, "previsao", lambda inscricoes: previsao)
    pagina = texto(abrir(client, montar()))
    frase = "5 pessoas serão avisadas por e-mail. 1 não tem endereço: Marina Souza."
    assert pagina.count(frase) == 2, "no que a pessoa recebe, e no que acontece ao confirmar"
    assert "Ninguém será avisado agora. O e-mail sai quando a publicação for registrada." in pagina


def test_desligados_a_conferencia_o_diz(client, montar, settings):  # noqa: F811
    """FR-11845."""
    settings.AVISOS_AOS_CANDIDATOS = False
    pagina = texto(abrir(client, montar()))
    assert "Nenhum e-mail sairá: o envio de avisos está desligado nesta instalação." in pagina


def test_o_cartao_diz_a_situacao_e_so_oferece_reenviar_na_falha(client, montar):  # noqa: F811
    """FR-11842, FR-11843, CA-C10."""
    edital = montar()
    convocacao = publicada(client, edital)
    na_fila = texto(tela(client, edital))
    assert "Aviso por e-mail: na fila de envio." in na_fila and "Reenviar o aviso" not in na_fila
    assert "Avisos por e-mail desta convocação: 1 na fila." in na_fila

    responder(convocacao, avisos.FALHA_DEFINITIVA)
    falhou = texto(tela(client, edital))
    assert "não saiu: o servidor de correio recusou a mensagem." in falhou
    assert "Reenviar o aviso" in falhou

    volta = client.get(reenviar(client, edital, convocacao)["Location"])
    assert "Aviso na fila de envio." in texto(volta)
    assert Aviso.objects.filter(origem=avisos.CONVOCACAO).count() == 2


def test_o_incerto_pede_por_que(client, montar):  # noqa: F811
    edital = montar()
    convocacao = publicada(client, edital)
    responder(convocacao, avisos.INDETERMINADA)
    pagina = tela(client, edital).content.decode()
    assert "não se sabe se saiu." in pagina and 'name="justificativa"' in pagina
    volta = client.get(reenviar(client, edital, convocacao)["Location"])
    assert "Diga por que enviar de novo." in texto(volta)


def test_o_parado_na_fila_e_dito(client, montar, settings):  # noqa: F811
    """O temporizador desligado não dispara alarme nenhum: é esta frase que o revela."""
    edital = montar()
    publicada(client, edital)
    settings.AVISOS_ALERTA_DE_PENDENTE_MIN = -1
    assert "parado na fila desde" in texto(tela(client, edital))


def test_a_providencia_so_existe_na_falha(client, montar):  # noqa: F811
    """FR-11844, SC-5608."""
    edital = montar()
    convocacao = publicada(client, edital)
    centro = reverse("interface:centro-do-edital", args=[edital.id])
    frase = "Ver o aviso de convocação que não saiu"
    assert frase not in texto(client.get(centro, follow=True))
    responder(convocacao, avisos.FALHA_DEFINITIVA)
    pagina = client.get(centro, follow=True)
    assert frase in texto(pagina)
    assert f"#convocacao-{convocacao.id}" in pagina.content.decode()


def test_quem_nao_conduz_nao_reenvia(client, montar):  # noqa: F811
    edital = montar()
    convocacao = publicada(client, edital)
    responder(convocacao, avisos.FALHA_DEFINITIVA)
    identificar(client, "paula", ["publicador"])
    assert reenviar(client, edital, convocacao).status_code in (403, 404)
    assert Aviso.objects.filter(origem=avisos.CONVOCACAO).count() == 1


def test_a_publicacao_do_edital_diz_quantas_serao_avisadas(client, montar):  # noqa: F811
    """A página da `149` também: quem publica ali é quem decide avisar."""
    edital = montar()
    confirmar(client, edital, abrir(client, edital), veiculo="EXTERNO")
    pagina = client.get(reverse("interface:publicacao-de-convocados", args=[edital.id]))
    assert "1 pessoa será avisada por e-mail." in texto(pagina)
    assert "1 pessoa será avisada por e-mail." in texto(tela(client, edital)), "e no registro"


def test_o_prazo_vencido_nao_se_reenvia(client, montar, monkeypatch):  # noqa: F811
    edital = montar()
    convocacao = publicada(client, edital)
    responder(convocacao, avisos.FALHA_DEFINITIVA)
    monkeypatch.setattr(avisar, "_por_que_nao_avisar", lambda *a, **k: avisar.VENCIDA)
    volta = client.get(reenviar(client, edital, convocacao)["Location"])
    assert "Este aviso não se reenvia mais: prazo encerrado." in texto(volta)
    assert timezone.now() < convocacao.vencimento
