"""O que ainda se faz depois do estado final, pelo fluxo de hoje (auditoria de 30/12/2026).

Não é teste do produto: é a reprodução pedida na segunda rodada da auditoria de governança. Tudo
aqui passa pelos comandos — publicar, interpor, admitir, julgar, encerrar e cancelar —, sem gravar
estado por fora. Fica em `doc/auditoria-governanca-de-acessos-2026-12-30/roteiros/`; para rodar,
copie para `backend/tests/integration/processos/`.
"""

import pytest

from processo_seletivo.portal.identidade import IdentidadeDoCandidato
from processo_seletivo.processos.application.finalizacao import (
    cancel_edital,
    close_edital,
    close_process,
)
from processo_seletivo.processos.models import Edital, ProcessoSeletivo
from processo_seletivo.publicacoes.models_retificacao import VersaoConsolidada
from processo_seletivo.recursos.application.admitir import admitir
from processo_seletivo.recursos.application.interpor import interpor
from processo_seletivo.recursos.application.julgar import julgar
from processo_seletivo.recursos.models import DecisaoRecurso
from processo_seletivo.resultados.models import ResultadoEtapa
from processo_seletivo.seguranca.domain import Actor
from processo_seletivo.shared.api.problems import DomainError
from tests.fixtures.divulgacao import emitir, montar_marco, pontuar, publicar_o_ato
from tests.fixtures.edital import cabe_recurso
from tests.fixtures.publicacao import create_retification
from tests.fixtures.recursos_us4 import assinatura_de, cenario_julgavel, julgador

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

GESTORA = Actor(
    "gabi", "cefor", frozenset({"edital:encerrar", "edital:cancelar", "processo:encerrar"})
)


def _ato_do_edital(comando, edital, chave):
    edital.refresh_from_db()
    return comando(
        actor=GESTORA,
        edital_id=edital.id,
        expected_revision=edital.revision,
        reason="Auditoria de governança",
        idempotency_key=chave,
        correlation_id="auditoria-governanca",
    )


def _encerrar_o_processo(edital):
    processo = ProcessoSeletivo.objects.get(pk=edital.processo_id)
    close_process(
        actor=GESTORA,
        processo_id=processo.id,
        expected_revision=processo.revision,
        reason="Auditoria de governança",
        idempotency_key="encerrar-processo-auditoria-01",
        correlation_id="auditoria-governanca",
    )
    processo.refresh_from_db()
    return processo


def _julgar(recurso, chave):
    return julgar(
        actor=julgador(),
        recurso_id=recurso.id,
        especie=DecisaoRecurso.Especie.INDEFERIDO,
        motivacao="Sem razão.",
        idempotency_key=chave,
    )


def test_processo_encerrado_com_recurso_pendente_pela_via_do_cancelamento(
    gestor, api_client, manager_headers, process_payload
):
    """Encerrar o Edital é recusado; cancelá-lo, não. E o Processo encerra sem olhar o recurso."""
    peca = cenario_julgavel(
        gestor, api_client, manager_headers, process_payload, seed=141, codigo="1141"
    )
    edital, recurso = peca["cenario"]["edital"], peca["recurso"]

    with pytest.raises(DomainError) as recusa:
        _ato_do_edital(close_edital, edital, "encerrar-auditoria-000001")
    assert recusa.value.code == "pendencias_impeditivas"
    assert "1 recurso aguarda decisão" in recusa.value.detail

    _ato_do_edital(cancel_edital, edital, "cancelar-auditoria-000001")
    processo = _encerrar_o_processo(edital)
    edital.refresh_from_db()
    assert (edital.status, processo.status) == ("CANCELADO", "ENCERRADO")
    assert not DecisaoRecurso.objects.filter(recurso=recurso).exists()

    # O recurso continua julgável, com o Processo encerrado.
    _julgar(recurso, "julgar-depois-do-fim-0001")
    assert DecisaoRecurso.objects.filter(recurso=recurso).count() == 1


def test_encerramento_regular_e_recurso_que_chega_depois(
    gestor, api_client, manager_headers, process_payload
):
    """O Edital encerra com o resultado por divulgar; divulgado depois, abre prazo, e a pessoa recorre.

    É o encerramento regular (ENCERRADO, e não cancelado), sem nada gravado por fora.
    """
    cenario = montar_marco(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        seed=77,
        codigo="1177",
        regra_da_etapa={"minimumScore": "60.0000", "eliminatory": True},
        janela_recursal=cabe_recurso(),
    )
    cenario["inscricoes"] = pontuar(
        cenario, gestor, ["55.0000", "90.0000"], primeiro=771, sufixo="77", etapa=cenario["etapa"]
    )
    cenario["ato"] = emitir(cenario, gestor, marco=cenario["marco"], chave="emitir-auditoria-77")
    edital = cenario["edital"]

    # 1. O Edital encerra: resultado emitido e não divulgado só adverte.
    _ato_do_edital(close_edital, edital, "encerrar-auditoria-000077")
    edital.refresh_from_db()
    assert edital.status == Edital.Status.ENCERRADO

    # 2. O resultado é divulgado depois do encerramento, e o prazo de recurso abre.
    publicar_o_ato(cenario, chave="publicar-auditoria-77", ato=cenario["ato"])

    # 3. A pessoa eliminada recorre, dentro do prazo, com o Edital encerrado.
    inscricao = cenario["inscricoes"][0]
    superado = ResultadoEtapa.vigentes.get(inscricao=inscricao, etapa_id=cenario["etapa"])
    recurso = interpor(
        identidade=IdentidadeDoCandidato(
            inscricao.identity_subject, inscricao.nome, inscricao.cpf_normalizado, "c@ex.br"
        ),
        inscricao=inscricao,
        resultado=superado,
        fundamentacao="A prova entregue não foi considerada.",
        assinatura_do_objeto=str(superado.pk),
        idempotency_key="interpor-auditoria-77",
    )

    # 4. O Processo encerra, com o recurso sem juízo nem decisão.
    processo = _encerrar_o_processo(edital)
    assert processo.status == ProcessoSeletivo.Status.ENCERRADO

    # 5. E ainda se admite e se julga.
    admitir(
        actor=julgador(),
        recurso_id=recurso.id,
        admitido=True,
        motivo="Tempestivo.",
        assinatura_do_estado=assinatura_de(recurso),
        idempotency_key="admitir-auditoria-77",
    )
    _julgar(recurso, "julgar-auditoria-000077")
    assert DecisaoRecurso.objects.filter(recurso=recurso).count() == 1


def test_edital_encerrado_nao_se_retifica(gestor, api_client, manager_headers, process_payload):
    """A outra metade da frase da `196`: desde 01/11, Edital em estado final não ganha Retificação."""
    cenario = montar_marco(
        gestor, api_client, manager_headers, process_payload, seed=78, codigo="1178"
    )
    edital = cenario["edital"]
    _ato_do_edital(close_edital, edital, "encerrar-auditoria-000078")
    assert VersaoConsolidada.objects.filter(edital=edital).exists()

    recusada = create_retification(
        api_client,
        edital,
        [{"targetPath": "/title", "operation": "REPLACE", "newValue": "Outro título"}],
        esperar=409,
    )

    assert recusada["code"] == "invalid_state"
