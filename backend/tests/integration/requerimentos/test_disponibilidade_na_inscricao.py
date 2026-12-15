"""A escrita do Requerimento *na inscrição* fecha com a inscrição (189, FR-9124 a FR-9129).

**O que a auditoria confirmou por execução.** Depois do fim do período, `gravar` **e** `enviar`
eram aceitos, e a submissão da inscrição em seguida recusava — ficava um Requerimento enviado de uma
inscrição que nunca poderia ser enviada, e uma tela que oferecia "Preencher" ao lado de "esta
inscrição não pode mais ser enviada".

**A pergunta é a da inscrição, e não uma segunda.** `recebe_inscricoes` lê o estado do Edital e o
período do conteúdo vigente; uma Retificação que prorroga reabre os dois juntos.
"""

from datetime import timedelta
from unittest import mock

import pytest
from django.utils import timezone

from processo_seletivo.processos.models import ProcessoSeletivo
from processo_seletivo.requerimentos.application import exigencia, preencher
from processo_seletivo.requerimentos.application import selectors as leitura
from processo_seletivo.requerimentos.domain import nomes
from processo_seletivo.requerimentos.models import RequerimentoDeMatricula
from processo_seletivo.shared.api.problems import DomainError
from tests.fixtures import jornada_do_convocado as jornada
from tests.fixtures.candidato import MARIA
from tests.fixtures.requerimento import (
    campos_de_exemplo,
    enviar_atualizacao,
    pronta_para_enviar,
    publicar_com_requerimento,
)

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

DEPOIS_DAS_INSCRICOES = timedelta(days=30)


@pytest.fixture
def rascunho(
    api_client, manager_headers, process_payload, candidatos_registrados, raiz_de_arquivos
):
    """Inscrição em rascunho num Edital *na inscrição*, com o Requerimento guardado pela metade."""
    edital = publicar_com_requerimento(
        api_client, manager_headers, process_payload, "AT_ENROLLMENT"
    )
    inscricao = pronta_para_enviar(edital)
    preencher.abrir_rascunho(inscricao=inscricao)
    preencher.gravar(
        inscricao=inscricao, dados={"municipio_natal": "Vitória"}, expected_revision=None
    )
    return inscricao


def depois_das_inscricoes():
    return mock.patch(
        "django.utils.timezone.now", return_value=timezone.now() + DEPOIS_DAS_INSCRICOES
    )


def enviar(inscricao, aceite=True):
    versao = preencher._conteudo(inscricao)
    return preencher.enviar(
        identidade=MARIA,
        inscricao=inscricao,
        versao_exibida_id=versao.id,
        declaracao_exibida=preencher.declaracao_publicada(versao.content),
        aceite=aceite,
    )


def instantaneo(inscricao):
    return list(RequerimentoDeMatricula.objects.filter(inscricao=inscricao).values())


class TestEncerradasAsInscricoes:
    def test_gravar_e_recusado_com_a_frase_da_inscricao(self, rascunho):
        antes = instantaneo(rascunho)

        with depois_das_inscricoes(), pytest.raises(DomainError) as recusa:
            preencher.gravar(inscricao=rascunho, dados=campos_de_exemplo(), expected_revision=None)

        assert recusa.value.code == "registration_closed"
        assert instantaneo(rascunho) == antes

    def test_enviar_e_recusado_e_o_rascunho_continua(self, rascunho):
        """FR-9124, SC-3154. A auditoria viu este envio ser aceito."""
        preencher.gravar(inscricao=rascunho, dados=campos_de_exemplo(), expected_revision=None)
        antes = instantaneo(rascunho)

        with depois_das_inscricoes(), pytest.raises(DomainError) as recusa:
            enviar(rascunho)

        assert recusa.value.code == "registration_closed"
        assert instantaneo(rascunho) == antes
        assert exigencia.vigente_de(rascunho).status == nomes.RASCUNHO

    def test_a_leitura_diz_que_as_inscricoes_terminaram(self, rascunho):
        """FR-9128: o rascunho continua legível, e nada oferece escrita."""
        with depois_das_inscricoes():
            apurado = preencher.apurar(rascunho)
        lido = leitura.leitura(apurado, inscricao_em_rascunho=True)

        assert apurado.inscricao_encerrada
        assert apurado.estado_de_leitura == nomes.EM_PREENCHIMENTO
        assert not lido.pode_escrever
        assert lido.titulo == leitura.INSCRICOES_ENCERRADAS[0]

    def test_abrir_o_rascunho_que_nao_existe_e_recusado(
        self, api_client, manager_headers, process_payload, candidatos_registrados, raiz_de_arquivos
    ):
        edital = publicar_com_requerimento(
            api_client, manager_headers, process_payload, "AT_ENROLLMENT"
        )
        inscricao = pronta_para_enviar(edital)

        with depois_das_inscricoes(), pytest.raises(DomainError) as recusa:
            preencher.abrir_rascunho(inscricao=inscricao)

        assert recusa.value.code == "registration_closed"
        assert not RequerimentoDeMatricula.objects.filter(inscricao=inscricao).exists()


class TestACorrida:
    def test_o_encerramento_entre_abrir_e_enviar_recusa_sem_gravar(self, rascunho):
        """FR-9129: a tela foi aberta com o período aberto; o envio chega depois do fim."""
        preencher.gravar(inscricao=rascunho, dados=campos_de_exemplo(), expected_revision=None)
        revisao = exigencia.vigente_de(rascunho).revision

        with depois_das_inscricoes(), pytest.raises(DomainError):
            preencher.gravar(
                inscricao=rascunho,
                dados={**campos_de_exemplo(), "bairro": "Outro"},
                expected_revision=revisao,
            )

        assert exigencia.vigente_de(rascunho).revision == revisao


class TestAProrrogacao:
    def test_a_mesma_pergunta_le_o_periodo_do_conteudo_vigente(self, rascunho):
        """FR-9124: a Retificação que prorroga muda o conteúdo vigente, e a mesma pergunta passa a
        responder "aberto". Prova-se aqui que ela lê o período do conteúdo que recebe."""
        conteudo = preencher._conteudo(rascunho).content
        prorrogado = {
            **conteudo,
            "schedule": [
                {**evento, "endAt": (timezone.now() + timedelta(days=60)).isoformat()}
                if evento.get("isRegistrationPeriod")
                else evento
                for evento in conteudo["schedule"]
            ],
        }

        with depois_das_inscricoes():
            assert preencher._inscricao_recebe_envio(rascunho, conteudo) is False
            assert preencher._inscricao_recebe_envio(rascunho, prorrogado) is True


class TestProcessoEmEstadoFinal:
    @pytest.mark.parametrize("estado", ["ENCERRADO", "CANCELADO"])
    def test_o_raiz_na_inscricao_fica_somente_leitura(self, rascunho, estado):
        """FR-9125: em estado final, somente leitura, em qualquer momento declarado."""
        ProcessoSeletivo.objects.filter(editais__id=rascunho.edital_id).update(status=estado)
        antes = instantaneo(rascunho)

        with pytest.raises(DomainError):
            preencher.gravar(inscricao=rascunho, dados=campos_de_exemplo(), expected_revision=None)

        assert instantaneo(rascunho) == antes
        apurado = preencher.apurar(rascunho)
        assert apurado.fechado_pelo_processo
        assert not leitura.leitura(apurado, inscricao_em_rascunho=True).pode_escrever


class TestAAtualizacaoSobConvocacaoValida:
    def test_o_fim_das_inscricoes_nao_fecha_a_atualizacao(
        self, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos
    ):
        """FR-9126: quem declarou na inscrição e foi convocado atualiza pela convocação, mesmo com
        as inscrições encerradas — a pergunta da inscrição nem é feita para o sucessor."""
        fx = jornada.Montagem(gestor, api_client, manager_headers, process_payload)
        cenario = jornada.montar("B2", fx)

        with mock.patch.object(preencher, "_inscricao_recebe_envio", return_value=False):
            sucessor = enviar_atualizacao(cenario.pessoa, {**campos_de_exemplo(), "numero": "31"})

        assert sucessor.status == nomes.ENVIADO
