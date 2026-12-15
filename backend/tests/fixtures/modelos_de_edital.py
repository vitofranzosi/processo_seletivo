"""Apoio comum aos testes da biblioteca de Modelos de Edital (188).

**A base é a origem rica do `023`**: sorteio, Modalidade com Regra Normativa, desempate por Etapa e
por fato, corte que governa Etapa e anexo vinculado a documento. É a que exercita as quatro
referências que a gravação não confere, e o modelo usa a mesma cópia — uma base pobre não provaria
nada. Os nomes são próprios (`base_rica`, `vazio_do_cefor`) para não sombrear os do `023` nos
diretórios em que os dois convivem.
"""

import pytest

from processo_seletivo.editais.application import modelos as servico
from processo_seletivo.processos.models import Edital
from tests.conftest import ator_institucional
from tests.fixtures.autoridades import registrar_unidade
from tests.fixtures.legado import publicar_como_acervo


def _criar_edital(api_client, escopo, codigo, numero, chave):
    criado = api_client.post(
        "/api/v1/admin/processos",
        {
            "institutionalCode": codigo,
            "title": f"Processo {codigo}",
            "firstEdital": {"number": numero, "year": 2027, "title": f"Edital {numero}/2027"},
        },
        format="json",
        HTTP_AUTHORIZATION=f"Bearer gestor-x|{escopo}|processo:criar,processo:ativar,edital:criar",
        HTTP_IDEMPOTENCY_KEY=chave,
        HTTP_X_CORRELATION_ID="188",
    )
    assert criado.status_code == 201, criado.content
    return Edital.objects.get(processo_id=criado.json()["id"])


@pytest.fixture
def base_rica(db, api_client, manager_headers, process_payload):
    """Edital publicado no Cefor, rico, com um Anexo que um requisito usa."""
    from tests.integration.editais.test_reaproveitamento import (
        _vincular_anexo_e_fechar_cronograma,
        rascunho_rico,
    )

    return publicar_como_acervo(
        api_client,
        manager_headers,
        process_payload,
        draft=rascunho_rico(),
        anexos=1,
        antes_de_submeter=_vincular_anexo_e_fechar_cronograma,
    )


@pytest.fixture
def vazio_do_cefor(db, api_client, base_rica):
    return _criar_edital(api_client, "cefor", "PS-2027-188", "88", "vazio-do-cefor-0001")


@pytest.fixture
def curadora():
    return ator_institucional("curadora", "modelo:curar", escopo="institucional")


@pytest.fixture
def campus(db, api_client):
    """Um Edital vazio na Unidade `campus-a` e quem o elabora."""
    registrar_unidade("campus-a", sigla="Campus A")
    edital = _criar_edital(api_client, "campus-a", "CA-2027-01", "5", "campus-a-processo-0001")
    return edital, ator_institucional("elaboradora-a", "edital:elaborar", escopo="campus-a")


def disponibilizar(curadora, base, *, nome="Ingresso por sorteio", chave="disp-0001"):
    return servico.disponibilizar(
        actor=curadora,
        edital_id=base.id,
        nome=nome,
        finalidade="Curso técnico com sorteio público e reserva de vagas.",
        categoria="ESTUDANTES",
        idempotency_key=chave,
        correlation_id="188",
    )


def aplicar(modelo, edital, ator, *, chave="aplicar-0001", substituindo=False):
    edital.refresh_from_db()
    return servico.aplicar_modelo(
        actor=ator,
        edital_id=edital.id,
        modelo_id=modelo.id,
        expected_revision=edital.revision,
        idempotency_key=chave,
        correlation_id="188",
        substituindo=substituindo,
    )
