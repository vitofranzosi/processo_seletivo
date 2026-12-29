"""A mensagem ao candidato só vai a e-mail que ainda é da conta (237, FR-13912, SC-7303)."""

import pytest
from django.core import mail
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.avisos.application.despacho import despachar
from processo_seletivo.avisos.models import Aviso, DestinatarioDoAviso, TentativaDeEnvio
from processo_seletivo.identidade.application import associacao, credenciais
from processo_seletivo.identidade.application.endereco import (
    endereco_da_inscricao,
    endereco_vigente,
)
from processo_seletivo.identidade.models import CandidateIdentity
from processo_seletivo.inscricoes.application import confirmacao
from tests.fixtures.avisos import avisar_resultado
from tests.fixtures.divulgacao import montar_ato_publicavel, publicar_o_ato
from tests.fixtures.recuperacao import NOVO, PERDIDO, conta_com_inscricao

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


def trocar_de_email(conta, novo=NOVO):
    """Pela própria pessoa: acrescenta, torna principal e remove os outros."""
    nova = associacao.associar_credencial(conta, novo, novo)
    credenciais.tornar_principal(conta, nova.pk)
    for antiga in conta.credenciais.exclude(pk=nova.pk):
        assert credenciais.remover(conta, antiga.pk) == credenciais.REMOVIDA


def test_a_regra(selecao):
    conta, inscricao = conta_com_inscricao(selecao)
    assert endereco_vigente(inscricao, PERDIDO) == PERDIDO
    assert endereco_vigente(inscricao, PERDIDO.upper()) == PERDIDO.upper()
    trocar_de_email(conta)
    assert endereco_vigente(inscricao, PERDIDO) == NOVO
    assert endereco_da_inscricao(inscricao) == NOVO
    # Quem avalia não tem inscrição, e a conta de antes do login não tem e-mail provado.
    assert endereco_vigente(None, "quem.avalia@exemplo.test") == "quem.avalia@exemplo.test"
    conta.credenciais.all().delete()
    assert endereco_vigente(inscricao, PERDIDO) == PERDIDO


@pytest.fixture
def na_fila(gestor, api_client, manager_headers, process_payload):
    """Um aviso confirmado, à espera do despacho, a duas pessoas com conta e e-mail provado."""
    cenario = montar_ato_publicavel(
        gestor, api_client, manager_headers, process_payload, pontuacoes=("90.0000", "70.0000")
    )
    for inscricao in cenario["inscricoes"]:
        conta, _ = CandidateIdentity.objects.get_or_create(
            subject=inscricao.identity_subject, defaults={"created_at": timezone.now()}
        )
        if not conta.credenciais.exists():
            associacao.associar_credencial(conta, inscricao.email.lower(), inscricao.email)
    publicacao = publicar_o_ato(cenario)
    mail.outbox.clear()
    avisar_resultado(cenario["edital"], publicacao.marco_id)
    aviso = Aviso.objects.get()
    destinatario = aviso.destinatarios.select_related("inscricao").order_by("id").first()
    return destinatario


def _conta_de(destinatario):
    return CandidateIdentity.objects.get(subject=destinatario.inscricao.identity_subject)


def test_o_aviso_que_esperava_na_fila_vai_ao_principal(na_fila):
    gravado = na_fila.endereco
    trocar_de_email(_conta_de(na_fila))

    despachar()

    para = [m.to[0] for m in mail.outbox]
    assert NOVO in para and gravado not in para
    # O confirmado não se reescreve; quem diz para onde foi é a tentativa.
    relido = DestinatarioDoAviso.objects.get(pk=na_fila.pk)
    assert relido.endereco == gravado
    assert relido.para_onde_foi == NOVO
    # Quem não trocou não ganha o campo.
    outra = TentativaDeEnvio.objects.exclude(destinatario=na_fila).get()
    assert outra.endereco_usado == ""


def test_a_nova_tentativa_tambem(na_fila, settings):
    settings.AVISOS_INTERVALOS_DE_RETENTATIVA = (0, 0, 0)
    backend = settings.EMAIL_BACKEND
    settings.EMAIL_BACKEND = "tests.integration.identidade.test_endereco_vigente.Indisponivel"
    despachar()
    assert na_fila.tentativas.get().endereco_usado == ""
    trocar_de_email(_conta_de(na_fila))
    settings.EMAIL_BACKEND = backend
    mail.outbox.clear()
    despachar()
    assert na_fila.tentativas.order_by("numero").last().endereco_usado == NOVO


class Indisponivel:
    """Um servidor que abre a conexão e adia toda mensagem."""

    def __init__(self, *args, **kwargs):
        pass

    def open(self):
        return True

    def close(self):
        pass

    def send_messages(self, mensagens):
        import smtplib

        raise smtplib.SMTPDataError(451, b"tente mais tarde")


def test_as_telas_dizem_para_onde_foi(na_fila, client, settings):
    from tests.interface.conftest import identificar

    trocar_de_email(_conta_de(na_fila))
    despachar()
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    identificar(client, "paulo.gestor", ["gestor"])
    aviso = client.get(reverse("interface:aviso", args=[na_fila.aviso_id])).content.decode()
    assert NOVO in aviso and na_fila.endereco not in aviso
    pagina = client.get(
        reverse("interface:apoio-pessoa", args=[_conta_de(na_fila).pk])
    ).content.decode()
    assert "Última mensagem aceita pelo servidor em" in pagina
    assert na_fila.endereco not in pagina


def test_a_confirmacao_refeita_vai_ao_principal(selecao):
    from processo_seletivo.portal.views import dados_da_confirmacao
    from tests.fixtures.recuperacao import LUCIA

    conta, inscricao = conta_com_inscricao(selecao)
    trocar_de_email(conta)
    mail.outbox.clear()

    class Pedido:
        def build_absolute_uri(self, caminho):
            return f"https://exemplo.test{caminho}"

    confirmacao.confirmar(
        inscricao=inscricao,
        ator=LUCIA,
        montar_dados=lambda: dados_da_confirmacao(Pedido(), inscricao),
    )
    assert [m.to for m in mail.outbox] == [[NOVO]]
    inscricao.refresh_from_db()
    assert inscricao.email == PERDIDO


def test_o_comprovante_nao_atribui_a_mensagem_ao_endereco_antigo(selecao, client, monkeypatch):
    from types import SimpleNamespace

    from tests.fixtures.candidato import MARIA, identificar

    conta, inscricao = conta_com_inscricao(selecao)
    enviada = SimpleNamespace(enviada=True, em=timezone.now())
    monkeypatch.setattr(confirmacao, "ultima", lambda _: enviada)
    identificar(client, MARIA)
    pagina = reverse("portal:comprovante", args=[inscricao.pk])
    assert f"para <strong>{PERDIDO}</strong>" in client.get(pagina).content.decode()

    trocar_de_email(conta)
    from processo_seletivo.portal.identidade import CHAVE_DA_PROVA

    sessao = client.session
    sessao[CHAVE_DA_PROVA] = timezone.now().isoformat()
    sessao.save()
    corpo = client.get(pagina).content.decode()
    assert "Enviamos a confirmação em" in corpo
    # O endereço da época continua no comprovante (FR-13913).
    assert f"<dt>E-mail</dt><dd>{PERDIDO}</dd>" in corpo


def test_o_aviso_de_cpf_coincidente_vai_ao_principal(caso_de_cpf_da_maria):
    from processo_seletivo.coincidencias.application.avisos import SOLICITACAO, preparar
    from tests.fixtures.candidato import MARIA, registrar

    trocar_de_email(registrar(MARIA))
    aviso = preparar(
        caso=caso_de_cpf_da_maria.caso,
        evento=SOLICITACAO,
        solicitado_por="sistema:teste",
        solicitado_em=timezone.now(),
    )
    enderecos = set(aviso.destinatarios.values_list("endereco", flat=True))
    assert NOVO in enderecos and MARIA.email not in enderecos
