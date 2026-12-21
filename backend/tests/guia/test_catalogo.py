"""O catálogo do Guia: a forma, as referências e o vocabulário (203, FR-10700 a FR-10713,
FR-10741).

Roda sem banco, sobre o catálogo da release **e** sobre o demonstrativo (R-011). Hoje a release é
vazia, e passa (FR-10718); o demonstrativo prova que as verificações alcançam um tutorial de
verdade.
"""

import dataclasses
import re

import pytest

from processo_seletivo.guia import catalogo
from tests.fixtures.guia import DEMONSTRATIVO
from tests.guia import conferencia
from tests.novidades.test_catalogo import JARGAO, PALAVRAS_DO_SISTEMA

RELEASE = catalogo.ler(catalogo.ARQUIVO.read_text(encoding="utf-8"))
DEMONSTRATIVOS = catalogo.ler(DEMONSTRATIVO.read_text(encoding="utf-8"))
TODOS = RELEASE + DEMONSTRATIVOS

MINIMO = """
[[tutorial]]
id = "fazer-a-tarefa"
titulo = "Fazer a tarefa"
resumo = "Quando a tarefa se faz."
papeis = ["presidencia"]
cenario = "C08"
specs = ["018"]

[[tutorial.passo]]
texto = "Abra «Minhas atividades»."
tela = "interface:minhas-etapas"
"""


def test_o_catalogo_da_release_se_le_e_nasce_vazio():
    """FR-10700, FR-10718: os tutoriais de produção são o GUIA-2."""
    assert catalogo.tutoriais() == ()
    assert catalogo.disponiveis() == ()


def _assinaturas(tutorial):
    """O que identifica o demonstrativo além do id: renomear o id não basta para o contrabandear."""
    passos = tuple(" ".join(catalogo.normalizar(p.texto).split()) for p in tutorial.passos)
    return {
        ("id", tutorial.id),
        ("titulo", catalogo.normalizar(tutorial.titulo)),
        ("passos", passos),
        ("telas", tuple(sorted({p.tela for p in tutorial.passos}))),
    }


def test_o_demonstrativo_nunca_esta_no_catalogo_da_release():
    """FR-10718: o demonstrativo prova os guardiões, e não ensina ninguém. Nem pelo id, nem pelo
    título, nem pelos passos, nem pelo conjunto de telas (achado 4 do code review do #671). É esta
    verificação, e não a de cima, que continua valendo depois do primeiro tutorial (GUIA-2)."""
    demonstrativo = set().union(*(_assinaturas(t) for t in DEMONSTRATIVOS))
    for tutorial in RELEASE:
        assert not _assinaturas(tutorial) & demonstrativo, tutorial.id


def test_o_demonstrativo_renomeado_ainda_e_recusado():
    (demonstrativo,) = DEMONSTRATIVOS
    renomeado = dataclasses.replace(demonstrativo, id="decidir-um-recurso")
    assert _assinaturas(renomeado) & _assinaturas(demonstrativo) - {("id", demonstrativo.id)}


def test_o_tutorial_minimo_se_le_com_os_rotulos_extraidos():
    (tutorial,) = catalogo.ler(MINIMO)
    assert tutorial.passos[0].rotulos == ("Minhas atividades",)
    assert tutorial.papeis_do(tutorial.passos[0]) == ("presidencia",)


@pytest.mark.parametrize(
    ("troca", "mensagem"),
    [
        (('titulo = "Fazer a tarefa"', ""), "falta 'titulo'"),
        (('cenario = "C08"', ""), "falta 'cenario'"),
        (('specs = ["018"]', 'specs = ["018"]\nimagem = "tela.png"'), "campo desconhecido imagem"),
        (('specs = ["018"]', 'specs = ["018"]\ncaptura = "x"'), "campo desconhecido captura"),
        (('id = "fazer-a-tarefa"', 'id = "Fazer"'), "'id' deve ser minúsculo"),
        # O `$` de `match` aceitaria a quebra de linha no fim (achado 9).
        (('id = "fazer-a-tarefa"', 'id = "fazer-a-tarefa\\n"'), "'id' deve ser minúsculo"),
        (
            (
                'tela = "interface:minhas-etapas"',
                'tela = "interface:minhas-etapas"\nparametros = 3',
            ),
            "'parametros' deve ser uma tabela",
        ),
        (('cenario = "C08"', 'cenario = "oito"'), "código como C08"),
        (("«Minhas atividades»", "«Minhas atividades"), "« sem »"),
        (("«Minhas atividades»", "«»"), "rótulo vazio"),
        (("«Minhas atividades»", "«Convocar os 3 titulares»"), "tem número"),
        (
            (
                'tela = "interface:minhas-etapas"',
                'tela = "interface:minhas-etapas"\npapeis = ["gestor"]',
            ),
            "não está nos papéis do tutorial",
        ),
        (('titulo = "Fazer a tarefa"', f'titulo = "{"x" * 81}"'), "passa de 80"),
        (
            (
                'specs = ["018"]',
                'specs = ["018"]\npalavras_de_busca = ["a", "b", "c", "d", "e", "f"]',
            ),
            "até 5 palavras de busca",
        ),
    ],
)
def test_o_tutorial_malformado_e_recusado_dizendo_onde(troca, mensagem):
    """FR-10701, FR-10704, FR-10707, FR-10709, FR-10741: a mensagem diz o tutorial e o campo."""
    with pytest.raises(catalogo.CatalogoInvalido, match=mensagem) as recusa:
        catalogo.ler(MINIMO.replace(*troca))
    assert "tutorial 1" in str(recusa.value)


def test_mais_de_dez_passos_pede_duas_tarefas():
    passo = (
        '\n[[tutorial.passo]]\ntexto = "Abra «Minhas atividades»."\n'
        'tela = "interface:minhas-etapas"\n'
    )
    with pytest.raises(catalogo.CatalogoInvalido, match="divida a tarefa em duas"):
        catalogo.ler(MINIMO + passo * 10)


def test_id_repetido_e_recusado():
    with pytest.raises(catalogo.CatalogoInvalido, match="se repete"):
        catalogo.ler(MINIMO + MINIMO)


def test_o_arquivo_so_tem_tutoriais():
    with pytest.raises(catalogo.CatalogoInvalido, match="sobra nota"):
        catalogo.ler(MINIMO + '\n[[nota]]\nid = "x"\n')


def test_os_papeis_vem_do_vocabulario_que_o_gps_ja_tem():
    """FR-10702, `D-004`: o catálogo de papéis concedíveis e as bases do resolvedor da `161`."""
    assert catalogo.nome_do_papel("julgador") == "Julgador de recursos"
    assert catalogo.nome_do_papel("presidencia") == "Presidência"
    assert catalogo.papel_existe("designacao")
    assert not catalogo.papel_existe("comissao")


@pytest.mark.parametrize("tutorial", TODOS, ids=lambda t: t.id)
def test_rota_papel_cenario_ancora_e_spec_existem(tutorial):
    """FR-10710, FR-10713."""
    assert conferencia.referencias(tutorial) == []


@pytest.mark.parametrize("tutorial", TODOS, ids=lambda t: t.id)
def test_o_texto_fala_a_lingua_de_quem_opera_fora_dos_rotulos(tutorial):
    """FR-10706, R-013: dentro das « » o rótulo é como a tela o escreve; fora, o vocabulário das
    Novidades. E nenhuma pessoa pelo nome: nem o ator fictício do cenário."""
    textos = [tutorial.titulo, tutorial.resumo, tutorial.antes, tutorial.depois]
    textos += [passo.texto for passo in tutorial.passos]
    for texto in textos:
        fora = catalogo.MARCA.sub("", texto)
        assert not JARGAO.search(fora), (tutorial.id, JARGAO.search(fora).group(0))
        assert not PALAVRAS_DO_SISTEMA.search(fora), (tutorial.id, fora)
        assert not re.search(r"\btreino\.", texto), (tutorial.id, texto)


def test_as_referencias_quebradas_se_dizem_uma_a_uma():
    """FR-10717: uma linha por falta, com o tutorial e o passo."""
    (tutorial,) = catalogo.ler(
        MINIMO.replace('["presidencia"]', '["comissao"]')
        .replace('"C08"', '"C99"')
        .replace('["018"]', '["999"]')
        .replace("interface:minhas-etapas", "interface:minhas-etapa")
        .replace('specs = ["999"]', 'specs = ["999"]\ndocumentacao = "ancora-que-nao-existe"')
        # Uma rota que existe, mas não é da gestão (FR-10710): o Guia é da gestão.
        + '\n[[tutorial.passo]]\ntexto = "Abra a vitrine."\ntela = "portal:vitrine"\n'
    )
    falhas = conferencia.referencias(tutorial)
    assert falhas == [
        "fazer-a-tarefa: o papel 'comissao' não existe no GPS",
        "fazer-a-tarefa: o cenário C99 não existe",
        "fazer-a-tarefa: a âncora 'ancora-que-nao-existe' não existe na Documentação",
        "fazer-a-tarefa: a spec 999 não existe",
        'fazer-a-tarefa, passo 1: a tela "interface:minhas-etapa" não existe na gestão',
        'fazer-a-tarefa, passo 2: a tela "portal:vitrine" não existe na gestão',
    ]


def test_o_passo_diz_o_que_distingue_a_tela_numa_rota_de_varias():
    """Achado 2: as seis etapas da composição são `interface:compor-etapa`."""
    (tutorial,) = catalogo.ler(
        MINIMO.replace(
            'tela = "interface:minhas-etapas"',
            'tela = "interface:compor-etapa"\nparametros = { etapa = "cronograma" }',
        )
    )
    (passo,) = tutorial.passos
    assert passo.parametros == {"etapa": "cronograma"}
    assert passo.e_a_tela("interface:compor-etapa", {"etapa": "cronograma", "edital_id": "x"})
    assert not passo.e_a_tela("interface:compor-etapa", {"etapa": "perfis"})
    assert not passo.e_a_tela("interface:compor-etapa", {})
