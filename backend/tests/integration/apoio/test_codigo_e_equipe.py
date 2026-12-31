"""O código de referência e a página da equipe (236, FR-13830 a FR-13842)."""

from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.apoio.domain import nomes
from processo_seletivo.apoio.models import TentativaNaoConcluida
from processo_seletivo.identidade.models import CandidateIdentity
from tests.fixtures.candidato import JOAO, MARIA

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

CODIGO = "7KQ2-M4XD"


def _falha(**campos):
    base = {
        "ocorrida_em": timezone.now(),
        "ato": nomes.ENVIAR_INSCRICAO,
        "natureza": nomes.FALHA,
        "motivo": nomes.MOTIVO_DA_FALHA,
        "correlacao": "11111111-2222-4333-8444-555555555555",
    }
    return TentativaNaoConcluida.objects.create(**{**base, **campos})


def _abrir(navegador, codigo=CODIGO):
    return navegador.get(reverse("interface:apoio-codigo", args=[codigo]))


def test_o_codigo_diz_quando_o_que_quem_e_a_situacao(equipe, inscricao_de_maria):
    _falha(
        referencia=CODIGO,
        pessoa=MARIA.subject,
        edital_id=inscricao_de_maria.edital_id,
        inscricao_id=inscricao_de_maria.pk,
    )
    _falha(pessoa=JOAO.subject, edital_id=inscricao_de_maria.edital_id)
    _falha(pessoa="cand:3", ocorrida_em=timezone.now() - timedelta(hours=3))

    # Como a pessoa o copiou: em minúscula e sem traço.
    resposta = _abrir(equipe("apoio"), "7kq2m4xd")

    corpo = resposta.content.decode()
    assert resposta.status_code == 200
    assert "ao enviar a inscrição, no Edital" in corpo
    assert "Maria Silva" in corpo
    assert "<strong>outra pessoa teve</strong> falha ao fazer o mesmo" in corpo
    assert "11111111-2222-4333-8444-555555555555" in corpo
    assert "ainda dá para tentar de novo" in corpo
    assert nomes.MOTIVO_DA_FALHA not in corpo


def test_o_codigo_de_outra_unidade_e_o_inexistente_respondem_igual(equipe, inscricao_de_maria):
    _falha(referencia=CODIGO, pessoa=MARIA.subject, edital_id=inscricao_de_maria.edital_id)
    de_fora = equipe("apoio", escopo="outra-unidade")
    existente, inexistente = _abrir(de_fora), _abrir(de_fora, "2222-2222")
    assert existente.status_code == inexistente.status_code == 404
    assert "Nada encontrado com este código" in existente.content.decode()
    assert "Maria" not in existente.content.decode()


def test_sem_edital_a_falha_aparece_sem_dizer_quem(equipe, inscricao_de_maria):
    _falha(referencia=CODIGO, ato=nomes.PAGINA, pessoa=MARIA.subject)
    corpo = _abrir(equipe("apoio", escopo="outra-unidade")).content.decode()
    assert "Uma pessoa sem inscrição nesta unidade" in corpo
    assert "Maria" not in corpo
    assert str(CandidateIdentity.objects.get(subject=MARIA.subject).pk) not in corpo


def test_com_as_inscricoes_suspensas_nao_se_manda_tentar(equipe, inscricao_de_maria, monkeypatch):
    from processo_seletivo.apoio.application import falha

    monkeypatch.setattr(falha, "fechamento_do_rascunho", lambda *_: ("suspensas", None))
    _falha(referencia=CODIGO, pessoa=MARIA.subject, edital_id=inscricao_de_maria.edital_id)
    corpo = _abrir(equipe("apoio")).content.decode()
    assert "Fim das inscrições" in corpo
    assert "ainda dá para tentar de novo" not in corpo


def test_a_falha_de_outra_pagina_nao_e_a_mesma(equipe, inscricao_de_maria):
    _falha(referencia=CODIGO, ato=nomes.PAGINA, detalhe={"pagina": "portal:conta"})
    _falha(ato=nomes.PAGINA, pessoa=JOAO.subject, detalhe={"pagina": "portal:comprovante"})
    assert "Não há registro de outra falha" in _abrir(equipe("apoio")).content.decode()


# --- A equipe -------------------------------------------------------------------------------------


def _da_equipe(navegador, subject):
    return navegador.get(reverse("interface:apoio-equipe", args=[subject]))


def test_a_pagina_diz_a_comissao_a_etapa_e_o_que_depende_dela(
    equipe, gestor, edital_a, processo_a, comissao_de_a, etapa_a1
):
    """O que ela lê em "Minhas atividades" e o que aparece aqui são a mesma derivação (FR-13841)."""
    from processo_seletivo.comissoes.models import MembroComissao
    from tests.fixtures.comissao import alocar_em

    joao = MembroComissao.objects.get(processo=processo_a, identity_subject="joao")
    alocar_em(gestor, processo_a, joao, edital_a, etapa_a1)

    corpo = _da_equipe(equipe("gestor"), "joao").content.decode()
    assert "Comissão: " in corpo
    assert "Alocação à Etapa: " in corpo
    # É o que explica a tela vazia de quem foi alocado e não recebeu inscrição.
    assert "nenhuma inscrição distribuída a ela" in corpo
    assert f"Processo {processo_a.institutional_code}" in corpo


def test_o_que_depende_dela_e_o_que_minhas_atividades_mostra(
    equipe, gestor, api_client, manager_headers, process_payload
):
    """A mesma derivação, sem entrar como ela (FR-13841)."""
    from tests.fixtures.convocacao import montar_cenario_da_convocacao

    montar_cenario_da_convocacao(
        gestor, api_client, manager_headers, process_payload, prefixo="236-equipe"
    )
    lida = _da_equipe(equipe("apoio"), "maria").context["pessoa"]
    completa = equipe(subject="maria").get(reverse("interface:minhas-etapas")).context["completa"]
    for aqui, la in (
        (lida.requerem, completa.requerem),
        (lida.impedidas, completa.impedidas),
        (lida.aguardam, completa.aguardando_prazo),
        (lida.com_outros, completa.com_outros),
    ):
        assert [grupo["ato"] for grupo in aqui] == [grupo.ato for grupo in la]
    assert lida.requerem


def test_o_edital_que_nao_pode_ser_lido_e_dito_e_nao_vira_nada(
    equipe, gestor, edital_a, comissao_de_a, monkeypatch
):
    """FR-6874 da `160`: calar a leitura que falhou diria um falso "nada a fazer"."""
    from processo_seletivo.interface import atividades

    monkeypatch.setattr(atividades.a, "do_edital", lambda *_a, **_k: None)
    corpo = _da_equipe(equipe("apoio"), "maria").content.decode()
    assert f"Não foi possível ler agora: Edital {edital_a.number}/{edital_a.year}" in corpo
    assert "É o que a página “Minhas atividades” mostra a ela" not in corpo


def test_o_identificador_com_barra_nao_derruba_a_procura(equipe, gestor, processo_a):
    from tests.fixtures.comissao import constituir

    constituir(gestor, processo_a, [("IFES/fulano", "PRESIDENTE")])
    navegador = equipe("apoio")
    navegador.post(reverse("interface:apoio"), {"termo": "fulano"})
    pagina = navegador.get(reverse("interface:apoio"))
    assert pagina.status_code == 200
    assert _da_equipe(navegador, "IFES/fulano").status_code == 200


def test_o_nao_publicado_nao_se_nomeia_a_quem_nao_o_le(
    equipe, gestor, api_client, manager_headers, process_payload
):
    """FR-13842: o papel do apoio não lê rascunho; o Gestor lê."""
    from processo_seletivo.processos.models import ProcessoSeletivo
    from tests.fixtures.comissao import constituir

    criado = api_client.post(
        "/api/v1/admin/processos", process_payload, format="json", **manager_headers
    )
    assert criado.status_code == 201, criado.content
    processo = ProcessoSeletivo.objects.get()
    constituir(gestor, processo, [("maria", "PRESIDENTE")])

    corpo = _da_equipe(equipe("apoio"), "maria").content.decode()
    assert processo.institutional_code not in corpo
    assert "Edital ainda não publicado" in corpo
    assert processo.institutional_code in _da_equipe(equipe("gestor"), "maria").content.decode()


def test_quem_saiu_da_comissao_nao_aparece_na_procura(equipe, comissao_de_a):
    from processo_seletivo.apoio.application import procura
    from processo_seletivo.comissoes.models import MembroComissao

    MembroComissao.objects.filter(identity_subject="joao").update(
        ativo=False, inativado_em=timezone.now(), inativado_por="carlos"
    )
    assert procura.pessoas_da_equipe(equipe("apoio").ator, "joao") == []


def test_acha_se_a_equipe_pelo_nome(equipe, comissao_de_a):
    navegador = equipe("apoio")
    navegador.post(reverse("interface:apoio"), {"termo": "joao"})
    corpo = navegador.get(reverse("interface:apoio")).content.decode()
    assert reverse("interface:apoio-equipe", args=["joao"]) in corpo


def test_quem_nao_e_da_unidade_responde_404(equipe, db):
    assert (
        equipe("apoio").get(reverse("interface:apoio-equipe", args=["ninguem"])).status_code == 404
    )
