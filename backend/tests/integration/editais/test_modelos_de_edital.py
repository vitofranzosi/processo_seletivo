"""A biblioteca de Modelos de Edital contra o banco (188).

A base destes cenários é a origem rica do `023` (`rascunho_rico`): sorteio, Modalidade com Regra
Normativa, desempate por Etapa e por fato, corte que governa Etapa e anexo vinculado a documento. É
a que exercita as quatro referências que a gravação não confere — uma base pobre não provaria nada
sobre a cópia, e o modelo usa a mesma cópia.
"""

import json

import pytest
from django.db import connection, transaction

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.editais.application import modelos as servico
from processo_seletivo.editais.application.reaproveitamento import mapa_de_identidades
from processo_seletivo.editais.models.modelos import ModeloDeEdital
from processo_seletivo.processos.models import Edital
from processo_seletivo.publicacoes.application.publish_edital import edital_snapshot
from processo_seletivo.publicacoes.application.selectors import effective_version
from processo_seletivo.publicacoes.domain.elevacao import elevar
from processo_seletivo.shared.api.problems import DomainError
from tests.fixtures.modelos_de_edital import aplicar, disponibilizar
from tests.fixtures.publicacao import retify
from tests.integration.editais.test_reaproveitamento import PERFIL, _dar_execucao_a

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


def contagens():
    from processo_seletivo.editais.models.perfis import PerfilVaga
    from processo_seletivo.shared.idempotency import IdempotencyRecord

    return (
        RegistroAuditoria.objects.count(),
        PerfilVaga.objects.count(),
        IdempotencyRecord.objects.count(),
    )


# ---- US2: disponibilizar ---------------------------------------------------------------------


def test_disponibilizar_fixa_a_versao_vigente_e_registra_quem(curadora, base_rica):
    modelo = disponibilizar(curadora, base_rica)

    assert modelo.versao_id == effective_version(edital_id=base_rica.id).pk
    assert modelo.situacao == ModeloDeEdital.Situacao.DISPONIVEL
    assert modelo.criado_por == "curadora"
    evento = RegistroAuditoria.objects.get(operation=servico.DISPONIBILIZAR)
    assert evento.aggregate_id == modelo.pk
    assert evento.detalhe["edital"] == str(base_rica.id)
    assert evento.detalhe["depois"]["nome"] == "Ingresso por sorteio"


def test_a_repeticao_com_a_mesma_chave_nao_cria_outro(curadora, base_rica):
    primeiro = disponibilizar(curadora, base_rica)
    segundo = disponibilizar(curadora, base_rica)
    assert primeiro.pk == segundo.pk
    assert ModeloDeEdital.objects.count() == 1


def test_nome_repetido_sem_distinguir_maiusculas_e_recusado(curadora, base_rica):
    disponibilizar(curadora, base_rica)
    with pytest.raises(DomainError) as recusa:
        disponibilizar(curadora, base_rica, nome="INGRESSO POR SORTEIO", chave="disp-0002")
    assert recusa.value.code == "nome_repetido"


def test_edital_em_elaboracao_nao_e_base(curadora, vazio_do_cefor):
    assert vazio_do_cefor not in servico.bases_elegiveis(curadora)
    with pytest.raises(DomainError) as recusa:
        disponibilizar(curadora, vazio_do_cefor)
    assert recusa.value.status == 404


def test_as_bases_sao_de_todas_as_unidades(curadora, base_rica, campus):
    assert list(servico.bases_elegiveis(curadora)) == [base_rica]


def test_o_modelo_e_oferecido_a_quem_elabora_em_outra_unidade(curadora, base_rica, campus):
    modelo = disponibilizar(curadora, base_rica)
    _, ator_do_campus = campus

    fichas = servico.biblioteca(ator_do_campus)

    assert [ficha.modelo.pk for ficha in fichas] == [modelo.pk]
    ficha = fichas[0]
    assert ficha.unidade_base == "Cefor"
    assert "sorteio" in [c.chave for c in ficha.caracteristicas]
    assert ficha.sorteia


def test_a_busca_alcanca_a_caracteristica_que_o_curador_nao_escreveu(curadora, base_rica, campus):
    servico.disponibilizar(
        actor=curadora,
        edital_id=base_rica.id,
        nome="Designer educacional",
        finalidade="Seleção de profissionais.",
        categoria="PROFISSIONAIS",
        idempotency_key="disp-0003",
    )
    _, ator = campus
    assert len(servico.biblioteca(ator, busca="SORTEIO")) == 1
    assert servico.biblioteca(ator, categoria="BOLSISTAS") == []


# ---- US1: aplicar ----------------------------------------------------------------------------


def test_aplicar_em_outra_unidade_entrega_a_versao_base_inteira(curadora, base_rica, campus):
    modelo = disponibilizar(curadora, base_rica)
    alvo, ator = campus
    base = elevar(modelo.versao.content)

    aplicado = aplicar(modelo, alvo, ator)

    snapshot = edital_snapshot(aplicado)
    for colecao in ("profiles", "schedule", "stages", "documentRequirements"):
        assert len(snapshot[colecao]) == len(base[colecao]), colecao
    assert aplicado.anexos.count() == len(base["attachments"])
    marco = snapshot["profiles"][0]["classificationMilestones"][0]
    assert marco["orderProduction"] == "POR_SORTEIO"
    assert len(marco["tiebreakers"]) == 2
    texto = json.dumps(snapshot, default=str)
    for identidade in mapa_de_identidades(base):
        assert identidade not in texto
    assert aplicado.institution_scope == "campus-a"
    anexo = aplicado.anexos.select_related("artefato").get().artefato
    assert anexo.congelado_em is None
    assert anexo.document_hash == base_rica.anexos.get().artefato.document_hash


def test_o_evento_de_aplicacao_nomeia_modelo_versao_e_o_que_revisar(curadora, base_rica, campus):
    modelo = disponibilizar(curadora, base_rica)
    alvo, ator = campus

    aplicar(modelo, alvo, ator)

    evento = RegistroAuditoria.objects.get(operation=servico.APLICAR, aggregate_id=alvo.id)
    assert evento.reason == str(modelo.versao_id)
    assert evento.detalhe["modelo"] == str(modelo.pk)
    assert evento.detalhe["nome"] == "Ingresso por sorteio"
    assert evento.detalhe["edital_base"]["unidade"] == "Cefor"
    categorias = {item["categoria"] for item in evento.detalhe["revisar"]}
    assert {"vagas", "datas", "textos", "anexos", "fundamentos"} <= categorias
    # Não é o evento do reaproveitamento: a trilha distingue as duas origens (D-005).
    assert not RegistroAuditoria.objects.filter(
        aggregate_id=alvo.id, operation="REAPROVEITAR_EDITAL"
    ).exists()
    assert list(servico.aplicacoes_do_modelo(modelo)) == [evento]


def test_a_repeticao_devolve_o_mesmo_edital_sem_nova_linha(curadora, base_rica, campus):
    modelo = disponibilizar(curadora, base_rica)
    alvo, ator = campus
    aplicado = aplicar(modelo, alvo, ator)
    antes = contagens()

    alvo.refresh_from_db()
    de_novo = servico.aplicar_modelo(
        actor=ator,
        edital_id=alvo.id,
        modelo_id=modelo.id,
        expected_revision=alvo.revision - 1,
        idempotency_key="aplicar-0001",
    )

    assert de_novo.pk == aplicado.pk
    assert contagens() == antes


def test_rascunho_cheio_so_e_substituido_com_confirmacao(curadora, base_rica, campus):
    modelo = disponibilizar(curadora, base_rica)
    alvo, ator = campus
    aplicar(modelo, alvo, ator)

    with pytest.raises(DomainError) as recusa:
        aplicar(modelo, alvo, ator, chave="aplicar-0002")
    assert recusa.value.code == "draft_not_empty"

    aplicar(modelo, alvo, ator, chave="aplicar-0003", substituindo=True)
    assert alvo.anexos.count() == 1


def test_nada_da_execucao_da_base_vem_junto(curadora, base_rica, campus):
    _dar_execucao_a(base_rica)
    modelo = disponibilizar(curadora, base_rica)
    alvo, ator = campus

    aplicado = aplicar(modelo, alvo, ator)

    assert base_rica.inscricoes.count() == 2
    for colecao in ("inscricoes", "alocacoes", "resultados", "sorteios"):
        assert getattr(aplicado, colecao).count() == 0, colecao


def test_a_conferencia_preve_e_nao_deixa_residuo(curadora, base_rica, campus):
    modelo = disponibilizar(curadora, base_rica)
    alvo, ator = campus
    antes = contagens()
    revisao = alvo.revision

    resposta = servico.conferir_modelo(
        actor=ator, edital_id=alvo.id, modelo_id=modelo.id, expected_revision=revisao
    )

    assert resposta.aplicavel
    alvo.refresh_from_db()
    assert alvo.revision == revisao
    assert contagens() == antes
    assert alvo.anexos.count() == 0


def test_regra_que_endureceu_recusa_inteira_e_a_conferencia_diz_o_motivo(
    curadora, base_rica, campus, monkeypatch
):
    from processo_seletivo.editais.application import draft
    from processo_seletivo.editais.domain.etapas import StageValidationError

    modelo = disponibilizar(curadora, base_rica)
    alvo, ator = campus

    def mais_rigorosa(*args, **kwargs):
        raise StageValidationError("Regra nova: peso acima de 1 não é mais aceito.")

    monkeypatch.setattr(draft, "validate_stages", mais_rigorosa)

    resposta = servico.conferir_modelo(
        actor=ator, edital_id=alvo.id, modelo_id=modelo.id, expected_revision=alvo.revision
    )
    assert not resposta.aplicavel
    assert "peso" in resposta.motivo
    with pytest.raises(DomainError):
        aplicar(modelo, alvo, ator)
    alvo.refresh_from_db()
    assert servico.rascunho_vazio(alvo)
    assert alvo.anexos.count() == 0


def test_versao_de_esquema_antigo_se_aplica_elevada(curadora, base_rica, campus, monkeypatch):
    modelo = disponibilizar(curadora, base_rica)
    alvo, ator = campus
    legado = {k: v for k, v in modelo.versao.content.items() if k != "attachments"}
    legado["schemaVersion"] = 8
    for perfil in legado["profiles"]:
        for marco in perfil.get("classificationMilestones") or []:
            marco.pop("drawMethod", None)
    for documento in legado["documentRequirements"]:
        documento.pop("attachmentId", None)
    # A versão é append-only por gatilho: o conteúdo legado chega pelo leitor, como no `023`.
    original = servico._modelo_oferecido

    def com_conteudo_legado(modelo_id):
        lido = original(modelo_id)
        lido.versao.content = legado
        return lido

    monkeypatch.setattr(servico, "_modelo_oferecido", com_conteudo_legado)

    aplicado = aplicar(modelo, alvo, ator)

    assert aplicado.etapas.count() == 1
    assert aplicado.perfis.get().marcos.count() == 1
    assert aplicado.anexos.count() == 0


# ---- US3: o modelo evolui sem alcançar os derivados ------------------------------------------


def test_a_versao_fixada_sobrevive_a_retificacao_da_base(curadora, base_rica, campus, api_client):
    modelo = disponibilizar(curadora, base_rica)
    retify(
        api_client,
        base_rica,
        [
            {
                "targetPath": f"/profiles/id={PERFIL}/name",
                "operation": "REPLACE",
                "newValue": "Nome retificado",
            }
        ],
    )
    alvo, ator = campus

    aplicado = aplicar(modelo, alvo, ator)

    assert aplicado.perfis.get().name == "Designer Educacional"


def test_atualizar_a_versao_nao_alcanca_o_derivado_e_vale_para_a_proxima(
    curadora, base_rica, campus, api_client
):
    modelo = disponibilizar(curadora, base_rica)
    alvo, ator = campus
    derivado = aplicar(modelo, alvo, ator)
    retify(
        api_client,
        base_rica,
        [
            {
                "targetPath": f"/profiles/id={PERFIL}/name",
                "operation": "REPLACE",
                "newValue": "Nome retificado",
            }
        ],
    )

    atualizado = servico.atualizar_versao(
        actor=curadora, modelo_id=modelo.id, expected_revision=modelo.revision
    )

    assert atualizado.versao_id == effective_version(edital_id=base_rica.id).pk
    assert atualizado.revision == 2
    derivado.refresh_from_db()
    assert derivado.perfis.get().name == "Designer Educacional"
    evento = RegistroAuditoria.objects.get(operation=servico.ATUALIZAR_VERSAO)
    assert evento.detalhe["antes"]["versao"] == str(modelo.versao_id)
    assert evento.detalhe["depois"]["versao"] == str(atualizado.versao_id)
    with pytest.raises(DomainError) as recusa:
        servico.atualizar_versao(
            actor=curadora, modelo_id=modelo.id, expected_revision=atualizado.revision
        )
    assert recusa.value.code == "versao_ja_atual"


def test_editar_registra_antes_e_depois_e_recusa_revisao_obsoleta(curadora, base_rica):
    modelo = disponibilizar(curadora, base_rica)

    editado = servico.editar(
        actor=curadora,
        modelo_id=modelo.id,
        expected_revision=1,
        nome="Ingresso por sorteio público",
        finalidade=modelo.finalidade,
        categoria="ESTUDANTES",
    )

    assert editado.revision == 2
    evento = RegistroAuditoria.objects.get(operation=servico.ALTERAR)
    assert evento.detalhe == {
        "versao": 1,
        "antes": {"nome": "Ingresso por sorteio"},
        "depois": {"nome": "Ingresso por sorteio público"},
    }
    with pytest.raises(DomainError) as recusa:
        servico.editar(
            actor=curadora,
            modelo_id=modelo.id,
            expected_revision=1,
            nome="Outro",
            finalidade="x",
            categoria="OUTRAS",
        )
    assert recusa.value.code == "stale_revision"


def test_descontinuado_sai_da_biblioteca_e_recusa_a_aplicacao(curadora, base_rica, campus):
    modelo = disponibilizar(curadora, base_rica)
    alvo, ator = campus
    derivado = aplicar(modelo, alvo, ator)

    servico.descontinuar(actor=curadora, modelo_id=modelo.id, expected_revision=1)

    assert servico.biblioteca(ator) == []
    assert [f.modelo.pk for f in servico.fora_da_biblioteca(curadora)] == [modelo.pk]
    with pytest.raises(DomainError) as recusa:
        servico.obter(ator, modelo.id)
    assert recusa.value.status == 404
    with pytest.raises(DomainError) as recusa:
        aplicar(modelo, alvo, ator, chave="aplicar-0009", substituindo=True)
    assert recusa.value.status == 404
    # O derivado continua como estava, e a trilha dele continua nomeando o modelo.
    derivado.refresh_from_db()
    assert derivado.perfis.count() == 1
    assert servico.origem_por_modelo(derivado).detalhe["nome"] == "Ingresso por sorteio"

    servico.reativar(actor=curadora, modelo_id=modelo.id, expected_revision=2)
    assert len(servico.biblioteca(ator)) == 1


def test_base_cancelada_deixa_de_ser_oferecida(curadora, base_rica, campus):
    modelo = disponibilizar(curadora, base_rica)
    _, ator = campus
    Edital.objects.filter(pk=base_rica.pk).update(status=Edital.Status.CANCELADO)

    assert servico.biblioteca(ator) == []
    fora = servico.fora_da_biblioteca(curadora)
    assert fora[0].motivo == "O Edital-base deixou de estar publicado ou encerrado"
    modelo.refresh_from_db()
    assert modelo.situacao == ModeloDeEdital.Situacao.DISPONIVEL


@pytest.mark.django_db(transaction=True)
def test_o_modelo_nao_se_exclui(curadora, base_rica):
    modelo = disponibilizar(curadora, base_rica)
    with pytest.raises(TypeError):
        modelo.delete()
    if connection.vendor != "postgresql":
        pytest.skip("o gatilho é do PostgreSQL")
    with pytest.raises(Exception, match="não se exclui"), transaction.atomic():
        ModeloDeEdital.objects.filter(pk=modelo.pk).delete()
    assert ModeloDeEdital.objects.filter(pk=modelo.pk).exists()


def test_a_repeticao_depois_de_descontinuar_devolve_o_edital_ja_criado(curadora, base_rica, campus):
    """Achado da revisão do #605: a chave é consultada antes da elegibilidade do modelo."""
    modelo = disponibilizar(curadora, base_rica)
    alvo, ator = campus
    revisao = alvo.revision
    aplicado = aplicar(modelo, alvo, ator, chave="repeticao-0001")
    servico.descontinuar(actor=curadora, modelo_id=modelo.id, expected_revision=1)

    de_novo = servico.aplicar_modelo(
        actor=ator,
        edital_id=alvo.id,
        modelo_id=modelo.id,
        expected_revision=revisao,
        idempotency_key="repeticao-0001",
    )

    assert de_novo.pk == aplicado.pk


# ---- a publicação própria da Etapa no modelo (185, revisão de 16/12/2026) --------------------


def test_aplicar_leva_os_eventos_associados_para_a_etapa_do_destino(
    curadora, campus, api_client, manager_headers, gestor
):
    """FR-8714, D-013: as marcas adotadas viajam, remapeadas, e nenhum Evento nasce nem some.

    A base é um Edital publicado com a verificação PPI em Sim e os quatro Eventos que o Cronograma
    já tinha associados a ela — o desenho da revisão, em que nada é criado pela Etapa.
    """
    from django.utils import timezone

    from processo_seletivo.editais.domain.etapas import problemas_da_publicacao_propria
    from tests.fixtures.alcance import rascunho_com_alcance
    from tests.fixtures.publicacao import publish_original
    from tests.integration.divulgacao.test_resultado_proprio_da_etapa import _prever_atos

    rascunho = rascunho_com_alcance(1880)
    _prever_atos(rascunho, rascunho["stages"][1], timezone.now())
    base = publish_original(
        api_client,
        {**manager_headers, "HTTP_IDEMPOTENCY_KEY": "modelo-185-base-0001"},
        {
            "institutionalCode": "PS-2027-1880",
            "title": "Processo 1880",
            "firstEdital": {
                "number": "1880",
                "year": 2027,
                "contactEmail": "selecao@exemplo.test",
                "title": "Edital 1880",
            },
        },
        draft=rascunho,
    )
    modelo = disponibilizar(curadora, base, nome="Verificação com publicação própria")
    alvo, ator = campus

    aplicado = edital_snapshot(aplicar(modelo, alvo, ator))

    origem = effective_version(edital_id=base.id).content
    assert len(aplicado["schedule"]) == len(origem["schedule"])
    marcados = [evento for evento in aplicado["schedule"] if evento.get("stageResult")]
    verificacao = next(etapa for etapa in aplicado["stages"] if etapa["ownResultPublication"])
    assert {evento["stageResult"]["role"] for evento in marcados} == {
        "CONVOCACAO",
        "PRELIMINAR",
        "RECURSO",
        "DEFINITIVA",
    }
    assert {evento["stageResult"]["stageId"] for evento in marcados} == {str(verificacao["id"])}
    assert problemas_da_publicacao_propria(aplicado["stages"], aplicado["schedule"]) == []
