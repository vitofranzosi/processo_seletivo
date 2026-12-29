"""A atualização do Requerimento enviado é um ato só, e nunca desfaz a obrigação cumprida (189).

**O defeito que esta feature corrige, confirmado por execução em 15/12/2026.** *Salvar a
atualização* criava o sucessor em rascunho; como vigente é a folha da cadeia, a convocação voltava a
pedir o Requerimento, o dossiê dizia "não enviado", a exportação listava a pessoa como faltando — e,
vencido o prazo, ela não saía mais desse estado. Aqui se prende o contrário, nos três leitores
(SC-3152), e em todo caminho de recusa: abrir, desistir, ser recusado e perder a corrida não tocam
o banco (FR-9116 a FR-9119).

**E o legado** (FR-9122): a cadeia `[enviado, rascunho]` que a versão anterior deixou continua
existindo. Ela é concluída só com o aceite da própria pessoa, e esta feature não a altera.
"""

from datetime import timedelta
from types import SimpleNamespace
from unittest import mock

import pytest
from django.utils import timezone

from processo_seletivo.matriculas.application.populacao import declaracoes_de
from processo_seletivo.requerimentos.application import exigencia, preencher
from processo_seletivo.requerimentos.application import selectors as leitura
from processo_seletivo.requerimentos.domain import nomes
from processo_seletivo.requerimentos.models import RequerimentoDeMatricula
from processo_seletivo.shared.api.problems import DomainError
from tests.fixtures import jornada_do_convocado as jornada
from tests.fixtures.requerimento import (
    campos_de_exemplo,
    enviar_atualizacao,
    sucessor_em_rascunho_legado,
)

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


@pytest.fixture
def fx(gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    return jornada.Montagem(gestor, api_client, manager_headers, process_payload)


@pytest.fixture
def enviado(fx):
    """B2 da `118`: o Requerimento *na convocação*, enviado, com a chamada em aberto."""
    return jornada.montar("B2", fx)


def faltando_na_exportacao(pessoa):
    return [i.id for i in declaracoes_de([SimpleNamespace(inscricao=pessoa)]).faltando]


def cadeia(pessoa):
    return list(
        RequerimentoDeMatricula.objects.filter(inscricao=pessoa)
        .order_by("created_at")
        .values_list("status", flat=True)
    )


class TestOAtoUnico:
    def test_o_sucessor_nasce_enviado_com_o_aceite(self, enviado):
        """FR-9117: versão aceita, resumo da declaração, instante e convocação — tudo no ato."""
        pessoa = enviado.pessoa
        anterior = exigencia.vigente_de(pessoa)

        sucessor = enviar_atualizacao(pessoa, {**campos_de_exemplo(), "numero": "31"})

        assert sucessor.status == nomes.ENVIADO
        assert sucessor.requerimento_anterior_id == anterior.id
        assert sucessor.versao_aceita_id is not None
        assert sucessor.declaracao_hash
        assert sucessor.declaracao_aceita_em is not None
        assert sucessor.convocacao_autorizadora_id == enviado.convocacao.id
        assert cadeia(pessoa) == [nomes.ENVIADO, nomes.ENVIADO]

    def test_o_antecessor_continua_intacto(self, enviado):
        """FR-9120 e FR-409 da `029`: a linha inteira, e não um campo."""
        pessoa = enviado.pessoa
        anterior = exigencia.vigente_de(pessoa)
        antes = RequerimentoDeMatricula.objects.filter(pk=anterior.pk).values().get()

        enviar_atualizacao(pessoa, {**campos_de_exemplo(), "numero": "31"})

        assert RequerimentoDeMatricula.objects.filter(pk=anterior.pk).values().get() == antes


class TestNadaMudaSemOEnvio:
    """FR-9116 e FR-9118: cada recusa deixa o banco como estava, e o enviado continua vigente."""

    @pytest.mark.parametrize(
        ("ajuste", "codigo"),
        [
            ({"aceite": False}, nomes.DECLARACAO_NAO_ACEITA),
            ({"dados": campos_de_exemplo()}, nomes.SUCESSOR_NAO_AUTORIZADO),
            ({"dados": {**campos_de_exemplo(), "numero": "31", "cep": ""}}, "field_required"),
        ],
        ids=["sem-aceite", "nada-mudou", "campo-faltando"],
    )
    def test_a_recusa_nao_cria_linha(self, enviado, ajuste, codigo):
        pessoa = enviado.pessoa
        vigente = exigencia.vigente_de(pessoa)
        dados = ajuste.get("dados", {**campos_de_exemplo(), "numero": "31"})

        with pytest.raises(DomainError) as recusa:
            enviar_atualizacao(pessoa, dados, aceite=ajuste.get("aceite", True))

        assert recusa.value.code == codigo
        assert cadeia(pessoa) == [nomes.ENVIADO]
        assert exigencia.vigente_de(pessoa).id == vigente.id

    def test_edital_retificado_durante_a_conferencia(self, enviado):
        pessoa = enviado.pessoa
        versao = preencher._conteudo(pessoa)

        with pytest.raises(DomainError) as recusa:
            preencher.enviar_atualizacao(
                identidade=jornada.cenarios.Titular(pessoa),
                inscricao=pessoa,
                dados={**campos_de_exemplo(), "numero": "31"},
                anterior_exibido_id=exigencia.vigente_de(pessoa).id,
                versao_exibida_id=versao.id,
                declaracao_exibida="Outro texto, que a tela exibiu antes da Retificação.",
                aceite=True,
            )

        assert recusa.value.code == nomes.EDITAL_ATUALIZADO
        assert cadeia(pessoa) == [nomes.ENVIADO]

    def test_abrir_a_conferencia_e_desistir_nao_muda_os_tres_leitores(self, enviado):
        """O abandono — o caso que o pedido nomeou: dossiê e exportação seguem lendo o enviado."""
        pessoa = enviado.pessoa
        preencher.autorizacao_para_atualizar(pessoa)

        assert cadeia(pessoa) == [nomes.ENVIADO]
        assert leitura.para_o_dossie(pessoa)["enviado"] is True
        assert faltando_na_exportacao(pessoa) == []


class TestOsLeitoresDepoisDaAtualizacao:
    def test_dossie_e_exportacao_leem_o_sucessor_enviado(self, enviado):
        """FR-9120, SC-3152: nenhum dos três volta a ler "não enviado"."""
        pessoa = enviado.pessoa
        sucessor = enviar_atualizacao(pessoa, {**campos_de_exemplo(), "numero": "31"})

        dossie = leitura.para_o_dossie(pessoa)
        assert dossie["enviado"] is True
        assert dossie["requerimento"].id == sucessor.id
        assert faltando_na_exportacao(pessoa) == []
        assert (
            declaracoes_de([SimpleNamespace(inscricao=pessoa)]).por_inscricao[pessoa.id].id
            == sucessor.id
        )

    def test_depois_do_prazo_o_sucessor_continua_enviado(self, enviado):
        """O beco da auditoria: com o rascunho vigente, vencido o prazo, a pessoa ficava presa."""
        pessoa = enviado.pessoa
        enviar_atualizacao(pessoa, {**campos_de_exemplo(), "numero": "31"})

        depois_do_prazo = timezone.now() + timedelta(days=10)  # o vencimento da B2 é de 5 dias
        with mock.patch("django.utils.timezone.now", return_value=depois_do_prazo):
            apurado = preencher.apurar(pessoa)
        assert apurado.estado_de_leitura == nomes.ESTADO_ENVIADO
        assert faltando_na_exportacao(pessoa) == []


class TestConcorrencia:
    def test_o_enviado_exibido_nao_e_mais_o_vigente(self, enviado):
        """FR-9119: a segunda aba mandou o enviado que já foi sucedido."""
        pessoa = enviado.pessoa
        exibido = exigencia.vigente_de(pessoa).id
        enviar_atualizacao(pessoa, {**campos_de_exemplo(), "numero": "31"})
        versao = preencher._conteudo(pessoa)

        with pytest.raises(DomainError) as recusa:
            preencher.enviar_atualizacao(
                identidade=jornada.cenarios.Titular(pessoa),
                inscricao=pessoa,
                dados={**campos_de_exemplo(), "numero": "32"},
                anterior_exibido_id=exibido,
                versao_exibida_id=versao.id,
                declaracao_exibida=preencher.declaracao_publicada(versao.content),
                aceite=True,
            )

        assert recusa.value.code == "revision_conflict"
        assert cadeia(pessoa) == [nomes.ENVIADO, nomes.ENVIADO]

    def test_a_corrida_no_banco_vira_a_mesma_recusa(self, enviado):
        """Duas abas que passam juntas pela conferência esbarram na restrição de um sucessor por
        requerimento; a violação é tomada num ponto de salvamento e dita em palavras."""
        pessoa = enviado.pessoa
        anterior = exigencia.vigente_de(pessoa)
        original = preencher.faltando_para_enviar

        def a_outra_aba_chegou_antes(requerimento, **kwargs):
            sucessor_em_rascunho_legado(anterior, enviado.convocacao, numero="99")
            return original(requerimento, **kwargs)

        with (
            mock.patch.object(preencher, "faltando_para_enviar", a_outra_aba_chegou_antes),
            pytest.raises(DomainError) as recusa,
        ):
            enviar_atualizacao(pessoa, {**campos_de_exemplo(), "numero": "31"})

        assert recusa.value.code == "revision_conflict"
        assert cadeia(pessoa) == [nomes.ENVIADO], "a transação inteira foi desfeita"


class TestNenhumCaminhoCriaRascunhoSucessor:
    def test_o_comando_de_dois_atos_nao_existe_mais(self):
        """FR-9121, SC-3153: `atualizar` era o único criador de sucessor em rascunho."""
        assert not hasattr(preencher, "atualizar")


class TestOLegado:
    """FR-9122: a cadeia `[enviado, rascunho]` de antes da 189."""

    def test_com_a_chamada_aberta_a_pessoa_conclui_com_o_aceite(self, enviado):
        pessoa = enviado.pessoa
        anterior = exigencia.vigente_de(pessoa)
        sucessor_em_rascunho_legado(anterior, enviado.convocacao, numero="31")

        apurado = preencher.apurar(pessoa)
        lido = leitura.leitura(apurado, convocado=True, atualizacao_iniciada=True)
        assert lido.titulo == leitura.ATUALIZACAO_NAO_ENVIADA[0]
        assert lido.pode_escrever

        versao = preencher._conteudo(pessoa)
        enviado_agora = preencher.enviar(
            identidade=jornada.cenarios.Titular(pessoa),
            inscricao=pessoa,
            versao_exibida_id=versao.id,
            declaracao_exibida=preencher.declaracao_publicada(versao.content),
            aceite=True,
        )
        assert enviado_agora.status == nomes.ENVIADO
        assert cadeia(pessoa) == [nomes.ENVIADO, nomes.ENVIADO]

    def test_nunca_e_promovido_sem_o_aceite(self, enviado):
        pessoa = enviado.pessoa
        sucessor_em_rascunho_legado(exigencia.vigente_de(pessoa), enviado.convocacao, numero="31")
        versao = preencher._conteudo(pessoa)

        with pytest.raises(DomainError) as recusa:
            preencher.enviar(
                identidade=jornada.cenarios.Titular(pessoa),
                inscricao=pessoa,
                versao_exibida_id=versao.id,
                declaracao_exibida=preencher.declaracao_publicada(versao.content),
                aceite=False,
            )

        assert recusa.value.code == nomes.DECLARACAO_NAO_ACEITA
        assert cadeia(pessoa) == [nomes.ENVIADO, nomes.RASCUNHO]

    def test_a_conferencia_nova_nao_abre_sobre_o_legado(self, enviado):
        """A atualização de um ato só exige o enviado como vigente; sobre o rascunho legado, a
        pessoa conclui o que começou, e não abre outro."""
        pessoa = enviado.pessoa
        anterior = exigencia.vigente_de(pessoa)
        sucessor_em_rascunho_legado(anterior, enviado.convocacao, numero="31")
        versao = preencher._conteudo(pessoa)

        with pytest.raises(DomainError) as recusa:
            preencher.enviar_atualizacao(
                identidade=jornada.cenarios.Titular(pessoa),
                inscricao=pessoa,
                dados={**campos_de_exemplo(), "numero": "40"},
                anterior_exibido_id=anterior.id,
                versao_exibida_id=versao.id,
                declaracao_exibida=preencher.declaracao_publicada(versao.content),
                aceite=True,
            )

        assert recusa.value.code == "revision_conflict"
        assert cadeia(pessoa) == [nomes.ENVIADO, nomes.RASCUNHO]
