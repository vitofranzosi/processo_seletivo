"""O envio exige telefone, e só o envio (206, história 1).

FR-11000 e FR-11001 (a recusa é do comando), FR-11005 (onde ela fica entre as outras), e o passado:
FR-11015 a FR-11017 — a inscrição enviada antes desta regra continua exatamente como estava.
"""

import dataclasses

import pytest
from django.urls import reverse

from processo_seletivo.inscricoes.application.rascunho import (
    abrir_inscricao,
    anexar_documento,
    gravar_dados,
)
from processo_seletivo.inscricoes.application.submissao import enviar_inscricao
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.publicacoes.models_retificacao import VersaoConsolidada
from processo_seletivo.shared.api.problems import DomainError
from tests.fixtures.candidato import (
    JOAO,
    MARIA,
    MODALIDADE_AC,
    PERFIL_DOCENTE,
    TELEFONE,
    identificar,
    pdf,
)
from tests.fixtures.selecao import DOCUMENTO_DE_TODOS, DOCUMENTO_DO_PERFIL

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

DOCUMENTOS = ((DOCUMENTO_DE_TODOS, "rg.pdf"), (DOCUMENTO_DO_PERFIL, "diploma.pdf"))


def _pronta(inscricao, *, telefone=TELEFONE, identidade=MARIA, documentos=DOCUMENTOS):
    inscricao = gravar_dados(
        identidade=identidade,
        inscricao=inscricao,
        dados={"modality_id": MODALIDADE_AC, "telefone": telefone},
    )
    for requisito, nome in documentos:
        anexar_documento(
            identidade=identidade, inscricao=inscricao, requirement_id=requisito, arquivo=pdf(nome)
        )
    inscricao.refresh_from_db()
    return inscricao


def _enviar(inscricao, identidade=MARIA, chave="envio-206"):
    return enviar_inscricao(
        identidade=identidade,
        inscricao=inscricao,
        declaracoes={"veracidade": True, "ciencia": True},
        idempotency_key=chave,
    )


def _enviada_antes_da_206(selecao):
    """A inscrição de João como ficaram as de antes: enviada, e sem telefone.

    Promovida pelo queryset, como `tests.fixtures.comissao.inscrever` faz — o comando de hoje não
    a produziria, e é justamente por isso que ela representa o passado.
    """
    from django.utils import timezone

    rascunho = abrir_inscricao(identidade=JOAO, edital_id=selecao.id, profile_id=PERFIL_DOCENTE)
    rascunho = _pronta(rascunho, telefone="", identidade=JOAO)
    agora = timezone.now()
    Inscricao.objects.filter(pk=rascunho.pk).update(
        status=Inscricao.Status.SUBMETIDA,
        protocolo=f"INS-{agora.year}-ANTIGA01",
        submitted_at=agora,
        versao_aceita=VersaoConsolidada.objects.filter(edital=selecao).latest("materialized_at"),
        declaracoes_aceitas_em=agora,
        data_nascimento=JOAO.data_nascimento,
    )
    return Inscricao.objects.get(pk=rascunho.pk)


def test_sem_telefone_o_envio_e_recusado_e_nada_muda(inscricao_de_maria):
    """FR-11000: a recusa nomeia o telefone, e a inscrição continua o rascunho que era."""
    inscricao = _pronta(inscricao_de_maria, telefone="")
    revisao = inscricao.revision

    with pytest.raises(DomainError) as recusa:
        _enviar(inscricao)

    assert recusa.value.code == "phone_required"
    assert recusa.value.status == 422
    assert "telefone" in str(recusa.value.detail)
    inscricao.refresh_from_db()
    assert inscricao.status == Inscricao.Status.RASCUNHO
    assert inscricao.revision == revisao
    assert inscricao.protocolo == ""


def test_com_telefone_o_envio_conclui_e_a_enviada_o_guarda(inscricao_de_maria):
    """SC-4800: toda enviada pelo comando tem telefone."""
    enviada = _enviar(_pronta(inscricao_de_maria))

    assert enviada.status == Inscricao.Status.SUBMETIDA
    assert enviada.telefone == TELEFONE


@pytest.mark.parametrize("guardado", ["(00) 99999-0000", "(27) 99999-9999", "28934"])
def test_telefone_que_deixou_de_ser_valido_tambem_e_recusado(inscricao_de_maria, guardado):
    """FR-11000 pede telefone **válido**.

    O rascunho de antes da `206` pode guardar um número que a validação de então aceitava. Ele chega
    ao comando pelo banco, sem passar por tela nenhuma, e a recusa tem de estar lá (FR-11001).
    """
    inscricao = _pronta(inscricao_de_maria)
    Inscricao.objects.filter(pk=inscricao.pk).update(telefone=guardado)
    inscricao.refresh_from_db()

    with pytest.raises(DomainError) as recusa:
        _enviar(inscricao)

    assert recusa.value.code == "phone_required"


def test_a_falta_da_data_e_dita_antes_da_falta_do_telefone(inscricao_de_maria):
    """FR-11005: a ordem das recusas que já existiam não muda."""
    inscricao = _pronta(inscricao_de_maria, telefone="")
    sem_data = dataclasses.replace(MARIA, data_nascimento=None)

    with pytest.raises(DomainError) as recusa:
        _enviar(inscricao, identidade=sem_data)

    assert recusa.value.code == "birth_date_required"


def test_a_falta_do_telefone_e_dita_antes_da_falta_de_documento(inscricao_de_maria):
    """FR-11005: dado pessoal que falta vem antes de documento e de declaração."""
    inscricao = _pronta(inscricao_de_maria, telefone="", documentos=())

    with pytest.raises(DomainError) as recusa:
        _enviar(inscricao)

    assert recusa.value.code == "phone_required"


def test_com_telefone_a_falta_de_documento_continua_a_mesma_recusa(inscricao_de_maria):
    inscricao = _pronta(inscricao_de_maria, documentos=())

    with pytest.raises(DomainError) as recusa:
        _enviar(inscricao)

    assert recusa.value.code == "missing_required_documents"


def test_a_enviada_de_antes_continua_igual_linha_a_linha(selecao, candidatos_registrados):
    """FR-11015, FR-11016 e SC-4801: a regra vale do envio seguinte em diante, e só."""
    antiga = _enviada_antes_da_206(selecao)
    antes = Inscricao.objects.filter(pk=antiga.pk).values().get()

    maria = abrir_inscricao(identidade=MARIA, edital_id=selecao.id, profile_id=PERFIL_DOCENTE)
    _enviar(_pronta(maria))

    depois = Inscricao.objects.filter(pk=antiga.pk).values().get()
    assert depois == antes
    assert depois["telefone"] == ""
    assert depois["status"] == Inscricao.Status.SUBMETIDA


def test_o_comprovante_da_enviada_de_antes_nao_muda(client, selecao, candidatos_registrados):
    """FR-11017: a página não ganha a linha do telefone, e o PDF é o mesmo, byte a byte."""
    antiga = _enviada_antes_da_206(selecao)
    identificar(client, JOAO)
    pagina = reverse("portal:comprovante", args=[antiga.id])
    arquivo = reverse("portal:comprovante-pdf", args=[antiga.id])
    antes = client.get(arquivo)
    assert antes.status_code == 200

    maria = abrir_inscricao(identidade=MARIA, edital_id=selecao.id, profile_id=PERFIL_DOCENTE)
    _enviar(_pronta(maria))

    assert client.get(arquivo).content == antes.content
    corpo = client.get(pagina).content.decode()
    assert "João Souza" in corpo
    assert "Telefone" not in corpo
