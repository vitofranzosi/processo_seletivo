"""O reclassificado volta a ser chamável — e a chamada nova passa pela fila (019, `US4`).

**O beco que este arquivo prende.** O reclassificado vai para o fim da fila, chega a vez dele, e a
chamada precisa acontecer. Bloquear por "já tem convocação vigente" a tornava impossível; oferecer
a sucessão como saída era pior, porque sucessão pula as guardas de ordem — a única forma de chamá-lo
furaria a fila.

O que separa os dois casos é o **desfecho**: chamada sem desfecho está aguardando resposta, e a
segunda seria uma duplicata; chamada com desfecho está concluída, e a segunda é uma chamada nova.
"""

import pytest
from django.utils import timezone

from processo_seletivo.convocacao.application import selectors
from processo_seletivo.convocacao.application.desfechar import desfechar
from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.convocacao.models import Convocacao
from processo_seletivo.ocupacao.application.causar_faixa import causar_faixa_seguinte
from processo_seletivo.ocupacao.domain.apuracao import chave_da_inscricao
from processo_seletivo.publicacoes.domain.vocabulario_da_regra import (
    FORMA_POR_MENSAGEM_INDIVIDUAL,
)
from processo_seletivo.shared.api.problems import DomainError
from tests.fixtures.convocacao import (
    apurar,
    convocar,
    habilitar_na_etapa_governada,
    indeferir_na_etapa_governada,
    montar_o_69,
)
from tests.fixtures.corte import MARCO, regra
from tests.fixtures.edital import PROFILE_ID
from tests.fixtures.ocupacao import montar_cenario_da_ocupacao

pytestmark = pytest.mark.django_db(transaction=True)


def contexto(edital):
    return selectors.contexto_do_recorte(
        edital=edital, perfil_id=PROFILE_ID, marco_id=MARCO, lista_id=None
    )


def responder(edital, gestor, convocacao_id, especie, chave):
    return desfechar(
        actor=gestor,
        processo_id=edital.processo_id,
        convocacao_id=convocacao_id,
        especie=especie,
        fundamento="Não compareceu à chamada do item 7.2 do Edital 69/2026.",
        idempotency_key=chave,
        correlation_id="teste-convocacao-019",
    )


def test_o_reclassificado_e_chamavel_de_novo_sem_motivo_de_sucessao(cenario_do_77, gestor):
    """A chamada nova é uma chamada, e não a correção da anterior.

    O percurso é o que o 69/2026 descreve: a titular não comparece e é reclassificada; a suplente é
    chamada para a vaga e desiste; esgotada a lista, a reclassificada volta a ser chamável — e a
    convocação dela nasce **raiz**, sem sucessão, porque nada está sendo corrigido.
    """
    edital, _, _ = cenario_do_77
    inicio = contexto(edital)["fila"]
    reclassificada, titular, suplente = inicio[0], inicio[1], inicio[2]
    primeira = convocar(edital, gestor, reclassificada, idempotency_key="rc-1")
    responder(edital, gestor, primeira["id"], nomes.RECLASSIFICACAO, "rc-1-desfecho")
    # **A reclassificação exclui, e a apuração fica obsoleta**: emitir a seguinte é o passo que o
    # próprio sistema exige antes de qualquer chamada nova (`FR-266`).
    apurar(edital, gestor, chave="rc-apura-1", motivo="Reclassificação registrada")
    convocar(edital, gestor, titular, idempotency_key="rc-titular")
    chamada = convocar(
        edital, gestor, suplente, especie=nomes.SUPLENCIA, idempotency_key="rc-suplente"
    )
    responder(edital, gestor, chamada["id"], nomes.DESISTENCIA_EXPRESSA, "rc-suplente-desiste")
    apurar(edital, gestor, chave="rc-apura-2", motivo="Desistência da suplente")

    assert contexto(edital)["fila"] == [reclassificada], "esgotada a lista, ela é a próxima"

    segunda = convocar(edital, gestor, reclassificada, idempotency_key="rc-2")

    assert segunda["sucede"] is None, "é chamada nova, e não sucessora"
    assert Convocacao.objects.filter(inscricao_id=reclassificada, edital=edital).count() == 2


def test_a_chamada_aguardando_desfecho_continua_bloqueando(cenario_do_77, gestor):
    """A metade que a recusa existe para proteger: duas chamadas em aberto para a mesma pessoa."""
    edital, _, _ = cenario_do_77
    alguem = contexto(edital)["fila"][0]
    convocar(edital, gestor, alguem, idempotency_key="rc-aberta")

    with pytest.raises(DomainError) as erro:
        convocar(edital, gestor, alguem, idempotency_key="rc-duplicata")

    assert erro.value.code == nomes.CONVOCACAO_VIGENTE_EXISTENTE


def test_o_reclassificado_ainda_nao_fura_a_fila(cenario_do_77, gestor):
    """`reclassificado_antes_do_esgotamento` continua valendo para a chamada nova.

    **É a garantia que a saída pela sucessão destruía**: chamada nova passa pelas guardas de ordem;
    sucessão não passa, porque corrige um ato já praticado.
    """
    edital, _, _ = cenario_do_77
    inicio = contexto(edital)["fila"]
    reclassificado = inicio[0]
    primeira = convocar(edital, gestor, reclassificado, idempotency_key="rf-1")
    responder(edital, gestor, primeira["id"], nomes.RECLASSIFICACAO, "rf-1-desfecho")
    apurar(edital, gestor, chave="rf-apura", motivo="Reclassificação registrada")

    with pytest.raises(DomainError) as erro:
        convocar(edital, gestor, reclassificado, idempotency_key="rf-2")

    assert erro.value.code == nomes.RECLASSIFICADO_ANTES_DO_ESGOTAMENTO


# --- Quem a ordem ainda traz além da faixa (FR-283, emendada em 26/12/2026) ---------------------


@pytest.fixture
def cenario_do_69(db, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    return montar_o_69(gestor, api_client, manager_headers, process_payload)


def chamar_e_responder(edital, gestor, inscricao, desfecho, chave):
    chamada = convocar(edital, gestor, inscricao, idempotency_key=chave)
    responder(edital, gestor, chamada["id"], desfecho, f"{chave}-desfecho")
    apurar(edital, gestor, chave=f"{chave}-apura", motivo="Desfecho registrado")


def pedir_a_faixa_seguinte(edital, gestor, chave):
    causar_faixa_seguinte(
        actor=gestor,
        processo_id=edital.processo_id,
        edital=edital,
        perfil_id=PROFILE_ID,
        marco_id=MARCO,
        idempotency_key=chave,
        correlation_id="teste-convocacao-019",
    )
    apurar(edital, gestor, chave=f"{chave}-apura", motivo="Faixa seguinte emitida")


def test_o_reclassificado_espera_quem_a_faixa_ainda_nao_alcancou(cenario_do_69, gestor):
    """Sem suplente declarado, a fila só tinha o reclassificado, e ele era chamado de novo com os
    demais classificados ainda à espera. Agora a vez é da faixa seguinte, até a ordem acabar."""
    edital = cenario_do_69
    [reclassificada] = contexto(edital)["fila"]
    chamar_e_responder(edital, gestor, reclassificada, nomes.RECLASSIFICACAO, "r69-1")

    leitura = selectors.leitura_do_recorte(
        edital=edital, perfil_id=PROFILE_ID, marco_id=MARCO, lista_id=None
    )
    assert leitura["fila"] == []
    assert leitura["esgotou"], "é o que faz o Centro oferecer a faixa seguinte"
    assert len(leitura["alemDaFaixa"]) == 2
    with pytest.raises(DomainError) as erro:
        convocar(edital, gestor, reclassificada, idempotency_key="r69-antes-da-vez")
    assert erro.value.code == nomes.LISTA_ALCANCADA_ESGOTADA

    for numero in (2, 3):
        pedir_a_faixa_seguinte(edital, gestor, f"r69-faixa-{numero}")
        suplente = contexto(edital)["fila"][0]
        assert suplente != reclassificada
        chamar_e_responder(edital, gestor, suplente, nomes.DESISTENCIA_EXPRESSA, f"r69-{numero}")

    assert contexto(edital)["fila"] == [reclassificada], "a ordem acabou, e a vez volta a ela"
    convocar(edital, gestor, reclassificada, idempotency_key="r69-de-novo")


def test_sem_continuacao_o_reclassificado_volta_ao_fim_da_faixa(
    db, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos
):
    """O Edital que não admite faixa seguinte não tem quem mais esperar: nada muda nele."""
    edital, _, _ = montar_cenario_da_ocupacao(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        prefixo="reclassifica-sem-continuacao",
        geral=1,
        cut=regra(targetCount=1, governedStage="NONE"),
        forma=FORMA_POR_MENSAGEM_INDIVIDUAL,
    )
    apurar(edital, gestor, chave="rsc-apura")
    [reclassificada] = contexto(edital)["fila"]
    chamar_e_responder(edital, gestor, reclassificada, nomes.RECLASSIFICACAO, "rsc-1")

    assert contexto(edital)["fila"] == [reclassificada]


def test_eliminado_na_etapa_governada_nao_segura_a_vez(
    db, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos
):
    """Quem a faixa seguinte traria já eliminado não seria chamado: esperá-lo prenderia a vaga."""
    edital, _, inscricoes = montar_cenario_da_ocupacao(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        prefixo="reclassifica-eliminado",
        geral=1,
        cut=regra(targetCount=1, continuation="ALLOWED"),
        forma=FORMA_POR_MENSAGEM_INDIVIDUAL,
    )
    habilitar_na_etapa_governada(edital, inscricoes[:1])
    indeferir_na_etapa_governada(edital, inscricoes[1:3])
    apurar(edital, gestor, chave="rel-apura")
    [reclassificada] = contexto(edital)["fila"]
    chamar_e_responder(edital, gestor, reclassificada, nomes.RECLASSIFICACAO, "rel-1")

    assert contexto(edital)["fila"] == [reclassificada]


@pytest.mark.parametrize("aceita", [True, False])
def test_so_com_quem_aceitou_por_outra_lista_a_leitura_diz_que_esgotou(
    cenario_do_69, gestor, monkeypatch, aceita
):
    """Ele não pode ser chamado por aqui (223), e a tela mandava chamá-lo sem oferecer a faixa. A
    chamada ainda aberta na outra lista continua se decidindo lá, antes."""
    from processo_seletivo.convocacao.application import noutra_lista

    edital = cenario_do_69
    [reclassificada] = contexto(edital)["fila"]
    chamar_e_responder(edital, gestor, reclassificada, nomes.RECLASSIFICACAO, "r69-1")
    pedir_a_faixa_seguinte(edital, gestor, "r69-faixa-2")
    [segunda] = contexto(edital)["fila"]
    chamada = noutra_lista.NoutraLista(lista="Outra lista", aceita=aceita, desde=timezone.now())
    monkeypatch.setattr(
        noutra_lista, "do_recorte", lambda **_: {chave_da_inscricao(segunda): chamada}
    )

    leitura = selectors.leitura_do_recorte(
        edital=edital, perfil_id=PROFILE_ID, marco_id=MARCO, lista_id=None
    )

    assert [pessoa["id"] for pessoa in leitura["fila"]] == [segunda]
    assert leitura["esgotou"] is aceita


def test_o_reabilitado_que_foi_reclassificado_vai_para_o_fim(cenario_do_77, gestor, monkeypatch):
    """O recurso devolveu a vez, e ela já foi dada. À frente, os dois se travavam: ele, por não ser
    o último; os demais, por haver reabilitado na frente."""
    edital, _, _ = cenario_do_77
    primeira = contexto(edital)["fila"][0]
    monkeypatch.setattr(selectors, "reabilitados_por_deferimento", lambda **_: {primeira})
    chamar_e_responder(edital, gestor, primeira, nomes.RECLASSIFICACAO, "rr-1")

    fila = contexto(edital)["fila"]

    assert fila[-1] == primeira and len(fila) > 1
    convocar(edital, gestor, fila[0], idempotency_key="rr-2")
