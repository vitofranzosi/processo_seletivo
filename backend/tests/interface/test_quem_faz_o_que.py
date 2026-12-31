"""O bloco "Quem faz o quê neste Edital" no Centro de Controle (161).

Sobre o certame P1 da `127`: `maria` preside; `joao` está alocado à Prova didática, com duas
inscrições atribuídas e nenhuma concluída; a Análise documental não tem ninguém alocado, e a
Entrevista é declarada sem efeito no GPS. É o Edital em que a presidência mais precisa da pergunta:
há trabalho em aberto e há uma Etapa sem ninguém. E a unidade não tem vínculo de Publicador — a
identidade do seletor é declarada na sessão —, de modo que as duas publicações das inscrições que a
`196` cobra dizem "sem ninguém" (FR-6907), até que um vínculo seja concedido.
"""

import re

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.comissoes.models import AlocacaoEtapa, Funcao, MembroComissao
from processo_seletivo.interface import andamento as a
from processo_seletivo.interface import quem_faz_o_que as qf
from processo_seletivo.processos.models import ProcessoSeletivo
from tests.fixtures.andamento import certame_p1
from tests.fixtures.comissao import constituir
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

PROVA, ANALISE = "Prova didática", "Análise documental"
PROIBIDAS = ("atrasad", "seu prazo", "prazo da comissão", "parado")


@pytest.fixture
def p1(gestor, api_client, manager_headers, process_payload, seletor_ligado):
    return certame_p1(gestor, api_client, manager_headers, process_payload)


def centro(client, edital, subject="maria", papeis=()):
    identificar(client, subject, list(papeis))
    resposta = client.get(reverse("interface:detalhe", args=[edital.id]))
    assert resposta.status_code == 200
    return resposta


def html_do_bloco(resposta):
    texto = resposta.content.decode()
    if 'id="quem-faz-o-que"' not in texto:
        return ""
    depois = texto.split('id="quem-faz-o-que"', 1)[1]
    return depois.split('id="administracao"', 1)[0].split('id="listas-titulo"', 1)[0]


def publicador_na_unidade(edital):
    """Um vínculo vigente de Publicador na unidade do Edital, com uma pessoa institucional."""
    from django.contrib.auth import get_user_model

    from processo_seletivo.seguranca.models import Vinculo

    pessoa = get_user_model().objects.create(
        username="pessoa-161-publicadora", first_name="Paula Publicadora", is_active=True
    )
    Vinculo.objects.create(
        pessoa=pessoa,
        escopo=edital.processo.institution_scope,
        papel="publicador",
        concedido_em=timezone.now(),
        concedido_por="teste-161",
        motivo="teste do bloco",
    )


def linhas_que_contam(bloco):
    return [linha for frente in bloco.frentes for linha in frente.linhas if linha.conta]


def etapa(bloco, nome):
    return next(e for frente in bloco.frentes for e in frente.etapas if e.nome == nome)


# ---------------------------------------------------------------------------------------------
# US1: quem responde por cada frente
# ---------------------------------------------------------------------------------------------


def test_as_linhas_sao_as_providencias_do_centro_fase_a_fase(client, p1):
    """SC-2290, FR-6905: 100% nos dois sentidos, na fase que o Centro dá, com o mesmo título."""
    resposta = centro(client, p1["edital"])
    composto, bloco = resposta.context["centro"], resposta.context["quem_faz_o_que"]

    do_bloco = [(f.fase.chave, linha.item) for f in bloco.frentes for linha in f.linhas]
    do_centro = [(fase.chave, item) for fase in composto.fases for item in fase.providencias]
    assert do_bloco == do_centro and do_centro, "as mesmas providências, na mesma ordem"
    html = html_do_bloco(resposta)
    for _, item in do_centro:
        assert item.titulo in html


def test_o_bloco_fica_depois_da_primeira_dobra_e_recolhido(client, p1):
    """FR-6900 (R-3 da revisão de 21/12): depois da grade, antes de "Onde cada lista está"."""
    texto = centro(client, p1["edital"]).content.decode()
    grade, bloco, listas = (
        texto.index('class="cc-grade cc-grade-das-acoes'),
        texto.index('id="quem-faz-o-que"'),
        texto.index('id="listas-titulo"'),
    )
    assert grade < bloco < listas
    assert '<details class="cartao qf-bloco" id="quem-faz-o-que">' in texto, "fechado"


def test_cada_etapa_com_os_alocados_e_a_conta_da_mesa(client, p1):
    """FR-6913: a Prova didática com `joao` e as 2 pendentes da Mesa, a mesma conta da `171`."""
    bloco = centro(client, p1["edital"]).context["quem_faz_o_que"]

    prova = etapa(bloco, PROVA)
    assert [(al.quem.subject, al.pendentes) for al in prova.alocados] == [("joao", 2)]
    assert not prova.sem_ninguem


def test_a_presidencia_e_voce_e_o_nome_vem_com_a_base(client, p1):
    """FR-6908, FR-6912: o alto diz quem preside; quem olha é "você"."""
    resposta = centro(client, p1["edital"])
    html = html_do_bloco(resposta)

    assert "<strong>Preside a comissão:</strong> você." in html
    assert 'joao <span class="qf-bases">(alocação à Etapa · 2 pendentes)</span>' in html
    assert qf.NOTA_DO_GESTOR in html


def test_a_etapa_sem_efeito_no_gps_nao_diz_pendentes(client, p1):
    """R-004: sem panorama não há a conta, e "nada pendente" afirmaria o que não se leu."""
    AlocacaoEtapa.objects.create(
        membro=p1["membros"]["joao"],
        edital=p1["edital"],
        etapa_id=_id_da_etapa(p1, "Entrevista"),
        criado_em=timezone.now(),
        criado_por="teste",
    )
    bloco = centro(client, p1["edital"]).context["quem_faz_o_que"]

    entrevista = etapa(bloco, "Entrevista")
    assert [(al.quem.subject, al.pendentes) for al in entrevista.alocados] == [("joao", None)]


def _id_da_etapa(p1, nome):
    from processo_seletivo.publicacoes.application.selectors import effective_version

    conteudo = effective_version(edital_id=p1["edital"].id, at=timezone.now()).content
    return next(e["id"] for e in conteudo["stages"] if e["name"] == nome)


# ---------------------------------------------------------------------------------------------
# US2: o que está sem ninguém
# ---------------------------------------------------------------------------------------------


def test_a_etapa_sem_alocacao_conta_no_titulo_e_leva_a_alocacao(client, p1):
    """US2, FR-6909, FR-6913, UX-720: a Etapa vazia, com o link da Equipe."""
    resposta = centro(client, p1["edital"])
    bloco = resposta.context["quem_faz_o_que"]

    analise = etapa(bloco, ANALISE)
    assert analise.sem_ninguem and not analise.alocados
    equipe = reverse("interface:comissao", args=[p1["processo"].id])
    alocacoes = f"{equipe}?edital={p1['edital'].id}"
    assert analise.url_da_base == alocacoes
    html = html_do_bloco(resposta)
    assert "Sem avaliador designado." in html and f'href="{alocacoes}"' in html
    publicacoes = linhas_que_contam(bloco)
    assert {linha.item.p.responsavel for linha in publicacoes} == {a.PUBLICA}
    vazias = [e.nome for f in bloco.frentes for e in f.etapas if e.sem_ninguem]
    assert vazias == [ANALISE, "Entrevista"], (
        "a sem efeito no GPS também: tenha ou não o que avaliar"
    )
    assert bloco.sem_ninguem == len(vazias) + len(publicacoes)
    assert f"!</span> {bloco.sem_ninguem} sem ninguém</span>" in html


def test_sem_ausencia_o_titulo_nao_fala_em_sem_ninguem(client, p1):
    """UX-720, SC-2292: nunca "0 sem ninguém"."""
    constituir_alocando_a_analise(p1)
    publicador_na_unidade(p1["edital"])
    resposta = centro(client, p1["edital"])

    assert resposta.context["quem_faz_o_que"].sem_ninguem == 0
    summary = html_do_bloco(resposta).split("</summary>", 1)[0]
    assert "sem ninguém" not in summary


def constituir_alocando_a_analise(p1):
    for nome in (ANALISE, "Entrevista"):
        AlocacaoEtapa.objects.create(
            membro=p1["membros"]["joao"],
            edital=p1["edital"],
            etapa_id=_id_da_etapa(p1, nome),
            criado_em=timezone.now(),
            criado_por="teste",
        )


def test_a_comissao_sem_presidencia_conta_e_diz_que_o_gestor_responde(client, p1):
    """FR-6912 (Q-161-1, a recomendada), FR-6911 com a R-4 da revisão de 21/12."""
    MembroComissao.objects.filter(processo=p1["processo"], identity_subject="maria").update(
        ativo=False, inativado_em=timezone.now(), inativado_por="teste"
    )
    resposta = centro(client, p1["edital"], "carlos", ["gestor"])
    bloco = resposta.context["quem_faz_o_que"]

    assert bloco.sem_presidencia
    assert bloco.sem_ninguem == 3 + len(linhas_que_contam(bloco)), (
        "a presidência, as duas Etapas sem alocação e as publicações sem vínculo de Publicador"
    )
    html = html_do_bloco(resposta)
    assert "Comissão sem presidência." in html and qf.NOTA_SEM_PRESIDENCIA in html
    conducao = [
        linha
        for frente in bloco.frentes
        for linha in frente.linhas
        if linha.item.p.responsavel == a.CONDUZ and linha.item.p.situacao in a.A_PRATICAR
    ]
    assert conducao and all(linha.sem_ninguem and not linha.conta for linha in conducao), (
        "cada ato de condução diz sem ninguém, e a ausência conta uma vez só, no alto"
    )


def test_processo_encerrado_nao_diz_sem_ninguem_da_comissao(client, p1):
    """Caso-limite: o bloco diz uma vez que a comissão não pratica mais nada."""
    ProcessoSeletivo.objects.filter(pk=p1["processo"].pk).update(
        status=ProcessoSeletivo.Status.ENCERRADO
    )
    resposta = centro(client, p1["edital"])
    bloco = resposta.context["quem_faz_o_que"]

    assert not etapa(bloco, ANALISE).sem_ninguem
    contam = linhas_que_contam(bloco)
    assert all(linha.item.p.responsavel == a.PUBLICA for linha in contam), (
        "os papéis da unidade continuam contando: só a comissão para"
    )
    assert bloco.sem_ninguem == len(contam)
    assert qf.PROCESSO_ENCERRADO in html_do_bloco(resposta)


# ---------------------------------------------------------------------------------------------
# US4: o que o bloco não diz
# ---------------------------------------------------------------------------------------------


def test_o_bloco_tem_a_nota_de_cobertura_e_nao_fala_em_atraso(client, p1):
    """FR-6917 a FR-6920, SC-2293."""
    html = html_do_bloco(centro(client, p1["edital"])).lower()

    assert qf.COBERTURA.lower() in html
    assert "o que este bloco não mostra" in html
    for palavra in PROIBIDAS:
        assert palavra not in html, palavra
    assert not re.search(r"há \d+ dias?", html), "FR-6918"


# ---------------------------------------------------------------------------------------------
# US5: quem vê, e o custo
# ---------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("subject", "papeis", "ve"),
    [
        ("maria", [], True),
        ("carlos", ["gestor"], True),
        ("auditora", ["auditor"], True),
        ("joao", [], False),
        ("paula", ["publicador"], False),
        ("julio", ["julgador"], False),
        ("elisa", ["elaborador"], False),
        ("hugo", ["homologador"], False),
    ],
)
def test_quem_ve_o_bloco(client, p1, subject, papeis, ve):
    """FR-6901, SC-2296: a presidência, o Gestor e a auditoria; os demais, sem ele."""
    resposta = centro(client, p1["edital"], subject, papeis)

    assert (resposta.context["quem_faz_o_que"] is not None) is ve
    assert ('id="quem-faz-o-que"' in resposta.content.decode()) is ve


def test_quem_nao_ve_o_bloco_nao_paga_a_leitura(client, p1, monkeypatch):
    """FR-6924: para quem não vê, nem o resolvedor roda."""

    def proibido(*args, **kwargs):
        raise AssertionError("o bloco foi lido para quem não o vê")

    monkeypatch.setattr(qf, "ler", proibido)
    centro(client, p1["edital"], "joao")


def _consultas_do_bloco(client, p1):
    identificar(client, "maria", [])
    contador = {}
    original = qf.ler

    def medindo(*args, **kwargs):
        global _ultimo_bloco
        with CaptureQueriesContext(connection) as capturadas:
            saida = original(*args, **kwargs)
        contador["consultas"] = list(capturadas)
        _ultimo_bloco = saida
        return saida

    qf.ler = medindo
    try:
        client.get(reverse("interface:detalhe", args=[p1["edital"].id]))
    finally:
        qf.ler = original
    return contador["consultas"]


def test_o_custo_do_bloco_nao_cresce_com_alocados_nem_designacoes(client, p1):
    """FR-6923, SC-2294: o mesmo número com 2 e com 10 alocados, e com 1 e com 5 designações.

    A primeira medição tem 2 alocados, e não 1: o P1 já aloca `joao` à Prova didática, e o membro
    institucional entra junto. O que o SC-2294 prende é o número não crescer entre as duas.

    **Pelo caminho real** (code review do #660): cada designado tem pessoa e o papel Formalização
    vigente — sem eles, o resolvedor descartaria a designação, e o teste não mediria nada —, e um
    membro alocado é institucional (`pessoa-…`), para que a leitura dos nomes entre nas duas
    medições.
    """
    from django.contrib.auth import get_user_model

    from processo_seletivo.formalizacao.models import DesignacaoParaFormalizacao
    from processo_seletivo.seguranca.models import Vinculo

    edital = p1["edital"]
    escopo = edital.processo.institution_scope

    def designar(quantas, inicio):
        for n in range(inicio, inicio + quantas):
            pessoa = get_user_model().objects.create(
                username=f"pessoa-161-setor-{n}", first_name=f"Setor {n}", is_active=True
            )
            Vinculo.objects.create(
                pessoa=pessoa,
                escopo=escopo,
                papel="formalizacao",
                concedido_em=timezone.now(),
                concedido_por="teste-161",
                motivo="teste do orçamento",
            )
            DesignacaoParaFormalizacao.objects.create(
                edital=edital,
                pessoa=pessoa.username,
                perfis=[],
                motivo="teste",
                designado_por="maria",
                unidade_de_atuacao=escopo,
                designado_em=timezone.now(),
            )

    def alocar(membros):
        for membro in membros.values():
            AlocacaoEtapa.objects.create(
                membro=membro,
                edital=edital,
                etapa_id=p1["etapa"],
                criado_em=timezone.now(),
                criado_por="teste",
            )

    get_user_model().objects.create(
        username="pessoa-161-membro", first_name="Marta Institucional", is_active=True
    )
    alocar(
        constituir(
            _gestor(), p1["processo"], [("pessoa-161-membro", Funcao.MEMBRO)], prefixo="qf-161-i"
        )
    )
    designar(1, 0)
    com_um = _consultas_do_bloco(client, p1)
    bloco_com_um = _ultimo_bloco
    assert len(_designados(bloco_com_um)) == 1

    alocar(
        constituir(
            _gestor(),
            p1["processo"],
            [(f"membro{n}", Funcao.MEMBRO) for n in range(8)],
            prefixo="qf-161",
        )
    )
    designar(4, 1)
    com_dez = _consultas_do_bloco(client, p1)
    assert len(_designados(_ultimo_bloco)) == 5

    assert len(com_dez) == len(com_um), [q["sql"][:90] for q in com_dez]
    assert len(com_um) <= 7, "o teto do plano (R-006)"


_ultimo_bloco = None


def _designados(bloco):
    conclusao = [f for f in bloco.frentes if f.fase.chave == "conclusao"]
    return (conclusao[0].designacoes or []) if conclusao else []


def _gestor():
    from tests.conftest import ator_institucional

    return ator_institucional("carlos", "comissao:gerir")


def test_abrir_o_bloco_nao_grava_nada(client, p1):
    """FR-6921, SC-2295: só leituras."""
    for consulta in _consultas_do_bloco(client, p1):
        assert consulta["sql"].lstrip().upper().startswith("SELECT"), consulta["sql"]


def test_o_papel_da_unidade_sem_vinculo_diz_o_que_leu_e_com_vinculo_nomeia(client, p1):
    """FR-6907, FR-6926 (R-1 da revisão de 21/12): a publicação das inscrições, pelo Publicador."""
    html = html_do_bloco(centro(client, p1["edital"]))
    assert "nenhum vínculo de Publicador registrado na unidade" in html
    assert "ninguém pode" not in html

    publicador_na_unidade(p1["edital"])
    html = html_do_bloco(centro(client, p1["edital"]))
    assert 'Paula Publicadora <span class="qf-bases">(papel Publicador na unidade)</span>' in html
    assert "nenhum vínculo de Publicador" not in html
