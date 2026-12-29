"""Onde o nome civil aparece, por varredura das telas (243, FR-14502 a FR-14504, SC-7900, SC-7903).

Uma lista de telas escrita à mão deixaria de fora justamente a que ninguém lembrou. Aqui o teste
abre **toda** rota `GET` que o cenário consegue preencher, com a pessoa tendo nome social, e procura
o civil.
"""

import re

import pytest
from django.http import FileResponse
from django.urls import URLPattern, URLResolver, reverse

from processo_seletivo.interface import urls as da_gestao
from processo_seletivo.portal import urls as do_portal
from tests.fixtures.edital import PROFILE_ID
from tests.fixtures.formalizacao import (
    convocar_direto,
    definir_documentos,
    designar_direto,
    gerar_pacote,
    inscrever,
    montar_cenario_da_formalizacao,
    tirar_a_aptidao,
)
from tests.fixtures.nome_social import LIA, conta_de, informar
from tests.integration.formalizacao.apoio import (
    abrir_zip,
    baixar,
    comprovante_da,
    pastas,
    relacao,
    verificar,
)
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.integration, pytest.mark.django_db(transaction=True)]
CIVIL = "Leandro Quintela Prado"

#: As da FR-14503 que um `GET` alcança, com o papel que as abre.
MOSTRAM_OS_DOIS = {
    "gestor": {"documentos-da-convocacao"},
    "formalizacao": {"formalizacao-pessoa"},
    "apoio": set(),
    "auditor": set(),
}


@pytest.fixture
def cenario(gestor, api_client, manager_headers, process_payload, raiz_de_arquivos, settings):
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    cenario = montar_cenario_da_formalizacao(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        aptas=2,
        nomes=[CIVIL, "Outra Pessoa"],
    )
    definir_documentos(cenario.edital, gestor)
    designar_direto(cenario.edital, "rui")
    # Uma pessoa já decidida, e outra com a convocação em aberto: é nesta que alguém confere.
    informar(cenario.aptas[0][0])
    em_aberto = inscrever(cenario.edital, 90, nome=CIVIL)
    cenario.sem_resposta = [(em_aberto, convocar_direto(cenario.edital, em_aberto))]
    informar(em_aberto, "Lia Prado")
    return cenario


def _enderecos(modulo, espaco, valores):
    """`{nome: endereço}` de toda rota cujos argumentos o cenário tem."""
    achados = {}

    def rotas(padroes, de_cima=()):
        for rota in padroes:
            argumentos = {*de_cima, *rota.pattern.converters}
            if isinstance(rota, URLResolver):
                yield from rotas(rota.url_patterns, argumentos)
            elif isinstance(rota, URLPattern) and rota.name:
                yield rota, argumentos

    for rota, argumentos in rotas(modulo.urlpatterns):
        if set(argumentos) <= set(valores):
            achados[rota.name] = reverse(
                f"{espaco}:{rota.name}", kwargs={a: valores[a] for a in argumentos}
            )
    return achados


def _valores(cenario, pessoa=None):
    inscricao, convocacao = pessoa or cenario.aptas[0]
    return {
        "edital_id": cenario.edital.id,
        "processo_id": cenario.edital.processo_id,
        "inscricao_id": inscricao.id,
        "convocacao_id": convocacao.id,
        "marco_id": convocacao.marco_id,
        "perfil_id": PROFILE_ID,
        "conta_id": conta_de(inscricao).pk,
    }


def _corpo(resposta):
    if isinstance(resposta, FileResponse) or resposta.streaming:
        resposta.close()
        return ""
    return resposta.content.decode("utf-8", "ignore")


@pytest.mark.parametrize("papel", list(MOSTRAM_OS_DOIS))
def test_nenhuma_tela_da_gestao_traz_o_civil_fora_das_declaradas(cenario, client, papel):
    quem = {"formalizacao": "rui", "gestor": "carlos"}.get(papel, "ana")
    identificar(client, quem, [papel])
    abertas, com_o_civil, com_o_social = 0, set(), set()
    enderecos = [
        par
        for pessoa in (cenario.aptas[0], cenario.sem_resposta[0])
        for par in _enderecos(da_gestao, "interface", _valores(cenario, pessoa)).items()
    ]
    for nome, endereco in enderecos:
        resposta = client.get(endereco)
        if resposta.status_code != 200:
            continue
        abertas += 1
        corpo = _corpo(resposta)
        # Inteiro ou em pedaços: o primeiro nome sozinho já exporia a pessoa.
        if re.search("Leandro|Quintela", corpo, re.I):
            com_o_civil.add(nome)
        if LIA in corpo:
            com_o_social.add(nome)
    assert com_o_civil == MOSTRAM_OS_DOIS[papel]
    if papel != "auditor":
        assert com_o_social, f"nenhuma das {abertas} telas mostrou a pessoa: a varredura não mediu"


def test_o_portal_mostra_o_civil_so_a_propria_pessoa(cenario, client):
    publicas = _enderecos(do_portal, "portal", {"edital_id": cenario.edital.id})
    for nome, endereco in publicas.items():
        assert not re.search("Leandro|Quintela", _corpo(client.get(endereco)), re.I), nome

    inscricao = cenario.aptas[0][0]
    sessao = client.session
    sessao["portal_identidade"] = str(conta_de(inscricao).pk)
    sessao.save()
    com_o_civil = {
        nome
        for nome, endereco in _enderecos(do_portal, "portal", _valores(cenario)).items()
        if re.search("Leandro|Quintela", _corpo(client.get(endereco)), re.I)
    }
    # O arquivo é o do dia do envio, e ali só havia o civil.
    dela = {"meus-dados", "comprovante", "comprovante-pdf", "inscricao", "requerimento", "revisao"}
    assert com_o_civil <= dela
    assert "meus-dados" in com_o_civil
    assert LIA in _corpo(client.get(reverse("portal:inscricoes")))


def test_o_pacote_do_setor_traz_os_dois_na_relacao_e_o_social_nas_pastas(cenario, client):
    identificar(client, "rui", ["formalizacao"])
    pacote = abrir_zip(
        baixar(client, cenario.edital, comprovante_da(verificar(client, cenario.edital)))
    )
    assert not [n for n in pacote.namelist() if re.search("Leandro|Quintela", n, re.I)]
    assert any(LIA in pasta for pasta in pastas(pacote))
    _, colunas, linhas = relacao(pacote)
    assert colunas[:4] == ["Perfil", "Nome", "Nome civil", "Protocolo"]
    assert sorted(linha[1:3] for linha in linhas) == [
        [LIA, CIVIL],
        ["Outra Pessoa", "Outra Pessoa"],
    ]


def test_o_setor_acha_pelos_dois_nomes_e_a_comissao_so_pelo_social(cenario, client):
    identificar(client, "rui", ["formalizacao"])
    pagina = reverse("interface:formalizacao-edital", args=[cenario.edital.id])
    for termo in ("Quintela", "lia prado"):
        assert LIA in client.post(pagina, {"q": termo}).content.decode(), termo

    identificar(client, "carlos", ["gestor"])
    _, convocacao = cenario.aptas[0]
    quadro = reverse("interface:convocacao", args=[cenario.edital.id, convocacao.marco_id])
    vezes = {
        termo: client.get(quadro, {"q": termo}).content.decode().count(LIA)
        for termo in ("lia prado", "Quintela", "ninguém com este nome")
    }
    # A página cita a pessoa noutros blocos; a busca pelo civil não acha nada.
    assert vezes["lia prado"] > vezes["Quintela"] == vezes["ninguém com este nome"]


def test_o_setor_acha_pelo_civil_quem_deixou_de_ser_apta(cenario, gestor, client):
    """Matriculada pelo civil, e procurada por ele quando desistiu."""
    inscricao, convocacao = cenario.aptas[0]
    gerar_pacote(cenario.edital, inscricao)
    tirar_a_aptidao(cenario.edital, gestor, convocacao)
    identificar(client, "rui", ["formalizacao"])
    pagina = reverse("interface:formalizacao-edital", args=[cenario.edital.id])
    corpo = client.post(pagina, {"q": "Quintela"}).content.decode()
    # Até o histórico, que cita todo mundo de cada pacote.
    achadas = corpo.split('id="historico-de-exportacoes"')[0]
    assert LIA in achadas and "Ninguém com esse nome" not in achadas


def test_quem_so_acompanha_nao_ve_o_civil_nos_documentos(cenario, client):
    """A página é a mesma; o nome civil só aparece a quem confere."""
    _, convocacao = cenario.sem_resposta[0]
    pagina = reverse(
        "interface:documentos-da-convocacao",
        args=[cenario.edital.id, convocacao.marco_id, convocacao.id],
    )
    identificar(client, "carlos", ["gestor"])
    assert CIVIL in client.get(pagina).content.decode()
    identificar(client, "ana", ["auditor"])
    assert CIVIL not in client.get(pagina).content.decode()


def test_conferir_identidade_revela_o_civil_com_motivo(cenario, client):
    identificar(client, "carlos", ["gestor"])
    inscricao = cenario.aptas[0][0]
    corpo = client.post(
        reverse("interface:conferir-identidade", args=[inscricao.id]), {"motivo": "Dúvida no RG"}
    ).content.decode()
    assert "<dt>Nome social</dt><dd>Lia Prado</dd>" in corpo
    assert f"<dt>Nome civil</dt><dd>{CIVIL}</dd>" in corpo
