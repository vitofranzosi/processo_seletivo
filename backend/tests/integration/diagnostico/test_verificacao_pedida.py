""" "Verificar tudo agora": a verificação completa pedida por uma pessoa (224, FR-12625 a FR-12631).

A execução é a da `222`, de verdade: as 26 sondas rodam. O que estes casos provam é o que a `224`
acrescentou — quem pediu, o intervalo, a recusa sem gravar, o evento na trilha — e que nada do
certame é tocado.
"""

from datetime import timedelta

import pytest
from django.apps import apps
from django.core import mail
from django.utils import timezone

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.diagnostico.application import acesso, executar, verificacao_pedida
from processo_seletivo.diagnostico.domain import limites, nomes
from processo_seletivo.diagnostico.models import ExecucaoDoDiagnostico
from processo_seletivo.seguranca.acessos import ESCOPO_INSTITUCIONAL
from processo_seletivo.shared.api.problems import DomainError
from tests.fixtures.diagnostico import administradora, ator_de, gravar_execucao

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

DO_DIAGNOSTICO = {"diagnostico.ExecucaoDoDiagnostico", "auditoria.RegistroAuditoria"}


@pytest.fixture
def ines():
    return administradora()


@pytest.fixture
def ator(ines):
    return ator_de(ines)


def _contagem_do_resto():
    """Quantas linhas tem cada tabela que **não** é a da execução nem a da trilha."""
    return {
        modelo._meta.label: modelo._default_manager.count()
        for modelo in apps.get_models()
        if not modelo._meta.proxy
        and modelo._meta.managed
        and modelo._meta.label not in DO_DIAGNOSTICO
    }


def test_a_execucao_e_a_da_222_com_origem_pessoa_e_a_pessoa_como_autora(
    ator, ines, raiz_de_arquivos
):
    """FR-12625, FR-12629: a mesma execução do comando, e exatamente um evento na trilha."""
    registro = verificacao_pedida.pedir(ator, correlation_id="pedido-1")

    assert ExecucaoDoDiagnostico.objects.get() == registro
    assert (registro.conjunto, registro.origem, registro.autor) == (
        nomes.COMPLETA,
        nomes.DE_PESSOA,
        ines,
    )
    assert len(registro.resultados) == 26
    evento = RegistroAuditoria.objects.get()
    assert (evento.operation, evento.permission) == (
        verificacao_pedida.OPERACAO,
        acesso.PERMISSAO,
    )
    assert (evento.actor_subject, evento.institution_scope) == (
        ines.username,
        ESCOPO_INSTITUCIONAL,
    )
    assert (evento.aggregate_type, evento.aggregate_id) == ("ExecucaoDoDiagnostico", registro.id)
    assert evento.new_state == registro.veredito
    assert evento.detalhe == {"veredito": registro.veredito, "conjunto": nomes.COMPLETA}
    assert evento.correlation_id == "pedido-1"
    # O detalhe não leva evidência nem endereço de servidor (D-013).
    assert "evidencia" not in str(evento.detalhe)


def test_o_pedido_dentro_do_intervalo_nao_executa_e_nao_grava_evento(ator, ines):
    """FR-12627, FR-12629: cinco minutos entre dois pedidos, para o sistema inteiro."""
    ha_dois_minutos = timezone.now() - timedelta(minutes=2)
    gravar_execucao(origem=nomes.DE_PESSOA, autor=ines, quando=ha_dois_minutos)

    with pytest.raises(DomainError) as recusa:
        verificacao_pedida.pedir(ator)

    assert (recusa.value.code, recusa.value.status) == (verificacao_pedida.EM_INTERVALO, 429)
    pedida = timezone.localtime(ha_dois_minutos)
    proxima = pedida + limites.INTERVALO_ENTRE_VERIFICACOES
    assert recusa.value.detail == (
        f"A última verificação pedida foi às {pedida:%H:%M}. A próxima pode ser pedida a partir "
        f"das {proxima:%H:%M}."
    )
    assert ExecucaoDoDiagnostico.objects.count() == 1
    assert not RegistroAuditoria.objects.exists()


def test_o_intervalo_e_do_sistema_inteiro_e_so_conta_o_pedido_de_pessoa(
    ator, ines, raiz_de_arquivos
):
    """FR-12627: o pedido de outra pessoa conta; a rotina e o comando, não."""
    bia = administradora("bia", nome="Bia Institucional", email="bia@exemplo.test")
    ha_um_minuto = timezone.now() - timedelta(minutes=1)
    gravar_execucao(origem=nomes.DO_COMANDO, quando=ha_um_minuto)
    gravar_execucao(conjunto=nomes.CONTINUA, origem=nomes.DA_ROTINA, quando=ha_um_minuto)

    verificacao_pedida.pedir(ator)

    with pytest.raises(DomainError) as recusa:
        verificacao_pedida.pedir(ator_de(bia))
    assert recusa.value.code == verificacao_pedida.EM_INTERVALO
    assert ExecucaoDoDiagnostico.objects.filter(origem=nomes.DE_PESSOA).count() == 1


def test_passado_o_intervalo_o_pedido_executa_de_novo(ator, ines, raiz_de_arquivos):
    gravar_execucao(
        origem=nomes.DE_PESSOA,
        autor=ines,
        quando=timezone.now() - limites.INTERVALO_ENTRE_VERIFICACOES - timedelta(seconds=1),
    )

    verificacao_pedida.pedir(ator)

    assert ExecucaoDoDiagnostico.objects.filter(origem=nomes.DE_PESSOA).count() == 2
    assert RegistroAuditoria.objects.count() == 1


def test_com_outro_pedido_em_curso_nao_executa_nem_espera(ator, monkeypatch):
    """FR-12628, UX-3909: o segundo clique não obtém a trava e recebe a resposta na hora."""
    monkeypatch.setattr(verificacao_pedida, "_obter_a_trava", lambda: False)
    monkeypatch.setattr(
        executar, "executar", lambda **_: pytest.fail("não podia chegar à execução")
    )

    with pytest.raises(DomainError) as recusa:
        verificacao_pedida.pedir(ator)

    assert (recusa.value.code, recusa.value.status) == (verificacao_pedida.EM_CURSO, 409)
    assert recusa.value.detail == verificacao_pedida.FRASE_EM_CURSO
    assert not ExecucaoDoDiagnostico.objects.exists()
    assert not RegistroAuditoria.objects.exists()


def test_com_a_rotina_rodando_o_pedido_diz_que_ha_uma_verificacao_em_curso(ator, monkeypatch):
    """FR-12628: a trava de execução única da 222 está com a rotina de cinco minutos."""

    def em_curso(**_):
        raise executar.EmCurso("Há outra verificação em curso.")

    monkeypatch.setattr(executar, "executar", em_curso)

    with pytest.raises(DomainError) as recusa:
        verificacao_pedida.pedir(ator)

    assert recusa.value.code == verificacao_pedida.EM_CURSO
    assert not RegistroAuditoria.objects.exists()


def test_a_execucao_que_nao_pode_rodar_e_dita_como_tal_e_nao_grava(ator, monkeypatch):
    """FR-12630: o resultado anterior nunca é apresentado como novo."""

    def impossivel(**_):
        raise executar.Impossivel("OperationalError")

    monkeypatch.setattr(executar, "executar", impossivel)

    with pytest.raises(DomainError) as recusa:
        verificacao_pedida.pedir(ator)

    assert (recusa.value.code, recusa.value.status) == (verificacao_pedida.IMPOSSIVEL, 503)
    assert "não um resultado novo" in recusa.value.detail
    # A mensagem não repete o que o banco respondeu (FR-12663).
    assert "OperationalError" not in recusa.value.detail
    assert not ExecucaoDoDiagnostico.objects.exists()
    assert not RegistroAuditoria.objects.exists()


def test_a_verificacao_pedida_nao_toca_o_certame_nem_envia_mensagem(ator, raiz_de_arquivos):
    """FR-12662, SC-6208, SC-6209: só nascem a execução e o evento dela; o resto fica."""
    antes = _contagem_do_resto()

    verificacao_pedida.pedir(ator)

    assert _contagem_do_resto() == antes
    assert mail.outbox == []
    assert ExecucaoDoDiagnostico.objects.count() == 1
    assert RegistroAuditoria.objects.count() == 1


def test_a_trava_do_pedido_e_outra_e_nao_a_da_execucao():
    """Duas travas: a do pedido é de transação, a da execução é de sessão. Se fossem a mesma, o
    pedido tomaria a trava e a própria execução a encontraria ocupada."""
    assert verificacao_pedida.TRAVA_DO_PEDIDO != executar.TRAVA
