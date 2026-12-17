"""Os casos longos da suspensão (194, US4, FR-9612, FR-9613, FR-9621, FR-9662, FR-9672, FR-9674).

O término que passa com as inscrições suspensas, a Retificação que o estende e a retomada que a
cita; a Retificação no meio da suspensão, que muda a data e não retoma; e a suspensão antes da
abertura.
O relógio do domínio é o conteúdo publicado: "o término passou" é uma Retificação que o põe no
passado, como `encerrar_inscricoes` faz para os outros testes.
"""

import json
from datetime import timedelta
from types import SimpleNamespace

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.avaliacoes.application.distribuicao import _exigir_conjunto_fechado
from processo_seletivo.inscricoes.application import suspensao_atos as atos
from processo_seletivo.inscricoes.domain.periodo import (
    ENCERRADO,
    FUTURO,
    SUSPENSO,
    periodo_de_inscricoes,
    recebe_inscricoes,
)
from processo_seletivo.inscricoes.infrastructure import documento_da_suspensao as documento
from processo_seletivo.inscricoes.models import RetomadaDasInscricoes
from processo_seletivo.publicacoes.application.selectors import effective_version
from processo_seletivo.publicacoes.models_retificacao import Retificacao
from processo_seletivo.shared.api.problems import DomainError
from tests.fixtures.publicacao import encerrar_inscricoes, retify
from tests.fixtures.selecao import publicar_selecao, rascunho_aberto_com_documentos
from tests.fixtures.suspensao import AUTORIDADE, gestor, retomar, suspender

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


def _periodo(edital):
    return periodo_de_inscricoes(
        effective_version(edital_id=edital.id).content,
        timezone.now(),
        suspensao=atos.suspensao_aberta(edital.id),
    )


def test_o_termino_passa_durante_a_suspensao_e_o_conjunto_fecha(api_client, selecao):
    """`QE-2` da 194: encerrado no término publicado, com a marca da suspensão."""
    suspender(selecao)

    encerrar_inscricoes(api_client, selecao, timezone.now() - timedelta(minutes=1))

    periodo = _periodo(selecao)
    assert periodo.estado == ENCERRADO
    assert periodo.suspensa_desde is not None
    _exigir_conjunto_fechado(selecao)  # a distribuição passa: o conjunto fechou no término


def test_com_o_termino_passado_a_retomada_recusa_e_manda_retificar(api_client, selecao):
    suspender(selecao)
    encerrar_inscricoes(api_client, selecao, timezone.now() - timedelta(minutes=1))

    with pytest.raises(DomainError) as recusa:
        atos.previa_da_retomada(
            actor=gestor(),
            edital_id=selecao.id,
            motivo="Retomar o certame.",
            autoridade_id=AUTORIDADE,
        )

    assert recusa.value.code == "termino_publicado_passou"
    assert "publique antes uma Retificação" in recusa.value.detail


def test_a_pagina_diz_suspensas_e_encerradas_sem_retomada(client, api_client, selecao):
    """FR-9674: as duas coisas, e não só "encerradas"."""
    suspender(selecao)
    encerrar_inscricoes(api_client, selecao, timezone.now() - timedelta(minutes=1))

    html = client.get(reverse("portal:selecao", args=[selecao.id])).content.decode()

    assert "e encerradas no término publicado" in html
    assert "sem retomada" in html


def test_a_retificacao_que_estende_volta_a_suspenso_e_a_retomada_a_cita(api_client, selecao):
    """FR-9621, FR-9613: estendido o término, suspenso de novo; a retomada cita a Retificação."""
    suspender(selecao)
    encerrar_inscricoes(api_client, selecao, timezone.now() - timedelta(minutes=1), suffix="passou")
    encerrar_inscricoes(api_client, selecao, timezone.now() + timedelta(days=10), suffix="estende")

    assert _periodo(selecao).estado == SUSPENSO

    retomar(selecao)

    retomada = RetomadaDasInscricoes.objects.get()
    ultima = (
        Retificacao.objects.filter(edital=selecao, status=Retificacao.Status.PUBLICADA)
        .order_by("-publication__published_at")
        .first()
    )
    assert retomada.retificacao_citada == ultima
    conteudo = json.loads(bytes(retomada.conteudo_publico))
    assert "término fixado pela Retificação" in " ".join(documento.frases_da_retomada(conteudo))
    assert _periodo(selecao).aberto


def test_a_retificacao_no_meio_da_suspensao_muda_a_data_e_nao_retoma(api_client, selecao):
    """FR-9662, FR-9675."""
    suspender(selecao)
    novo_fim = timezone.now() + timedelta(days=20)

    encerrar_inscricoes(api_client, selecao, novo_fim)

    periodo = _periodo(selecao)
    assert periodo.estado == SUSPENSO
    assert abs((periodo.fim - novo_fim).total_seconds()) < 1
    assert not recebe_inscricoes(
        status="PUBLICADO",
        conteudo=effective_version(edital_id=selecao.id).content,
        agora=timezone.now(),
        suspensao=atos.suspensao_aberta(selecao.id),
    )


@pytest.fixture
def por_abrir(raiz_de_arquivos, api_client, manager_headers, process_payload):
    """O período começa daqui a dois dias (FR-9672)."""
    return publicar_selecao(
        api_client,
        manager_headers,
        process_payload,
        rascunho=rascunho_aberto_com_documentos(timezone.now() + timedelta(days=3)),
    )


def test_suspender_antes_da_abertura(client, por_abrir):
    """`QE-3` da 194: aceita, e a página diz "antes da abertura"."""
    suspender(por_abrir)

    periodo = _periodo(por_abrir)
    html = client.get(reverse("portal:selecao", args=[por_abrir.id])).content.decode()

    assert periodo.estado == SUSPENSO and periodo.antes_da_abertura
    assert "Inscrições suspensas antes da abertura, prevista para" in html


def test_retomar_antes_do_inicio_devolve_por_abrir(por_abrir):
    suspender(por_abrir)
    retomar(por_abrir)

    assert _periodo(por_abrir).estado == FUTURO
    # O documento não promete recebimento agora: diz quando ele começa (FR-9672).
    conteudo = json.loads(bytes(RetomadaDasInscricoes.objects.get().conteudo_publico))
    frases = " ".join(documento.frases_da_retomada(conteudo))
    assert "fica retomado o período de inscrições" in frases
    assert "O recebimento de inscrições começa em" in frases
    assert "fica retomado o recebimento" not in frases


def test_as_telas_dizem_que_o_periodo_ainda_nao_abriu(client, settings, por_abrir):
    """Suspender e retomar antes da abertura não param nem devolvem recebimento agora."""
    from tests.interface.conftest import identificar

    settings.INTERFACE_SELETOR_IDENTIDADE = True
    identificar(client, "gustavo.gestor", ["gestor"])

    suspender_ = client.get(reverse("interface:suspender-inscricoes", args=[por_abrir.id]))
    suspender(por_abrir)
    retomar_ = client.get(reverse("interface:retomar-inscricoes", args=[por_abrir.id]))

    assert (
        "enquanto durar a suspensão, ele não abre no início publicado"
        in suspender_.content.decode()
    )
    assert "para assim que você publicar" not in suspender_.content.decode()
    assert "o recebimento começa no início publicado" in retomar_.content.decode()
    assert "volta assim que você publicar" not in retomar_.content.decode()


def test_a_retomada_cita_a_retificacao_que_fixou_o_periodo_e_nao_a_ultima(api_client, selecao):
    """FR-9613: uma Retificação posterior que não mexe no período não é citada como a do término."""
    suspender(selecao)
    encerrar_inscricoes(api_client, selecao, timezone.now() + timedelta(days=20), suffix="estende")
    conteudo = effective_version(edital_id=selecao.id).content
    designado = next(e for e in conteudo["schedule"] if e.get("isRegistrationPeriod") is True)
    retify(
        api_client,
        selecao,
        [
            {
                "targetPath": f"/schedule/id={designado['id']}/description",
                "operation": "REPLACE",
                "newValue": "Período de inscrições, pelo GPS",
            }
        ],
        suffix="descricao",
    )

    retomar(selecao)

    estende, descricao = Retificacao.objects.filter(
        edital=selecao, status=Retificacao.Status.PUBLICADA
    ).order_by("publication__published_at")
    assert RetomadaDasInscricoes.objects.get().retificacao_citada == estende
    assert descricao != estende


def _com_periodo_cancelado():
    agora = timezone.now()
    return SimpleNamespace(
        content={
            "schedule": [
                {
                    "id": "e1",
                    "isRegistrationPeriod": True,
                    "status": "CANCELADO",
                    "startAt": (agora - timedelta(days=2)).isoformat(),
                    "endAt": (agora + timedelta(days=20)).isoformat(),
                }
            ]
        }
    )


def test_com_o_periodo_cancelado_a_retomada_diz_o_cancelamento_e_nao_o_termino():
    """Uma Retificação cancelou o período durante a suspensão: o término não passou."""
    agora = timezone.now()
    aberta = SimpleNamespace(desde=agora - timedelta(days=1), numero=1)

    recusa = atos._recusa_da_retomada(None, _com_periodo_cancelado(), agora, aberta)

    assert recusa.code == "periodo_cancelado"
    assert "já passou" not in recusa.detail


def test_com_o_periodo_cancelado_suspender_diz_o_cancelamento_e_nao_ja_suspensas():
    agora = timezone.now()
    aberta = SimpleNamespace(desde=agora - timedelta(days=1), numero=1)

    recusa = atos._recusa_da_suspensao(None, _com_periodo_cancelado(), agora, aberta)

    assert recusa.code == "nada_a_suspender"
    assert "o período foi cancelado" in recusa.detail
