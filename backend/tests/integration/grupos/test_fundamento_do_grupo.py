"""A frase do grupo no fundamento só afirma o esgotamento que houve (204, FR-10819; 120, FR-3857).

Dois defeitos da revisão do PR: o esgotamento de quem regulariza era medido na fila de chamada, em
que o indeferido não está; e a correção gravava a frase do instante sem que a prévia a assinasse.
"""

from datetime import timedelta

import pytest
from django.utils import timezone

from processo_seletivo.convocacao.application import fluxo, selectors
from processo_seletivo.convocacao.application.grupos import do_recorte
from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.convocacao.models import Convocacao
from processo_seletivo.publicacoes.application.selectors import effective_version
from processo_seletivo.shared.api.problems import DomainError
from tests.fixtures.convocacao import (
    apurar,
    convocar,
    habilitar_na_etapa_governada,
    indeferir_na_etapa_governada,
)
from tests.fixtures.corte import MARCO, emitir, montar_cenario_do_corte, regra
from tests.fixtures.edital import PROFILE_ID
from tests.fixtures.grupos import GRUPO_1, GRUPO_2, GRUPO_3, publicar_com_grupos
from tests.fixtures.ocupacao import rascunho_com_quadro
from tests.fixtures.publicacao import publish_original

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

ESGOTADO = "aguarda chamada nesta lista"
TRES_DIAS = timedelta(days=3)


@pytest.fixture
def montar(gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    """Um marco que decide a vaga e governa a Entrevista: é nele que há quem regularizar.

    Três vagas. As notas deixam a posição 0 na frente, e os grupos confirmam a mesma ordem.
    """

    def _montar(*, grupos=None, indeferidas=(), habilitadas=()):
        def rascunho(cut=None):  # noqa: ARG001 — o corte é o deste cenário
            base, pontuada = rascunho_com_quadro(cut=regra(targetCount=3))
            if grupos:
                base["profiles"][0]["classificationMilestones"][0]["groupPriority"] = True
            return base, pontuada

        edital, _, inscricoes = montar_cenario_do_corte(
            gestor,
            api_client,
            manager_headers,
            process_payload,
            prefixo="g204-fundamento",
            draft_factory=rascunho,
            publicar=publicar_com_grupos if grupos else publish_original,
            grupos=grupos,
        )
        emitir(edital, gestor, chave="g204-fundamento-corte")
        habilitar_na_etapa_governada(edital, [inscricoes[n] for n in habilitadas])
        indeferir_na_etapa_governada(edital, [inscricoes[n] for n in indeferidas])
        apurar(edital, gestor, chave="g204-fundamento-apurar")
        return edital, inscricoes

    return _montar


UM_DE_CADA = {0: GRUPO_1, 1: GRUPO_2, 2: GRUPO_3, 3: GRUPO_3}


def _conferencia(edital, inscricao, especie):
    return fluxo.conferencia_da_chamada(
        edital=edital,
        perfil_id=PROFILE_ID,
        marco_id=MARCO,
        lista_id=None,
        inscricao_id=inscricao.id,
        especie=especie,
        vencimento=timezone.now() + TRES_DIAS,
        justifica_precedencia=True,
    )


def _regularizar(edital, gestor, inscricao, **extra):
    convocar(
        edital,
        gestor,
        inscricao,
        especie=nomes.PARA_REGULARIZAR,
        idempotency_key=f"regularizar-{inscricao.id}",
        **extra,
    )
    return Convocacao.objects.get(inscricao=inscricao)


# --- quem regulariza ----------------------------------------------------------------------------


def test_regularizar_a_frente_do_grupo_1_nao_diz_que_ele_se_esgotou(montar, gestor):
    """Dois indeferidos, e o do Grupo 2 é chamado antes: o do Grupo 1 ainda espera a vez dele."""
    edital, inscricoes = montar(grupos=UM_DE_CADA, indeferidas=(0, 1), habilitadas=(2,))

    conferido = _conferencia(edital, inscricoes[1], nomes.PARA_REGULARIZAR)["fundamento"]
    gravado = _regularizar(edital, gestor, inscricoes[1], justifica_precedencia=True).fundamento

    for texto in (conferido, gravado):
        assert "Grupo de prioridade: Grupo 2 — Outros campi." in texto
        assert ESGOTADO not in texto


def test_o_habilitado_do_grupo_1_na_fila_tambem_aguarda_chamada(montar, gestor):
    """Ninguém do Grupo 1 a regularizar, e um do Grupo 1 a chamar para a vaga: não se esgotou."""
    edital, inscricoes = montar(grupos=UM_DE_CADA, indeferidas=(1,), habilitadas=(0, 2))

    assert ESGOTADO not in _regularizar(edital, gestor, inscricoes[1]).fundamento


def test_sem_ninguem_do_grupo_1_a_regularizacao_diz_o_esgotamento(montar, gestor):
    edital, inscricoes = montar(grupos=UM_DE_CADA, indeferidas=(0, 1), habilitadas=(2,))
    _regularizar(edital, gestor, inscricoes[0])

    fundamento = _regularizar(edital, gestor, inscricoes[1]).fundamento
    assert fundamento.endswith(f"ninguém do “Grupo 1 — Campus” {ESGOTADO}.")


def test_a_previa_da_correcao_de_quem_regulariza_mede_o_mesmo(montar, gestor):
    edital, inscricoes = montar(grupos=UM_DE_CADA, indeferidas=(0, 1), habilitadas=(2,))
    raiz = _regularizar(
        edital,
        gestor,
        inscricoes[1],
        justifica_precedencia=True,
        vencimento=timezone.now() + TRES_DIAS,
    )
    previa = _previa(edital, raiz)
    assert previa["especie"] == nomes.PARA_REGULARIZAR
    assert ESGOTADO not in previa["fundamento"]


# --- a correção ---------------------------------------------------------------------------------


def _previa(edital, raiz):
    """A prévia que o cartão da convocação montaria agora."""
    leitura = selectors.leitura_do_recorte(
        edital=edital, perfil_id=PROFILE_ID, marco_id=MARCO, lista_id=None
    )
    versao = effective_version(edital_id=edital.id)
    return fluxo.previa_das_correcoes(
        leitura,
        versao=versao,
        perfil_id=PROFILE_ID,
        fundamentos=fluxo.fundamentos_por_especie(
            edital=edital, perfil_id=PROFILE_ID, lista_id=None, apuracao=leitura["apuracao"]
        ),
        grupos=do_recorte(
            edital=edital,
            conteudo=versao.content,
            perfil_id=PROFILE_ID,
            marco_id=MARCO,
            lista_id=None,
        ),
    )[str(raiz.id)]


def _corrigir(edital, gestor, raiz, previa, *, chave):
    fluxo.convocar_e_comunicar(
        actor=gestor,
        processo_id=edital.processo_id,
        edital_id=edital.id,
        perfil_id=PROFILE_ID,
        marco_id=MARCO,
        inscricao_id=raiz.inscricao_id,
        idempotency_key=chave,
        correlation_id="teste-204",
        vencimento=timezone.now() + 2 * TRES_DIAS,
        complemento="",
        motivo="A mensagem saiu com atraso.",
        endereco_do_portal="http://testserver/selecoes/inscricoes/",
        correcao={"convocacao_id": str(raiz.id), "assinatura": previa["assinatura"]},
    )
    return Convocacao.objects.get(convocacao_anterior=raiz)


def _chamar(edital, gestor, inscricao, **extra):
    convocar(
        edital,
        gestor,
        inscricao,
        idempotency_key=f"chamar-{inscricao.id}",
        vencimento=timezone.now() + TRES_DIAS,
        **extra,
    )
    return Convocacao.objects.get(inscricao=inscricao)


def test_a_frase_que_muda_depois_da_previa_recusa_a_correcao(montar, gestor):
    """A prévia abre com o Grupo 1 na fila; outra pessoa o convoca, e a apuração não muda."""
    edital, inscricoes = montar(grupos=UM_DE_CADA, habilitadas=(0, 1, 2))
    raiz = _chamar(edital, gestor, inscricoes[1], justifica_precedencia=True)
    velha = _previa(edital, raiz)
    assert ESGOTADO not in velha["fundamento"]
    _chamar(edital, gestor, inscricoes[0])

    with pytest.raises(DomainError) as erro:
        _corrigir(edital, gestor, raiz, velha, chave="previa-velha")
    assert erro.value.code == nomes.PREVIA_DA_CORRECAO_SUPERADA
    assert "quem ainda aguarda chamada" in erro.value.detail
    assert not Convocacao.objects.filter(convocacao_anterior=raiz).exists()

    nova = _previa(edital, raiz)
    assert (
        _corrigir(edital, gestor, raiz, nova, chave="previa-nova").fundamento
        == (nova["fundamento"])
    )


def test_sem_grupos_a_chamada_de_outra_pessoa_nao_derruba_a_previa(montar, gestor):
    """FR-10823: o mesmo intervalo, num Edital sem grupos, continua corrigindo."""
    edital, inscricoes = montar(habilitadas=(0, 1, 2))
    raiz = _chamar(edital, gestor, inscricoes[1], justifica_precedencia=True)
    previa = _previa(edital, raiz)
    _chamar(edital, gestor, inscricoes[0])

    assert (
        _corrigir(edital, gestor, raiz, previa, chave="sem-grupos").fundamento
        == (previa["fundamento"])
    )
