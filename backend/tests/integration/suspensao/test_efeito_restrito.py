"""O que a suspensão não toca, e o que ela deixa na trilha (194, FR-9663, FR-9664, FR-9682).

A suspensão é das inscrições: os demais atos do Edital seguem como antes, e o comunicado continua
sem efeito nenhum. O "não toca" dos demais atos se prende pela dependência — nenhum app desses atos
lê a suspensão —, porque um teste por ato provaria só os atos que alguém lembrou de testar.
"""

import ast
from pathlib import Path

import pytest
from django.utils import timezone

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.inscricoes.application import suspensao_atos as atos
from processo_seletivo.inscricoes.domain import suspensao as nomes
from processo_seletivo.inscricoes.domain.periodo import SUSPENSO, periodo_de_inscricoes
from processo_seletivo.inscricoes.models import RetomadaDasInscricoes
from processo_seletivo.publicacoes.application.selectors import effective_version
from tests.conftest import ator_institucional
from tests.fixtures.suspensao import MOTIVO, retomar, suspender

RAIZ = Path(__file__).resolve().parents[3] / "processo_seletivo"

# Os apps dos atos que a FR-9663 enumera: recurso, avaliação, convocação, resultado, agenda,
# avisos, validade e formalização. A avaliação lê a suspensão num ponto só, de propósito — o
# conjunto continua aberto (FR-9660) —, e por isso o guardião olha só o domínio dela. As
# coincidências entraram com a `QE-6`: a suspensão não fecha o envio do documento de identificação.
SEM_A_SUSPENSAO = (
    "recursos",
    "convocacao",
    "resultados",
    "agendamento",
    "avisos",
    "formalizacao",
    "matriculas",
    "avaliacoes/domain",
    "coincidencias",
)
MODULOS_DA_SUSPENSAO = (
    "processo_seletivo.inscricoes.application.suspensao",
    "processo_seletivo.inscricoes.application.suspensao_atos",
    "processo_seletivo.inscricoes.models.SuspensaoDasInscricoes",
)


def _importa_a_suspensao(arquivo):
    arvore = ast.parse(arquivo.read_text(encoding="utf-8"))
    for no in ast.walk(arvore):
        if isinstance(no, ast.ImportFrom) and no.module:
            nomes_importados = {f"{no.module}.{alias.name}" for alias in no.names} | {no.module}
            if nomes_importados & set(MODULOS_DA_SUSPENSAO):
                return True
        if isinstance(no, ast.Import) and any(
            alias.name in MODULOS_DA_SUSPENSAO for alias in no.names
        ):
            return True
    return False


def test_os_demais_atos_nao_leem_a_suspensao():
    """FR-9663: recurso, convocação, resultado, agenda, avisos, validade e formalização."""
    leitores = [
        str(arquivo.relative_to(RAIZ))
        for pasta in SEM_A_SUSPENSAO
        for arquivo in (RAIZ / pasta).rglob("*.py")
        if "migrations" not in arquivo.parts and _importa_a_suspensao(arquivo)
    ]
    assert leitores == []


@pytest.mark.django_db
def test_o_comunicado_publicado_na_suspensao_nao_retoma(selecao):
    """FR-9664: publicar um comunicado não suspende nem retoma."""
    from tests.integration.comunicados.conftest import publicar_comunicado

    suspender(selecao)
    publicar_comunicado(
        ator_institucional("carla.publicadora", "comunicado:elaborar", "comunicado:publicar"),
        selecao,
        titulo="As inscrições voltam em breve",
    )

    periodo = periodo_de_inscricoes(
        effective_version(edital_id=selecao.id).content,
        timezone.now(),
        suspensao=atos.suspensao_aberta(selecao.id),
    )
    assert periodo.estado == SUSPENSO
    assert not RetomadaDasInscricoes.objects.exists()


@pytest.mark.django_db
def test_cada_ato_deixa_na_trilha_o_motivo_e_o_alcance(selecao):
    """FR-9682: ator, ação, Edital, ato, instante, motivo e alcance."""
    suspensao = suspender(selecao)
    retomar(selecao)

    eventos = {
        evento.operation: evento
        for evento in RegistroAuditoria.objects.filter(
            operation__in=(nomes.SUSPENDER_INSCRICOES, nomes.RETOMAR_INSCRICOES)
        )
    }
    assert set(eventos) == {nomes.SUSPENDER_INSCRICOES, nomes.RETOMAR_INSCRICOES}
    for evento in eventos.values():
        assert evento.detalhe["edital"] == str(selecao.id)
        assert evento.detalhe["numero"] == 1
        assert evento.detalhe["motivo"]
        assert "avisos" in evento.detalhe and "rascunhos" in evento.detalhe
        assert evento.detalhe["desde"]
    assert eventos[nomes.SUSPENDER_INSCRICOES].detalhe["motivo"] == MOTIVO
    assert "inscricoesEnviadas" in eventos[nomes.SUSPENDER_INSCRICOES].detalhe
    assert str(eventos[nomes.SUSPENDER_INSCRICOES].aggregate_id) == suspensao["id"]
