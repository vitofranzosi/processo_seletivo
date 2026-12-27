"""Ninguém é chamado além das vagas quando a faixa cresce depois da apuração (019, FR-4547).

**O defeito que este arquivo prende chamou cinco pessoas para três vagas**, na simulação dos modelos
de Edital de 27/12/2026. Surge uma vaga, a apuração diz que ela falta, e a faixa seguinte alcança a
próxima pessoa. A partir daí ela é titular pela contagem, e a chamada dela não era descontada. Mas a
apuração vigente, emitida antes da faixa, continuava dizendo que faltava uma vaga: o Centro mandava
pedir outra faixa, e a segunda chamada saía para a mesma vaga.
"""

import pytest

from processo_seletivo.convocacao.application import selectors
from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.convocacao.models import Convocacao
from processo_seletivo.interface.conducao_da_convocacao import vagas_sem_chamada
from processo_seletivo.ocupacao.application.causar_faixa import causar_faixa_seguinte
from processo_seletivo.shared.api.problems import DomainError
from tests.fixtures.convocacao import convocar, montar_cenario_da_convocacao, montar_o_69
from tests.fixtures.corte import MARCO, regra
from tests.fixtures.edital import PROFILE_ID
from tests.integration.convocacao.test_reclassificacao_integrada import responder
from tests.integration.ocupacao.test_acrescimo import acrescentar

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def cenario_do_tmd(db, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    """Uma vaga e cadastro de reserva, corte sem suplente e sem Etapa depois: o desenho do TMD."""
    return montar_o_69(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        prefixo="alem-das-vagas",
        reserva="UNLIMITED",
    )


def recorte(edital):
    return {"edital": edital, "perfil_id": PROFILE_ID, "marco_id": MARCO, "lista_id": None}


def pedir_a_faixa_seguinte(edital, gestor, chave):
    """Só o ato da tela, **sem apurar depois**: é entre os dois que o defeito aparecia."""
    causar_faixa_seguinte(
        actor=gestor,
        processo_id=edital.processo_id,
        edital=edital,
        perfil_id=PROFILE_ID,
        marco_id=MARCO,
        idempotency_key=chave,
        correlation_id="teste-alem-das-vagas",
    )


def fila(edital):
    return selectors.contexto_do_recorte(**recorte(edital))["fila"]


def sem_chamada(edital):
    return vagas_sem_chamada(selectors.leitura_do_recorte(**recorte(edital)))


def test_a_vaga_que_surge_com_todos_aceitos_chama_uma_pessoa_so(cenario_do_tmd, gestor):
    """Todos aceitam, surge uma vaga, e a faixa seguinte é pedida duas vezes."""
    edital = cenario_do_tmd
    primeira = convocar(edital, gestor, fila(edital)[0], idempotency_key="alem-1")
    responder(edital, gestor, primeira["id"], nomes.ACEITE, "alem-1-aceite")
    acrescentar(edital, gestor, chave="alem-vaga")
    pedir_a_faixa_seguinte(edital, gestor, "alem-faixa-1")

    convocar(edital, gestor, fila(edital)[0], idempotency_key="alem-2")

    assert sem_chamada(edital) == 0, "a vaga nova já tem uma chamada em aberto"
    pedir_a_faixa_seguinte(edital, gestor, "alem-faixa-2")
    with pytest.raises(DomainError) as erro:
        convocar(edital, gestor, fila(edital)[0], idempotency_key="alem-3")
    assert erro.value.code == nomes.SEM_DEFICIT
    assert Convocacao.objects.filter(edital=edital).count() == 2


def test_a_vaga_de_quem_a_faixa_acabou_de_alcancar_espera_a_chamada_dela(cenario_do_tmd, gestor):
    """Duas faixas antes de chamar: a vaga é da primeira que elas alcançaram, e só dela."""
    edital = cenario_do_tmd
    primeira = convocar(edital, gestor, fila(edital)[0], idempotency_key="alem-1")
    responder(edital, gestor, primeira["id"], nomes.ACEITE, "alem-1-aceite")
    acrescentar(edital, gestor, chave="alem-vaga")
    pedir_a_faixa_seguinte(edital, gestor, "alem-faixa-1")
    pedir_a_faixa_seguinte(edital, gestor, "alem-faixa-2")
    titular, outra = fila(edital)

    with pytest.raises(DomainError) as erro:
        convocar(
            edital,
            gestor,
            outra,
            idempotency_key="alem-fora-da-vez",
            justifica_precedencia=True,
        )
    assert erro.value.code == nomes.SEM_DEFICIT

    convocar(edital, gestor, titular, idempotency_key="alem-2")


def test_a_desistencia_devolve_a_vaga_e_a_proxima_e_chamada(cenario_do_tmd, gestor):
    """A trava segura a segunda chamada, e não a vaga: quem desiste a libera."""
    edital = cenario_do_tmd
    primeira = convocar(edital, gestor, fila(edital)[0], idempotency_key="alem-1")
    responder(edital, gestor, primeira["id"], nomes.ACEITE, "alem-1-aceite")
    acrescentar(edital, gestor, chave="alem-vaga")
    pedir_a_faixa_seguinte(edital, gestor, "alem-faixa-1")
    segunda = convocar(edital, gestor, fila(edital)[0], idempotency_key="alem-2")
    responder(edital, gestor, segunda["id"], nomes.DESISTENCIA_EXPRESSA, "alem-2-desiste")

    assert sem_chamada(edital) == 1
    pedir_a_faixa_seguinte(edital, gestor, "alem-faixa-2")
    convocar(edital, gestor, fila(edital)[0], idempotency_key="alem-3")

    assert sem_chamada(edital) == 0


def test_com_etapa_depois_do_corte_a_habilitada_nova_tambem_cobre_a_vaga(
    gestor, api_client, manager_headers, process_payload, raiz_de_arquivos
):
    """Três vagas e faixa de dois: a terceira pessoa entra depois da apuração, habilitada, e cobre a
    vaga que falta."""
    edital, _, _ = montar_cenario_da_convocacao(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        prefixo="alem-com-etapa",
        cut=regra(continuation="ALLOWED"),
    )
    pedir_a_faixa_seguinte(edital, gestor, "alem-faixa-1")
    for n in range(3):
        convocar(edital, gestor, fila(edital)[0], idempotency_key=f"alem-{n}")

    assert sem_chamada(edital) == 0
