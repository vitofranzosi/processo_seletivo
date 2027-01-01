"""O que o cancelamento muda no resto do sistema, e o que ele não muda (190, FR-9223 a FR-9227).

A cancelada sai de toda participação pela porta única da `182` — que já considera só as enviadas —,
e não por um filtro novo em cada consumidor (FR-9223). O caso de CPF coincidente que fica com uma
identidade só se dissolve sem nada gravado (FR-9226). E a gestão vê a cancelada como cancelada:
nem recebida, nem rascunho (FR-9224, FR-9225).
"""

import pytest
from django.utils import timezone

from processo_seletivo.coincidencias.application import participacao
from processo_seletivo.coincidencias.application.selectors import _carregar, estado_do_caso
from processo_seletivo.coincidencias.domain.estados import EstadoDoCaso
from processo_seletivo.coincidencias.models import CasoDeCpfCoincidente
from processo_seletivo.inscricoes.application.consulta import consulta_de_inscricoes
from processo_seletivo.inscricoes.application.rascunho import abrir_inscricao
from processo_seletivo.inscricoes.application.submissao import enviar_inscricao
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.interface import supervisao, visao_geral
from processo_seletivo.processos.models import Edital
from processo_seletivo.publicacoes.application.selectors import effective_version
from processo_seletivo.seguranca.domain import Actor
from processo_seletivo.shared.api.problems import DomainError
from tests.builders.coincidencias import acrescentar_inscricao, caso_com_solicitacao
from tests.fixtures.cancelamento import DECLARACOES, cancelar, enviar, preencher
from tests.fixtures.candidato import JOAO, MARIA, PERFIL_DOCENTE, PERFIL_TECNICO
from tests.fixtures.publicacao import retify

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

REGRA_DE_CPF = {
    "evidenceEventId": "evento",
    "reviewEventId": "evento",
    "institutionalEmail": "selecao@example.test",
    "instructions": "Envie documento oficial.",
    "retentionDays": 90,
    "effectiveRegistrationRule": "LATEST_PER_PROFILE_THEN_TOTAL_LIMIT",
}


def _gestor():
    return Actor("bruno.gestor", "cefor", frozenset({"inscricao:consultar"}))


@pytest.fixture
def enviada(inscricao_de_maria):
    return enviar(inscricao_de_maria)


@pytest.fixture
def duas_canceladas(enviada, candidatos_registrados):
    """Maria envia antes e cancela depois; João envia depois e cancela antes.

    As duas ordens possíveis da seção — pelo envio e pelo cancelamento — dão resultados opostos,
    e é isso que o teste da ordem precisa para distinguir uma da outra.
    """
    da_de_joao = enviar(
        abrir_inscricao(identidade=JOAO, edital_id=enviada.edital_id, profile_id=PERFIL_TECNICO),
        JOAO,
        chave="envio-190-joao",
    )
    cancelar(da_de_joao, identidade=JOAO)
    cancelar(enviada)
    return enviada, da_de_joao


# ---------------------------------------------------------------------------
# A porta única de participação (FR-9223, SC-3161)
# ---------------------------------------------------------------------------


def test_a_cancelada_sai_do_recorte_de_participacao(enviada):
    antes = participacao.aferir(edital_id=enviada.edital_id, instante=timezone.now())
    assert enviada.pk in antes.inscricoes_do_recorte

    cancelar(enviada)

    depois = participacao.aferir(edital_id=enviada.edital_id, instante=timezone.now())
    assert enviada.pk not in depois.inscricoes_do_recorte
    assert enviada.pk not in depois.inscricoes_efetivas
    # A assinatura muda: a prévia lida antes do cancelamento não confirma ato depois dele.
    assert antes.assinatura != depois.assinatura


# ---------------------------------------------------------------------------
# O caso de CPF coincidente (FR-9226, SC-3164)
# ---------------------------------------------------------------------------


def test_o_caso_que_fica_com_uma_identidade_se_dissolve_e_nao_pende(
    selecao, candidatos_registrados
):
    cenario = caso_com_solicitacao(selecao, outra_identidade=None)
    outra = acrescentar_inscricao(cenario)
    conteudo = {**effective_version(edital_id=selecao.id, at=timezone.now()).content}
    conteudo["coincidentCpfRule"] = REGRA_DE_CPF
    revisao_antes = cenario.caso.revisao

    pendente = participacao.aferir(edital_id=selecao.id, instante=timezone.now(), conteudo=conteudo)
    assert cenario.caso.pk in pendente.casos_pendentes

    assert cancelar(cenario.inscricao).cancelada

    dissolvido = participacao.aferir(
        edital_id=selecao.id, instante=timezone.now(), conteudo=conteudo
    )
    assert dissolvido.casos_pendentes == ()
    assert outra.pk in dissolvido.inscricoes_efetivas
    caso = CasoDeCpfCoincidente.objects.get(pk=cenario.caso.pk)
    # O cancelamento altera o caso (182, FR-8415): a revisão sobe, e nada mais se grava.
    assert caso.revisao == revisao_antes + 1
    # A fila da comissão lê o mesmo: o caso aparece como dissolvido, e não como trabalho.
    (carregado,) = _carregar(CasoDeCpfCoincidente.objects.filter(pk=caso.pk))
    assert estado_do_caso(carregado) == EstadoDoCaso.DISSOLVIDO


# ---------------------------------------------------------------------------
# O teto devolvido (015, FR-064; SC-3163)
# ---------------------------------------------------------------------------


def test_cancelar_no_perfil_a_libera_o_envio_no_perfil_b_com_teto_de_uma(
    api_client, selecao, candidatos_registrados
):
    retify(
        api_client,
        selecao,
        [{"targetPath": "/maxInscricoesPorCandidato", "operation": "REPLACE", "newValue": 1}],
        suffix="teto187",
    )
    Edital.objects.filter(pk=selecao.pk).update(max_inscricoes_por_candidato=1)
    primeira = enviar(
        abrir_inscricao(identidade=MARIA, edital_id=selecao.id, profile_id=PERFIL_DOCENTE)
    )
    segunda = preencher(
        abrir_inscricao(identidade=MARIA, edital_id=selecao.id, profile_id=PERFIL_TECNICO)
    )
    with pytest.raises(DomainError):
        enviar_inscricao(
            identidade=MARIA, inscricao=segunda, declaracoes=DECLARACOES, idempotency_key="b-1"
        )

    assert cancelar(primeira).cancelada
    segunda.refresh_from_db()
    enviada_b = enviar_inscricao(
        identidade=MARIA, inscricao=segunda, declaracoes=DECLARACOES, idempotency_key="b-2"
    )

    assert enviada_b.status == Inscricao.Status.SUBMETIDA


# ---------------------------------------------------------------------------
# A gestão (FR-9224, FR-9225, FR-9227)
# ---------------------------------------------------------------------------


def test_a_lista_da_gestao_separa_a_cancelada(enviada):
    cancelar(enviada)

    consulta = consulta_de_inscricoes(actor=_gestor(), edital_id=enviada.edital_id)

    assert consulta["total"] == 0
    assert consulta["total_rascunhos"] == 0
    assert consulta["total_canceladas"] == 1
    assert [linha["id"] for linha in consulta["canceladas"]] == [enviada.pk]
    assert consulta["recebidas"] == [] and consulta["em_preenchimento"] == []
    linha = consulta["canceladas"][0]
    assert linha["cancelada_em"] is not None
    # A lista exigida é a gravada no envio, como a da enviada (044).
    assert linha["esperados"] == 2 and linha["recebidos"] == 2


def test_as_canceladas_vem_pela_ordem_do_cancelamento_e_nao_do_envio(duas_canceladas):
    de_maria, de_joao = duas_canceladas

    consulta = consulta_de_inscricoes(actor=_gestor(), edital_id=de_maria.edital_id)

    assert [linha["id"] for linha in consulta["canceladas"]] == [de_maria.pk, de_joao.pk]


def test_os_paineis_nunca_contam_a_cancelada_como_rascunho(enviada):
    cancelar(enviada)
    edital = Edital.objects.get(pk=enviada.edital_id)

    contagem = visao_geral.contagens_por_edital([edital])[edital.id]
    pulso = supervisao.contagens_por_edital(edital.processo)[edital.id]

    assert sum(contagem["rascunhos"].values()) == 0
    assert sum(contagem["submetidas"].values()) == 0
    assert sum(contagem["canceladas"].values()) == 1
    assert pulso == {Inscricao.Status.CANCELADA: 1}


def test_a_supervisao_diz_de_qual_edital_sao_as_canceladas(enviada, client, gestor, settings):
    """O cartão soma o Processo; a tabela por Edital diz onde estão, como faz com as outras."""
    import re

    from django.urls import reverse

    from processo_seletivo.comissoes.domain.funcoes import Funcao
    from tests.fixtures.comissao import constituir
    from tests.interface.conftest import identificar

    settings.INTERFACE_SELETOR_IDENTIDADE = True
    processo = Edital.objects.get(pk=enviada.edital_id).processo
    constituir(gestor, processo, [("maria", Funcao.PRESIDENTE)], prefixo="cancelamento-190")
    identificar(client, "maria", ["elaborador"])
    url = reverse("interface:supervisao", args=[processo.id])

    def cabecalho():
        corpo = client.get(url).content.decode()
        return re.sub(r"\s+", " ", re.search(r"(?s)<thead>.*?</thead>", corpo).group(0))

    # Sem cancelada no Processo, a tabela fica como era.
    assert "Canceladas pela titular" not in cabecalho()

    cancelar(enviada)

    assert "Canceladas pela titular" in cabecalho()


def test_com_menos_de_cinco_inscricoes_o_relatorio_nao_diz_se_houve_cancelamento(enviada):
    """A mesma frase antes e depois: se só viesse com o cancelamento, diria que houve (271)."""
    from processo_seletivo.interface import relatorio_do_edital
    from tests.integration.relatorio.conftest import Enderecos

    edital = Edital.objects.get(pk=enviada.edital_id)
    dita = "Com menos de 5 inscrições, o relatório não diz se houve cancelamento."
    for _ in range(2):
        relatorio = relatorio_do_edital.ler(edital, agora=timezone.now(), enderecos=Enderecos())
        assert dita in relatorio.frases
        assert "cancelada" not in " ".join(relatorio.frases)
        cancelar(enviada)


def test_o_relatorio_conta_as_canceladas_a_parte(enviada, monkeypatch):
    from processo_seletivo.interface import relatorio_do_edital
    from tests.integration.relatorio.conftest import Enderecos

    monkeypatch.setattr(relatorio_do_edital, "MINIMO_PARA_DETALHAR", 0)
    cancelar(enviada)
    edital = Edital.objects.get(pk=enviada.edital_id)

    relatorio = relatorio_do_edital.ler(edital, agora=timezone.now(), enderecos=Enderecos())

    frases = " ".join(relatorio.frases)
    assert "1 inscrição foi cancelada pela titular" in frases
    assert "não conta como recebida" in frases
    assert "Recebeu 1" not in frases


def test_o_relatorio_concorda_o_plural_das_canceladas(duas_canceladas, monkeypatch):
    from processo_seletivo.interface import relatorio_do_edital
    from tests.integration.relatorio.conftest import Enderecos

    monkeypatch.setattr(relatorio_do_edital, "MINIMO_PARA_DETALHAR", 0)
    edital = Edital.objects.get(pk=duas_canceladas[0].edital_id)

    relatorio = relatorio_do_edital.ler(edital, agora=timezone.now(), enderecos=Enderecos())

    assert (
        "2 inscrições foram canceladas pela titular durante o período de inscrições, e não "
        "contam como recebidas." in relatorio.frases
    )


def test_o_dossie_da_gestao_diz_quando_e_por_que(enviada):
    from processo_seletivo.inscricoes.application.consulta import inscricao_para_consulta

    cancelar(enviada, motivo="PERFIL_ERRADO")

    dossie = inscricao_para_consulta(actor=_gestor(), inscricao_id=enviada.pk)

    assert dossie["cancelamento"].motivo == "PERFIL_ERRADO"
    # Os documentos continuam lá: guardados como registro (FR-9221).
    assert all(documento["enviado"] for documento in dossie["documentos"])
