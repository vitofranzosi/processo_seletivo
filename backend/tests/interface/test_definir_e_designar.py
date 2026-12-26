"""Definir os documentos e designar quem os recebe, num gesto só (218, parte F)."""

import re

import pytest
from django.urls import reverse

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.formalizacao.application import definir
from processo_seletivo.formalizacao.domain import nomes
from processo_seletivo.formalizacao.models import (
    DefinicaoDosDocumentosDaFormalizacao,
    DesignacaoParaFormalizacao,
)
from tests.fixtures.documentos_da_convocacao import CERTIDAO, HISTORICO, IDENTIDADE
from tests.fixtures.formalizacao import (
    DA_CONVOCACAO,
    definir_documentos,
    designar_direto,
    montar_cenario_da_formalizacao,
)
from tests.interface.conftest import identificar
from tests.seguranca.apoio import pessoa, vincular

pytestmark = [pytest.mark.integration, pytest.mark.django_db]

MOTIVO = "Memorando 12/2026: o Registro Acadêmico formaliza estes vínculos."


@pytest.fixture
def edital(gestor, api_client, manager_headers, process_payload, raiz_de_arquivos, seletor_ligado):
    return montar_cenario_da_formalizacao(
        gestor, api_client, manager_headers, process_payload, aptas=1, prefixo="gesto-218"
    ).edital


@pytest.fixture
def renata(db):
    alguem = pessoa("renata", nome="Renata Registro", email="renata@ifes.edu.br")
    vincular(alguem, "cefor", nomes.PAPEL)
    return alguem.username


@pytest.fixture
def maria(client, edital):
    """A presidência do Processo: define e designa."""
    identificar(client, "maria", [])
    return client


def tela(edital):
    return reverse("interface:formalizacao-definicao", args=[edital.id])


def gravados():
    return (
        DefinicaoDosDocumentosDaFormalizacao.objects.count(),
        DesignacaoParaFormalizacao.objects.count(),
    )


def marcados(resposta):
    corpo = resposta.content.decode()
    return {
        re.search(r'value="([^"]+)"', campo).group(1)
        for campo in re.findall(r"<input[^>]*name=\"requisito\"[^>]*>", corpo)
        if "checked" in campo
    }


def test_as_duas_partes_num_envio_com_um_motivo(maria, edital, renata):
    """US5, cenário 1; FR-12245; SC-5926."""
    corpo = maria.get(tela(edital)).content.decode()
    assert "Disponibilizar ao setor" in corpo and 'id="quem-recebe"' in corpo
    resposta = maria.post(
        tela(edital),
        {"requisito": [str(IDENTIDADE), str(CERTIDAO)], "pessoa": renata, "motivo": MOTIVO},
        follow=True,
    )
    assert "Definição e designação gravadas." in resposta.content.decode()
    definicao = definir.vigente(edital)
    designacao = DesignacaoParaFormalizacao.objects.get()
    assert set(definicao.requisitos) == {str(IDENTIDADE), str(CERTIDAO)}
    assert (designacao.pessoa, designacao.perfis) == (renata, [])
    assert definicao.motivo == designacao.motivo == MOTIVO
    eventos = RegistroAuditoria.objects.filter(operation__in=[nomes.DEFINIR, nomes.DESIGNAR])
    assert sorted(eventos.values_list("operation", flat=True)) == [nomes.DEFINIR, nomes.DESIGNAR]


@pytest.mark.parametrize("falta", ["papel", "motivo", "documento"])
def test_as_duas_ou_nenhuma(maria, edital, renata, falta):
    """US5, cenário 2; FR-12245: a recusa de uma parte desfaz a outra, e nada se perde na tela."""
    sem_papel = pessoa("carla", nome="Carla", email="carla@ifes.edu.br").username
    dados = {
        "requisito": [] if falta == "documento" else [str(HISTORICO)],
        "pessoa": sem_papel if falta == "papel" else renata,
        "motivo": "" if falta == "motivo" else MOTIVO,
    }
    resposta = maria.post(tela(edital), dados)
    assert resposta.status_code == 422
    assert gravados() == (0, 0)
    assert resposta.context["erro"]
    assert marcados(resposta) == set(dados["requisito"])
    corpo = resposta.content.decode()
    if falta != "papel":
        assert f'<option value="{renata}" selected>' in corpo
    if falta != "motivo":
        assert MOTIVO in corpo


def test_sem_escolher_ninguem_grava_so_a_definicao(maria, edital, renata):
    """US5, cenário 4; FR-12246."""
    maria.post(tela(edital), {"requisito": [str(HISTORICO)], "pessoa": "", "motivo": MOTIVO})
    assert gravados() == (1, 0)


def test_o_atalho_marca_os_da_convocacao_e_nada_grava(maria, edital, renata):
    """US5, cenário 3; FR-12248, FR-12249."""
    assert marcados(maria.get(tela(edital))) == set()
    resposta = maria.post(
        tela(edital),
        {
            "atalho": "convocacao",
            "requisito": [str(IDENTIDADE)],
            "pessoa": renata,
            "motivo": "rascunho",
        },
    )
    assert resposta.status_code == 200
    assert gravados() == (0, 0)
    assert marcados(resposta) == {str(IDENTIDADE), *map(str, DA_CONVOCACAO)}
    corpo = resposta.content.decode()
    assert "Nada foi gravado ainda." in corpo and "rascunho" in corpo
    assert f'<option value="{renata}" selected>' in corpo


def test_o_atalho_deixa_de_fora_o_que_so_a_reserva_entrega(maria, edital, monkeypatch):
    """FR-12248."""
    from dataclasses import replace

    originais = definir.requisitos_do_edital(edital)
    da_reserva = [
        replace(r, por_modalidade=True) if r.id == str(CERTIDAO) else r for r in originais
    ]
    monkeypatch.setattr(definir, "requisitos_do_edital", lambda _: da_reserva)
    resposta = maria.post(tela(edital), {"atalho": "convocacao"})
    assert marcados(resposta) == set(map(str, DA_CONVOCACAO)) - {str(CERTIDAO)}


@pytest.mark.parametrize("existe", ["definicao", "designacao"])
def test_depois_da_primeira_parte_ficam_os_dois_formularios(maria, edital, gestor, renata, existe):
    """US5, cenário 5; FR-12247, D-008."""
    outra = pessoa("bia", nome="Bia", email="bia@ifes.edu.br")
    vincular(outra, "cefor", nomes.PAPEL)
    if existe == "definicao":
        definir_documentos(edital, gestor)
    else:
        designar_direto(edital, outra.username)
    corpo = maria.get(tela(edital)).content.decode()
    assert 'id="quem-recebe"' not in corpo
    assert "Gravar a definição" in corpo
    assert reverse("interface:formalizacao-designar", args=[edital.id]) in corpo


def test_quem_so_define_nao_recebe_o_gesto(client, edital, renata):
    """Casos-limite: o Gestor define e não designa. O envio forjado é recusado e nada grava."""
    identificar(client, "carlos", ["gestor"])
    corpo = client.get(tela(edital)).content.decode()
    assert 'id="quem-recebe"' not in corpo and "Gravar a definição" in corpo
    forjado = client.post(
        tela(edital), {"requisito": [str(HISTORICO)], "pessoa": renata, "motivo": MOTIVO}
    )
    assert forjado.status_code == 403
    assert gravados() == (0, 0)
    identificar(client, "auditora", ["auditor"])
    assert client.post(tela(edital), {"atalho": "convocacao"}).status_code == 403


def test_designar_sem_definir_continua_possivel(maria, edital, renata):
    """FR-12247."""
    corpo = maria.get(tela(edital)).content.decode()
    assert "Designar sem definir os documentos agora" in corpo
    maria.post(
        reverse("interface:formalizacao-designar", args=[edital.id]),
        {"pessoa": renata, "motivo": MOTIVO},
    )
    assert gravados() == (0, 1)
