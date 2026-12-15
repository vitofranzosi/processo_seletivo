"""O comando que cancela a inscrição: quem, quando, com o quê, e uma vez só (187).

As três barreiras são do servidor (FR-8911 a FR-8913): a tela não decide nada que o comando não
confira de novo, sob trava. Estes casos chamam o comando diretamente, sem portal, e por isso provam
a regra para qualquer caminho que um dia chegue a ele.
"""

import threading

import pytest
from django.db import connection, connections
from django.utils import timezone

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.identidade.application import desafio
from processo_seletivo.identidade.application.credenciais import cpf_congelado
from processo_seletivo.identidade.models import DesafioDeAcesso
from processo_seletivo.inscricoes.application import cancelamento
from processo_seletivo.inscricoes.application.rascunho import abrir_inscricao
from processo_seletivo.inscricoes.models import CancelamentoDaInscricao, Inscricao
from processo_seletivo.shared.api.problems import DomainError
from tests.fixtures.cancelamento import cancelar, codigo_para, enviar, fechar_o_prazo
from tests.fixtures.candidato import JOAO, MARIA, PERFIL_TECNICO, registrar

pytestmark = pytest.mark.integration


@pytest.fixture
def enviada(inscricao_de_maria):
    return enviar(inscricao_de_maria)


def _estado(inscricao):
    return Inscricao.objects.get(pk=inscricao.pk).status


# ---------------------------------------------------------------------------
# Quem e o quê (FR-8903, FR-8929)
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_so_a_titular_cancela_e_os_outros_leem_inexistente(enviada):
    """De outra pessoa, a mesma resposta de inscrição inexistente (FR-8903; 010, FR-071)."""
    with pytest.raises(DomainError) as recusa:
        cancelar(enviada, identidade=JOAO, codigo="123456")

    assert recusa.value.status == 404
    assert _estado(enviada) == Inscricao.Status.SUBMETIDA


@pytest.mark.django_db
def test_rascunho_nao_se_cancela(inscricao_de_maria):
    with pytest.raises(DomainError) as recusa:
        cancelamento.pedir_codigo(registro=registrar(MARIA), inscricao=inscricao_de_maria)

    assert recusa.value.code == "not_submitted"


@pytest.mark.django_db
def test_a_cancelada_devolve_a_confirmacao_registrada_sem_ato_novo(enviada):
    """O segundo pedido, com outra chave, não cria ato nem evento (FR-8929)."""
    primeiro = cancelar(enviada, chave="primeira")
    segundo = cancelar(enviada, chave="segunda", codigo="000000")

    assert primeiro.cancelada and segundo.cancelada
    assert CancelamentoDaInscricao.objects.filter(inscricao=enviada).count() == 1
    assert (
        RegistroAuditoria.objects.filter(aggregate_id=enviada.pk, operation="CANCELAR").count() == 1
    )


@pytest.mark.django_db
def test_motivo_fora_da_lista_e_recusado(enviada):
    with pytest.raises(DomainError) as recusa:
        cancelar(enviada, motivo="QUALQUER_COISA")

    assert recusa.value.status == 422
    assert _estado(enviada) == Inscricao.Status.SUBMETIDA


@pytest.mark.django_db
def test_sem_motivo_fica_o_nao_informado(enviada):
    """O motivo é opcional (FR-8916): nada escolhido é "Prefiro não informar", e não vazio."""
    cancelar(enviada)

    assert CancelamentoDaInscricao.objects.get(inscricao=enviada).motivo == "NAO_INFORMADO"


# ---------------------------------------------------------------------------
# Quando (FR-8900 a FR-8902)
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_fora_do_prazo_e_recusado_e_diz_quando_terminou(enviada, monkeypatch):
    codigo = codigo_para(enviada)
    fechar_o_prazo(monkeypatch)

    with pytest.raises(DomainError) as recusa:
        cancelar(enviada, codigo=codigo)

    assert recusa.value.code == "registration_closed"
    assert "O prazo terminou em" in recusa.value.detail
    assert _estado(enviada) == Inscricao.Status.SUBMETIDA


@pytest.mark.django_db
def test_fora_do_prazo_nem_o_codigo_sai(enviada, monkeypatch, mailoutbox):
    fechar_o_prazo(monkeypatch)

    with pytest.raises(DomainError) as recusa:
        cancelamento.pedir_codigo(registro=registrar(MARIA), inscricao=enviada)

    assert recusa.value.code == "registration_closed"
    assert mailoutbox == []


@pytest.mark.django_db
def test_depois_de_ato_que_fecha_o_universo_e_recusado(enviada, monkeypatch):
    """A Retificação que reabre o período não reabre o cancelamento (FR-8902)."""
    monkeypatch.setattr(cancelamento, "alcancada_por_ato_posterior", lambda inscricao: True)

    with pytest.raises(DomainError) as recusa:
        cancelar(enviada)

    assert recusa.value.code == "cancellation_after_closing_act"
    assert _estado(enviada) == Inscricao.Status.SUBMETIDA


@pytest.mark.django_db
def test_a_inscricao_recem_enviada_nao_consta_de_ato_algum(enviada):
    """A trava defensiva lê relações que existem: um nome errado ali levantaria, e não diria não."""
    assert cancelamento.alcancada_por_ato_posterior(enviada) is False


# ---------------------------------------------------------------------------
# Com o quê: código, ciência (FR-8912, FR-8913, SC-3102)
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_sem_codigo_nada_acontece(enviada):
    desfecho = cancelar(enviada, codigo="")

    assert desfecho.recusa == cancelamento.SEM_CODIGO
    assert _estado(enviada) == Inscricao.Status.SUBMETIDA


@pytest.mark.django_db
def test_sem_ciencia_nada_acontece_e_o_codigo_continua_valendo(enviada):
    """A caixa esquecida não gasta o código nem uma tentativa."""
    codigo = codigo_para(enviada)

    desfecho = cancelar(enviada, codigo=codigo, ciente=False)

    assert desfecho.recusa == cancelamento.SEM_CIENCIA
    assert _estado(enviada) == Inscricao.Status.SUBMETIDA
    assert cancelar(enviada, codigo=codigo).cancelada


@pytest.mark.django_db
def test_codigo_errado_nada_acontece_e_a_tentativa_conta(enviada):
    """A tentativa fica gravada: é o teto de tentativas que impede adivinhar (D-011)."""
    codigo = codigo_para(enviada)
    errado = "000000" if codigo != "000000" else "111111"

    desfecho = cancelar(enviada, codigo=errado)

    assert desfecho.recusa == cancelamento.CODIGO_RECUSADO
    assert _estado(enviada) == Inscricao.Status.SUBMETIDA
    pendente = DesafioDeAcesso.objects.get(
        finalidade=cancelamento.FINALIDADE, alvo_id=enviada.pk, consumido_em__isnull=True
    )
    assert pendente.tentativas_codigo == 1
    # E a repetição com a mesma chave segue: a reserva sem resultado não prende a titular.
    assert cancelar(enviada, codigo=codigo).cancelada


@pytest.mark.django_db
def test_o_codigo_de_uma_inscricao_nao_cancela_outra(enviada, selecao):
    """O código é da inscrição-alvo (D-013): pedir para A e usar em B não vale."""
    outra = enviar(
        abrir_inscricao(identidade=MARIA, edital_id=selecao.id, profile_id=PERFIL_TECNICO),
        chave="envio-187-tecnico",
    )
    codigo_de_a = codigo_para(enviada)

    desfecho = cancelar(outra, codigo=codigo_de_a)

    assert desfecho.recusa == cancelamento.CODIGO_RECUSADO
    assert _estado(outra) == Inscricao.Status.SUBMETIDA


@pytest.mark.django_db
def test_o_codigo_de_entrar_nao_cancela(enviada):
    """A sessão sozinha não basta, nem o código que abriu a sessão (D-002)."""
    _recibo, codigo = desafio.solicitar(
        email_canonico=MARIA.email.lower(), finalidade=DesafioDeAcesso.Finalidade.ENTRAR
    )

    desfecho = cancelar(enviada, codigo=codigo)

    assert desfecho.recusa == cancelamento.CODIGO_RECUSADO
    assert _estado(enviada) == Inscricao.Status.SUBMETIDA


@pytest.mark.django_db
def test_o_codigo_vai_para_a_credencial_principal(enviada, mailoutbox):
    cancelamento.pedir_codigo(registro=registrar(MARIA), inscricao=enviada)

    assert len(mailoutbox) == 1
    assert mailoutbox[0].to == [MARIA.email]
    assert "cancelar" in mailoutbox[0].subject.lower()


# ---------------------------------------------------------------------------
# O ato (FR-8905, FR-8907, FR-8910)
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_o_ato_a_trilha_e_o_cpf_congelado(enviada):
    antes = timezone.now()

    desfecho = cancelar(enviada, motivo="DESISTENCIA")

    assert desfecho.cancelada
    ato = CancelamentoDaInscricao.objects.get(inscricao=enviada)
    assert ato.cancelada_em >= antes
    evento = RegistroAuditoria.objects.get(aggregate_id=enviada.pk, operation="CANCELAR")
    # Edital, versão, Perfil e motivo — sem CPF e sem nome (FR-8907).
    assert "DESISTENCIA" in evento.reason
    assert MARIA.nome not in evento.reason
    assert "".join(c for c in MARIA.cpf if c.isdigit()) not in evento.reason
    # O comprovante do envio continua em mãos, e o CPF continua impresso nele (FR-8910).
    assert cpf_congelado(registrar(MARIA))


# ---------------------------------------------------------------------------
# Uma vez só (FR-8914, SC-3106)
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_a_mesma_chave_repetida_nao_cria_outro_ato(enviada):
    codigo = codigo_para(enviada)

    primeiro = cancelar(enviada, codigo=codigo, chave="duplo-clique")
    segundo = cancelar(enviada, codigo=codigo, chave="duplo-clique")

    assert primeiro.cancelada and segundo.cancelada
    assert CancelamentoDaInscricao.objects.filter(inscricao=enviada).count() == 1


@pytest.mark.django_db(transaction=True)
@pytest.mark.skipif(connection.vendor != "postgresql", reason="a trava é do PostgreSQL")
def test_duas_confirmacoes_simultaneas_produzem_um_ato(
    raiz_de_arquivos, api_client, manager_headers, process_payload, candidatos_registrados
):
    """O duplo clique de verdade: duas conexões, a mesma chave, o mesmo código (SC-3106)."""
    from datetime import timedelta

    from tests.fixtures.selecao import publicar_selecao, rascunho_aberto_com_documentos

    selecao = publicar_selecao(
        api_client,
        manager_headers,
        process_payload,
        rascunho=rascunho_aberto_com_documentos(timezone.now() - timedelta(seconds=1)),
    )
    from tests.fixtures.candidato import PERFIL_DOCENTE

    enviada = enviar(
        abrir_inscricao(identidade=MARIA, edital_id=selecao.id, profile_id=PERFIL_DOCENTE)
    )
    codigo = codigo_para(enviada)
    barreira = threading.Barrier(2)
    desfechos, erros = [], []

    def confirmar():
        try:
            barreira.wait(timeout=10)
            desfechos.append(cancelar(enviada, codigo=codigo, chave="simultanea"))
        except Exception as exc:  # pragma: no cover - o que falhar é o que o teste mostra
            erros.append(exc)
        finally:
            connections.close_all()

    linhas = [threading.Thread(target=confirmar) for _ in range(2)]
    for linha in linhas:
        linha.start()
    for linha in linhas:
        linha.join(timeout=30)

    assert erros == []
    assert [d.cancelada for d in desfechos] == [True, True]
    assert CancelamentoDaInscricao.objects.filter(inscricao=enviada).count() == 1
    assert (
        RegistroAuditoria.objects.filter(aggregate_id=enviada.pk, operation="CANCELAR").count() == 1
    )
