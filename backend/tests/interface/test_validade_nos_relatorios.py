"""A validade nos relatórios: o do Edital, o PDF dele e o consolidado da unidade (187, US7).

O cenário é o da execução (`tests/integration/divulgacao/test_validade_em_execucao.py`): o Edital
da convocação da `019`, publicado com a regra de 2 anos, uma única vez, e com o resultado definitivo
do recorte da ampla concorrência. A soma do consolidado é conferida também sobre fatos sintéticos,
sem banco, como a suíte da `100` faz.
"""

from datetime import date, datetime, timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.divulgacao.application import validade
from processo_seletivo.divulgacao.domain import validade as conta
from processo_seletivo.interface import relatorio_consolidado as rc
from processo_seletivo.interface import relatorio_do_edital as rel
from processo_seletivo.interface import relatorio_pdf
from processo_seletivo.processos.models import Edital
from tests.integration.divulgacao.test_validade_em_execucao import (
    DOIS_ANOS_UMA_VEZ,
    _definitiva,
    _montar,
    _prorrogar,
    _registrar,
)
from tests.interface.conftest import identificar
from tests.unit.interface.test_relatorio_consolidado import conjunto, fatos

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]
AGORA = datetime(2026, 10, 24, 14, 0, tzinfo=rc.ZONA)


class Enderecos:
    """Os endereços fixos da suíte da `099`, com o da prorrogação."""

    def selecao(self):
        return "https://gps.exemplo/selecao/"

    def resultado(self, publicacao_id):
        return f"https://gps.exemplo/resultados/{publicacao_id}/"

    def prorrogacao(self, ato_id):
        return f"https://gps.exemplo/validade/prorrogacoes/{ato_id}/documento.pdf"


def _ler(edital, agora=None):
    return rel.ler(edital, agora=agora or timezone.now(), enderecos=Enderecos())


def _texto_do_pdf(relatorio):
    from tests.interface.test_fluxo import texto_de_pdf_bytes

    return " ".join(texto_de_pdf_bytes(relatorio_pdf.compor(relatorio, emissao=1)).split())


@pytest.fixture
def com_definitiva(db, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    edital, _ = _montar(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        regra=DOIS_ANOS_UMA_VEZ,
        prefixo="rel-187",
    )
    return edital, _definitiva(edital)


class TestORelatorioDoEdital:
    def test_prorrogado_diz_os_dois_terminos_a_prorrogacao_e_o_documento(
        self, com_definitiva, gestor
    ):
        """FR-8954, FR-8955: a seção, a tabela e a relação de documentos, na página e no PDF."""
        edital, publicacao = com_definitiva
        _registrar(edital, gestor, publicacao)
        _prorrogar(edital, gestor)
        leitura = validade.situacao_da_validade(edital)
        inicio = leitura.situacao.inicio
        original = conta.termino(inicio, DOIS_ANOS_UMA_VEZ, 0)
        vigente = conta.termino(inicio, DOIS_ANOS_UMA_VEZ, 1)
        ato = leitura.prorrogacoes[0]

        relatorio = _ler(edital)

        pares = dict(relatorio.validade.pares)
        assert pares["Regra"].startswith("O prazo de validade deste processo seletivo é de 2")
        assert pares["Término original"] == f"{original:%d/%m/%Y}"
        assert pares["Término vigente"] == f"{vigente:%d/%m/%Y}"
        assert pares["Início da validade"].startswith(f"{inicio:%d/%m/%Y} · resultado definitivo")
        assert "1 registrada" in pares["Prorrogação"]
        assert "nenhuma prorrogação restante" in pares["Prorrogação"]
        (linha,) = relatorio.validade.prorrogacoes
        assert linha.titulo == "Prorrogação da validade nº 1"
        assert linha.termino_novo == f"{vigente:%d/%m/%Y}"
        documento = next(d for d in relatorio.documentos if d.da_validade)
        assert documento.sha256 == ato.documento_hash
        assert documento.endereco.endswith(f"/validade/prorrogacoes/{ato.id}/documento.pdf")

        texto = _texto_do_pdf(relatorio)
        for trecho in (
            "Validade do processo seletivo",
            "Término original",
            f"{original:%d/%m/%Y}",
            "Término vigente",
            "Prorrogação da validade nº 1",
            ato.documento_hash[:32],
        ):
            assert trecho in texto, trecho

    def test_a_pagina_tem_a_mesma_secao(self, client, seletor_ligado, com_definitiva, gestor):
        edital, publicacao = com_definitiva
        _registrar(edital, gestor, publicacao)
        _prorrogar(edital, gestor)
        identificar(client, "carlos", ["gestor"])

        corpo = client.get(reverse("interface:relatorio-do-edital", args=[edital.id]))
        corpo = corpo.content.decode()

        assert "Validade do processo seletivo" in corpo
        assert "Término original" in corpo and "Término vigente" in corpo
        ato = edital.prorrogacoes_da_validade.get()
        assert reverse("portal:prorrogacao-da-validade", args=[ato.id]) in corpo

    def test_o_inicio_pendente_e_providencia_do_edital(self, com_definitiva):
        """FR-8956: dito do Edital inteiro, sem nome de Perfil à frente."""
        edital, _ = com_definitiva

        relatorio = _ler(edital)

        assert rel.FRASE_DO_INICIO_PENDENTE in relatorio.pendencias
        assert relatorio.especie == rel.ACOMPANHAMENTO
        # O fato, e não a ordem da gestão: o relatório é de quem não opera (revisão de código).
        situacao = dict(relatorio.validade.pares)["Situação na data dos dados"]
        assert situacao.startswith("Início ainda não registrado")
        assert "registre" not in situacao

    def test_um_registro_posterior_a_referencia_nao_aparece(self, com_definitiva, gestor):
        """FR-8957: o relatório de um instante não cita o que veio depois dele."""
        edital, publicacao = com_definitiva
        _registrar(edital, gestor, publicacao)
        _prorrogar(edital, gestor)
        ato = edital.prorrogacoes_da_validade.get()
        antes_da_prorrogacao = ato.publicado_em - timedelta(microseconds=1)
        registro = edital.inicios_da_validade.get()
        antes_do_inicio = registro.registrado_em - timedelta(microseconds=1)

        entre = _ler(edital, antes_da_prorrogacao)
        pares = dict(entre.validade.pares)
        assert pares["Término original"] == pares["Término vigente"]
        assert entre.validade.prorrogacoes == ()
        assert not any(d.da_validade for d in entre.documentos)

        antes = _ler(edital, antes_do_inicio)
        assert "Início da validade" not in dict(antes.validade.pares)
        assert rel.FRASE_DO_INICIO_PENDENTE in antes.pendencias

    def test_sem_regra_diz_que_nao_estrutura_e_nao_chama_de_ilimitada(
        self, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos
    ):
        """FR-8954, FR-8904."""
        edital, _ = _montar(
            gestor, api_client, manager_headers, process_payload, regra=None, prefixo="rel-sem"
        )

        secao = _ler(edital).validade

        assert secao.frase.startswith("O Edital não estrutura a validade no GPS.")
        assert secao.pares == ()
        assert "não afirma que a validade seja ilimitada" in secao.frase


# --- O consolidado, sobre fatos sintéticos -------------------------------------------------------


def _leitura(condicao, *, termino=None, dias=None, cancelado=False):
    return validade.Leitura(
        situacao=conta.Situacao(
            condicao=condicao,
            regra=DOIS_ANOS_UMA_VEZ if condicao != conta.NAO_ESTRUTURADA else None,
            termino=termino,
            dias_restantes=dias,
        ),
        registro_do_inicio=None,
        prorrogacoes=(),
        cancelado=cancelado,
    )


def _com(f, leitura):
    f.validade = leitura
    return f


@pytest.mark.django_db(transaction=False)
def test_o_consolidado_distribui_os_nao_cancelados_por_condicao():
    """FR-8958, D-016: a soma é a `atende` do filtro da Lista, e o cancelado fica fora."""
    fim = date(2028, 3, 15)
    perto = date(2026, 11, 20)
    lista = [
        _com(fatos("1"), _leitura(conta.VIGENTE, termino=fim, dias=500)),
        _com(fatos("2"), _leitura(conta.VIGENTE, termino=perto, dias=27)),
        _com(fatos("3"), _leitura(conta.EXPIRADA, termino=date(2026, 8, 15))),
        _com(fatos("4"), _leitura(conta.INICIO_PENDENTE)),
        _com(fatos("5"), _leitura(conta.AGUARDANDO_RESULTADO)),
        _com(fatos("6"), _leitura(conta.NAO_ESTRUTURADA)),
        _com(
            fatos("7", status=Edital.Status.CANCELADO),
            _leitura(conta.VIGENTE, termino=fim, dias=500, cancelado=True),
        ),
    ]

    c = rc.consolidar(lista, conjunto(*lista), agora=AGORA)

    assert dict(c.validade) == {
        "vigente": 2,
        f"termina em até {conta.DIAS_DE_ANTECEDENCIA} dias": 1,
        "expirada": 1,
        "início a registrar": 1,
        "aguardando o início da contagem": 1,
        "sem validade estruturada": 1,
    }
    por_numero = {linha.edital.number: linha.validade for linha in c.relacao}
    assert por_numero == {
        "1": "até 15/03/2028",
        "2": "termina em 20/11/2026",
        "3": "expirada em 15/08/2026",
        "4": "início a registrar",
        "5": "aguardando o início da contagem",
        "6": "sem validade estruturada",
        "7": "não se aplica",
    }
    assert all("sem prazo" not in texto for texto in por_numero.values())

    from processo_seletivo.interface import relatorio_consolidado_pdf
    from tests.interface.test_fluxo import texto_de_pdf_bytes

    texto = " ".join(texto_de_pdf_bytes(relatorio_consolidado_pdf.compor(c, emissao=1)).split())
    assert "Validade do processo seletivo" in texto
    assert "2 de 6" in texto, "o universo é o dos não cancelados"
    assert "expirada em 15/08/2026" in texto


@pytest.mark.django_db(transaction=False)
def test_fatos_sem_validade_nao_inventam_a_distribuicao():
    """Os fatos montados à mão não trazem a validade, e o consolidado não a supõe."""
    lista = [fatos("1"), fatos("2")]
    c = rc.consolidar(lista, conjunto(*lista), agora=AGORA)
    assert c.validade == []
    assert {linha.validade for linha in c.relacao} == {""}


@pytest.mark.django_db(transaction=False)
def test_o_inicio_pendente_entra_nas_providencias_do_consolidado():
    pendente = rel.Pendencia(rel.INICIO_DA_VALIDADE_PENDENTE, None)
    lista = [fatos("1", pendencias=(pendente,), total_omitido=True)]
    c = rc.consolidar(lista, conjunto(*lista), agora=AGORA)
    # Pública, e por isso dita mesmo no Edital abaixo do limiar de privacidade.
    assert ("início da validade ainda não registrado", 1, 1) in c.pendencias_por_tipo
