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
            "firstEdital": {
                "number": numero,
                "year": 2027,
                "contactEmail": "selecao@exemplo.test",
                "title": f"Edital {numero}/2027",
            },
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


# ---- os modelos de referência do GPS (201) -------------------------------------------------------


@pytest.fixture
def vazio_sem_publicado(db, api_client):
    """Um Edital vazio no Cefor, numa base **sem nenhum Edital publicado** (SC-4200)."""
    return _criar_edital(api_client, "cefor", "PS-2027-201", "201", "vazio-sem-publicado-0001")


def aplicar_referencia(
    edital, ator, *, chave="sintetico-de-teste", ancora="2027-06-01", idem="ref-0001", **extra
):
    from processo_seletivo.editais.application import modelos_de_referencia

    edital.refresh_from_db()
    return modelos_de_referencia.aplicar_modelo_de_referencia(
        actor=ator,
        edital_id=edital.id,
        chave=chave,
        data_ancora=ancora,
        expected_revision=edital.revision,
        idempotency_key=idem,
        correlation_id="201",
        **extra,
    )


ELABORADORA = ("elaboradora", "edital:elaborar", "edital:submeter")


def achados_da_submissao(edital):
    """Os achados que `submit_edital` calcularia agora, pela conferência dele (research T-009).

    Repetidos aqui, e não lidos da recusa, porque a recusa junta as mensagens numa frase e perde o
    código: a verificação de cada modelo compara **códigos** com os impedimentos que ele declara.
    """
    from django.utils import timezone

    from processo_seletivo.editais.application import modelos_de_etapa
    from processo_seletivo.editais.domain.validation import (
        ATO_DE_PUBLICACAO,
        validate_for_publication,
    )
    from processo_seletivo.publicacoes.application.publish_edital import edital_snapshot
    from processo_seletivo.sorteios.application import conferencia

    edital.refresh_from_db()
    snapshot = edital_snapshot(edital)
    referencias = conferencia.referencias_a_conferir(snapshot)
    situacoes = conferencia.conferir(referencias) if referencias else {}
    agora = timezone.now()
    conferidas = conferencia.conferidas(referencias, situacoes, agora=agora)
    return validate_for_publication(
        snapshot, ato=ATO_DE_PUBLICACAO, agora=agora, situacoes=conferidas
    ) + modelos_de_etapa.achados(edital, snapshot.get("stages") or [])


def impedimentos(edital):
    from processo_seletivo.editais.domain.validation import blocking_findings

    return sorted({achado.code for achado in blocking_findings(achados_da_submissao(edital))})


def extracao_ficticia(edital):
    """Uma extração fictícia: o concurso 5900, no primeiro sábado depois do último Evento."""
    from datetime import timedelta

    ultimo = max(evento.end_at or evento.start_at for evento in edital.cronograma.eventos.all())
    dia = ultimo.date() + timedelta(days=1)
    while dia.weekday() != 5:
        dia += timedelta(days=1)
    return {"occurrence": "5900", "occurrenceAt": f"{dia.isoformat()}T19:00:00-03:00"}


def declarar_extracao(edital):
    """A extração que o derivado de um modelo de sorteio pede, em todo método que a espera.

    Pelo ORM, e não pela tela: este é o atalho dos testes de integração. O teste de interface do
    critério central (SC-4200) a declara pela etapa Classificação.
    """
    from processo_seletivo.editais.domain.perfis import espera_a_extracao
    from processo_seletivo.editais.models.perfis import MarcoClassificatorio
    from processo_seletivo.processos.models import Edital

    edital.refresh_from_db()
    extracao = extracao_ficticia(edital)
    # O método vazio é o marco que referencia o comum, e não o que espera a extração.
    if edital.metodo_de_sorteio_comum and espera_a_extracao(edital.metodo_de_sorteio_comum):
        Edital.objects.filter(pk=edital.pk).update(
            metodo_de_sorteio_comum={**edital.metodo_de_sorteio_comum, **extracao}
        )
    for marco in MarcoClassificatorio.objects.filter(perfil__edital=edital):
        if marco.metodo_de_sorteio and espera_a_extracao(marco.metodo_de_sorteio):
            marco.metodo_de_sorteio = {**marco.metodo_de_sorteio, **extracao}
            marco.save(update_fields=["metodo_de_sorteio"])


def submeter(edital, ator, *, chave="submeter-201"):
    from processo_seletivo.publicacoes.application.publish_edital import submit_edital

    edital.refresh_from_db()
    submetido, _, _ = submit_edital(
        actor=ator,
        edital_id=edital.id,
        expected_revision=edital.revision,
        idempotency_key=chave,
        correlation_id="201",
    )
    return submetido
