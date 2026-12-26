"""A cláusula dos grupos no documento do Edital (204, T029; FR-10803, FR-10820, FR-10823)."""

import re

import pytest

from processo_seletivo.publicacoes.infrastructure import pdf
from processo_seletivo.publicacoes.models import DocumentoPublicado
from tests.fixtures.grupos import GRUPOS, publicar_com_grupos, rascunho_com_prioridade
from tests.fixtures.marco_intermediario import rascunho_do_900
from tests.fixtures.publicacao import publish_original
from tests.unit.publicacoes.test_pdf import texto_de

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


def _texto(edital):
    documento = DocumentoPublicado.objects.get(publicacao__edital=edital)
    return re.sub(r"\s+", " ", texto_de(bytes(documento.bytes)))


def test_o_documento_publica_os_grupos_na_ordem(api_client, manager_headers, process_payload):
    texto = _texto(
        publicar_com_grupos(
            api_client, manager_headers, process_payload, draft=rascunho_com_prioridade()[0]
        )
    )
    lugares = [texto.index(f"{g['name']}: {g['definition']}".rstrip(".")) for g in GRUPOS]
    assert lugares == sorted(lugares)
    assert "Quem é de um grupo vem antes de quem é dos grupos seguintes" in texto
    assert "são convocadas, no Perfil" in texto, "onde a prioridade se aplica, e quantos"
    assert "O grupo declarado é conferido na Etapa" in texto
    assert "Antes da pontuação, a ordem observa os grupos de prioridade deste Edital." in texto


def test_o_documento_diz_a_etapa_em_que_a_prioridade_nao_vale(
    api_client, manager_headers, process_payload
):
    """FR-10811: o marco intermediário escolhe, e o texto publicado não promete o que ele não faz.

    A publicação passa: a falta da prioridade ali é advertência, e nunca impedimento.
    """
    draft, _ = rascunho_com_prioridade()
    draft["profiles"][0]["classificationMilestones"][0]["groupPriority"] = False
    texto = _texto(publicar_com_grupos(api_client, manager_headers, process_payload, draft=draft))
    assert "salvo na convocação para a Etapa “Entrevista”, que não observa os grupos" in texto
    assert "Para a Etapa “Entrevista”, são convocadas" not in texto


def test_a_precedencia_da_reserva_so_sai_com_reserva(api_client, manager_headers, process_payload):
    """FR-10820: a leitura que a procuradoria ainda confirma é uma frase só, e tem onde sair."""
    from processo_seletivo.editais.domain.grupos import frase_da_precedencia

    sem_reserva, _ = rascunho_com_prioridade(ppi=None)
    texto = _texto(
        publicar_com_grupos(api_client, manager_headers, process_payload, draft=sem_reserva)
    )
    assert frase_da_precedencia() not in texto


def test_com_reserva_o_documento_diz_que_ela_vem_antes(
    api_client, manager_headers, process_payload
):
    from processo_seletivo.editais.domain.grupos import frase_da_precedencia

    com_reserva, _ = rascunho_com_prioridade()
    texto = _texto(
        publicar_com_grupos(api_client, manager_headers, process_payload, draft=com_reserva)
    )
    assert texto.count(frase_da_precedencia()) == 1


def test_o_documento_sem_grupos_nao_fala_deles(api_client, manager_headers, process_payload):
    """FR-10823: o mesmo certame, sem a declaração."""
    texto = _texto(
        publish_original(api_client, manager_headers, process_payload, draft=rascunho_do_900()[0])
    )
    assert "grupo" not in texto.lower()


def test_a_redacao_1_tambem_diz_que_a_ordem_observa_os_grupos(
    api_client, manager_headers, process_payload
):
    """A Retificação sai na redação do Edital que retifica (227), e pode ligar a prioridade num
    Edital anterior a ela: sem a linha, a norma publicada ficaria fora do documento."""
    draft, _ = rascunho_com_prioridade()
    edital = publicar_com_grupos(api_client, manager_headers, process_payload, draft=draft)
    conteudo = edital.versoes_consolidadas.latest("materialized_at").content
    composicao = pdf.Composicao(redacao=pdf.REDACAO_1)
    pdf._perfis(composicao, pdf._grafado(conteudo, previa=False), 1, pdf._Numerador())
    texto = " ".join(str(item) for item in composicao.itens)
    assert "Antes da pontuação, a ordem observa os grupos de prioridade" in texto
