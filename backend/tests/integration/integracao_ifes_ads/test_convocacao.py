"""Convocação e desfecho completam o funil (210, US3; FR-11404, FR-11405, FR-11411).

**Transacional**, como os cenários da convocação de onde vêm: eles emitem apuração e comunicação
dentro de comandos que confirmam a própria transação.
"""

import pytest

from processo_seletivo.convocacao.application.desfechar import desfechar
from processo_seletivo.convocacao.domain import nomes as convocacao
from processo_seletivo.convocacao.models import Convocacao, DesfechoDaConvocacao
from processo_seletivo.integracao_ifes_ads.application.envio import enviar_eventos
from processo_seletivo.integracao_ifes_ads.domain import nomes
from tests.fixtures.convocacao import montar_cenario_da_convocacao
from tests.fixtures.formalizacao import montar_cenario_da_formalizacao

pytestmark = [pytest.mark.integration, pytest.mark.django_db(transaction=True)]


def _por_tipo(servidor, tipo):
    return [corpo for corpo in servidor.recebidos if corpo["tipo"] == tipo]


def test_convocacao_aceite_e_desistencia_depois_do_aceite(
    ligada, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos
):
    cenario = montar_cenario_da_formalizacao(
        gestor, api_client, manager_headers, process_payload, aptas=1
    )
    [(inscricao, chamada)] = cenario.aptas
    aceite = DesfechoDaConvocacao.objects.get(convocacao=chamada)
    desfechar(
        actor=gestor,
        processo_id=cenario.edital.processo_id,
        convocacao_id=chamada.id,
        especie=convocacao.DESISTENCIA_EXPRESSA,
        fundamento="Carta entregue pela pessoa.",
        idempotency_key="210-desistencia",
        correlation_id="teste-210",
        depois_do_aceite=True,
    )
    desistencia = DesfechoDaConvocacao.objects.get(desfecho_anterior=aceite)

    resumo = enviar_eventos()

    assert not resumo.alertas
    [convocada] = _por_tipo(ligada, nomes.CONVOCADA)
    assert convocada["inscricao"] == {"id": str(inscricao.id)}
    assert convocada["convocacao"] == {"id": str(chamada.id)}
    desfechos = _por_tipo(ligada, nomes.DESFECHO_DA_CONVOCACAO)
    assert [d["desfecho"] for d in desfechos] == [
        {
            "id": str(aceite.id),
            "convocacao_id": str(chamada.id),
            "desfecho_anterior_id": None,
            "resultado": "ocupou_vaga",
            "motivo": "aceite",
        },
        {
            "id": str(desistencia.id),
            "convocacao_id": str(chamada.id),
            "desfecho_anterior_id": str(aceite.id),
            "resultado": "nao_ocupou_vaga",
            "motivo": "desistencia",
        },
    ]
    for corpo in (convocada, *desfechos):
        assert "candidato" not in corpo, "convocação e desfecho vão sem dado pessoal"
        assert set(corpo) <= {
            "versao",
            "id_evento",
            "tipo",
            "ocorrido_em",
            "inscricao",
            "convocacao",
            "desfecho",
        }
    tipos = ligada.tipos()
    assert tipos.index(nomes.CONVOCADA) < tipos.index(nomes.DESFECHO_DA_CONVOCACAO)


def test_a_correcao_da_convocacao_nao_gera_convocada_e_o_desfecho_dela_gera(
    ligada, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos
):
    from tests.integration.convocacao.test_correcao_da_convocacao import chamar, corrigir

    edital, _, _ = montar_cenario_da_convocacao(
        gestor, api_client, manager_headers, process_payload, prefixo="ifes-ads-210"
    )
    raiz = chamar(edital, gestor)
    corrigida = Convocacao.objects.get(id=corrigir(edital, gestor, raiz)["convocacao"]["id"])
    assert corrigida.convocacao_anterior_id == raiz.id

    enviar_eventos()

    convocadas = _por_tipo(ligada, nomes.CONVOCADA)
    assert [c["convocacao"]["id"] for c in convocadas] == [str(raiz.id)]


def test_a_convocacao_para_regularizar_nao_gera_convocada(
    ligada, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos
):
    from tests.fixtures.convocacao import convocar

    edital, _, inscricoes = montar_cenario_da_convocacao(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        prefixo="ifes-ads-210-reg",
        indeferidas=(0,),
    )
    declarado = convocar(
        edital,
        gestor,
        inscricoes[0],
        especie=convocacao.PARA_REGULARIZAR,
        idempotency_key="210-regularizar",
    )
    regularizar = Convocacao.objects.get(id=declarado["id"])
    assert regularizar.especie == convocacao.PARA_REGULARIZAR

    enviar_eventos()

    assert str(regularizar.id) not in {
        c["convocacao"]["id"] for c in _por_tipo(ligada, nomes.CONVOCADA)
    }
