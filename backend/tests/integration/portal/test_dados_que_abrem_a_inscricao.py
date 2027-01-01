"""O botão de "Seus dados" guarda o cadastro e abre a inscrição da vaga que a tela nomeia (269).

Antes, quem completava o cadastro voltava à página da vaga e precisava tocar de novo em
"Inscrever-se nesta vaga". O gesto continua explícito: o botão diz o que faz, e só ele o faz.
"""

import re
import uuid
from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.apoio.models import TentativaNaoConcluida
from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.identidade.models import CandidateIdentity
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.jornada_de_inscricao.leitura import numeros
from tests.fixtures.jornada_de_inscricao import DOC, TEC, Pessoa, cpf, relogio_que_anda

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

BOTAO = "Salvar dados e continuar a inscrição"


@pytest.fixture
def relogio(settings):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    with relogio_que_anda() as andando:
        yield andando


@pytest.fixture
def edital(relogio, selecao):
    return selecao


def vaga(edital, perfil=DOC):
    return reverse("portal:inscrever", args=[edital.id, perfil])


def dados(pessoa, **mais):
    return {
        "nome": "Pessoa de Teste",
        "cpf": cpf(pessoa.n),
        "data_nascimento": "01/01/2000",
        **mais,
    }


def tela(pessoa):
    return pessoa.client.get(reverse("portal:meus-dados")).content.decode()


def campo(corpo, nome):
    achado = re.search(rf'name="{nome}" value="([^"]+)"', corpo)
    return achado.group(1) if achado else ""


def levada_pelo_formulario(corpo):
    return campo(corpo, "vaga")


def salvar(pessoa, da_vaga, **mais):
    """O formulário como a tela o envia, com o botão que abre."""
    ocultos = {"vaga": da_vaga, "abrir": "1", "conta": campo(tela(pessoa), "conta")}
    return pessoa.client.post(reverse("portal:meus-dados"), dados(pessoa, **(ocultos | mais)))


@pytest.fixture
def a_caminho(edital):
    """Confirmou o código a caminho da vaga, e está em "Seus dados"."""
    return Pessoa(edital).clicar().pedir_codigo().confirmar()


def test_um_toque_guarda_os_dados_e_abre_a_inscricao(a_caminho, edital):
    corpo = tela(a_caminho)
    assert BOTAO in corpo
    assert "Você está se inscrevendo para <strong>Professor de Informática</strong>" in corpo
    assert "Ela ainda não será enviada." in corpo
    assert levada_pelo_formulario(corpo) == vaga(edital)
    assert not Inscricao.objects.exists(), "abrir a tela não abre a inscrição"

    resposta = salvar(a_caminho, levada_pelo_formulario(corpo))

    inscricao = a_caminho.inscricao()
    assert resposta.url == reverse("portal:inscricao", args=[inscricao.id])
    assert inscricao.status == Inscricao.Status.RASCUNHO
    assert inscricao.cpf_normalizado == cpf(a_caminho.n)
    chegada = a_caminho.client.get(resposta.url).content.decode()
    assert "Seus dados foram salvos, e a sua inscrição está aberta." in chegada
    assert "A inscrição ainda não foi enviada." in chegada


def test_o_toque_repetido_leva_a_mesma_inscricao(a_caminho, edital):
    primeira = salvar(a_caminho, vaga(edital))
    segunda = salvar(a_caminho, vaga(edital))
    assert primeira.url == segunda.url
    assert Inscricao.objects.count() == 1
    assert (
        RegistroAuditoria.objects.filter(operation="CRIAR", aggregate_type="Inscricao").count() == 1
    )


def test_a_vaga_aberta_e_a_que_a_tela_nomeou_e_nao_a_da_outra_aba(a_caminho, edital):
    desta_aba = levada_pelo_formulario(tela(a_caminho))
    a_caminho.clicar(TEC)  # na outra aba, que troca a vaga da sessão

    salvar(a_caminho, desta_aba)

    assert [str(i.profile_id) for i in Inscricao.objects.all()] == [DOC]
    # E a outra aba, ao salvar, abre a dela.
    salvar(a_caminho, vaga(edital, TEC))
    assert {str(i.profile_id) for i in Inscricao.objects.all()} == {DOC, TEC}


def test_o_dado_recusado_nao_abre_nada_e_o_botao_continua(a_caminho, edital):
    corpo = salvar(a_caminho, vaga(edital), cpf="111.111.111-11").content.decode()
    assert not Inscricao.objects.exists()
    assert BOTAO in corpo and levada_pelo_formulario(corpo) == vaga(edital)


def test_o_prazo_que_acaba_com_a_tela_aberta_guarda_os_dados_e_explica(a_caminho, edital, relogio):
    desta_tela = levada_pelo_formulario(tela(a_caminho))
    relogio.andar(days=10, hours=1)

    resposta = salvar(a_caminho, desta_tela)

    assert not Inscricao.objects.exists()
    assert a_caminho.conta.cpf_normalizado == cpf(a_caminho.n)
    assert resposta.url == f"{reverse('portal:selecao', args=[edital.id])}#vaga-{DOC}"
    recusada = TentativaNaoConcluida.objects.get()
    assert (recusada.ato, recusada.motivo) == ("ABRIR_INSCRICAO", "registration_closed")
    pagina = a_caminho.client.get(resposta.url.split("#")[0]).content.decode()
    assert "Seus dados foram guardados." in pagina
    assert "não estão recebendo pedidos agora" in pagina


def test_com_o_prazo_ja_acabado_o_botao_nao_promete(a_caminho, relogio):
    relogio.andar(days=10, hours=1)
    corpo = tela(a_caminho)
    assert BOTAO not in corpo and campo(corpo, "abrir") == ""
    assert ">Continuar</button>" in corpo


def test_as_inscricoes_suspensas_entre_a_tela_e_o_toque(a_caminho, edital, monkeypatch):
    """A recusa do comando, que lê a suspensão sob a trava, também leva à página da vaga."""
    from processo_seletivo.portal import views
    from processo_seletivo.shared.api.problems import DomainError

    def recusa(**_):
        raise DomainError("registration_suspended", "As inscrições estão suspensas.", 409)

    monkeypatch.setattr(views, "abrir_inscricao", recusa)
    resposta = salvar(a_caminho, vaga(edital))
    assert resposta.url.endswith(f"#vaga-{DOC}")
    assert a_caminho.conta.cpf_normalizado == cpf(a_caminho.n)


def test_o_limite_atingido_volta_a_pagina_da_vaga(edital):
    """Conta antiga sem data de nascimento: já enviou no limite, e está de volta a "Seus dados"."""
    from unittest import mock

    from processo_seletivo.portal import views

    pessoa = Pessoa(edital).ate_abrir(DOC).enviar(DOC)
    with (
        mock.patch.object(views, "teto_de_inscricoes", return_value=1),
        mock.patch.object(views, "teto_atingido", side_effect=lambda _, *, enviadas: enviadas >= 1),
    ):
        resposta = salvar(pessoa, vaga(edital, TEC))
        pagina = pessoa.client.get(resposta.url.split("#")[0]).content.decode()
    assert Inscricao.objects.count() == 1
    assert resposta.url.endswith(f"#vaga-{TEC}")
    assert "Você já enviou o máximo de inscrições deste Edital." in pagina
    assert "não estão recebendo" not in pagina


def test_a_aba_de_quem_saiu_nao_grava_na_conta_de_quem_entrou(a_caminho, edital):
    da_primeira = tela(a_caminho)
    a_caminho.sair()
    segunda = Pessoa(edital)
    segunda.client = a_caminho.client
    segunda.entrar()

    resposta = salvar(a_caminho, vaga(edital), conta=campo(da_primeira, "conta"))

    assert resposta.url == reverse("portal:meus-dados")
    assert segunda.conta.cpf_normalizado == ""
    assert not Inscricao.objects.exists()
    assert "Esta tela foi aberta com outra conta, e nada foi salvo." in tela(segunda)


def test_a_vaga_sem_a_conta_nao_grava(a_caminho, edital):
    salvar(a_caminho, vaga(edital), conta="")
    assert a_caminho.conta.cpf_normalizado == ""


def test_com_a_inscricao_ja_enviada_o_botao_nao_promete_abrir(edital):
    """Conta anterior à data de nascimento obrigatória (180), com a inscrição já enviada."""
    pessoa = Pessoa(edital).ate_abrir().enviar()
    CandidateIdentity.objects.update(data_nascimento=None)
    pessoa.clicar()
    sessao = pessoa.client.session
    sessao["portal_acesso_destino"] = vaga(edital)
    sessao.save()
    assert BOTAO not in tela(pessoa)
    chegada = salvar(pessoa, vaga(edital), cpf=cpf(pessoa.n))
    pagina = pessoa.client.get(chegada.url).content.decode()
    assert "Seus dados foram salvos." in pagina and "a sua inscrição está aberta" not in pagina


def test_a_vaga_retirada_com_a_tela_aberta_diz_que_os_dados_ficaram(a_caminho, monkeypatch, edital):
    from processo_seletivo.publicacoes.application import selectors

    de_verdade = selectors.selecao_publica

    def sem_a_vaga(**alvo):
        versao = de_verdade(**alvo)
        versao.content["profiles"] = [p for p in versao.content["profiles"] if p["id"] != DOC]
        return versao

    monkeypatch.setattr(selectors, "selecao_publica", sem_a_vaga)
    resposta = salvar(a_caminho, vaga(edital))
    assert resposta.url == reverse("portal:inscricoes")
    lista = a_caminho.client.get(resposta.url).content.decode()
    assert "A vaga que você tinha escolhido não está mais no Edital." in lista


def test_o_erro_depois_do_prazo_nao_troca_a_vaga_da_tela(a_caminho, edital, relogio):
    a_caminho.clicar(TEC)
    relogio.andar(days=10, hours=1)
    corpo = salvar(a_caminho, vaga(edital), cpf="111.111.111-11").content.decode()
    assert levada_pelo_formulario(corpo) == vaga(edital)
    assert "Inscrição em <strong>Professor de Informática</strong>" in corpo
    assert BOTAO not in corpo


def test_o_aviso_da_reconciliacao_aparece_antes_de_perder_a_validade(a_caminho):
    sessao = a_caminho.client.session
    sessao["portal_aviso"] = "Se mudar de ideia, você pode vincular a participação anterior."
    sessao.save()
    assert "você pode vincular a participação anterior" in tela(a_caminho)


def test_quem_so_veio_corrigir_um_dado_nao_abre_inscricao(edital):
    """O destino de uma vaga esquecido na sessão não vira botão de abrir."""
    pessoa = Pessoa(edital).entrar().completar_dados()
    sessao = pessoa.client.session
    sessao["portal_acesso_destino"] = vaga(edital)
    sessao.save()
    assert BOTAO not in tela(pessoa)


def test_sem_vaga_a_caminho_a_tela_so_guarda(edital):
    pessoa = Pessoa(edital).entrar()
    assert BOTAO not in tela(pessoa)
    assert salvar(pessoa, "").url == reverse("portal:inscricoes")
    assert not Inscricao.objects.exists()


def test_a_inscricao_sem_clique_gravado_ganha_comeco(edital):
    """Chegou pelo endereço do acesso, ou a medição perdeu o clique."""
    pessoa = Pessoa(edital)
    pessoa.client.get(reverse("portal:acesso"), {"destino": vaga(edital)})
    pessoa.pedir_codigo().confirmar()
    salvar(pessoa, vaga(edital))
    lido = numeros(edital.pk)
    assert (lido.iniciadas, lido.abertas, lido.medidas) == (1, 1, 1)


@pytest.mark.parametrize(
    "forjada",
    [
        "https://exemplo.invalido/selecoes/",
        "//exemplo.invalido/x",
        "http://[",
        "/selecoes/conta",
        "perfil-inventado",
        "edital-inventado",
    ],
)
def test_o_endereco_forjado_guarda_os_dados_e_nao_abre_nada(a_caminho, edital, forjada):
    if forjada == "perfil-inventado":
        forjada = vaga(edital, uuid.uuid4())
    elif forjada == "edital-inventado":
        forjada = reverse("portal:inscrever", args=[uuid.uuid4(), DOC])
    resposta = salvar(a_caminho, forjada)
    assert resposta.status_code == 302 and resposta.url.startswith("/selecoes/")
    assert a_caminho.conta.cpf_normalizado == cpf(a_caminho.n)
    assert not Inscricao.objects.exists()


def test_sem_sessao_o_formulario_nao_grava_nem_abre(edital):
    de_fora = Pessoa(edital)
    resposta = salvar(de_fora, vaga(edital))
    assert resposta.url == reverse("portal:acesso")
    assert not Inscricao.objects.exists()


def test_o_formulario_aberto_antes_da_mudanca_continua_valendo(a_caminho, edital):
    resposta = a_caminho.client.post(reverse("portal:meus-dados"), dados(a_caminho))
    assert resposta.url == f"{reverse('portal:selecao', args=[edital.id])}#vaga-{DOC}"
    assert not Inscricao.objects.exists()


def test_quem_ja_tem_cadastro_continua_passando_pela_pagina_da_vaga(edital, relogio):
    pessoa = Pessoa(edital).entrar().completar_dados()
    relogio.andar(minutes=5)
    pessoa.outro_aparelho().clicar().pedir_codigo().confirmar()
    assert not Inscricao.objects.exists()
    pessoa.clicar()
    assert pessoa.inscricao()


def test_a_medicao_da_jornada_continua_certa(edital, relogio):
    pela_tela_nova = Pessoa(edital).clicar().pedir_codigo().confirmar()
    relogio.andar(minutes=7)
    salvar(pela_tela_nova, vaga(edital))
    parou = Pessoa(edital).clicar().pedir_codigo().confirmar()
    assert parou

    lido = numeros(edital.pk)
    assert lido.chegaram == (2, 2, 2, 1, 1, 0)
    assert lido.medidas == lido.abertas == 1
    assert lido.minutos_ate_abrir == (), "só das concluídas"
    pela_tela_nova.enviar()
    assert numeros(edital.pk).minutos_ate_abrir == (5,), "sete minutos, arredondados"


def test_a_retomada_dias_depois_abre_pela_mesma_tela(edital, relogio):
    pessoa = Pessoa(edital).clicar().pedir_codigo().confirmar()
    relogio.andar(days=3)
    corpo = tela(pessoa)
    assert BOTAO in corpo
    assert salvar(pessoa, levada_pelo_formulario(corpo)).url.startswith("/selecoes/inscricoes/")
    assert timezone.now() - pessoa.inscricao().created_at < timedelta(minutes=1)
