"""A elevação com limite, e o guardião que torna a reconstrução possível (201, research T-014).

A aplicação de um modelo de referência do GPS se reconstrói a partir do evento: o arquivo, elevado
**até** a versão de esquema registrada e deslocado pela âncora registrada, tem de dar o resumo
aplicado (FR-10426, D-010). Isso só vale enquanto nenhum degrau reescrever chave que já existe — o
que hoje é verdade por construção, porque cada `elevar_*` acrescenta só o que falta. Este arquivo
prende essa propriedade: um degrau futuro que precisar reescrever chave quebra aqui, no PR que o
fizer, e não na reconstrução de um derivado antigo.
"""

import pytest

from processo_seletivo.publicacoes.domain import elevacao
from processo_seletivo.publicacoes.domain.elevacao import VERSAO_DE_ORIGEM, elevar
from processo_seletivo.shared.canonical import SCHEMA_VERSION

VERSOES = range(VERSAO_DE_ORIGEM, SCHEMA_VERSION + 1)


def conteudo_v4():
    """Uma entidade de cada nível que a elevação alcança, na forma mais antiga que ela aceita."""
    return {
        "schemaVersion": VERSAO_DE_ORIGEM,
        "stages": [{"id": "etapa"}],
        "profiles": [{"id": "perfil", "classificationMilestones": [{"id": "marco"}]}],
        "schedule": [{"id": "evento"}],
        "documentRequirements": [{"id": "documento"}],
    }


@pytest.mark.parametrize("ate", VERSOES)
def test_elevar_ate_n_para_no_degrau_n(ate):
    assert elevar(conteudo_v4(), ate=ate)["schemaVersion"] == ate


@pytest.mark.parametrize("ate", VERSOES)
def test_elevar_por_partes_da_o_mesmo_que_elevar_de_uma_vez(ate):
    """`elevar(elevar(x, ate=N))` é `elevar(x)`: o caminho em dois trechos não muda o destino."""
    assert elevar(elevar(conteudo_v4(), ate=ate)) == elevar(conteudo_v4())


def test_o_padrao_e_o_esquema_vigente():
    assert elevar(conteudo_v4()) == elevar(conteudo_v4(), ate=SCHEMA_VERSION)


def _sentinelas(degraus):
    return {chave: f"declarado-{chave}" for degrau in degraus.values() for chave in degrau}


@pytest.mark.parametrize(
    "nivel,degraus",
    [
        ("stages", elevacao.DEGRAUS),
        ("schedule", elevacao.DEGRAUS_DE_EVENTO),
        ("documentRequirements", elevacao.DEGRAUS_DE_DOCUMENTO),
    ],
)
def test_nenhum_degrau_reescreve_a_chave_que_ja_existe(nivel, degraus):
    """Toda chave que algum degrau escreve, declarada antes com outro valor, atravessa intacta."""
    declarado = _sentinelas(degraus)
    conteudo = {**conteudo_v4(), nivel: [{"id": "x", **declarado}]}

    for ate in VERSOES:
        elevado = elevar(conteudo, ate=ate)[nivel][0]
        assert {chave: elevado[chave] for chave in declarado} == declarado, ate


def test_nenhum_degrau_reescreve_a_chave_do_perfil_nem_a_do_marco():
    do_perfil = _sentinelas(elevacao.DEGRAUS_DE_PERFIL)
    do_marco = _sentinelas(elevacao.DEGRAUS_DE_MARCO)
    conteudo = {
        **conteudo_v4(),
        "profiles": [
            {"id": "p", **do_perfil, "classificationMilestones": [{"id": "m", **do_marco}]}
        ],
    }
    for ate in VERSOES:
        perfil = elevar(conteudo, ate=ate)["profiles"][0]
        marco = perfil["classificationMilestones"][0]
        # A coleção dos marcos é a lista acima, e não a sentinela: o que se confere são as demais.
        assert {c: perfil[c] for c in do_perfil if c != "classificationMilestones"} == {
            c: v for c, v in do_perfil.items() if c != "classificationMilestones"
        }
        assert {c: marco[c] for c in do_marco} == do_marco


def test_nenhum_degrau_da_raiz_reescreve_a_chave_que_ja_existe():
    declarado = _sentinelas(elevacao.DEGRAUS_DA_RAIZ)
    conteudo = {**conteudo_v4(), **declarado}
    for ate in VERSOES:
        elevado = elevar(conteudo, ate=ate)
        assert {chave: elevado[chave] for chave in declarado} == declarado


def test_um_degrau_acrescentado_depois_nao_muda_o_que_se_eleva_ate_o_registrado(monkeypatch):
    """O caso de prova da SC-4210, no nível da função: o degrau novo só vale acima do limite."""
    registrado = SCHEMA_VERSION
    antes = elevar(conteudo_v4(), ate=registrado)
    monkeypatch.setitem(elevacao.DEGRAUS_DE_EVENTO, SCHEMA_VERSION + 1, {"degrauFicticio": "x"})
    monkeypatch.setattr(
        elevacao, "VERSOES_ELEVAVEIS", frozenset(range(VERSAO_DE_ORIGEM, SCHEMA_VERSION + 2))
    )

    assert elevar(conteudo_v4(), ate=registrado) == antes
    assert elevar(conteudo_v4(), ate=SCHEMA_VERSION + 1)["schedule"][0]["degrauFicticio"] == "x"
