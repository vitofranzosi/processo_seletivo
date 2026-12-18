"""A validade vista de fora: a página da gestão, o Centro, o encerramento e o portal (187, US5).

O cenário é o da execução (`tests/integration/divulgacao/test_validade_em_execucao.py`): o Edital
da convocação da `019`, publicado com a regra de 2 anos, uma única vez, e com o resultado definitivo
do recorte da ampla concorrência.
"""

from datetime import timedelta
from unittest import mock

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.divulgacao.models import InicioDaValidade, ProrrogacaoDaValidade
from processo_seletivo.processos.models import Edital
from tests.fixtures.autoridades import AUTORIDADE_DA_SUITE
from tests.integration.divulgacao.test_validade_em_execucao import (
    DOIS_ANOS_UMA_VEZ,
    _definitiva,
    _montar,
    _prorrogar,
    _registrar,
)
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


@pytest.fixture
def com_definitiva(db, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    edital, _ = _montar(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        regra=DOIS_ANOS_UMA_VEZ,
        prefixo="tela-187",
    )
    return edital, _definitiva(edital)


@pytest.fixture
def conduz(client, seletor_ligado):
    identificar(client, "carlos", ["gestor"])
    return client


def _pagina(client, edital):
    return client.get(reverse("interface:validade-do-processo-seletivo", args=[edital.id]))


class TestAPaginaDaValidade:
    def test_o_inicio_pendente_sugere_a_publicacao_e_registra_pela_tela(
        self, conduz, com_definitiva
    ):
        edital, publicacao = com_definitiva

        corpo = _pagina(conduz, edital).content.decode()
        assert "Início pendente." in corpo
        assert "Registrar início da validade" in corpo
        assert "— sugerido" in corpo
        assert "homologação do resultado final" in corpo  # a cláusula, e não o nome do registro
        # Cada definitiva diz o recorte e o que produz, antes de confirmar (FR-8912, FR-8914).
        inicio = timezone.localtime(publicacao.publicado_em).date()
        assert "· Ampla concorrência, publicado em" in corpo
        assert f"Início em {inicio:%d/%m/%Y} e término em " in corpo

        resposta = conduz.post(
            reverse("interface:validade-do-processo-seletivo", args=[edital.id]),
            {
                "acao": "inicio",
                "fundamento": f"pub:{publicacao.id}",
                "chave": "tela-inicio",
            },
        )
        assert resposta.status_code == 302, resposta.content
        assert InicioDaValidade.objects.filter(edital=edital).count() == 1

        corpo = conduz.get(resposta["Location"]).content.decode()
        assert "Início da validade registrado." in corpo
        # O que vem depois do ato, e a volta ao Edital (198, FR-10002).
        assert '<p class="retorno-ao-centro">' in corpo
        assert "Vigente" in corpo
        assert "Registrar prorrogação" in corpo
        assert "Este ato é publicado entre os documentos do Edital e não se desfaz." in corpo

    def test_a_prorrogacao_pela_tela_vai_ao_portal_com_o_documento(
        self, conduz, client, com_definitiva, gestor
    ):
        edital, publicacao = com_definitiva
        _registrar(edital, gestor, publicacao)

        resposta = conduz.post(
            reverse("interface:validade-do-processo-seletivo", args=[edital.id]),
            {
                "acao": "prorrogar",
                "autoridade": str(AUTORIDADE_DA_SUITE),
                "motivo": "Demanda de tutores no semestre.",
                "chave": "tela-prorrogar",
            },
        )
        assert resposta.status_code == 302, resposta.content
        ato = ProrrogacaoDaValidade.objects.get(edital=edital)

        portal = client.get(reverse("portal:selecao", args=[edital.id])).content.decode()
        assert f"Validade: até {ato.termino_novo:%d/%m/%Y}" in portal
        assert "Prorrogação da validade nº 1" in portal
        documento = client.get(reverse("portal:prorrogacao-da-validade", args=[ato.id]))
        assert documento.status_code == 200
        assert documento.content.startswith(b"%PDF")

    def test_a_recusa_volta_a_pagina_com_a_frase(self, conduz, com_definitiva, gestor):
        edital, publicacao = com_definitiva
        _registrar(edital, gestor, publicacao)
        _prorrogar(edital, gestor)

        resposta = conduz.post(
            reverse("interface:validade-do-processo-seletivo", args=[edital.id]),
            {
                "acao": "prorrogar",
                "autoridade": str(AUTORIDADE_DA_SUITE),
                "motivo": "De novo.",
                "chave": "tela-segunda",
            },
        )
        corpo = resposta.content.decode()
        assert resposta.status_code == 200
        assert "uma única prorrogação" in corpo
        assert "Registrar prorrogação" not in corpo.split("Prorrogações publicadas")[0]

    def test_o_edital_sem_regra_diz_que_nao_esta_estruturada_e_nao_que_e_ilimitada(
        self, conduz, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos
    ):
        edital, _ = _montar(
            gestor, api_client, manager_headers, process_payload, regra=None, prefixo="tela-sem"
        )

        corpo = _pagina(conduz, edital).content.decode()
        assert "não está estruturada no GPS" in corpo
        assert "ilimitad" not in corpo.replace("não afirma que a validade seja ilimitada", "")


class TestOCentroEOEncerramento:
    def test_o_edital_encerrado_mostra_a_validade_vigente_ao_lado(
        self, conduz, com_definitiva, gestor
    ):
        edital, publicacao = com_definitiva
        declarado = _registrar(edital, gestor, publicacao)
        Edital.objects.filter(pk=edital.pk).update(status=Edital.Status.ENCERRADO)

        corpo = conduz.get(reverse("interface:detalhe", args=[edital.id])).content.decode()
        termino = declarado["termino"].split("-")
        assert "Situação administrativa" in corpo
        assert f"Vigente até {termino[2]}/{termino[1]}/{termino[0]}" in corpo
        assert reverse("interface:validade-do-processo-seletivo", args=[edital.id]) in corpo

    def test_encerrar_o_processo_adverte_a_validade_vigente(self, com_definitiva, gestor):
        from processo_seletivo.interface import encerramento
        from processo_seletivo.interface.relatorio_do_edital import leitura_consistente

        edital, publicacao = com_definitiva
        _registrar(edital, gestor, publicacao)
        Edital.objects.filter(pk=edital.pk).update(status=Edital.Status.ENCERRADO)

        with leitura_consistente():
            advertencia = encerramento.do_processo(edital.processo, gestor, agora=timezone.now())

        frases = [item.mensagem for grupo in advertencia.grupos for item in grupo.itens]
        assert any("Encerrar o Processo impede as convocações" in frase for frase in frases)


class TestOPortal:
    def test_antes_do_inicio_o_portal_diz_a_regra_e_nao_a_pendencia(self, client, com_definitiva):
        edital, _ = com_definitiva

        portal = client.get(reverse("portal:selecao", args=[edital.id])).content.decode()

        assert "Validade: 2 anos a partir da publicação da homologação do resultado final" in portal
        assert "pendente" not in portal.lower().split("validade")[1][:80]

    def test_expirada_o_portal_diz_e_nada_some(self, client, com_definitiva, gestor):
        edital, publicacao = com_definitiva
        declarado = _registrar(edital, gestor, publicacao)
        depois = timezone.now() + timedelta(days=365 * 2 + 2)

        with mock.patch("django.utils.timezone.now", return_value=depois):
            portal = client.get(reverse("portal:selecao", args=[edital.id])).content.decode()

        termino = declarado["termino"].split("-")
        assert f"Validade encerrada em {termino[2]}/{termino[1]}/{termino[0]}" in portal
        assert "Edital" in portal


def test_a_recusa_na_chamada_externa_leva_a_pagina_da_validade(conduz, com_definitiva):
    """UX-1103 também na tela da chamada externa, que mostra a recusa como aviso."""
    from tests.fixtures.corte import MARCO
    from tests.integration.divulgacao.test_validade_em_execucao import _proxima

    edital, _ = com_definitiva
    # Um dia depois da publicação: a data do ato, arredondada ao minuto, não pode cair antes dela.
    amanha = timezone.now() + timedelta(days=1)
    with mock.patch("django.utils.timezone.now", return_value=amanha):
        resposta = conduz.post(
            reverse("interface:chamada-externa", args=[edital.id, MARCO]),
            {
                "lista": "",
                "inscricao": str(_proxima(edital)),
                "fundamento": "Desistência da titular, item 8.2.",
                "ato_em": timezone.localtime(amanha).strftime("%Y-%m-%dT%H:%M"),
                "documento": "Ofício 12/2026",
                "vencimento": "",
                "confirmar": "1",
                "chave": "externa-187",
            },
        )

    corpo = resposta.content.decode()
    assert "Registre o início da validade" in corpo
    assert reverse("interface:validade-do-processo-seletivo", args=[edital.id]) in corpo
