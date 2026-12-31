"""Quem consulta, o que alcança e o que fica na trilha (236, FR-13800 a FR-13803)."""

import uuid

import pytest
from django.urls import reverse

from processo_seletivo.apoio.application import consulta
from processo_seletivo.apoio.models import TentativaNaoConcluida
from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.identidade.models import CandidateIdentity, DesafioDeAcesso
from processo_seletivo.interface.identidade import DESCRICOES, PAPEIS, permissoes_de
from tests.fixtures.candidato import MARIA

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

PROCURA = reverse("interface:apoio")


def _conta():
    return CandidateIdentity.objects.get(subject=MARIA.subject)


def _pagina(conta=None):
    return reverse("interface:apoio-pessoa", args=[(conta or _conta()).pk])


def test_o_papel_consulta_e_so_o_gestor_reenvia():
    com = lambda permissao: {p for p, (_, lista) in PAPEIS.items() if permissao in lista}  # noqa: E731
    assert com(consulta.CONSULTAR) == {"gestor", "apoio"}
    assert com(consulta.REENVIAR) == {"gestor"}
    # E registra o pedido de recuperação de acesso, desde a `237`; outra pessoa aprova.
    assert permissoes_de(["apoio"]) == {consulta.CONSULTAR, "recuperacao:pedir"}
    assert DESCRICOES["apoio"]


@pytest.mark.parametrize("papel", ["apoio", "gestor"])
def test_quem_tem_a_permissao_abre_e_ve_o_item_na_barra(equipe, papel):
    navegador = equipe(papel)
    pagina = navegador.get(PROCURA)
    assert pagina.status_code == 200
    assert "no-store" in pagina["Cache-Control"]
    assert PROCURA in navegador.get(reverse("interface:lista")).content.decode()


@pytest.mark.parametrize("papel", sorted(set(PAPEIS) - {"gestor", "apoio"}))
def test_nenhum_outro_papel_abre(equipe, inscricao_de_maria, papel):
    navegador = equipe(papel)
    for endereco in (
        PROCURA,
        _pagina(),
        reverse("interface:apoio-endereco", args=[uuid.uuid4()]),
        reverse("interface:apoio-equipe", args=["alguem"]),
        reverse("interface:apoio-codigo", args=["7KQ2-M4XD"]),
    ):
        assert navegador.get(endereco).status_code == 403, endereco
    assert navegador.post(PROCURA, {"termo": "Maria"}).status_code == 403
    assert PROCURA not in navegador.get(reverse("interface:lista")).content.decode()
    assert not RegistroAuditoria.objects.filter(operation=consulta.OPERACAO).exists()


def test_sem_identidade_ninguem_passa(client, inscricao_de_maria):
    for endereco in (PROCURA, _pagina()):
        assert client.get(endereco).status_code in (302, 503)


def test_outra_unidade_responde_como_inexistente(equipe, inscricao_de_maria):
    de_fora = equipe("apoio", escopo="outra-unidade")
    existente = de_fora.get(_pagina())
    inexistente = de_fora.get(reverse("interface:apoio-pessoa", args=[uuid.uuid4()]))
    assert existente.status_code == inexistente.status_code == 404
    for termo in ("Maria", MARIA.email, MARIA.cpf):
        de_fora.post(PROCURA, {"termo": termo})
        corpo = de_fora.get(PROCURA).content.decode()
        assert "Nada encontrado" in corpo, termo
        assert _pagina() not in corpo


def test_a_consulta_vai_a_trilha_uma_vez_sem_o_endereco(equipe, inscricao_de_maria):
    navegador = equipe("apoio")
    navegador.get(_pagina())
    navegador.get(_pagina())
    (registro,) = RegistroAuditoria.objects.filter(operation=consulta.OPERACAO)
    assert registro.actor_subject == "silvia.apoio"
    assert registro.aggregate_id == _conta().pk
    assert MARIA.email not in f"{registro.reason}{registro.detalhe}"

    trilha = equipe("auditor", subject="ana.auditora").get(reverse("interface:trilha-da-unidade"))
    corpo = trilha.content.decode()
    assert "Consulta no Apoio ao atendimento" in corpo
    assert "Maria Silva" in corpo


def test_o_endereco_consultado_nao_vai_a_trilha(equipe, db):
    from tests.integration.apoio.test_procura import pedir_codigo

    pedido = pedir_codigo("joana@gmial.com")
    equipe("apoio").get(reverse("interface:apoio-endereco", args=[pedido.pk]))
    (registro,) = RegistroAuditoria.objects.filter(operation=consulta.OPERACAO)
    assert registro.aggregate_type == "EnderecoSemConta"
    assert "joana" not in f"{registro.reason}{registro.detalhe}{registro.correlation_id}"


def test_as_telas_dizem_o_prazo_configurado(equipe, settings):
    """O prazo é do ambiente: um número escrito na página mentiria quando ele mudasse (FR-13740)."""
    from tests.integration.apoio.test_procura import pedir_codigo

    settings.APOIO_RETENCAO_SEM_CONTA_DIAS = 47
    pedido = pedir_codigo("joana@exemplo.test")
    navegador = equipe("apoio")
    pagina = navegador.get(reverse("interface:apoio-endereco", args=[pedido.pk]))
    assert "apagados 47 dias depois" in pagina.content.decode()
    navegador.post(PROCURA, {"termo": "joana@"})
    assert "O registro dura 47 dias" in navegador.get(PROCURA).content.decode()
    navegador.post(PROCURA, {"termo": "ninguem@"})
    assert "ter mais de 47 dias" in navegador.get(PROCURA).content.decode()


def test_abrir_as_paginas_nao_muda_nada(equipe, inscricao_de_maria):
    antes = (
        list(CandidateIdentity.objects.values()),
        type(inscricao_de_maria).objects.values().get(pk=inscricao_de_maria.pk),
        DesafioDeAcesso.objects.count(),
        TentativaNaoConcluida.objects.count(),
    )
    navegador = equipe("gestor")
    navegador.get(_pagina())
    navegador.get(_pagina() + "?todos=1")
    assert antes == (
        list(CandidateIdentity.objects.values()),
        type(inscricao_de_maria).objects.values().get(pk=inscricao_de_maria.pk),
        DesafioDeAcesso.objects.count(),
        TentativaNaoConcluida.objects.count(),
    )


def test_so_o_gestor_reenvia_a_confirmacao(equipe, inscricao_de_maria):
    rota = reverse(
        "interface:apoio-reenviar-confirmacao", args=[_conta().pk, inscricao_de_maria.pk]
    )
    assert equipe("apoio").post(rota).status_code == 403
    assert equipe("gestor").get(rota).status_code == 405
