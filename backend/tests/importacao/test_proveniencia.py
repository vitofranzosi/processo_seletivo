"""A origem e as pendências da importação sobrevivem à elaboração (183, D-009, D-010; FR-8546,
FR-8548 a FR-8550; SC-2966).

O teste grava uma etapa **como a interface grava**: relê as cinco coleções pelos leitores do
assistente (`interface/forms.py`) e regrava por `replace_draft`. É essa gravação que apaga e recria
o rascunho, e é contra ela que a origem por identidade precisa resistir.
"""

import pytest

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.editais.application.draft import replace_draft
from processo_seletivo.editais.application.importacao import (
    OPERACAO,
    OPERACAO_DA_MARCA,
    importacao_do_edital,
    marcar_conferido,
)
from processo_seletivo.editais.models.documentos import DocumentoExigido
from processo_seletivo.interface import forms
from processo_seletivo.processos.models import Edital
from processo_seletivo.shared.api.problems import DomainError
from tests.conftest import ator_institucional
from tests.importacao.conftest import conteudo, importar

pytestmark = pytest.mark.django_db


def _gravar_como_a_tela(edital, ator, *, documentos=None):
    edital = Edital.objects.get(pk=edital.pk)
    replace_draft(
        actor=ator,
        edital_id=edital.pk,
        expected_revision=edital.revision,
        profiles=forms.perfis_persistidos(edital),
        schedule=forms.eventos_persistidos(edital),
        stages=forms.etapas_persistidas(edital),
        sections=forms.secoes_persistidas(edital),
        document_requirements=(
            documentos if documentos is not None else forms.documentos_persistidos(edital)
        ),
        correlation_id="teste-183",
        area="Perfis de Vaga",
    )
    return Edital.objects.get(pk=edital.pk)


def test_a_origem_resolve_depois_de_gravar_uma_etapa(edital_vazio, elaborador):
    editado, _ = importar(edital_vazio, elaborador, conteudo("e28"))
    antes = importacao_do_edital(editado)
    depois_de_gravar = importacao_do_edital(_gravar_como_a_tela(editado, elaborador))
    assert all(origem["vigente"] for origem in antes["origens"])
    assert [o["vigente"] for o in depois_de_gravar["origens"]] == [
        o["vigente"] for o in antes["origens"]
    ]
    assert len(depois_de_gravar["pendencias"]) == len(antes["pendencias"]) == 27


def test_objeto_removido_depois_aparece_como_removido(edital_vazio, elaborador):
    editado, _ = importar(edital_vazio, elaborador, conteudo("e28"))
    documentos = forms.documentos_persistidos(editado)
    removido = documentos.pop(0)
    _gravar_como_a_tela(editado, elaborador, documentos=documentos)
    origens = {
        o["rotulo"]: o for o in importacao_do_edital(editado)["origens"] if o["tipo"] == "documento"
    }
    assert origens[removido["name"]]["vigente"] is False
    assert not DocumentoExigido.objects.filter(pk=removido["id"]).exists()


def test_a_marca_grava_evento_proprio_e_nao_toca_a_importacao(edital_vazio, elaborador):
    editado, _ = importar(edital_vazio, elaborador, conteudo("e77"))
    evento = RegistroAuditoria.objects.get(aggregate_id=editado.pk, operation=OPERACAO)
    detalhe_antes = dict(evento.detalhe)
    a_conferir = importacao_do_edital(editado)["a_conferir"]

    marcar_conferido(actor=elaborador, edital_id=editado.pk, item="pendencia:0")
    marcar_conferido(actor=elaborador, edital_id=editado.pk, item="pendencia:0")  # sem duplicar

    marcas = RegistroAuditoria.objects.filter(aggregate_id=editado.pk, operation=OPERACAO_DA_MARCA)
    assert marcas.count() == 1
    assert marcas.get().detalhe == {"importacao": str(evento.event_id), "item": "pendencia:0"}
    evento.refresh_from_db()
    assert evento.detalhe == detalhe_antes
    importacao = importacao_do_edital(editado)
    assert importacao["a_conferir"] == a_conferir - 1
    assert importacao["pendencias"][0]["marca"].actor_subject == elaborador.subject
    assert Edital.objects.get(pk=editado.pk).revision == editado.revision


def test_outra_pessoa_registra_a_propria_conferencia(edital_vazio, elaborador):
    """FR-8550: a marca é de quem confere. A segunda pessoa grava a dela; a primeira continua."""
    editado, _ = importar(edital_vazio, elaborador, conteudo("e77"))
    a_conferir = importacao_do_edital(editado)["a_conferir"]
    outra = ator_institucional("carla", "edital:elaborar")

    primeira = marcar_conferido(actor=elaborador, edital_id=editado.pk, item="pendencia:0")
    segunda = marcar_conferido(actor=outra, edital_id=editado.pk, item="pendencia:0")
    de_novo = marcar_conferido(actor=outra, edital_id=editado.pk, item="pendencia:0")

    assert segunda.event_id != primeira.event_id and de_novo.event_id == segunda.event_id
    marcas = RegistroAuditoria.objects.filter(aggregate_id=editado.pk, operation=OPERACAO_DA_MARCA)
    assert marcas.count() == 2
    item = importacao_do_edital(editado)["pendencias"][0]
    assert item["marca"].event_id == primeira.event_id
    assert [m.actor_subject for m in item["marcas"]] == [elaborador.subject, outra.subject]
    assert importacao_do_edital(editado)["a_conferir"] == a_conferir - 1


def test_marcar_exige_elaborar_e_elaboracao_e_item_existente(edital_vazio, elaborador):
    editado, _ = importar(edital_vazio, elaborador, conteudo("e77"))
    leitor = ator_institucional("hugo", "edital:homologar")
    with pytest.raises(DomainError) as erro:
        marcar_conferido(actor=leitor, edital_id=editado.pk, item="pendencia:0")
    assert erro.value.status == 403
    with pytest.raises(DomainError) as erro:
        marcar_conferido(actor=elaborador, edital_id=editado.pk, item="pendencia:999")
    assert erro.value.code == "not_found"
    Edital.objects.filter(pk=editado.pk).update(status=Edital.Status.EM_REVISAO)
    with pytest.raises(DomainError) as erro:
        marcar_conferido(actor=elaborador, edital_id=editado.pk, item="pendencia:0")
    assert erro.value.code == "invalid_state"


def test_edital_sem_importacao_nao_tem_painel(edital_vazio):
    assert importacao_do_edital(edital_vazio) is None
