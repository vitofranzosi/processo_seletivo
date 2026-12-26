"""O inventário dos desfechos anteriores à `211`: lista, conta e não grava (RT-59 a RT-61)."""

from datetime import timedelta
from io import StringIO
from types import SimpleNamespace
from unittest import mock

import pytest
from django.apps import apps
from django.core.management import call_command
from django.utils import timezone

from processo_seletivo.convocacao.application.desfechar import desfechar
from processo_seletivo.convocacao.domain import desfechos_cabiveis, nomes
from processo_seletivo.requerimentos.application import preencher
from processo_seletivo.requerimentos.application.exigencia import vigente_de
from processo_seletivo.requerimentos.domain.nomes import ENVIADO
from tests.fixtures import documentos_da_convocacao as d
from tests.fixtures import jornada_do_convocado as j

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def fx(gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    return SimpleNamespace(
        gestor=gestor,
        api_client=api_client,
        manager_headers=manager_headers,
        process_payload=process_payload,
    )


def como_antes_da_211(cenario, gestor, convocacao, especie):
    """O desfecho que só a regra antiga admitia: as duas guardas novas desligadas, e só elas."""
    depois = timezone.now() + timedelta(days=9)
    with (
        mock.patch.object(desfechos_cabiveis, "inclusao_sem_requerimento", return_value=None),
        mock.patch.object(desfechos_cabiveis, "nao_atendimento_com_resposta", return_value=None),
        mock.patch("django.utils.timezone.now", return_value=depois),
    ):
        return desfechar(
            actor=gestor,
            processo_id=cenario[0].processo_id,
            convocacao_id=convocacao.id,
            especie=especie,
            fundamento="Registrado antes da 211.",
            idempotency_key=f"legado-{especie}",
            correlation_id="teste-211",
        )


def rodar():
    saida = StringIO()
    call_command("inventariar_desfechos_sem_lastro", stdout=saida)
    return saida.getvalue()


def contagens():
    return {m._meta.label: m._default_manager.count() for m in apps.get_models()}


def test_sem_caso_diz_zero_nos_dois_grupos(db):
    assert rodar().count("Total: 0.") == 2


def test_o_aceite_sem_requerimento_e_listado_sem_dado_pessoal(fx):
    cenario = j.certame(
        fx, prefixo="211-inv-a", documentos=d.documentos_do_aluno()[:1], requerimento=True
    )
    pessoa, convocacao = j.convocar(cenario, fx.gestor, letra="inva")
    como_antes_da_211(cenario, fx.gestor, convocacao, nomes.ACEITE)
    antes = contagens()

    saida = rodar()

    assert pessoa.protocolo in saida and "requerimento não começado" in saida
    assert saida.count("Total: 1.") == 1 and saida.count("Total: 0.") == 1
    for dado in (pessoa.nome, pessoa.cpf, pessoa.email):
        assert dado and dado not in saida
    assert contagens() == antes


def test_o_nao_atendimento_de_quem_entregou_e_listado_ate_ser_sucedido(fx):
    """RT-59, RT-60: o vigente aparece; o sucedido e o do Processo encerrado, não."""
    cenario = j.certame(fx, prefixo="211-inv-n", documentos=d.documentos_do_bolsista())
    pessoa, convocacao = j.convocar(cenario, fx.gestor, letra="invn")
    d.apresentar(pessoa, convocacao, d.FICHA)
    como_antes_da_211(cenario, fx.gestor, convocacao, nomes.NAO_ATENDIMENTO)

    saida = rodar()
    assert pessoa.protocolo in saida and "1 de 1 documentos enviados" in saida

    j.encerrar_o_processo(cenario[0])
    assert pessoa.protocolo not in rodar()
    j.encerrar_o_processo(cenario[0], estado="ATIVO")
    desfechar(
        actor=fx.gestor,
        processo_id=cenario[0].processo_id,
        convocacao_id=convocacao.id,
        especie=nomes.INDEFERIMENTO,
        fundamento="Reconsiderado.",
        motivo="O registro anterior descrevia um fato que não houve.",
        idempotency_key="sucede",
        ciencia_do_prazo=True,
        correlation_id="teste-211",
    )
    assert pessoa.protocolo not in rodar()


def test_o_requerimento_enviado_depois_do_nao_atendimento_nao_o_acusa(fx):
    """RT-69: chamada de novo por outra lista, a pessoa o enviou — e o primeiro ato estava certo."""
    cenario = j.certame(
        fx, prefixo="211-inv-d", documentos=d.documentos_do_aluno()[:1], requerimento=True
    )
    pessoa, convocacao = j.convocar(cenario, fx.gestor, letra="invd")
    como_antes_da_211(cenario, fx.gestor, convocacao, nomes.NAO_ATENDIMENTO)

    # A segunda chamada não se monta aqui: o que importa é o instante do envio que ela autoriza.
    with (
        mock.patch.object(preencher, "chamada_em_aberto", return_value=convocacao),
        mock.patch.object(preencher, "_prazo_da_chamada_decorrido", return_value=False),
        mock.patch("django.utils.timezone.now", return_value=timezone.now() + timedelta(days=60)),
    ):
        j.enviar_requerimento(pessoa)

    assert vigente_de(pessoa).status == ENVIADO
    assert pessoa.protocolo not in rodar()
