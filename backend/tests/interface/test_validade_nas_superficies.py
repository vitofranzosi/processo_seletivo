"""A validade nas superfícies de gestão e na vitrine (187, ampliação de 15/12, US7).

A Lista de Processos com a frase e o filtro (FR-8950 a FR-8952), o Histórico do Edital (FR-8953), a
leitura num instante (FR-8957) e o cartão da vitrine (FR-8961). O cenário de execução é o mesmo da
`test_validade_em_execucao.py`: um Edital só, que atravessa as condições — aguardando o resultado,
início pendente, vigente, perto do fim e expirada — enquanto o filtro é conferido em cada uma. Um
cenário de convocação por teste, porque dois colidem.
"""

from datetime import timedelta

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.auditoria.selectors import _atos_da_conducao
from processo_seletivo.divulgacao.application import validade
from processo_seletivo.divulgacao.domain import validade as conta
from processo_seletivo.divulgacao.models import InicioDaValidade, ProrrogacaoDaValidade
from tests.fixtures.publicacao import publish_original
from tests.integration.divulgacao.test_validade_em_execucao import (
    DOIS_ANOS_UMA_VEZ,
    _adiantado,
    _definitiva,
    _montar,
    _prorrogar,
    _registrar,
)
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


@pytest.fixture
def com_regra(db, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    edital, _ = _montar(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        regra=DOIS_ANOS_UMA_VEZ,
        prefixo="superficies-187",
    )
    return edital


@pytest.fixture
def gestao(client, seletor_ligado):
    identificar(client, "carlos", ["gestor"])
    return client


def _lista(client, **parametros):
    return client.get(reverse("interface:lista"), parametros).content.decode()


def _encontra(client, edital, filtro, situacao="todos"):
    """O Processo do Edital aparece na Lista sob o filtro, na aba dada?"""
    return f"{edital.number}/{edital.year}" in _lista(client, situacao=situacao, validade=filtro)


class TestAListaDeProcessos:
    def test_o_filtro_acompanha_o_edital_por_todas_as_condicoes(self, gestao, gestor, com_regra):
        """SC-3110, com um Edital que passa por cada condição."""
        edital = com_regra
        todas = [valor for valor, _ in validade.FILTROS if valor]

        def so_em(*esperados):
            for filtro in todas:
                assert _encontra(gestao, edital, filtro) == (filtro in esperados), filtro

        so_em(conta.AGUARDANDO_RESULTADO)
        # O marco com fidelidade (FR-8906): a regra conta da homologação.
        assert "Validade conta da homologação do resultado final" in _lista(
            gestao, situacao="todos"
        )

        _registrar(edital, gestor, _definitiva(edital))
        so_em(conta.VIGENTE)
        termino = validade.situacao_da_validade(edital).situacao.termino
        assert f"Validade até {termino:%d/%m/%Y}" in _lista(gestao, situacao="todos")

        perto = (termino - timezone.localdate()).days - 30
        with _adiantado(perto):
            # A sessão da gestão não sobrevive ao relógio adiantado: entra-se de novo.
            identificar(gestao, "carlos", ["gestor"])
            so_em(conta.VIGENTE, validade.PROXIMA)
            corpo = _lista(gestao, situacao="todos")
            assert f"Validade termina em {termino:%d/%m/%Y}" in corpo
            assert "perto-do-fim" in corpo

        with _adiantado((termino - timezone.localdate()).days + 2):
            identificar(gestao, "carlos", ["gestor"])
            so_em(conta.EXPIRADA)
            assert f"Validade expirada em {termino:%d/%m/%Y}" in _lista(gestao, situacao="todos")

    def test_o_inicio_pendente_tem_filtro_e_frase(self, gestao, com_regra):
        edital = com_regra
        _definitiva(edital)

        assert _encontra(gestao, edital, conta.INICIO_PENDENTE)
        assert "Validade: registrar o início" in _lista(gestao, situacao="todos")

    def test_o_filtro_combina_com_a_aba_a_busca_e_as_contagens(self, gestao, gestor, com_regra):
        edital = com_regra
        _registrar(edital, gestor, _definitiva(edital))
        numero = f"{edital.number}/{edital.year}"

        corpo = _lista(gestao, validade=conta.VIGENTE)
        # A aba padrão (em andamento) continua valendo, e a frase diz o filtro (UX-1108).
        assert numero in corpo
        assert "1 Processo com validade vigente, na aba Em andamento, mostrando 1–1." in corpo
        assert "Limpar o filtro de validade" in corpo
        # As contagens das abas contam com o filtro, e os links das abas o levam junto.
        assert 'Encerrados <span class="contagem-da-aba">(0)</span>' in corpo
        assert f"validade={conta.VIGENTE}" in corpo
        # Com a busca, o filtro continua.
        busca = _lista(gestao, busca=numero, validade=conta.EXPIRADA)
        assert "Nenhum Processo com validade expirada encontrado" in busca
        assert _encontra(gestao, edital, conta.VIGENTE, situacao="andamento")
        assert not _encontra(gestao, edital, conta.VIGENTE, situacao="encerrados")

    def test_o_filtro_sem_resultado_nao_diz_que_a_unidade_esta_vazia(self, gestao, com_regra):
        """Revisão de código: zero no filtro não é unidade sem Processo."""
        corpo = _lista(gestao, validade=conta.EXPIRADA)
        assert "Nenhum Processo com validade expirada, na aba Em andamento." in corpo
        assert "Nenhum Processo Seletivo no seu escopo institucional." not in corpo

    def test_valor_desconhecido_cai_no_padrao(self, gestao, com_regra):
        corpo = _lista(gestao, validade="ILIMITADA")
        assert "Limpar o filtro de validade" not in corpo
        assert f"{com_regra.number}/{com_regra.year}" in corpo


@pytest.mark.usefixtures("seletor_ligado")
def test_o_edital_sem_regra_so_diz_nao_estruturada_sob_o_filtro(
    client, api_client, manager_headers, process_payload
):
    """D-014: no acervo inteiro a frase seria ruído; sob o filtro, é a resposta pedida."""
    edital = publish_original(api_client, manager_headers, process_payload)
    identificar(client, "carlos", ["gestor"])

    assert "Validade não estruturada" not in _lista(client, situacao="todos")
    corpo = _lista(client, situacao="todos", validade=conta.NAO_ESTRUTURADA)
    assert f"{edital.number}/{edital.year}" in corpo
    assert "Validade não estruturada" in corpo
    assert not _encontra(client, edital, conta.VIGENTE)


@pytest.mark.usefixtures("seletor_ligado")
def test_a_lista_le_a_validade_em_numero_fixo_de_consultas(
    client, api_client, manager_headers, process_payload
):
    """SC-3109: as consultas da validade não crescem com os Editais da unidade (FR-8952)."""
    identificar(client, "carlos", ["gestor"])

    def medir():
        with CaptureQueriesContext(connection) as consultas:
            _lista(client, situacao="todos", validade=conta.VIGENTE)
        da_validade = [
            c["sql"]
            for c in consultas.captured_queries
            if "validity" in c["sql"] or "validade" in c["sql"]
        ]
        return len(consultas.captured_queries), len(da_validade)

    edital = publish_original(api_client, manager_headers, process_payload)
    poucos = medir()
    for numero in range(4):
        api_client.post(
            f"/api/v1/admin/processos/{edital.processo_id}/editais",
            {
                "number": str(40 + numero),
                "year": 2026,
                "contactEmail": "selecao@exemplo.test",
                "title": f"Edital {numero}",
            },
            format="json",
            **{**manager_headers, "HTTP_IDEMPOTENCY_KEY": f"lote-187-{numero:012d}"},
        )
    muitos = medir()

    assert muitos[1] == poucos[1]
    assert muitos[0] == poucos[0]


class TestOHistoricoEOInstante:
    def test_o_historico_alcanca_o_inicio_a_correcao_e_a_prorrogacao(self, gestor, com_regra):
        """FR-8953, SC-3112."""
        edital = com_regra
        publicacao = _definitiva(edital)
        _registrar(edital, gestor, publicacao)
        _registrar(edital, gestor, publicacao, chave="corrige", corrigir=True, motivo="Conferido.")
        _prorrogar(edital, gestor)

        ids = set(_atos_da_conducao(edital))
        assert (
            set(InicioDaValidade.objects.filter(edital=edital).values_list("id", flat=True)) <= ids
        )
        assert ProrrogacaoDaValidade.objects.get(edital=edital).id in ids

    def test_o_historico_mostra_os_atos_com_rotulo(self, client, seletor_ligado, gestor, com_regra):
        edital = com_regra
        _registrar(edital, gestor, _definitiva(edital))
        _prorrogar(edital, gestor)

        identificar(client, "aline.auditora", ["auditor"])
        corpo = client.get(reverse("interface:auditoria", args=[edital.id])).content.decode()
        assert "Registro do início da validade" in corpo
        assert "Prorrogação da validade" in corpo
        assert "REGISTRAR_INICIO_DA_VALIDADE" not in corpo

    def test_a_leitura_num_instante_ignora_o_que_veio_depois(self, gestor, com_regra):
        """FR-8957: antes da prorrogação, o término era o original."""
        edital = com_regra
        _registrar(edital, gestor, _definitiva(edital))
        antes = timezone.now()
        original = validade.situacao_da_validade(edital).situacao.termino
        with _adiantado(1):
            _prorrogar(edital, gestor)

        no_instante = validade.situacao_da_validade(edital, agora=antes)
        assert no_instante.situacao.termino == original
        assert no_instante.prorrogacoes == ()
        em_lote = validade.leituras_em_lote([edital], agora=antes)[edital.id]
        assert em_lote.situacao == no_instante.situacao
        depois = validade.situacao_da_validade(edital, agora=timezone.now() + timedelta(days=2))
        assert depois.situacao.termino > original


class TestAVitrineEAMesmaData:
    def test_o_cartao_diz_a_validade_e_todas_as_superficies_o_mesmo_termino(
        self, client, gestao, gestor, com_regra
    ):
        """FR-8961 e SC-3111 (Lista, Centro, vitrine e página da seleção)."""
        edital = com_regra
        _registrar(edital, gestor, _definitiva(edital))
        original = validade.situacao_da_validade(edital).situacao.termino
        # Sem relógio adiantado: a leitura respeita o instante (FR-8957), e uma prorrogação gravada
        # "amanhã" ficaria fora de toda superfície lida hoje — e o teste não provaria o "depois".
        _prorrogar(edital, gestor)
        termino = validade.situacao_da_validade(edital).situacao.termino
        assert termino == ProrrogacaoDaValidade.objects.get(edital=edital).termino_novo
        assert termino != original
        data = f"{termino:%d/%m/%Y}"

        assert f"Validade até {data}" in _lista(gestao, situacao="todos")
        centro = gestao.get(reverse("interface:detalhe", args=[edital.id])).content.decode()
        assert data in centro
        vitrine = client.get(reverse("portal:vitrine")).content.decode()
        assert f"Validade: até {data}" in vitrine
        assert "validade-do-cartao" in vitrine
        selecao = client.get(reverse("portal:selecao", args=[edital.id])).content.decode()
        assert f"Validade: até {data}" in selecao
        # O lote e a leitura de um Edital dizem o mesmo.
        lote = validade.leituras_em_lote([edital])[edital.id]
        assert lote.situacao.termino == termino
