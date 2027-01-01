"""O prazo à vista em quem preenche, e a volta à própria inscrição sem sessão (279)."""

import re
from datetime import timedelta
from urllib.parse import unquote

import pytest
from django.core import mail
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.inscricoes.domain.periodo import periodo_de_inscricoes
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.publicacoes.application import selectors
from tests.fixtures.jornada_de_inscricao import Pessoa
from tests.fixtures.publicacao import encerrar_inscricoes

pytestmark = [pytest.mark.integration, pytest.mark.django_db(transaction=True)]


@pytest.fixture
def pessoa(selecao, settings):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    return Pessoa(selecao).ate_abrir()


def pagina(pessoa, rota):
    return reverse(f"portal:{rota}", args=[pessoa.inscricao().pk])


def texto(resposta):
    return " ".join(re.sub(r"<[^>]+>", " ", resposta.content.decode()).split())


def prazo(edital):
    versao = selectors.selecao_publica(edital_id=edital.id)
    fim = periodo_de_inscricoes(versao.content, timezone.now(), suspensao=None).fim
    fim = timezone.localtime(fim)
    return f"{fim:%d/%m/%Y} às {fim:%H}h{fim:%M}"


@pytest.mark.parametrize("rota", ["inscricao", "revisao"])
def test_quem_preenche_le_ate_quando_pode_enviar(pessoa, selecao, rota):
    corpo = texto(pessoa.client.get(pagina(pessoa, rota)))

    assert prazo(selecao) in corpo
    assert "A inscrição ainda não foi enviada." in corpo


@pytest.mark.parametrize("rota", ["inscricao", "revisao"])
def test_encerrado_o_prazo_nada_convida_a_enviar(pessoa, selecao, api_client, rota):
    encerrar_inscricoes(api_client, selecao, timezone.now() - timedelta(minutes=1))

    corpo = texto(pessoa.client.get(pagina(pessoa, rota)))

    assert "Envie a inscrição até" not in corpo
    assert "Você pode enviá-la até" not in corpo
    assert "O período de inscrições terminou em" in corpo


def de_volta_pelo_codigo(pessoa, resposta):
    """Segue o caminho que o acesso oferece, como a pessoa: e-mail, código, e onde termina."""
    assert resposta.status_code == 302
    assert unquote(resposta["Location"]).startswith(reverse("portal:acesso") + "?destino=")
    from processo_seletivo.identidade.models import DesafioDeAcesso

    DesafioDeAcesso.objects.all().delete()
    pessoa.client.get(resposta["Location"])
    pessoa.pedir_codigo()
    codigo = re.search(r"\b(\d{6})\b", mail.outbox[-1].body).group(1)
    return pessoa.client.post(reverse("portal:acesso-codigo"), {"codigo": codigo})["Location"]


@pytest.mark.parametrize("rota", ["inscricao", "revisao"])
def test_sem_sessao_entra_e_volta_ao_rascunho(pessoa, rota):
    aqui = pagina(pessoa, rota)
    pessoa.outro_aparelho()

    assert de_volta_pelo_codigo(pessoa, pessoa.client.get(aqui)) == aqui


@pytest.mark.parametrize("rota", ["comprovante", "acompanhamento"])
def test_sem_sessao_entra_e_volta_a_inscricao_enviada(pessoa, rota):
    """O comprovante é o link da mensagem de confirmação: a 181 prometia esta volta (FR-8357)."""
    pessoa.enviar()
    aqui = pagina(pessoa, rota)
    pessoa.outro_aparelho()

    assert de_volta_pelo_codigo(pessoa, pessoa.client.get(aqui)) == aqui


def test_enviar_sem_sessao_nao_envia_e_volta_a_revisao(pessoa):
    """A sessão acabou com a revisão aberta: nada se envia, e a pessoa volta ao mesmo ponto."""
    aqui = pagina(pessoa, "revisao")
    pessoa.outro_aparelho()

    resposta = pessoa.client.post(aqui, {"veracidade": "on", "ciencia": "on"})

    assert Inscricao.objects.get().status == Inscricao.Status.RASCUNHO
    assert de_volta_pelo_codigo(pessoa, resposta) == aqui
    assert Inscricao.objects.get().status == Inscricao.Status.RASCUNHO


def test_com_outra_conta_a_recusa_diz_o_que_conferir(pessoa, selecao):
    """A mesma frase para a inscrição de outra pessoa e para a que não existe (009, FR-071)."""
    outra = Pessoa(selecao).entrar()
    alheia = outra.client.get(pagina(pessoa, "inscricao"))
    inventada = outra.client.get(
        reverse("portal:inscricao", args=["00000000-0000-0000-0000-0000000009ff"])
    )

    assert alheia.status_code == inventada.status_code == 404
    assert "confira se você entrou com o mesmo e-mail que usou nela" in texto(alheia)
    assert texto(alheia) == texto(inventada)
