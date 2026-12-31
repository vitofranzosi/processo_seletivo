"""O recurso decidido depois do fim se cumpre? (frente do encerramento, 30/12/2026)

Não é teste do produto: é a reprodução. Um Edital encerra com o resultado por divulgar; divulgado
depois, abre prazo; a pessoa eliminada recorre e o recurso é admitido. Daí o caso se divide: com o
Processo ainda ativo, ou já encerrado. Tudo pelos comandos. Para rodar, copie para
`backend/tests/integration/processos/`.
"""

from decimal import Decimal

import pytest

from processo_seletivo.portal.identidade import IdentidadeDoCandidato
from processo_seletivo.processos.application import pendencias_do_edital
from processo_seletivo.processos.application.finalizacao import close_edital, close_process
from processo_seletivo.processos.models import ProcessoSeletivo
from processo_seletivo.recursos.application.admitir import admitir
from processo_seletivo.recursos.application.interpor import interpor
from processo_seletivo.recursos.application.julgar import julgar
from processo_seletivo.recursos.models import DecisaoRecurso
from processo_seletivo.resultados.models import ResultadoEtapa
from processo_seletivo.seguranca.domain import Actor
from processo_seletivo.shared.api.problems import DomainError
from tests.fixtures.divulgacao import emitir, montar_marco, pontuar, publicar_o_ato
from tests.fixtures.edital import cabe_recurso
from tests.fixtures.mesa import concluir_como, distribuir_para
from tests.fixtures.recursos_us4 import assinatura_de, julgador
from tests.integration.resultados.test_reavaliacao import (
    _segundo_avaliador,
    consolidar_a_inscricao,
)

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

GESTORA = Actor("gabi", "cefor", frozenset({"edital:encerrar", "processo:encerrar"}))
ESPECIE = DecisaoRecurso.Especie


def _encerrar(comando, alvo, chave, **ids):
    alvo.refresh_from_db()
    comando(
        actor=GESTORA,
        expected_revision=alvo.revision,
        reason="Conclusão",
        idempotency_key=chave,
        correlation_id="encerramento",
        **ids,
    )


@pytest.fixture(params=["PROCESSO_ATIVO", "PROCESSO_ENCERRADO"])
def recurso_tardio(request, gestor, api_client, manager_headers, process_payload):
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
    etapa = cenario["etapa"]
    cenario["inscricoes"] = pontuar(
        cenario, gestor, ["55.0000", "90.0000"], primeiro=771, sufixo="77", etapa=etapa
    )
    # A segunda avaliadora entra antes de tudo terminar: o que se mede é cumprir, e não alocar.
    outra = _segundo_avaliador(cenario)
    cenario["ato"] = emitir(cenario, gestor, chave="emitir-tardio-77")
    edital = cenario["edital"]
    _encerrar(close_edital, edital, "encerrar-edital-tardio", edital_id=edital.id)
    publicar_o_ato(cenario, chave="publicar-tardio-77", ato=cenario["ato"])
    inscricao = cenario["inscricoes"][0]
    superado = ResultadoEtapa.vigentes.get(inscricao=inscricao, etapa_id=etapa)
    recurso = interpor(
        identidade=IdentidadeDoCandidato(
            inscricao.identity_subject, inscricao.nome, inscricao.cpf_normalizado, "c@ex.br"
        ),
        inscricao=inscricao,
        resultado=superado,
        fundamentacao="A prova entregue não foi considerada.",
        assinatura_do_objeto=str(superado.pk),
        idempotency_key="interpor-tardio-77",
    )
    if request.param == "PROCESSO_ENCERRADO":
        processo = ProcessoSeletivo.objects.get(pk=edital.processo_id)
        _encerrar(close_process, processo, "encerrar-proc-tardio", processo_id=processo.id)
    admitir(
        actor=julgador(),
        recurso_id=recurso.id,
        admitido=True,
        motivo="Tempestivo.",
        assinatura_do_estado=assinatura_de(recurso),
        idempotency_key="admitir-tardio-77",
    )
    return {
        "cenario": cenario,
        "recurso": recurso,
        "superado": superado,
        "inscricao": inscricao,
        "outra": outra,
        "ativo": request.param == "PROCESSO_ATIVO",
    }


def _decidir(caso, especie, **extra):
    return julgar(
        actor=julgador(),
        recurso_id=caso["recurso"].id,
        especie=especie,
        motivacao="Decisão da reprodução.",
        idempotency_key="julgar-tardio-000077",
        **extra,
    )


def _recusa_ou_passa(ativo, ato):
    """Com o Processo ativo o ato passa; encerrado, o domínio recusa com `invalid_state`."""
    if ativo:
        return ato()
    with pytest.raises(DomainError) as recusa:
        ato()
    assert recusa.value.code == "invalid_state"
    return None


def test_indeferido(recurso_tardio):
    _, sucessor = _decidir(recurso_tardio, ESPECIE.INDEFERIDO)
    assert sucessor is None  # nada a cumprir, em nenhum dos dois estados


def test_correcao_fixada_muda_a_nota_e_a_ordem_nao(recurso_tardio, gestor):
    """A nota muda no próprio ato. A classificação e a publicação é que precisam ser refeitas."""
    caso = recurso_tardio
    _, sucessor = _decidir(
        caso,
        ESPECIE.CORRECAO_FIXADA,
        etapa_id=caso["cenario"]["etapa"],
        pontuacao=Decimal("95.0000"),
        assinatura_do_resultado=str(caso["superado"].id),
    )
    assert sucessor.pontuacao == Decimal("95.0000")
    _recusa_ou_passa(
        caso["ativo"], lambda: emitir(caso["cenario"], gestor, chave="reemitir-tardio-77")
    )


def test_reavaliacao_determinada(recurso_tardio, gestor):
    caso, cenario = recurso_tardio, recurso_tardio["cenario"]
    _decidir(
        caso,
        ESPECIE.REAVALIACAO_DETERMINADA,
        etapa_id=cenario["etapa"],
        assinatura_do_resultado=str(caso["superado"].id),
    )

    def cumprir():
        distribuir_para(cenario, gestor, [caso["outra"]], [caso["inscricao"]], chave="lote-tardio")
        concluir_como(cenario, caso["outra"], caso["inscricao"], pontuacao="88.0000")
        assert consolidar_a_inscricao(caso, chave="consolidar-tardio-77")["feitas"] == 1
        emitir(cenario, gestor, chave="reemitir-reav-tardio-77")

    _recusa_ou_passa(caso["ativo"], cumprir)
    # A régua do próprio GPS já enxerga a obrigação; quem não pergunta é o encerramento do Processo.
    if not caso["ativo"]:
        from django.utils import timezone

        tipos = {
            s.tipo for s in pendencias_do_edital.impedimentos(cenario["edital"], agora=timezone.now())
        }
        assert pendencias_do_edital.REAVALIACAO_PENDENTE in tipos


def test_providencia_a_jusante(recurso_tardio, gestor):
    caso = recurso_tardio
    decisao, _ = _decidir(caso, ESPECIE.PROVIDENCIA_A_JUSANTE)
    _recusa_ou_passa(
        caso["ativo"],
        lambda: emitir(
            caso["cenario"], gestor, chave="reemitir-prov-tardio-77", decisoes=(decisao.id,)
        ),
    )
