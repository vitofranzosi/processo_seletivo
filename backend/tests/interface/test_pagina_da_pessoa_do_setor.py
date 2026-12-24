"""A página de uma pessoa para o setor da formalização (218, FR-12230 a FR-12234)."""

import re

import pytest
from django.urls import reverse

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.formalizacao.domain import nomes
from tests.fixtures.comissao import abrir_arquivo
from tests.fixtures.edital import PROFILE_ID
from tests.fixtures.formalizacao import (
    apta_noutro_perfil,
    definir_documentos,
    designar_direto,
    gerar_pacote,
    montar_cenario_da_formalizacao,
    servido,
)
from tests.integration.formalizacao.apoio import apagar, documentos_de
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.integration, pytest.mark.django_db]

OUTRO_PERFIL = "00000000-0000-0000-0000-00000000abcd"


@pytest.fixture
def cenario(gestor, api_client, manager_headers, process_payload, raiz_de_arquivos, seletor_ligado):
    montado = montar_cenario_da_formalizacao(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        aptas=3,
        indeferidas=1,
        nomes=["Alice Souza", "Bernardo Lima", "Cecília Prado"],
        prefixo="pessoa-218",
    )
    definir_documentos(montado.edital, gestor)
    return montado


@pytest.fixture
def rui(client, cenario):
    designar_direto(cenario.edital, "rui")
    identificar(client, "rui", ["formalizacao"])
    return client


def endereco(cenario, inscricao, consulta=""):
    return (
        reverse("interface:formalizacao-pessoa", args=[cenario.edital.id, inscricao.id]) + consulta
    )


def texto(resposta):
    corpo = resposta.content.decode().split("<main", 1)[1]
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", corpo))


def test_a_pagina_traz_os_documentos_e_o_leitor(rui, cenario):
    """US3, cenários 1 e 2; FR-12231, FR-12232."""
    alice = cenario.inscricoes_aptas[0]
    resposta = rui.get(endereco(cenario, alice))
    corpo, lido = resposta.content.decode(), texto(resposta)

    assert resposta.status_code == 200
    assert "Alice Souza" in lido and alice.protocolo in lido
    assert "Convocada em" in lido and "Aceite em" in lido and "Ainda não exportada" in lido
    assert "enviado na inscrição; sem conferência na convocação" in lido
    assert (
        corpo.count("data-abrir-documento data-alvo")
        == len(documentos_de(cenario.edital, alice))
        == 4
    )
    # Nada carrega sozinho, e o caminho sem script continua no link.
    assert 'src="about:blank"' in corpo and 'target="_blank"' in corpo
    assert "visualizador.js" in corpo
    assert "111.444.777-35" not in corpo and alice.email not in corpo


@pytest.mark.parametrize("quem", ["indeferida", "outro-perfil", "inexistente", "outro-edital"])
def test_fora_do_alcance_e_inexistente(client, cenario, gestor, quem):
    """US3, cenário 5; FR-12230."""
    from types import SimpleNamespace

    alvo = {
        "indeferida": lambda: cenario.indeferidas[0][0],
        "outro-perfil": lambda: apta_noutro_perfil(cenario, gestor, 80, perfil_id=OUTRO_PERFIL)[0],
        "inexistente": lambda: SimpleNamespace(id="00000000-0000-0000-0000-000000000001"),
        "outro-edital": lambda: cenario.inscricoes_aptas[0],
    }[quem]()
    if quem != "outro-edital":
        designar_direto(cenario.edital, "bia", perfis=[PROFILE_ID])
    identificar(client, "bia", ["formalizacao"])
    assert client.get(endereco(cenario, alvo)).status_code == 404


@pytest.mark.parametrize(("quem", "papeis"), [("maria", []), ("auditora", ["auditor"])])
def test_as_outras_bases_recebem_a_recusa_que_nomeia_o_papel(client, cenario, quem, papeis):
    """FR-12258; FR-3665 da `117`."""
    identificar(client, quem, papeis)
    resposta = client.get(endereco(cenario, cenario.inscricoes_aptas[0]))
    assert resposta.status_code == 403
    assert "papel Formalização" in resposta.content.decode()


def test_as_vizinhas_e_a_volta_sao_as_do_grupo(rui, cenario):
    """US3, cenário 4; FR-12233."""
    alice, bernardo, cecilia = cenario.inscricoes_aptas
    gerar_pacote(cenario.edital, bernardo)
    corpo = rui.get(endereco(cenario, alice, "?grupo=a_exportar")).content.decode()
    assert "Pessoa 1 de 2" in corpo
    assert f"{endereco(cenario, cecilia)}?grupo=a_exportar" in corpo
    assert "?grupo=a_exportar#relacao" in corpo
    # Sem relação no endereço, a de todas as aptas.
    assert "Pessoa 2 de 3" in rui.get(endereco(cenario, bernardo)).content.decode()
    assert rui.get(endereco(cenario, alice, f"?perfil={OUTRO_PERFIL}")).status_code == 404


def test_exportar_daqui_volta_a_pagina_com_a_confirmacao(rui, cenario):
    """FR-12234, FR-12225."""
    alice = cenario.inscricoes_aptas[0]
    pagina = rui.get(endereco(cenario, alice, "?grupo=a_exportar")).content.decode()
    assert f'data-volta-do-pacote="{endereco(cenario, alice)}?grupo=a_exportar"' in pagina
    resposta = rui.post(
        reverse("interface:formalizacao-exportar-pessoa", args=[cenario.edital.id, alice.id]),
        {"vez": "v1"},
    )
    pacote = resposta.cookies["gps_pacote"].value.split(".")[1]
    servido(resposta)
    lido = texto(rui.get(endereco(cenario, alice, f"?grupo=a_exportar&pacote={pacote}")))
    assert "Pacote gerado e disponibilizado para download em" in lido
    assert "com 1 pessoa." in lido
    assert "Última exportação:" in lido


def test_o_arquivo_abre_na_moldura_e_a_recusa_tambem(rui, cenario):
    """US3, cenário 3; FR-12232: a abertura e a falha vão para a trilha como antes."""
    alice = cenario.inscricoes_aptas[0]
    documento = documentos_de(cenario.edital, alice)[0]
    url = reverse(
        "interface:formalizacao-documento",
        args=[cenario.edital.id, alice.id, documento.origem, documento.objeto_id],
    )
    aberto = abrir_arquivo(rui, f"{url}?painel=1")
    assert aberto.status_code == 200
    assert aberto["X-Frame-Options"] == "SAMEORIGIN"
    assert RegistroAuditoria.objects.filter(operation=nomes.VISUALIZAR).count() == 1
    assert abrir_arquivo(rui, f"{url}?baixar=1").get("X-Frame-Options") != "SAMEORIGIN"

    apagar(documento)
    recusa = rui.get(f"{url}?painel=1")
    assert recusa.status_code == 409
    assert recusa["X-Frame-Options"] == "SAMEORIGIN"
    assert "data-recusa-no-painel" in recusa.content.decode()
    # Fora do painel, a página da área, como antes.
    assert "data-recusa-no-painel" not in rui.get(url).content.decode()
    assert RegistroAuditoria.objects.filter(operation=nomes.ARQUIVO_INDISPONIVEL).count() == 2
