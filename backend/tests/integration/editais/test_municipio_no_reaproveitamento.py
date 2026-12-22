"""A pergunta do município viaja com a cópia, e a cópia diz isso antes (205, FR-10909, FR-10910)."""

import pytest
from django.urls import reverse

from processo_seletivo.editais.application.reaproveitamento import (
    o_que_sera_descartado,
    rascunho_vazio,
)
from processo_seletivo.editais.domain.reaproveitamento import configuracao_da_inscricao
from processo_seletivo.editais.domain.residencia import solicita
from processo_seletivo.editais.referencia import catalogo
from processo_seletivo.processos.models import Edital
from processo_seletivo.shared.api.problems import DomainError
from tests.fixtures.modelos_de_edital import (  # noqa: F401
    aplicar,
    campus,
    curadora,
    disponibilizar,
)
from tests.fixtures.papel_de_producao import como_producao  # noqa: F401
from tests.fixtures.publicacao import publish_original
from tests.integration.editais.test_reaproveitamento_da_inscricao import (  # noqa: F401
    copiar,
    destino,
    elaborador,
)
from tests.interface.conftest import identificar, seletor_ligado  # noqa: F401

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


@pytest.fixture
def origem(api_client, manager_headers, process_payload):
    def publicar(pergunta):
        return publish_original(
            api_client,
            manager_headers,
            process_payload,
            antes_de_submeter=lambda edital: Edital.objects.filter(pk=edital.pk).update(
                solicita_municipio=pergunta
            ),
        )

    return publicar


def _pergunta(edital):
    return Edital.objects.values_list("solicita_municipio", flat=True).get(pk=edital.pk)


@pytest.mark.parametrize("pergunta", [True, False])
def test_a_escolha_da_origem_chega_ao_destino(origem, destino, elaborador, pergunta):  # noqa: F811
    copiar(destino, origem(pergunta), elaborador)

    assert _pergunta(destino) is pergunta


def test_a_origem_anterior_a_pergunta_copia_nao():
    """O conteúdo de antes não tem a chave; elevado, ele diz que não perguntava."""
    assert configuracao_da_inscricao({})["solicita_municipio"] is False


def test_o_destino_que_so_escolheu_perguntar_nao_e_vazio(origem, destino, elaborador):  # noqa: F811
    assert rascunho_vazio(destino)
    Edital.objects.filter(pk=destino.pk).update(solicita_municipio=True)
    destino.refresh_from_db()

    assert not rascunho_vazio(destino)
    assert o_que_sera_descartado(destino)["municipio"] is True
    publicada = origem(False)
    with pytest.raises(DomainError):
        copiar(destino, publicada, elaborador)
    assert _pergunta(destino) is True

    copiar(destino, publicada, elaborador, chave="205-troca", substituindo=True)
    assert _pergunta(destino) is False


def test_a_tela_diz_o_que_vem_e_o_que_se_perde(
    client,
    seletor_ligado,  # noqa: F811
    origem,
    destino,  # noqa: F811
):
    publicada = origem(True)
    Edital.objects.filter(pk=destino.pk).update(solicita_municipio=True)
    identificar(client, "elaborador-1", ["elaborador"])
    url = reverse("interface:reaproveitar", args=[destino.id])

    lista = " ".join(client.get(url).content.decode().split())
    assert "a pergunta sobre o município do candidato, " in lista
    assert "pergunta o município do candidato" in lista

    confirmacao = " ".join(
        client.post(url, {"origem": str(publicada.id), "chave_idempotencia": "205-tela"})
        .content.decode()
        .split()
    )
    assert "<li>A pergunta sobre o município em que o candidato mora</li>" in confirmacao
    assert "; e a pergunta sobre o município em que o candidato mora." in confirmacao


def test_o_modelo_de_edital_leva_a_escolha(origem, curadora, campus):  # noqa: F811
    """O Modelo aplica a versão fixada, em outra unidade, pelo mesmo núcleo da cópia."""
    alvo, ator = campus

    aplicado = aplicar(disponibilizar(curadora, origem(True)), alvo, ator)

    assert _pergunta(aplicado) is True


def test_os_modelos_de_referencia_nao_perguntam():
    """As versões lançadas são anteriores à pergunta, e versão lançada não se edita (201)."""
    ofertas = catalogo.do_pacote().ofertas

    assert ofertas, "o catálogo da entrega tem modelos"
    for chave, oferta in ofertas.items():
        assert not solicita(oferta.arquivo["conteudo"]), chave
