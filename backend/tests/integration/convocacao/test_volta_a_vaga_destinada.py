"""Quem saiu da lista não volta à vaga que já foi destinada à ampla (155, revisão de 26/12/2026).

O indeferimento registrado por engano, corrigido por um aceite depois da destinação, gravava em
silêncio: a vaga da cota já era de outra pessoa na ampla, e ficavam mais pessoas do que vagas.
"""

import pytest

from processo_seletivo.convocacao.application.desfechar import desfechar
from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.convocacao.models import DesfechoDaConvocacao
from processo_seletivo.ocupacao.domain import nomes as nomes_da_ocupacao
from processo_seletivo.shared.api.problems import DomainError
from tests.fixtures.ocupacao_sorteada import LISTA_PPI, certame_sorteado_com_quadro
from tests.integration.convocacao.test_suplencia import chamar
from tests.integration.ocupacao.test_concomitancia import apurar, emitir_cortes, habilitar
from tests.integration.ocupacao.test_condicao_do_esgotamento import sem_concomitancia
from tests.integration.ocupacao.test_desfazimento_da_destinacao import desfazer
from tests.integration.ocupacao.test_destinacao import destinar

pytestmark = pytest.mark.django_db(transaction=True)


def registrar(certame, gestor, convocacao, especie, chave, **extra):
    return desfechar(
        actor=gestor,
        processo_id=certame["processo"].id,
        convocacao_id=convocacao,
        especie=especie,
        fundamento="Fundamento.",
        idempotency_key=chave,
        correlation_id="teste-155",
        **extra,
    )


def corrigir(certame, gestor, convocacao, chave="volta-aceite"):
    return registrar(
        certame, gestor, convocacao, nomes.ACEITE, chave, motivo="Indeferido por engano"
    )


@pytest.fixture
def indeferida(db, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    """A única cotista da PPI, indeferida, e a vaga dela sem quem a ocupe."""

    def fazer():
        certame = certame_sorteado_com_quadro(
            gestor,
            api_client,
            manager_headers,
            process_payload,
            prefixo="volta",
            com_corte=True,
            quantos=8,
            geral=2,
            reversao=nomes_da_ocupacao.REVERSAO_POR_ESGOTAMENTO,
        )
        emitir_cortes(certame, gestor)
        habilitar(certame, certame["inscricoes"])
        apurar(certame, gestor, chave="volta-ampla")
        cotista = certame["cotista_ppi"]
        sem_concomitancia(certame, cotista)
        apurar(certame, gestor, chave="volta-ampla-2", motivo="Saída registrada")
        apurar(certame, gestor, lista_id=LISTA_PPI, chave="volta-ppi")
        chamada = chamar(
            certame, gestor, cotista.id, lista_id=LISTA_PPI, chave="volta-ch", especie=None
        )["id"]
        registrar(certame, gestor, chamada, nomes.INDEFERIMENTO, "volta-ind", ciencia_do_prazo=True)
        return certame, chamada

    return fazer


def test_a_correcao_e_recusada_e_cabe_depois_de_desfeita_a_destinacao(indeferida, gestor):
    certame, chamada = indeferida()
    destinar(certame, gestor)

    with pytest.raises(DomainError) as erro:
        corrigir(certame, gestor, chamada)

    assert erro.value.code == nomes.VAGA_JA_DESTINADA
    assert "Desfaça antes a destinação" in erro.value.detail
    assert DesfechoDaConvocacao.objects.count() == 1

    desfazer(certame, gestor)
    corrigir(certame, gestor, chamada, chave="volta-aceite-2")
    assert DesfechoDaConvocacao.objects.count() == 2


def test_com_outra_pessoa_ja_chamada_a_recusa_diz_por_que_nao_se_desfaz(indeferida, gestor):
    from tests.interface.test_destinacao_na_ocupacao import chamar_na_ampla

    certame, chamada = indeferida()
    destinar(certame, gestor)
    chamar_na_ampla(certame, gestor, "volta")

    with pytest.raises(DomainError) as erro:
        corrigir(certame, gestor, chamada)

    assert erro.value.code == nomes.VAGA_JA_DESTINADA
    assert "a destinação não se desfaz agora" in erro.value.detail
    assert "é decisão administrativa" in erro.value.detail


def test_sem_destinacao_a_correcao_continua_como_era(indeferida, gestor):
    certame, chamada = indeferida()

    corrigir(certame, gestor, chamada)

    assert DesfechoDaConvocacao.objects.count() == 2
