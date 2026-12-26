"""O aviso do resultado da convocação: pedido, gravado com o desfecho, relido antes de sair (156).

Fictício: as pessoas saem das fixtures, e as mensagens vão à caixa de memória da suíte.
"""

from datetime import timedelta
from types import SimpleNamespace
from unittest import mock

import pytest
from django.core import mail
from django.utils import timezone

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.avisos.application.despacho import despachar
from processo_seletivo.avisos.domain import nomes as avisos
from processo_seletivo.avisos.models import Aviso, DestinatarioDoAviso, InterrupcaoDoAviso
from processo_seletivo.convocacao.application import fluxo, situacao_dos_avisos
from processo_seletivo.convocacao.application.desfechar import desfechar
from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.convocacao.models import Convocacao, DesfechoDaConvocacao
from processo_seletivo.diagnostico.sondas import correio as sondas_do_correio
from processo_seletivo.shared.api.problems import DomainError
from tests.fixtures import documentos_da_convocacao as d
from tests.fixtures import jornada_do_convocado as j
from tests.fixtures.corte import MARCO, regra
from tests.fixtures.edital import PROFILE_ID

pytestmark = pytest.mark.django_db(transaction=True)

PORTAL = "https://selecoes.exemplo.test/selecoes/inscricoes/"


@pytest.fixture
def fx(gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    return SimpleNamespace(
        gestor=gestor,
        api_client=api_client,
        manager_headers=manager_headers,
        process_payload=process_payload,
    )


@pytest.fixture
def chamada(fx):
    cenario = j.certame(fx, prefixo="156-aviso", documentos=d.documentos_do_bolsista())
    pessoa, convocacao = j.convocar(cenario, fx.gestor, letra="156aviso")
    mail.outbox.clear()
    return SimpleNamespace(edital=cenario[0], pessoa=pessoa, convocacao=convocacao)


def registrar(chamada, gestor, especie=nomes.INDEFERIMENTO, chave="156", **extra):
    return desfechar(
        actor=gestor,
        processo_id=chamada.edital.processo_id,
        convocacao_id=chamada.convocacao.id,
        especie=especie,
        fundamento="Documentação não atendida.",
        idempotency_key=chave,
        correlation_id="teste-156",
        ciencia_do_prazo=True,
        endereco_do_portal=PORTAL,
        **{"avisar": True, **extra},
    )


def frase(chamada):
    return situacao_dos_avisos.do_desfecho(chamada.convocacao.id, agora=timezone.now())


def test_so_quem_pede_avisa_e_a_mensagem_sai_pelo_despacho(chamada, fx):
    """FR-6430, FR-6431, FR-6445, SC-2126, SC-2127."""
    declarado = registrar(chamada, fx.gestor)

    assert declarado["avisos"] == {"solicitados": 1, "semEndereco": 0}
    destinatario = DestinatarioDoAviso.objects.get(aviso__origem=avisos.DESFECHO)
    assert destinatario.desfecho == DesfechoDaConvocacao.objects.get()
    assert destinatario.convocacao == chamada.convocacao
    assert not mail.outbox, "o registro não envia"
    assert frase(chamada).startswith("solicitado em ")
    pedido = RegistroAuditoria.objects.get(operation=avisos.OPERACAO_CONFIRMAR)
    assert "pedido para 1 pessoa(s)" in pedido.reason
    assert destinatario.endereco not in pedido.reason

    despachar()

    [mensagem] = mail.outbox
    assert mensagem.to == [destinatario.endereco]
    assert mensagem.subject.endswith("há resultado registrado na sua convocação")
    assert f"/selecoes/inscricoes/{chamada.pessoa.id}/convocacao" in mensagem.body
    tudo = f"{mensagem.subject} {mensagem.body} {mensagem.alternatives[0][0]}"
    for proibido in (chamada.pessoa.nome, chamada.pessoa.protocolo, "ndefer", "não atendida"):
        assert proibido not in tudo
    assert frase(chamada).startswith("enviado em ")
    assert despachar().tentadas == 0


def test_sem_pedido_nada_se_grava(chamada, fx):
    """SC-2131."""
    declarado = registrar(chamada, fx.gestor, avisar=False)

    assert "avisos" not in declarado
    assert not Aviso.objects.filter(origem=avisos.DESFECHO).exists()
    assert frase(chamada) == ""


@pytest.mark.parametrize("chave", ["AVISOS_DE_DESFECHO", "AVISOS_AOS_CANDIDATOS"])
def test_com_uma_das_chaves_desligada_o_pedido_recusa_o_ato_inteiro(chamada, fx, settings, chave):
    """FR-6437, FR-6438, SC-2125."""
    setattr(settings, chave, False)

    with pytest.raises(DomainError) as recusa:
        registrar(chamada, fx.gestor)

    assert recusa.value.code == avisos.AVISO_ENVIO_DESABILITADO
    assert not DesfechoDaConvocacao.objects.exists()
    # Sem pedir, o registro continua possível.
    registrar(chamada, fx.gestor, avisar=False, chave="156-sem")
    assert not Aviso.objects.filter(origem=avisos.DESFECHO).exists()


def test_desligada_depois_o_despacho_nao_envia_e_religada_na_janela_envia(chamada, fx, settings):
    """FR-6438: o que ficou gravado espera, e não se interrompe."""
    registrar(chamada, fx.gestor)
    settings.AVISOS_DE_DESFECHO = False

    assert despachar().tentadas == 0
    assert not mail.outbox and not InterrupcaoDoAviso.objects.exists()
    # O diagnóstico não toma por parado o que o despacho segura de propósito.
    depois = timezone.now() + timedelta(hours=1)
    assert sondas_do_correio._parados(depois) == 0

    settings.AVISOS_DE_DESFECHO = True
    assert sondas_do_correio._parados(depois) == 1
    despachar()
    assert len(mail.outbox) == 1


def test_o_desfecho_substituido_antes_do_envio_interrompe_o_aviso(chamada, fx):
    """FR-6432."""
    registrar(chamada, fx.gestor)
    registrar(
        chamada,
        fx.gestor,
        especie=nomes.DESISTENCIA_EXPRESSA,
        chave="156-sucede",
        motivo="A pessoa desistiu por escrito.",
        avisar=False,
    )

    resumo = despachar()

    assert (resumo.interrompidos, len(mail.outbox)) == (1, 0)
    assert "o resultado registrado foi substituído" in InterrupcaoDoAviso.objects.get().motivo


def test_sem_endereco_o_desfecho_se_registra_e_nada_se_grava(chamada, fx, monkeypatch):
    """FR-6436."""
    monkeypatch.setattr(
        "processo_seletivo.identidade.application.endereco.enderecos_das_inscricoes",
        lambda inscricoes: {inscricao.id: "" for inscricao in inscricoes},
    )

    declarado = registrar(chamada, fx.gestor)

    assert declarado["avisos"] == {"solicitados": 0, "semEndereco": 1}
    assert DesfechoDaConvocacao.objects.exists()
    assert not Aviso.objects.filter(origem=avisos.DESFECHO).exists()


def test_o_lote_avisa_uma_vez_cada_pessoa(fx):
    """FR-6430 no registro em lote, que tem página própria desde a 216."""
    cenario = d.montar(
        fx.gestor,
        fx.api_client,
        fx.manager_headers,
        fx.process_payload,
        documentos=d.documentos_do_bolsista(),
        prefixo="156-lote",
        geral=2,
        cut=regra(surplusCount=1),
    )
    edital = cenario[0]
    for letra in ("a", "b"):
        _, convocacao = d.convocar_primeira(
            cenario,
            fx.gestor,
            chave=f"156-{letra}",
            vencimento=timezone.now() + timedelta(days=5),
        )
        d.comunicar(edital, fx.gestor, convocacao, chave=f"156-c-{letra}")
    mail.outbox.clear()
    recorte = {"perfil_id": PROFILE_ID, "marco_id": MARCO, "lista_id": None}
    depois = timezone.now() + timedelta(days=9)

    with mock.patch("django.utils.timezone.now", return_value=depois):
        previa = fluxo.previa_dos_vencidos(edital=edital, **recorte)
        declarado = fluxo.registrar_nao_atendimento_dos_vencidos(
            actor=fx.gestor,
            processo_id=edital.processo_id,
            edital_id=edital.id,
            alcance_confirmado=previa["assinatura"],
            idempotency_key="156-lote",
            avisar=True,
            endereco_do_portal=PORTAL,
            **recorte,
        )
        despachar()

    assert Convocacao.objects.count() == 2
    assert declarado["avisos"] == {"solicitados": 2, "semEndereco": 0}
    assert len(mail.outbox) == 2


def test_o_reenvio_da_066_o_recusa(chamada, fx):
    from processo_seletivo.avisos.application.confirmar import confirmar_reenvio

    registrar(chamada, fx.gestor)

    with pytest.raises(DomainError) as recusa:
        confirmar_reenvio(
            actor=fx.gestor,
            aviso_id=Aviso.objects.get(origem=avisos.DESFECHO).id,
            motivo=avisos.REENVIO_DE_FALHAS,
            assinatura="",
            enderecos=None,
            idempotency_key="156-reenvio",
            correlation_id="teste-156",
        )

    assert recusa.value.code == avisos.AVISO_DE_DESFECHO_SEM_REENVIO
