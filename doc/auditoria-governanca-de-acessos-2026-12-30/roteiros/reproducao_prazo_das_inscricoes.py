"""O prazo de recurso contra a análise das inscrições não impede encerrar o Edital (30/12/2026).

Reprodução, e não teste do produto. Rode de `backend/`:
`cp` para `tests/integration/divulgacao/` e `pytest`.
"""

import pytest

from processo_seletivo.processos.application.finalizacao import close_edital
from processo_seletivo.recursos.models import Recurso
from processo_seletivo.seguranca.domain import Actor
from tests.fixtures.inscricoes_publicadas import evento_de_recurso, publicar
from tests.integration.divulgacao.test_jornada_das_inscricoes import analisado, recorrer  # noqa: F401

pytestmark = pytest.mark.django_db(transaction=True)


def test_encerra_com_o_prazo_aberto_e_a_pessoa_recorre_depois(analisado):  # noqa: F811
    edital = analisado["edital"]
    preliminar = publicar(
        analisado, "PRELIMINAR", prazo=evento_de_recurso(analisado["seed"]), chave="preliminar"
    )
    assert preliminar.admite_recurso
    edital.refresh_from_db()
    close_edital(
        actor=Actor("gabi", "cefor", frozenset({"edital:encerrar"})),
        edital_id=edital.id,
        expected_revision=edital.revision,
        reason="Conclusão",
        idempotency_key="encerrar-prazo-inscricoes",
        correlation_id="encerramento",
    )
    edital.refresh_from_db()
    assert edital.status == "ENCERRADO"
    recorrer(analisado, analisado["inscricoes"][1])
    assert Recurso.objects.count() == 1
