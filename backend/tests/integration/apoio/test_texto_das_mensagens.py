"""O que se lê de cada mensagem no Apoio: o texto do aviso e a frase das demais (239)."""

from datetime import timedelta

import pytest
from django.core import mail
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.apoio.application import mensagens
from processo_seletivo.apoio.domain import nomes
from processo_seletivo.apoio.models import EnvioDeMensagem
from processo_seletivo.avisos.application.despacho import ConexaoNaoAbriu, despachar
from processo_seletivo.avisos.models import Aviso, DestinatarioDoAviso
from processo_seletivo.coincidencias.application import notificacoes
from processo_seletivo.comissoes.models import Funcao, MembroComissao
from processo_seletivo.identidade.models import CandidateIdentity
from tests.fixtures import correio
from tests.fixtures.avisos import avisar_resultado
from tests.fixtures.divulgacao import montar_ato_publicavel, publicar_o_ato

pytestmark = [pytest.mark.integration, pytest.mark.django_db]


@pytest.fixture
def avisada(gestor, api_client, manager_headers, process_payload):
    """Um aviso de resultado na fila, e a primeira pessoa que o recebe."""
    cenario = montar_ato_publicavel(
        gestor, api_client, manager_headers, process_payload, pontuacoes=("90.0000", "70.0000")
    )
    publicacao = publicar_o_ato(cenario)
    aviso = Aviso.objects.get(
        pk=avisar_resultado(
            cenario["edital"],
            publicacao.marco_id,
            assunto="Resultado publicado",
            corpo="Olá, {nome_do_candidato}.\n\nO resultado do {edital} foi publicado.",
        )["aviso"]
    )
    destinatario = aviso.destinatarios.select_related("inscricao").order_by("id").first()
    conta, _ = CandidateIdentity.objects.get_or_create(
        subject=destinatario.inscricao.identity_subject,
        defaults={"nome_civil": destinatario.inscricao.nome, "created_at": timezone.now()},
    )
    return aviso, destinatario, conta


def _pagina(equipe, conta):
    resposta = equipe("apoio").get(reverse("interface:apoio-pessoa", args=[conta.pk]))
    assert resposta.status_code == 200
    return resposta.content.decode()


def test_o_texto_do_aviso_e_o_que_a_pessoa_recebeu(equipe, avisada, settings):
    _, destinatario, conta = avisada
    correio.usar(settings)
    despachar()
    recebida = next(m for m in mail.outbox if m.to == [destinatario.endereco])
    (lida,) = mensagens.da_pessoa(conta, [], [destinatario.inscricao])
    assert (lida.assunto, lida.texto) == (recebida.subject, recebida.body)
    assert destinatario.inscricao.nome in lida.texto
    corpo = _pagina(equipe, conta)
    assert "Ver o texto" in corpo and "foi publicado." in corpo


def test_sem_conexao_a_mensagem_diz_por_que_espera(equipe, avisada, settings, monkeypatch):
    _, destinatario, conta = avisada
    correio.usar(settings, abertura=ConnectionRefusedError())
    with pytest.raises(ConexaoNaoAbriu):
        despachar()
    (espera,) = mensagens.da_pessoa(conta, [], [destinatario.inscricao])
    assert espera.resultado == "Na fila, ainda não enviada"
    assert "O servidor de correio não respondeu em" in espera.motivo
    assert "O servidor de correio não respondeu em" in _pagina(equipe, conta)

    real = timezone.now
    monkeypatch.setattr(timezone, "now", lambda: real() + timedelta(days=2))
    (vencida,) = mensagens.da_pessoa(conta, [], [destinatario.inscricao])
    assert vencida.resultado == "Não saiu no prazo de envio"
    assert "O servidor de correio não respondeu em" in vencida.motivo


def test_a_pagina_do_aviso_diz_que_faltou_conexao(equipe, avisada, settings):
    aviso, _, _ = avisada
    rota = reverse("interface:aviso", args=[aviso.pk])
    assert "o servidor de correio não respondeu" not in equipe("gestor").get(rota).content.decode()
    correio.usar(settings, abertura=ConnectionRefusedError())
    with pytest.raises(ConexaoNaoAbriu):
        despachar()
    assert "o servidor de correio não respondeu" in equipe("gestor").get(rota).content.decode()


@pytest.mark.parametrize("portal", ["http://localhost:8000", ""])
def test_o_endereco_da_sala_nao_aparece(settings, portal):
    settings.ENDERECO_DO_PORTAL = portal
    texto = mensagens._sem_a_sala(
        "Horário: 14h\nSala virtual: https://sala.exemplo/abc senha 123\n\n"
        "Orientações: entre por https://outra.exemplo/x\n\nVeja em http://localhost:8000/minhas"
    )
    assert "sala.exemplo" not in texto and "senha 123" not in texto
    assert "outra.exemplo" not in texto
    assert "Horário: 14h" in texto
    assert ("http://localhost:8000/minhas" in texto) is bool(portal)


def test_a_mensagem_sem_texto_guardado_diz_o_que_leva(equipe, inscricao_de_maria):
    conta = CandidateIdentity.objects.get(subject=inscricao_de_maria.identity_subject)
    EnvioDeMensagem.objects.create(
        tipo=nomes.MUDANCA_NO_ACESSO,
        endereco="maria@exemplo.test",
        pessoa=conta.subject,
        iniciado_em=timezone.now(),
        resultado="ACEITA",
    )
    corpo = _pagina(equipe, conta)
    assert nomes.O_QUE_LEVA[nomes.MUDANCA_NO_ACESSO] in corpo
    assert "Ver o texto" not in corpo


def _presidir(processo, subject, email):
    from django.contrib.auth import get_user_model

    get_user_model().objects.create_user(username=subject, email=email)
    return MembroComissao.objects.create(
        processo=processo,
        identity_subject=subject,
        display_label="Presidência",
        funcao=Funcao.PRESIDENTE,
        ativo=True,
        criado_em=timezone.now(),
        criado_por="teste",
    )


def test_a_presidencia_que_nao_recebeu_o_caso_aparece_no_apoio(
    equipe, caso_de_cpf_da_maria, settings
):
    """L-1: a recusa ia ao log, e a página de quem não recebeu nada dizia."""
    import smtplib

    caso = caso_de_cpf_da_maria.caso
    _presidir(caso.edital.processo, "presidente.real", "presidente@exemplo.test")
    recusa = smtplib.SMTPRecipientsRefused({"presidente@exemplo.test": (550, b"nao existe")})
    correio.usar(settings, recusa)
    notificacoes.notificar(caso.pk)

    navegador = equipe("apoio")
    (lida,) = mensagens.da_equipe(navegador.ator, "presidente.real")
    assert lida.resultado == "Recusada pelo servidor de correio"
    assert lida.edital == f"{caso.edital.number}/{caso.edital.year}"
    corpo = navegador.get(
        reverse("interface:apoio-equipe", args=["presidente.real"])
    ).content.decode()
    assert "Novo caso de CPF coincidente" in corpo and "550" in corpo
    # De outra unidade, a mensagem existe e não se mostra.
    assert mensagens.da_equipe(equipe("apoio", escopo="outra").ator, "presidente.real") == []


def test_a_programacao_aparece_na_pagina_de_quem_avalia(equipe, avisada):
    aviso, _, _ = avisada
    membro = _presidir(aviso.edital.processo, "avalia.real", "avalia@exemplo.test")
    DestinatarioDoAviso.objects.create(
        aviso=aviso,
        membro=membro,
        elegibilidade="ELEGIVEL",
        endereco="avalia@exemplo.test",
        resumo_da_programacao="r" * 64,
    )
    (lida,) = mensagens.da_equipe(equipe("apoio").ator, "avalia.real")
    assert lida.endereco == "avalia@exemplo.test" and lida.texto
