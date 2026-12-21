"""A aplicação de um modelo de referência do GPS contra o banco (201, US1, US4).

Com o modelo sintético (research T-015): o catálogo da entrega está vazio até o primeiro modelo
real passar pela revisão de domínio, e o código não espera por ela. **Nenhum Edital é publicado em
nenhum destes casos** (FR-10439): o destino é um Edital vazio numa base sem publicação.
"""

import json
from datetime import date

import pytest

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.editais.application import modelos_de_referencia as servico
from processo_seletivo.editais.application.reaproveitamento import mapa_de_identidades
from processo_seletivo.editais.domain import referencia
from processo_seletivo.editais.referencia import catalogo
from processo_seletivo.processos.models import Edital
from processo_seletivo.publicacoes.application.publish_edital import edital_snapshot
from processo_seletivo.publicacoes.domain.elevacao import elevar
from processo_seletivo.publicacoes.models_retificacao import VersaoConsolidada
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.canonical import SCHEMA_VERSION, canonical_sha256
from processo_seletivo.shared.idempotency import IdempotencyRecord
from tests import referencia_sintetica as sintetico
from tests.conftest import ator_institucional
from tests.fixtures.edital import actor_headers
from tests.fixtures.modelos_de_edital import (
    ELABORADORA,
    _criar_edital,
    achados_da_submissao,
    aplicar_referencia,
)
from tests.fixtures.publicacao import _gravar_rascunho

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

ANCORA = date(2027, 6, 1)


@pytest.fixture
def ator():
    return ator_institucional(*ELABORADORA)


@pytest.fixture
def destino(catalogo_sintetico, vazio_sem_publicado):
    return vazio_sem_publicado


def contagens():
    from processo_seletivo.editais.models.perfis import PerfilVaga

    return (
        RegistroAuditoria.objects.count(),
        PerfilVaga.objects.count(),
        IdempotencyRecord.objects.count(),
    )


def conteudo_do_modelo():
    return elevar(sintetico.arquivo()["conteudo"])


# ---- o que chega ao rascunho --------------------------------------------------------------------


def test_o_derivado_tem_as_colecoes_do_modelo_e_nenhuma_identidade_dele(destino, ator):
    """SC-4202, numa base sem Edital publicado nem versão consolidada (FR-10439)."""
    aplicado = aplicar_referencia(destino, ator, ancora=ANCORA)

    snapshot = edital_snapshot(aplicado)
    modelo = conteudo_do_modelo()
    for colecao in ("profiles", "schedule", "stages", "documentRequirements"):
        assert len(snapshot[colecao]) == len(modelo[colecao]), colecao
    assert len(referencia.secoes_redigidas(snapshot)) == len(referencia.secoes_redigidas(modelo))
    texto = json.dumps(snapshot, default=str)
    for identidade in mapa_de_identidades(modelo):
        assert identidade not in texto
    assert not Edital.objects.exclude(status=Edital.Status.EM_ELABORACAO).exists()
    assert not VersaoConsolidada.objects.exists()


def test_as_datas_do_rascunho_sao_as_que_a_conferencia_mostrou(destino, ator):
    """FR-10454: aplicar usa exatamente as datas mostradas para a mesma âncora."""
    mostradas = referencia.datas_calculadas(
        conteudo_do_modelo(), ancora_id=sintetico.ANCORA, data=ANCORA, hoje=date(2027, 1, 1)
    )

    aplicado = aplicar_referencia(destino, ator, ancora=ANCORA)

    gravadas = {
        evento.description: (
            referencia._local(evento.start_at.isoformat()),
            referencia._local(evento.end_at.isoformat()) if evento.end_at else None,
        )
        for evento in aplicado.cronograma.eventos.all()
    }
    assert gravadas == {data.descricao: (data.inicio, data.termino) for data in mostradas}
    assert {evento.status for evento in aplicado.cronograma.eventos.all()} == {"PLANEJADO"}


def test_a_revisao_do_edital_avanca_uma_vez(destino, ator):
    destino.refresh_from_db()
    antes = destino.revision
    aplicado = aplicar_referencia(destino, ator)
    assert aplicado.revision == antes + 1


def test_a_extracao_do_sorteio_nao_vem(destino, ator):
    aplicado = aplicar_referencia(destino, ator)
    metodo = aplicado.metodo_de_sorteio_comum
    assert metodo["source"] == "Loteria Federal"
    assert "occurrence" not in metodo and "occurrenceAt" not in metodo


# ---- o evento -----------------------------------------------------------------------------------


def test_o_evento_guarda_tudo_o_que_reconstroi_a_aplicacao(destino, ator):
    """FR-10424: origem, chave, nome, versão, dois resumos, esquema, âncora e o que revisar."""
    aplicar_referencia(destino, ator, ancora=ANCORA)

    evento = RegistroAuditoria.objects.get(operation=servico.OPERACAO, aggregate_id=destino.id)
    detalhe = evento.detalhe
    assert evento.reason == sintetico.VERSAO.resumo_do_conteudo
    assert detalhe["origem"] == "referencia"
    assert detalhe["chave"] == sintetico.CHAVE
    assert detalhe["nome"] == sintetico.MODELO.nome
    assert detalhe["versao_do_modelo"] == 1
    assert detalhe["lancada_em"] == "2026-12-21"
    assert detalhe["resumo"] == sintetico.VERSAO.resumo_do_conteudo
    assert detalhe["esquema"] == SCHEMA_VERSION
    assert detalhe["resumo_aplicado"] == canonical_sha256(
        referencia.deslocar(conteudo_do_modelo(), ancora_id=sintetico.ANCORA, data=ANCORA)
    )
    assert detalhe["edital_de_referencia"] == sintetico.MODELO.edital_de_referencia
    assert detalhe["ancora"] == {
        "id": sintetico.ANCORA,
        "evento": "Período de inscrições",
        "data": "2027-06-01",
    }
    categorias = {item["categoria"] for item in detalhe["revisar"]}
    assert {"datas", "textos", "anexos", "trechos"} <= categorias
    # O motivo de um trecho é anotação de quem preparou o modelo: não vai nem ao evento.
    assert sintetico.MOTIVO_DA_PAGINA not in json.dumps(detalhe, ensure_ascii=False)
    # Não é o evento do modelo da instituição nem o do reaproveitamento (FR-10424).
    assert not RegistroAuditoria.objects.filter(
        aggregate_id=destino.id,
        operation__in=("APLICAR_MODELO_DE_EDITAL", "REAPROVEITAR_EDITAL"),
    ).exists()
    assert list(servico.aplicacoes_do_modelo_de_referencia(sintetico.CHAVE)) == [evento]
    assert list(servico.aplicacoes_do_modelo_de_referencia(sintetico.CHAVE, versao=1)) == [evento]
    assert not servico.aplicacoes_do_modelo_de_referencia(sintetico.CHAVE, versao=2).exists()


# ---- idempotência, substituição e recusas -------------------------------------------------------


def test_a_repeticao_devolve_o_mesmo_edital_sem_nova_linha(destino, ator):
    aplicado = aplicar_referencia(destino, ator)
    antes = contagens()

    de_novo = servico.aplicar_modelo_de_referencia(
        actor=ator,
        edital_id=destino.id,
        chave=sintetico.CHAVE,
        data_ancora="2027-06-01",
        expected_revision=aplicado.revision - 1,
        idempotency_key="ref-0001",
    )

    assert de_novo.pk == aplicado.pk
    assert contagens() == antes


def test_a_repeticao_devolve_o_edital_mesmo_com_o_modelo_retirado_no_intervalo(
    destino, ator, monkeypatch
):
    """A reserva vem antes de ler o catálogo (FR-10418)."""
    from dataclasses import replace

    aplicado = aplicar_referencia(destino, ator)
    sem_o_modelo = sintetico.catalogo_sintetico(replace(sintetico.MODELO, atual=None))
    monkeypatch.setattr(catalogo, "atual", lambda: sem_o_modelo)

    assert aplicar_referencia(destino, ator).pk == aplicado.pk
    with pytest.raises(DomainError) as recusa:
        aplicar_referencia(destino, ator, idem="ref-0002", substituindo=True)
    assert recusa.value.status == 404


def test_a_mesma_chave_com_outra_data_e_conflito(destino, ator):
    """FR-10446: a data é parte do que se pediu."""
    aplicar_referencia(destino, ator, ancora="2027-06-01")
    with pytest.raises(DomainError) as recusa:
        aplicar_referencia(destino, ator, ancora="2027-07-01")
    assert recusa.value.code == "idempotency_conflict"


def test_rascunho_cheio_so_e_substituido_com_confirmacao(destino, ator):
    aplicar_referencia(destino, ator)
    with pytest.raises(DomainError) as recusa:
        aplicar_referencia(destino, ator, idem="ref-0002")
    assert recusa.value.code == "draft_not_empty"

    aplicar_referencia(destino, ator, idem="ref-0003", ancora="2027-08-02", substituindo=True)
    inscricoes = destino.cronograma.eventos.get(description="Período de inscrições")
    assert referencia._local(inscricoes.start_at.isoformat()).date() == date(2027, 8, 2)


@pytest.mark.parametrize("ancora", [None, "", "amanhã", "2027-02-30", "9999-12-31", "0001-01-01"])
def test_sem_data_valida_a_aplicacao_e_recusada_e_nada_e_gravado(destino, ator, ancora):
    """FR-10443."""
    antes = contagens()
    with pytest.raises(DomainError) as recusa:
        aplicar_referencia(destino, ator, ancora=ancora)
    assert recusa.value.code == "ancora_obrigatoria"
    assert recusa.value.campo == "ancora"
    assert contagens() == antes


def test_a_recusa_do_dominio_deixa_o_rascunho_como_estava(destino, ator, tmp_path, monkeypatch):
    """FR-10422: um valor que a gravação recusa recusa a aplicação inteira."""

    def vagas_negativas(dados):
        dados["conteudo"]["profiles"][0]["immediateVacancies"] = -1

    monkeypatch.setattr(
        catalogo, "atual", lambda: sintetico.catalogo_alterado(tmp_path, vagas_negativas)
    )
    destino.refresh_from_db()
    revisao, antes = destino.revision, contagens()

    with pytest.raises(DomainError):
        aplicar_referencia(destino, ator)

    destino.refresh_from_db()
    assert destino.revision == revisao
    assert contagens() == antes
    assert not destino.perfis.exists()


def test_chave_inexistente_e_404(destino, ator):
    with pytest.raises(DomainError) as recusa:
        aplicar_referencia(destino, ator, chave="nao-existe")
    assert recusa.value.status == 404


def test_destino_de_outra_unidade_e_404(destino):
    de_fora = ator_institucional("de-fora", "edital:elaborar", escopo="campus-a")
    with pytest.raises(DomainError) as recusa:
        aplicar_referencia(destino, de_fora)
    assert recusa.value.status == 404


def test_sem_elaborar_a_aplicacao_e_recusada(destino):
    so_le = ator_institucional("curadora", "modelo:curar")
    with pytest.raises(DomainError) as recusa:
        aplicar_referencia(destino, so_le)
    assert recusa.value.status == 403


# ---- a conferência ------------------------------------------------------------------------------


def test_a_conferencia_preve_e_nao_deixa_residuo(destino, ator):
    destino.refresh_from_db()
    revisao, antes = destino.revision, contagens()

    resposta = servico.conferir_modelo_de_referencia(
        actor=ator,
        edital_id=destino.id,
        chave=sintetico.CHAVE,
        expected_revision=revisao,
        data_ancora=ANCORA,
    )

    assert resposta.aplicavel, resposta.motivo
    destino.refresh_from_db()
    assert destino.revision == revisao
    assert contagens() == antes


def test_a_conferencia_sem_data_usa_o_dia_de_hoje(destino, ator):
    destino.refresh_from_db()
    resposta = servico.conferir_modelo_de_referencia(
        actor=ator, edital_id=destino.id, chave=sintetico.CHAVE, expected_revision=destino.revision
    )
    assert resposta.aplicavel, resposta.motivo


def test_a_conferencia_diz_inaplicavel_com_a_mensagem_do_dominio(
    destino, ator, tmp_path, monkeypatch
):
    def vagas_negativas(dados):
        dados["conteudo"]["profiles"][0]["immediateVacancies"] = -1

    monkeypatch.setattr(
        catalogo, "atual", lambda: sintetico.catalogo_alterado(tmp_path, vagas_negativas)
    )
    destino.refresh_from_db()
    resposta = servico.conferir_modelo_de_referencia(
        actor=ator, edital_id=destino.id, chave=sintetico.CHAVE, expected_revision=destino.revision
    )
    assert not resposta.aplicavel
    assert resposta.motivo


# ---- nenhuma regra nova (FR-10453) --------------------------------------------------------------


def test_os_achados_do_derivado_sao_os_de_um_edital_composto_a_mao_com_o_mesmo_conteudo(
    destino, ator, api_client
):
    """A submissão não sabe de onde o rascunho veio: os mesmos achados, pela mesma regra."""
    derivado = aplicar_referencia(destino, ator, ancora=ANCORA)
    a_mao = _criar_edital(api_client, "cefor", "PS-2027-202", "202", "composto-a-mao-0001")
    rascunho = {
        **sintetico.RASCUNHO,
        "schedule": referencia.deslocar(
            {"schedule": sintetico.RASCUNHO["schedule"]}, ancora_id=sintetico.ANCORA, data=ANCORA
        )["schedule"],
    }
    _gravar_rascunho(
        api_client, a_mao, rascunho, actor_headers("preparador", ["edital:elaborar"], key="mao")
    )

    def resumo(edital):
        return sorted((str(a.severity), a.code) for a in achados_da_submissao(edital))

    assert resumo(derivado) == resumo(a_mao)
