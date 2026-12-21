"""O resolvedor de responsáveis (161, FR-6906, FR-6907, FR-6908, FR-6916; R-001, R-003).

Duas camadas, como o módulo: `quem_pratica` sobre `Bases` montadas à mão, sem banco — é onde cada
papel da derivação acha a sua base —, e `ler(edital)` contra o banco, com os predicados que as telas
usam: inativo, revogado, suspenso e fora da unidade não contam.
"""

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone

from processo_seletivo.comissoes.models import AlocacaoAConferencia, Funcao, MembroComissao
from processo_seletivo.formalizacao.models import DesignacaoParaFormalizacao
from processo_seletivo.interface import andamento as a
from processo_seletivo.interface import responsaveis as r
from processo_seletivo.seguranca.models import RevogacaoDeVinculo, Vinculo
from tests.fixtures.andamento import certame_p1

P = r.Pessoa


def _bases():
    maria, joao, ana, paula = (
        P("maria", "Maria"),
        P("joao", "João"),
        P("ana", "Ana"),
        P("p", "Paula"),
    )
    return r.Bases(
        presidentes=[maria],
        alocados={"e1": [(joao, 1)]},
        conferencia=[(maria, None), (ana, "perfil-b")],
        designacoes=[(P("f", "Fábio"), ("perfil-a",))],
        por_papel={a.PUBLICA: [paula], a.JULGA: [], a.ACESSOS: [ana], a.RETIFICA: []},
    )


def _texto(quem):
    return [(q.nome, q.texto_das_bases) for q in quem]


def test_cada_papel_da_derivacao_acha_a_sua_base():
    bases = _bases()
    assert _texto(bases.quem_pratica(a.CONDUZ)) == [("Maria", "presidência")]
    assert _texto(bases.quem_pratica(a.AVALIA, etapa_id="e1")) == [("João", "alocação à Etapa")]
    assert bases.quem_pratica(a.AVALIA, etapa_id="outra") == []
    assert _texto(bases.quem_pratica(a.SETOR)) == [("Fábio", "designação para a formalização")]
    assert _texto(bases.quem_pratica(a.PUBLICA)) == [("Paula", "papel Publicador na unidade")]
    assert bases.quem_pratica(a.JULGA) == [], "sem vínculo, sem ninguém"
    assert _texto(bases.quem_pratica(a.ACESSOS)) == [
        ("Maria", "presidência"),
        ("Ana", "papel administração de acessos na unidade"),
    ]


def test_a_mesma_pessoa_aparece_uma_vez_com_as_bases_juntas():
    """Caso-limite: preside e está alocada à conferência (FR-6908)."""
    assert _texto(_bases().quem_pratica(a.CONFERE, perfil_id="perfil-a")) == [
        ("Maria", "presidência; alocação à conferência")
    ]


def test_a_conferencia_de_um_perfil_nao_cobre_o_outro():
    bases = _bases()
    assert [q.nome for q in bases.quem_pratica(a.CONFERE, perfil_id="perfil-a")] == ["Maria"]
    assert [q.nome for q in bases.quem_pratica(a.CONFERE, perfil_id="perfil-b")] == ["Maria", "Ana"]


def test_o_papel_que_nao_nomeia_base_nao_diz_quem_pode():
    """A Retificação em curso não é providência com base (R-001): `None`, e não "sem ninguém"."""
    assert _bases().quem_pratica(a.RETIFICACAO) is None
    assert _bases().quem_pratica("") is None


# ---------------------------------------------------------------------------------------------
# A leitura, contra o banco
# ---------------------------------------------------------------------------------------------


@pytest.fixture
def p1(gestor, api_client, manager_headers, process_payload):
    return certame_p1(gestor, api_client, manager_headers, process_payload)


def _pessoa(username, nome, *, ativa=True):
    return get_user_model().objects.create(
        username=username, first_name=nome, email=f"{username}@exemplo.test", is_active=ativa
    )


def _vinculo(pessoa, escopo, papel):
    return Vinculo.objects.create(
        pessoa=pessoa,
        escopo=escopo,
        papel=papel,
        concedido_em=timezone.now(),
        concedido_por="teste-161",
        motivo="teste do resolvedor",
    )


@pytest.mark.django_db(transaction=True)
@pytest.mark.integration
def test_a_comissao_e_as_alocacoes_vigentes(p1):
    bases = r.ler(p1["edital"])

    assert [p.subject for p in bases.presidentes] == ["maria"]
    assert [p.subject for p, _ in bases.alocados[str(p1["etapa"])]] == ["joao"]


@pytest.mark.django_db(transaction=True)
@pytest.mark.integration
def test_alocacao_e_vinculo_inativos_nao_contam(p1):
    """FR-6916: a base é a que a tela aceita hoje."""
    agora = timezone.now()
    joao = p1["membros"]["joao"]
    joao.alocacoes.update(ativo=False, inativado_em=agora, inativado_por="teste")
    AlocacaoAConferencia.objects.create(
        membro=joao,
        edital=p1["edital"],
        ativo=False,
        criado_em=agora,
        criado_por="teste",
        inativado_em=agora,
        inativado_por="teste",
        unidade_de_atuacao=p1["edital"].processo.institution_scope,
    )
    MembroComissao.objects.filter(identity_subject="maria").update(
        ativo=False, inativado_em=agora, inativado_por="teste"
    )

    bases = r.ler(p1["edital"])
    assert bases.presidentes == [] and not bases.tem_presidencia
    assert bases.alocados == {} and bases.conferencia == []


@pytest.mark.django_db(transaction=True)
@pytest.mark.integration
def test_a_presidencia_e_lida_como_a_derivacao_le_e_pelo_nome(p1):
    """UX-724: a pessoa institucional aparece pelo nome, nunca pelo identificador.

    **A presidência é a que a derivação lê** (code review do #660): vínculo ativo, sem tirar quem
    está suspenso, como `andamento._presidentes_ativos`. Tirá-la só aqui faria o bloco dizer
    "Comissão sem presidência" ao lado de um "O que fazer agora" que trata a condução como dela. Que
    nenhuma das duas leituras considere a suspensão é achado à parte
    (`doc/achado-comissao-suspensa-e-deriva-do-orcamento.md`).
    """
    from processo_seletivo.interface import andamento

    processo = p1["processo"]
    for subject, nome, ativa in (
        ("pessoa-161-ativa", "Rita Presidente", True),
        ("pessoa-161-suspensa", "Sérgio Suspenso", False),
    ):
        _pessoa(subject, nome, ativa=ativa)
        MembroComissao.objects.create(
            processo=processo,
            identity_subject=subject,
            funcao=Funcao.PRESIDENTE,
            criado_em=timezone.now(),
            criado_por="teste",
        )

    presidentes = r.ler(p1["edital"]).presidentes
    assert {p.subject for p in presidentes} == andamento._presidentes_ativos(processo)
    nomes = {p.nome for p in presidentes}
    assert {"Rita Presidente", "Sérgio Suspenso"} <= nomes
    assert not any(nome.startswith("pessoa-") for nome in nomes)


@pytest.mark.django_db(transaction=True)
@pytest.mark.integration
def test_o_papel_da_unidade_e_lido_pelo_vinculo_vigente_da_unidade_do_edital(p1):
    """FR-6907: vínculo vigente na unidade do Edital, e nenhuma outra fonte."""
    escopo = p1["edital"].processo.institution_scope
    vigente = _pessoa("pessoa-161-pub", "Paula Publicadora")
    revogada = _pessoa("pessoa-161-rev", "Renato Revogado")
    fora = _pessoa("pessoa-161-fora", "Fernanda de Fora")
    suspensa = _pessoa("pessoa-161-susp", "Sônia Suspensa", ativa=False)
    _vinculo(vigente, escopo, "publicador")
    RevogacaoDeVinculo.objects.create(
        vinculo=_vinculo(revogada, escopo, "publicador"),
        revogado_em=timezone.now(),
        revogado_por="teste",
        motivo="teste",
    )
    _vinculo(fora, "OUTRA-UNIDADE", "publicador")
    _vinculo(suspensa, escopo, "publicador")
    _vinculo(vigente, escopo, "julgador")

    bases = r.ler(p1["edital"])
    assert _texto(bases.quem_pratica(a.PUBLICA)) == [
        ("Paula Publicadora", "papel Publicador na unidade")
    ], "no papel da unidade, a suspensa não conta: sem ator, a tela a recusa"
    assert [q.nome for q in bases.quem_pratica(a.JULGA)] == ["Paula Publicadora"]
    assert bases.quem_pratica(a.RETIFICA) == []


@pytest.mark.django_db(transaction=True)
@pytest.mark.integration
def test_a_designacao_conta_so_com_o_papel_formalizacao_vigente(p1):
    """FR-3667 da `117`: revogar o papel corta as designações — e o bloco não as nomeia."""
    edital = p1["edital"]
    escopo = edital.processo.institution_scope
    com_papel = _pessoa("pessoa-161-form", "Fátima Formalização")
    sem_papel = _pessoa("pessoa-161-semp", "Saulo Sem Papel")
    _vinculo(com_papel, escopo, "formalizacao")
    for pessoa in (com_papel, sem_papel):
        DesignacaoParaFormalizacao.objects.create(
            edital=edital,
            pessoa=pessoa.username,
            perfis=[],
            motivo="teste",
            designado_por="maria",
            unidade_de_atuacao=escopo,
            designado_em=timezone.now(),
        )

    assert _texto(r.ler(edital).quem_pratica(a.SETOR)) == [
        ("Fátima Formalização", "designação para a formalização")
    ]
