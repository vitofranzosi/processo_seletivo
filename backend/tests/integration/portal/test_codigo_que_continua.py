"""O botão do código diz que continua a inscrição, e continua (274)."""

import re
import uuid
from datetime import timedelta

import pytest
from django.core import mail
from django.test import Client
from django.urls import reverse

from processo_seletivo.apoio.models import TentativaNaoConcluida
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.jornada_de_inscricao.leitura import numeros
from processo_seletivo.portal import views
from tests.fixtures.jornada_de_inscricao import DOC, TEC, Pessoa, relogio_que_anda

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]
CODIGO = "portal:acesso-codigo"
CONTINUAR = "Confirmar código e continuar a inscrição"


@pytest.fixture
def relogio(settings):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    with relogio_que_anda() as andando:
        yield andando


@pytest.fixture
def edital(relogio, selecao):
    return selecao


@pytest.fixture
def antiga(edital, relogio):
    """Cadastro completo, noutro aparelho: sem sessão nenhuma."""
    pessoa = Pessoa(edital).entrar().completar_dados()
    relogio.andar(minutes=5)
    return pessoa.outro_aparelho()


def vaga(edital, perfil=DOC):
    return reverse("portal:inscrever", args=[edital.id, perfil])


def tela(pessoa):
    return pessoa.client.get(reverse(CODIGO)).content.decode()


def continuar(pessoa, edital, perfil=DOC, **mais):
    """Toca no botão da tela que nomeia aquela vaga."""
    codigo = re.search(r"\b(\d{6})\b", mail.outbox[-1].body).group(1)
    dados = {"codigo": codigo, "vaga": vaga(edital, perfil), "abrir": "1", **mais}
    return pessoa.client.post(reverse(CODIGO), dados)


def campos(html, seletor):
    """Os campos ocultos do formulário daquela tela, como o navegador os mandaria."""
    formulario = re.search(rf"<form[^>]*{seletor}.*?</form>", html, re.S).group(0)
    return dict(re.findall(r'type="hidden" name="(\w+)" value="([^"]*)"', formulario))


def na_pagina_da_vaga(resposta, edital, perfil=DOC):
    return resposta.url == f"{reverse('portal:selecao', args=[edital.id])}#vaga-{perfil}"


def test_um_toque_confirma_o_codigo_e_abre_a_inscricao(antiga, edital):
    antiga.clicar().pedir_codigo()
    html = tela(antiga)
    assert CONTINUAR in html and "Ela ainda não será enviada." in html
    assert not Inscricao.objects.exists(), "abrir a tela não abre a inscrição"

    resposta = continuar(antiga, edital)

    inscricao = Inscricao.objects.get()
    assert str(inscricao.profile_id) == DOC
    assert resposta.url == reverse("portal:inscricao", args=[inscricao.pk])
    pagina = antiga.client.get(resposta.url).content.decode()
    assert "Sua inscrição está aberta." in pagina
    assert "A inscrição ainda não foi enviada." in pagina


def test_quem_nao_tem_cadastro_segue_para_os_dados(edital):
    nova = Pessoa(edital).clicar().pedir_codigo()
    assert CONTINUAR in tela(nova)
    assert continuar(nova, edital).url == reverse("portal:meus-dados")
    assert not Inscricao.objects.exists()
    html = nova.client.get(reverse("portal:meus-dados")).content.decode()
    assert "Salvar dados e continuar a inscrição" in html


def test_a_tela_e_a_mesma_para_quem_tem_e_para_quem_nao_tem_conta(antiga, edital):
    def lida(pessoa):
        pessoa.clicar().pedir_codigo()
        html = re.sub(r'name="csrfmiddlewaretoken" value="[^"]*"', "", tela(pessoa))
        return re.sub(r"daqui a \d+|data-espera=\"\d+\"", "", html).replace(pessoa.email, "·")

    assert lida(antiga) == lida(Pessoa(edital))


def test_o_endereco_compartilhado_para_na_tela_do_codigo(antiga, edital):
    """Nomeia a vaga, e não passa dali sem o código e o toque."""
    antiga.client.get(f"{reverse('portal:acesso')}?destino={vaga(edital)}")
    antiga.pedir_codigo()
    antiga.client.get(f"{reverse(CODIGO)}?destino={vaga(edital)}&abrir=1&vaga={vaga(edital)}")
    assert not Inscricao.objects.exists()
    assert "Professor de Informática" in tela(antiga)
    continuar(antiga, edital)
    assert Inscricao.objects.count() == 1
    lido = numeros(edital.pk)
    assert lido.chegaram == (1, 1, 1, 1, 1, 0), "sem clique na vaga, o começo é o e-mail"
    assert lido.dispensadas == (0, 0, 0, 1, 0, 0), "o e-mail e o código ela fez"


def test_o_codigo_errado_nao_abre_e_a_tela_continua_na_vaga_dela(antiga, edital):
    antiga.clicar(DOC).pedir_codigo().clicar(TEC)
    resposta = continuar(antiga, edital, DOC, codigo="000000")
    html = resposta.content.decode()
    assert resposta.status_code == 200 and "Código incorreto" in html
    assert CONTINUAR in html and "Professor de Informática" in html
    assert not Inscricao.objects.exists()


def test_duas_abas_cada_botao_abre_a_vaga_que_nomeou(antiga, edital):
    antiga.clicar(DOC).pedir_codigo().clicar(TEC)
    continuar(antiga, edital, DOC)
    assert str(Inscricao.objects.get().profile_id) == DOC


def test_o_email_informado_numa_aba_vale_para_a_vaga_dela(antiga, edital):
    endereco = reverse("portal:acesso")
    da_aba = antiga.clicar(DOC).client.get(endereco).content.decode()
    antiga.clicar(TEC)
    antiga.client.post(endereco, {**campos(da_aba, "novalidate"), "email": antiga.email})
    html = tela(antiga)
    assert campos(html, "data-uma-vez")["vaga"] == vaga(edital, DOC)
    # O reenvio e o "Usar outro e-mail" daquela tela também são da vaga dela.
    antiga.clicar(TEC)
    assert campos(html, 'id="reenvio"')["destino"] == vaga(edital, DOC)
    outro = re.search(r'href="([^"]+)">Usar outro e-mail', html).group(1)
    assert "Professor de Informática" in antiga.client.get(outro).content.decode()


def test_quem_ja_entrou_por_outra_aba_volta_a_vaga_e_nada_se_abre(antiga, edital):
    """O código daquela aba não se confere mais, e a conta pode ser a de outra pessoa."""
    antiga.clicar().pedir_codigo().confirmar()
    resposta = continuar(antiga, edital)
    assert na_pagina_da_vaga(resposta, edital) and not Inscricao.objects.exists()
    assert "Você entrou como" in antiga.client.get(resposta.url).content.decode()


@pytest.mark.parametrize("com_vaga_na_sessao", [True, False])
@pytest.mark.parametrize("forjada", ["http://[", "//fora.test", "/conta", "perfil", "de fora", ""])
def test_a_vaga_forjada_nao_abre_nem_leva_para_fora(antiga, edital, forjada, com_vaga_na_sessao):
    """Nem abre a da sessão, que esta tela não nomeou."""
    if com_vaga_na_sessao:
        antiga.clicar(TEC)
    antiga.pedir_codigo()
    forjada = {
        "perfil": vaga(edital, uuid.uuid4()),
        "de fora": f"https://fora.test{vaga(edital)}",
    }.get(forjada, forjada)
    resposta = continuar(antiga, edital, vaga=forjada)
    assert resposta.url.startswith("/") and not resposta.url.startswith("//")
    assert not Inscricao.objects.exists()


def test_de_outro_site_o_formulario_nao_entra(edital):
    estrito = Client(enforce_csrf_checks=True)
    dados = {"codigo": "123456", "abrir": "1", "vaga": vaga(edital)}
    assert estrito.post(reverse(CODIGO), dados).status_code == 403


def test_o_formulario_aberto_antes_da_mudanca_volta_a_vaga(antiga, edital):
    antiga.clicar().pedir_codigo().confirmar()
    assert not Inscricao.objects.exists()
    antiga.clicar()
    assert antiga.inscricao()


def test_sem_vaga_a_caminho_o_botao_so_entra(antiga, edital):
    antiga.pedir_codigo()
    html = tela(antiga)
    assert CONTINUAR not in html and ">Entrar</button>" in html


def test_a_vaga_que_nao_recebe_nao_promete(antiga, edital, relogio):
    antiga.clicar()
    relogio.andar(days=30)
    antiga.pedir_codigo()
    assert CONTINUAR not in tela(antiga)


def test_o_prazo_que_acaba_com_a_tela_aberta_explica_e_registra(antiga, edital, relogio):
    antiga.clicar()
    relogio.andar(days=10, hours=-1)
    antiga.pedir_codigo()
    assert CONTINUAR in tela(antiga)
    codigo = re.search(r"\b(\d{6})\b", mail.outbox[-1].body).group(1)
    with pytest.MonkeyPatch.context() as trocado:
        # O prazo acaba entre a tela e o toque; o código, de quinze minutos, ainda vale.
        from processo_seletivo.inscricoes.application import rascunho

        trocado.setattr(rascunho, "recebe_inscricoes", lambda **_: False)
        resposta = continuar(antiga, edital, codigo=codigo)
    assert na_pagina_da_vaga(resposta, edital) and not Inscricao.objects.exists()
    assert TentativaNaoConcluida.objects.count() == 1


def test_no_limite_volta_a_vaga_e_diz(antiga, edital, monkeypatch):
    antiga.clicar().pedir_codigo()
    monkeypatch.setattr(views, "_no_limite", lambda *_: True)
    resposta = continuar(antiga, edital)
    assert na_pagina_da_vaga(resposta, edital) and not Inscricao.objects.exists()
    assert "Seus dados foram guardados" not in antiga.client.get(resposta.url).content.decode()


def test_com_rascunho_continua_o_mesmo(antiga, edital, relogio):
    antiga.clicar().pedir_codigo()
    continuar(antiga, edital)
    relogio.andar(days=1)
    antiga.outro_aparelho().clicar().pedir_codigo()
    continuar(antiga, edital)
    assert Inscricao.objects.count() == 1


def test_com_a_inscricao_enviada_diz_que_ja_enviou(antiga, edital, relogio):
    antiga.clicar().pedir_codigo()
    continuar(antiga, edital)
    antiga.enviar()
    relogio.andar(minutes=5)
    antiga.outro_aparelho().clicar().pedir_codigo()
    resposta = continuar(antiga, edital)
    assert Inscricao.objects.count() == 1
    pagina = antiga.client.get(resposta.url, follow=True).content.decode()
    assert "Você já enviou a inscrição nesta vaga." in pagina


def test_a_aba_que_ficou_para_tras_diz_o_que_a_vaga_oferece(antiga, edital):
    """Com a inscrição já aberta, ali não há "Inscrever-se" em que tocar."""
    antiga.clicar().pedir_codigo()
    continuar(antiga, edital)
    resposta = continuar(antiga, edital)
    pagina = antiga.client.get(resposta.url).content.decode()
    assert "Você já começou a inscrição nesta vaga." in pagina
    assert "Para abrir sua inscrição nesta vaga" not in pagina


def test_sem_sessao_a_aba_antiga_recomeca_na_mesma_vaga(antiga, edital):
    antiga.clicar().pedir_codigo()
    antiga.client.logout()
    resposta = continuar(antiga, edital)
    assert "Professor de Informática" in antiga.client.get(resposta.url).content.decode()


def test_o_email_reenviado_depois_de_entrar_volta_a_vaga(antiga, edital):
    antiga.clicar().pedir_codigo().confirmar()
    dados = {"email": antiga.email, "destino": vaga(edital)}
    resposta = antiga.client.post(reverse("portal:acesso"), dados)
    assert na_pagina_da_vaga(resposta, edital)


def test_o_rascunho_de_prazo_encerrado_nao_se_diz_aberto(antiga, edital, relogio):
    antiga.clicar().pedir_codigo()
    continuar(antiga, edital)
    relogio.andar(days=9, hours=23, minutes=50)
    antiga.outro_aparelho().clicar().pedir_codigo()
    assert CONTINUAR in tela(antiga)
    relogio.andar(minutes=9)
    resposta = continuar(antiga, edital)
    pagina = antiga.client.get(resposta.url).content.decode()
    assert "Sua inscrição está aberta." not in pagina
    assert "terminou" in pagina


def test_a_vaga_que_nao_recebe_nao_comeca_jornada(antiga, edital, relogio):
    relogio.andar(days=30)
    antiga.client.get(f"{reverse('portal:acesso')}?destino={vaga(edital)}")
    antiga.pedir_codigo()
    assert numeros(edital.pk).iniciadas == 0


def test_acrescentar_email_a_conta_nao_ganha_o_botao(antiga, edital):
    antiga.clicar().pedir_codigo().confirmar()
    antiga.client.post(reverse("portal:conta-adicionar"), {"email": "outro@exemplo.test"})
    assert CONTINUAR not in tela(antiga)


def test_a_medicao_da_jornada_continua_certa(antiga, edital, relogio):
    antiga.clicar()
    relogio.andar(minutes=2)
    antiga.pedir_codigo()
    relogio.andar(minutes=1)
    continuar(antiga, edital)
    lido = numeros(edital.pk)
    assert lido.chegaram == (1, 1, 1, 1, 1, 0)
    assert lido.dispensadas == (0, 0, 0, 1, 0, 0), "o e-mail e o código ela fez"


def test_passar_dias_entre_a_tela_e_o_codigo_pede_outro_codigo(antiga, edital, relogio):
    antiga.clicar().pedir_codigo()
    codigo = re.search(r"\b(\d{6})\b", mail.outbox[-1].body).group(1)
    relogio._desvio += timedelta(hours=2)
    resposta = continuar(antiga, edital, codigo=codigo)
    assert "expirou" in resposta.content.decode() and not Inscricao.objects.exists()
