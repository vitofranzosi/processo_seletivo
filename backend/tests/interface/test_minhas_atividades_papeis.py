"""Minhas atividades com os papéis da unidade e a formalização (196, incremento B).

Cada caso monta **um** cenário (a idempotência da publicação faz dois colidirem) e lê a página como
a pessoa a lê. A coerência com o Centro é a guarda: a linha é a célula SUA do Centro do Edital
(D-003), e o pré-filtro só decide onde a derivação roda (R-004).
"""

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.interface import andamento as a
from processo_seletivo.interface import atividades as at
from tests.fixtures.andamento import certame_s1
from tests.fixtures.convocacao import montar_cenario_da_convocacao
from tests.fixtures.formalizacao import (
    definir_documentos,
    designar_direto,
    montar_cenario_da_formalizacao,
)
from tests.interface.conftest import identificar
from tests.seguranca.apoio import pessoa, vincular

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


@pytest.fixture
def base(gestor, api_client, manager_headers, process_payload, seletor_ligado):
    return gestor, api_client, manager_headers, process_payload


def abrir(client):
    resposta = client.get(reverse("interface:minhas-etapas"))
    assert resposta.status_code == 200
    return resposta.context["atividades"], resposta.content.decode()


def suas_no_centro(client, edital):
    resposta = client.get(reverse("interface:pagina-anterior", args=[edital.id]))
    assert resposta.status_code == 200
    return [item for item in resposta.context["nivel_1"].itens if item.sua]


@pytest.fixture
def espiao(monkeypatch):
    chamadas = []
    original = a.do_edital

    def do_edital(edital, ator, **kwargs):
        chamadas.append(edital.id)
        return original(edital, ator, **kwargs)

    monkeypatch.setattr(a, "do_edital", do_edital)
    return chamadas


# --- US1: quem publica --------------------------------------------------------------------------


def test_a_publicadora_ve_o_que_o_centro_lhe_diz_seu_e_com_a_base_do_papel(client, base):
    """FR-9814, FR-9809, SC-3601 (o primeiro caso), R-004: sem presidir, ela vê a publicação."""
    edital, _, _ = montar_cenario_da_convocacao(*base, prefixo="196-publicadora")
    identificar(client, "paula.publicadora", ["publicador"])
    atividades, html = abrir(client)

    centro = [item for item in suas_no_centro(client, edital) if item.responsavel == a.PUBLICA]
    linhas = [li for g in atividades.para_fazer for li in g.linhas]
    for item in centro:
        assert any(li.edital.id == edital.id and li.providencia.ato == item.ato for li in linhas), (
            f"'{item.ato}' é sua no Centro e não está na página"
        )
    publicar = [li for li in linhas if li.providencia.responsavel == a.PUBLICA]
    assert all(li.bases == (at.PUBLICADOR,) for li in publicar)
    if publicar:
        assert "como Publicador" in html


def test_a_publicadora_de_outra_unidade_nao_ve_nada_e_a_derivacao_nao_roda(client, base, espiao):
    """FR-9805: a base de papel alcança a unidade em que o papel vale, e só ela."""
    montar_cenario_da_convocacao(*base, prefixo="196-outra-unidade")
    identificar(client, "paula.publicadora", ["publicador"], escopo="outra-unidade")
    atividades, _ = abrir(client)
    assert atividades.para_fazer == []
    assert espiao == []


def test_sem_resultado_a_publicar_o_publicador_nao_paga_a_derivacao(client, base, espiao):
    """D-009, FR-9844, FR-9845: o pré-filtro decide onde a derivação roda.

    Desde 18/12 (FR-9815), as inscrições enviadas sem homologação também são trabalho do
    Publicador: o S1 homologa as dele antes, para que não reste nada a publicar."""
    from tests.fixtures.inscricoes_publicadas import publicar

    certame = certame_s1(*base)
    publicar(certame, "HOMOLOGACAO", chave="s1-homologacao")
    identificar(client, "paula.publicadora", ["publicador"])
    abrir(client)
    assert espiao == []


# --- US6: o Gestor --------------------------------------------------------------------------------


def test_o_gestor_ve_a_conducao_so_onde_ninguem_preside(client, base):
    """FR-9806, FR-9807, SC-3601 (o terceiro caso): a mesma regra na página e no Centro."""
    from processo_seletivo.comissoes.models import MembroComissao

    certame = certame_s1(*base)
    identificar(client, "carlos", ["gestor"])
    com_presidencia, _ = abrir(client)
    assert not any(at.GESTAO in g.bases for g in com_presidencia.para_fazer)

    MembroComissao.objects.filter(processo=certame["edital"].processo).update(
        ativo=False, inativado_em=timezone.now()
    )
    sem_presidencia, html = abrir(client)
    # As do Processo inteiro (constituir a comissão) não são de Edital, e não estão no Centro.
    conducao = [
        g
        for g in sem_presidencia.para_fazer
        if at.GESTAO in g.bases and not g.providencia.natureza.startswith("processo_")
    ]
    assert conducao, "sem presidência ativa, a condução é do Gestor"
    centro = suas_no_centro(client, certame["edital"])
    for grupo in conducao:
        assert any(item.ato == grupo.ato for item in centro), grupo.ato


# --- US4: a formalização --------------------------------------------------------------------------


@pytest.fixture
def formalizacao(
    gestor, api_client, manager_headers, process_payload, raiz_de_arquivos, seletor_ligado
):
    return montar_cenario_da_formalizacao(
        gestor, api_client, manager_headers, process_payload, aptas=2, prefixo="196-formalizacao"
    )


def test_a_presidencia_ve_definir_os_documentos(client, formalizacao):
    """FR-9820, linha 82: definir é de quem conduz."""
    identificar(client, "maria", [])
    atividades, _ = abrir(client)
    assert any(g.ato == "Definir os documentos que vão ao setor" for g in atividades.para_fazer)


def test_designar_e_da_presidencia_e_de_quem_administra_os_acessos_uma_linha_so(
    client, formalizacao, gestor
):
    """FR-9820, FR-9811, linha 83, SC-3601 (o segundo caso)."""
    from processo_seletivo.seguranca.acessos import GERIR

    definir_documentos(formalizacao.edital, gestor)
    identificar(client, "maria", [])
    atividades, _ = abrir(client)
    designar = [g for g in atividades.para_fazer if g.ato == "Designar quem recebe os documentos"]
    assert len(designar) == 1 and designar[0].bases == (at.PRESIDENCIA,)

    # O seletor de demonstração não concede `acesso:gerir`: a leitura, com o ator dela.
    from processo_seletivo.seguranca.domain import Actor

    gil = Actor("gil.acessos", formalizacao.edital.institution_scope, frozenset({GERIR}))
    atividades = at.ler(gil, vinculos=[], atribuicoes=[], carga={})
    designar = [g for g in atividades.para_fazer if g.ato == "Designar quem recebe os documentos"]
    assert designar and designar[0].bases == (at.ACESSOS,)


def test_o_setor_designado_ve_exportar_com_quantas_aguardam(client, formalizacao, gestor):
    """FR-9820, linha 84: "designada a você"."""
    from processo_seletivo.formalizacao.domain import nomes

    rui = pessoa("rui", nome="Rui Registro", email="rui@ifes.edu.br")
    vincular(rui, "cefor", nomes.PAPEL)
    definir_documentos(formalizacao.edital, gestor)
    designar_direto(formalizacao.edital, rui.username)
    identificar(client, rui.username, ["formalizacao"])
    atividades, _ = abrir(client)
    exportar = [g for g in atividades.para_fazer if at.DESIGNACAO in g.bases]
    assert exportar, [g.ato for g in atividades.para_fazer]
    assert exportar[0].providencia.contagem == 2


# --- US5: o Edital antes da publicação ------------------------------------------------------------


@pytest.mark.usefixtures("de_antes_da_217")
def test_os_atos_do_edital_vao_a_todo_portador_do_papel_com_quem_iniciou(
    client, api_client, manager_headers, process_payload, seletor_ligado
):
    """FR-9822, Q-MA-3, R-006: a leitura da `104`, com a base do papel e quem iniciou."""
    from processo_seletivo.processos.models import Edital
    from tests.fixtures.edital import actor_headers, complete_draft

    criado = api_client.post(
        "/api/v1/admin/processos", process_payload, format="json", **manager_headers
    )
    edital = Edital.objects.get(processo_id=criado.json()["id"])

    identificar(client, "eva.elaboradora", ["elaborador"])
    atividades, html = abrir(client)
    [continuar] = [g for g in atividades.para_fazer if g.ato == "Continuar a elaboração"]
    assert continuar.bases == (at.ELABORADOR,)
    assert f"iniciado por {edital.created_by}" in html

    elabora = actor_headers("ana.elaboradora", ["edital:elaborar", "edital:submeter"])
    api_client.put(
        f"/api/v1/admin/editais/{edital.id}/rascunho",
        complete_draft(),
        format="json",
        **{**elabora, "HTTP_IF_MATCH": '"1"'},
    )
    api_client.post(
        f"/api/v1/admin/editais/{edital.id}/submissoes",
        format="json",
        **{**elabora, "HTTP_IF_MATCH": '"2"'},
    )
    identificar(client, "bruno.homologador", ["homologador"])
    atividades, html = abrir(client)
    [homologar] = [g for g in atividades.para_fazer if g.ato == "Homologar o Edital"]
    assert homologar.bases == (at.HOMOLOGADOR,)
    assert homologar.providencia.desde is not None
    assert "desde " in html


# --- US4: o recurso -------------------------------------------------------------------------------


def test_instruir_o_recurso_e_de_quem_conduz_e_decidir_e_do_julgador(
    client, gestor, api_client, manager_headers, process_payload, seletor_ligado
):
    """FR-9819, linha 67a: a instrução ganha dono; o Julgador continua com a decisão."""
    from processo_seletivo.recursos.application.instruir import instruir
    from tests.fixtures.recursos_us4 import cenario_julgavel

    peca = cenario_julgavel(
        gestor, api_client, manager_headers, process_payload, seed=196, codigo="1960"
    )
    # Quem preside, com ou sem o papel de julgar: a linha pede ação, e o link abre a tela de
    # instrução (197, FR-9961, FR-9962). Até a `197` a única tela era a peça de quem julga, e o #643
    # tornara a linha impedida para quem presidia sem julgar.
    for papeis in (["julgador"], []):
        identificar(client, "maria", papeis)
        atividades, html = abrir(client)
        instruir_ = [g for g in atividades.para_fazer if g.ato == "Instruir 1 recurso admitido"]
        assert instruir_, (papeis, [g.ato for g in atividades.para_fazer])
        assert not any(g.ato.startswith("Instruir") for g in atividades.impedidas)
        url = instruir_[0].providencia.url
        assert url == reverse("interface:recurso-instrucao", args=[peca["recurso"].id])
        assert client.get(url).status_code == 200
        assert "Hoje a instrução fica na tela de julgamento do recurso" not in html

    identificar(client, "marta.julgadora", ["julgador"])
    atividades, _ = abrir(client)
    atos = [g.ato for g in atividades.para_fazer]
    assert "Decidir recursos (1)" in atos and not any(a.startswith("Instruir") for a in atos)

    instruir(
        actor=gestor,
        recurso_id=peca["recurso"].id,
        parecer=True,
        razao="O parecer atacado, para o julgamento.",
        idempotency_key="196-instruir",
    )
    identificar(client, "maria", [])
    atividades, _ = abrir(client)
    assert not any(g.ato.startswith("Instruir") for g in atividades.para_fazer)
    assert not any(g.ato.startswith("Instruir") for g in atividades.impedidas)


def test_a_pendencia_de_instruir_e_o_parecer_a_anexar_e_nao_a_falta_de_anexo(
    client, raiz_de_arquivos, gestor, api_client, manager_headers, process_payload, seletor_ligado
):
    """197, FR-9964: a linha existe enquanto o parecer atacado, com texto, não foi anexado.

    Um documento anexado por iniciativa não a resolve, porque o parecer continua faltando. O
    parecer anexado a resolve, ainda que nenhum documento tenha sido. O recurso contra a
    publicação, que não tem parecer, não gera linha (é o C08, em `test_centro_nos_cenarios.py`).
    """
    from processo_seletivo.recursos.application.instruir import instruir
    from tests.fixtures.instrucao import autoridade, cenario_instruivel

    montado = cenario_instruivel(
        gestor, api_client, manager_headers, process_payload, seed=198, codigo="1980"
    )
    instruir(
        actor=autoridade(),
        recurso_id=montado["recurso"].id,
        documento_ids=[str(montado["documento"].id)],
        idempotency_key="197-documento",
    )
    identificar(client, "maria", [])
    atividades, _ = abrir(client)
    assert any(g.ato == "Instruir 1 recurso admitido" for g in atividades.para_fazer)

    instruir(
        actor=autoridade(),
        recurso_id=montado["recurso"].id,
        parecer=True,
        idempotency_key="197-parecer",
    )
    atividades, _ = abrir(client)
    for grupo in (atividades.para_fazer, atividades.impedidas):
        assert not any(g.ato.startswith("Instruir") for g in grupo)


# --- US5 e US6: as atividades do Processo inteiro -------------------------------------------------


def test_o_gestor_ve_constituir_a_comissao_e_encerrar_o_processo(client, base):
    """FR-9821 (linha 8), FR-9827 (linha 86, Q-MA-4): pelo estado do Processo, em lote."""
    from processo_seletivo.comissoes.models import MembroComissao
    from processo_seletivo.processos.models import Edital

    certame = certame_s1(*base)
    processo = certame["edital"].processo
    identificar(client, "carlos", ["gestor"])
    atividades, _ = abrir(client)
    assert not any(g.ato.startswith("Constituir") for g in atividades.para_fazer)

    MembroComissao.objects.filter(processo=processo).update(
        ativo=False, inativado_em=timezone.now()
    )
    atividades, html = abrir(client)
    [constituir] = [g for g in atividades.para_fazer if g.ato.startswith("Constituir")]
    assert constituir.primeira.contexto == f"Processo {processo.institutional_code}"
    assert reverse("interface:comissao", args=[processo.id]) in html

    Edital.objects.filter(processo=processo).update(status=Edital.Status.ENCERRADO)
    atividades, html = abrir(client)
    assert any(g.ato == "Encerrar o Processo" for g in atividades.para_fazer)
    assert reverse("interface:processo-ato", args=[processo.id, "encerrar"]) in html
