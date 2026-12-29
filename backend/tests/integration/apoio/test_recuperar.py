"""A página de recuperar o acesso (237, FR-13921 a FR-13928)."""

import re
import uuid
from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.identidade.application import associacao, credenciais, recuperacao
from processo_seletivo.identidade.models import RecuperacaoDeAcesso
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.interface.identidade import PAPEIS
from tests.fixtures.candidato import MARIA, registrar
from tests.fixtures.recuperacao import (
    NOVO,
    PAULO,
    PERDIDO,
    aprovada,
    conta_com_inscricao,
    inscrever_noutra_unidade,
    pedir,
)

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


@pytest.fixture
def conta(selecao):
    return conta_com_inscricao(selecao)[0]


def pagina(conta):
    return reverse("interface:apoio-recuperar", args=[conta.pk])


def formulario(**campos):
    ontem = timezone.localtime(timezone.now() - timedelta(days=1))
    return {
        "acao": "pedir",
        "email": NOVO,
        "prova": "PRESENCIAL",
        "recebido_em": ontem.strftime("%Y-%m-%dT%H:%M"),
        "motivo": "Documento conferido no balcão.",
        **campos,
    }


def texto(resposta):
    return re.sub(r"\s+", " ", resposta.content.decode())


# --- Quem abre ------------------------------------------------------------------------------------


def test_a_jornada_das_duas_pessoas(equipe, conta):
    lucia = equipe("apoio", subject="lucia.apoio")
    ficha = texto(lucia.get(reverse("interface:apoio-pessoa", args=[conta.pk])))
    assert pagina(conta) in ficha and "Perdeu todos os e-mails? Recuperar o acesso" in ficha

    vazia = texto(lucia.get(pagina(conta)))
    assert "O pedido não suspende prazo nem reserva vaga" in vazia
    assert "Cópia de documento, nunca" in vazia
    assert lucia.post(pagina(conta), formulario()).status_code == 302

    a_espera = texto(lucia.get(pagina(conta)))
    assert "Pedido à espera de aprovação" in a_espera and NOVO in a_espera
    assert "Aprovar o e-mail novo" not in a_espera

    paulo = equipe("gestor", subject="paulo.gestor")
    dele = texto(paulo.get(pagina(conta)))
    # Os fatos e a consequência vêm antes do botão.
    assert PERDIDO in dele
    assert dele.index("O que o GPS registrou") < dele.index("todos os e-mails de hoje saem")
    assert dele.index("todos os e-mails de hoje saem") < dele.index("Aprovar o e-mail novo")
    assert "Ver a linha do tempo" in dele

    feito = RecuperacaoDeAcesso.objects.get()
    paulo.post(pagina(conta), {"acao": "aprovar", "recuperacao": feito.pk})
    aprovado = texto(paulo.get(pagina(conta)))
    assert "Aprovado: falta a pessoa entrar" in aprovado and "Vale até" in aprovado
    assert "por lucia.apoio" in aprovado and "por paulo.gestor" in aprovado


@pytest.mark.parametrize("papel", sorted(set(PAPEIS) - {"gestor", "apoio"}))
def test_nenhum_outro_papel_abre_nem_envia(equipe, conta, papel):
    navegador = equipe(papel)
    assert navegador.get(pagina(conta)).status_code == 403
    assert navegador.post(pagina(conta), formulario()).status_code == 403
    assert not RecuperacaoDeAcesso.objects.exists()


def test_de_outra_unidade_e_inexistente_tem_a_mesma_resposta(equipe, conta):
    de_fora = equipe("gestor", escopo="outra-unidade")
    fora = de_fora.get(pagina(conta))
    nenhuma = de_fora.get(reverse("interface:apoio-recuperar", args=[uuid.uuid4()]))
    assert (fora.status_code, nenhuma.status_code) == (404, 404)


def test_quem_pediu_nao_aprova_nem_montando_o_envio(equipe, conta):
    regina = equipe("gestor", subject="regina.gestora")
    regina.post(pagina(conta), formulario())
    assert "Outra pessoa, com o papel de Gestor, precisa aprovar" in texto(
        regina.get(pagina(conta))
    )
    feito = RecuperacaoDeAcesso.objects.get()
    resposta = regina.post(pagina(conta), {"acao": "aprovar", "recuperacao": feito.pk})
    assert resposta.status_code == 403
    feito.refresh_from_db()
    assert feito.aprovado_em is None


def test_o_ato_nao_alcanca_o_pedido_de_outra_conta(equipe, conta, selecao):
    from tests.fixtures.recuperacao import inscricao_enviada

    outra = associacao.criar_identidade_com("joao@exemplo.test", "joao@exemplo.test")
    inscricao_enviada(selecao, subject=outra.subject, email="joao@exemplo.test")
    feito = pedir(outra)
    paulo = equipe("gestor")
    for alvo in (feito.pk, uuid.uuid4(), "nada"):
        envio = {"acao": "aprovar", "recuperacao": alvo}
        assert paulo.post(pagina(conta), envio).status_code == 404
    feito.refresh_from_db()
    assert feito.aprovado_em is None


# --- Quando não cabe ------------------------------------------------------------------------------


def test_sem_inscricao_enviada_diz_o_que_fazer(equipe, inscricao_de_maria):
    corpo = texto(equipe("apoio").get(pagina(registrar(MARIA))))
    assert "Não há inscrição enviada a recuperar" in corpo
    assert "Registrar o pedido" not in corpo


def test_a_conta_vazia_leva_a_outra_de_mesmo_cpf(equipe, conta):
    """Quem procura pelo e-mail de que a pessoa escreve cai na conta que ela acabou de criar."""
    vazia = associacao.criar_identidade_com(NOVO, NOVO)
    credenciais.gravar_nucleo(
        vazia, nome="Maria Silva", cpf="123.456.789-09", data_nascimento="01/01/2000"
    )
    corpo = texto(equipe("apoio").get(pagina(vazia)))
    assert "Há outra com o mesmo CPF" in corpo and pagina(conta) in corpo


def test_com_inscricao_noutra_unidade_nao_diz_que_ha_outra(equipe, conta, selecao):
    inscrever_noutra_unidade(conta, selecao)
    corpo = texto(equipe("apoio").get(pagina(conta)))
    assert "não pode ser recuperada por esta página" in corpo
    assert "outra unidade" not in corpo and "outra-unidade" not in corpo


# --- As recusas -----------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("campos", "frase"),
    [
        ({"email": "nada"}, "Informe um e-mail válido"),
        ({"email": PERDIDO}, "a pessoa pode entrar por ele"),
        ({"prova": ""}, "Diga qual prova foi conferida"),
        ({"recebido_em": "ontem"}, "Informe o dia e a hora"),
        ({"recebido_em": "2999-01-01T10:00"}, "não pode ter pedido no futuro"),
        ({"motivo": ""}, "Escreva o motivo"),
    ],
)
def test_a_recusa_aparece_na_pagina_com_o_que_foi_digitado(equipe, conta, campos, frase):
    enviado = formulario(**campos)
    resposta = equipe("apoio").post(pagina(conta), enviado)
    corpo = texto(resposta)
    assert resposta.status_code == 409 and frase in corpo
    preservado = "motivo" if "motivo" not in campos else "email"
    assert enviado[preservado] in corpo
    assert 'aria-invalid="true"' in corpo and 'role="alert"' in corpo


def test_encerrar_pela_pagina_pede_motivo(equipe, conta):
    feito = aprovada(conta)
    lucia = equipe("apoio")
    envio = {"acao": "encerrar", "recuperacao": feito.pk}
    assert "Escreva o motivo para encerrar" in texto(lucia.post(pagina(conta), envio))
    lucia.post(pagina(conta), {**envio, "encerramento": "A titular não pediu."})
    corpo = texto(lucia.get(pagina(conta)))
    assert "Encerrada" in corpo and "A titular não pediu." in corpo
    assert "Registrar o pedido" in corpo


# --- Os instantes, e nada sobre prazo -------------------------------------------------------------


def test_os_quatro_instantes_e_nenhuma_conta_de_prazo(equipe, conta):
    aprovada(conta)
    recuperacao.efetivar(conta, email_canonico=NOVO, email_como_informado=NOVO)
    corpo = texto(equipe("gestor").get(pagina(conta)))
    for rotulo in ("A pessoa pediu", "Registrado", "Aprovado", "A pessoa entrou"):
        assert f"<dt>{rotulo}</dt>" in corpo
    for sugestao in ("devolver", "dias gastos", "Corrigir", "tempo gasto", "fraude"):
        assert sugestao not in corpo


def test_a_consulta_fica_na_trilha_e_a_resposta_nao_se_guarda(equipe, conta):
    from processo_seletivo.apoio.application import consulta
    from processo_seletivo.auditoria.models import RegistroAuditoria

    resposta = equipe("apoio").get(pagina(conta))
    assert "no-store" in resposta["Cache-Control"]
    assert RegistroAuditoria.objects.filter(operation=consulta.OPERACAO).count() == 1


def test_o_reenvio_diz_para_onde_vai(equipe, conta):
    """O rótulo do botão da página da pessoa segue o principal (FR-13912)."""
    from processo_seletivo.auditoria.models import RegistroAuditoria  # noqa: F401
    from processo_seletivo.inscricoes.application import confirmacao

    inscricao = Inscricao.objects.get(identity_subject=conta.subject)
    falha = confirmacao.Tentativa(numero=1, em=timezone.now(), resultado=confirmacao.NAO_ENVIADA)
    nova = associacao.associar_credencial(conta, NOVO, NOVO)
    credenciais.tornar_principal(conta, nova.pk)
    credenciais.remover(conta, conta.credenciais.get(email_canonico=PERDIDO).pk)
    with pytest.MonkeyPatch.context() as troca:
        troca.setattr(confirmacao, "tentativas", lambda _: [falha])
        corpo = texto(equipe("gestor").get(reverse("interface:apoio-pessoa", args=[conta.pk])))
    assert f"Reenviar a confirmação a {NOVO}" in corpo
    assert inscricao.email == PERDIDO


def test_a_trilha_da_unidade_mostra_quem_pediu_e_quem_aprovou(equipe, conta):
    """Duas pessoas abrem a conta de alguém: quem fiscaliza a unidade tem de as achar."""
    feito = aprovada(conta, motivo="Conferido no polo.")
    recuperacao.encerrar(PAULO, feito.pk, motivo="A titular não pediu.")
    corpo = texto(equipe("auditor").get(reverse("interface:trilha-da-unidade") + "?assunto=apoio"))
    for rotulo in ("Pedido", "Aprovação", "Encerramento"):
        assert f"{rotulo} de recuperação de acesso de candidato" in corpo, rotulo
    assert "O acesso de um candidato" in corpo and "À espera de aprovação" in corpo
    assert "Conferido no polo." in corpo and "A titular não pediu." in corpo
    assert "A_ESPERA" not in corpo and NOVO not in corpo


def test_a_aprovacao_vencida_nao_e_pedido_em_aberto(equipe, conta):
    feito = aprovada(conta)
    ficha = reverse("interface:apoio-pessoa", args=[conta.pk])
    aviso = "Há um pedido de recuperação de acesso em aberto"
    assert aviso in texto(equipe("apoio").get(ficha))
    antes = timezone.now() - timedelta(days=6)
    RecuperacaoDeAcesso.objects.filter(pk=feito.pk).update(aprovado_em=antes)
    assert aviso not in texto(equipe("apoio").get(ficha))
    assert "Aprovação vencida" in texto(equipe("apoio").get(pagina(conta)))
