"""O catálogo em código confere com o contrato, linha a linha (222, FR-12406, FR-12449, D-018).

As tabelas 1 e 3 de `contracts/verificacoes.md` são a forma em que a regra é revisada por quem
conhece a operação. Se o código e a tabela discordarem, um dos dois foi mudado sozinho — e o que
este teste impede é descobrir isso em produção.
"""

import re
from datetime import timedelta
from pathlib import Path

from django.utils.module_loading import import_string

from processo_seletivo.diagnostico import catalogo
from processo_seletivo.diagnostico.domain import nomes

CONTRATO = (
    Path(__file__).resolve().parents[4]
    / "specs/222-diagnostico-do-ambiente/contracts/verificacoes.md"
).read_text(encoding="utf-8")

CRITICIDADE = {"C": nomes.CRITICA, "I": nomes.IMPORTANTE, "F": nomes.INFORMATIVA}
APLICABILIDADE = {"O": nomes.OBRIGATORIA, "P": nomes.OPCIONAL, "K": nomes.CONDICIONAL}
NIVEL = {"C": nomes.CONFIGURADO, "D": nomes.DISPONIVEL, "T": nomes.TESTADO, "—": ""}
VALIDADE = {"15 min": timedelta(minutes=15), "24 h": timedelta(hours=24)}
RESPONSAVEL = {
    "App": catalogo.APP,
    "Infra": catalogo.INFRA,
    "Correio": catalogo.CORREIO,
    "Dir": catalogo.DIRETORIO,
}


def _secao(titulo):
    inicio = CONTRATO.index(titulo)
    fim = CONTRATO.find("\n## ", inicio + 1)
    return CONTRATO[inicio : fim if fim != -1 else None]


def _linhas(secao):
    """As linhas de dados da primeira tabela da seção: as que começam por um código entre crases."""
    return [
        [celula.strip() for celula in linha.strip().strip("|").split("|")]
        for linha in secao.splitlines()
        if re.match(r"^\| `[a-z-]+` \|", linha)
    ]


def test_cada_verificacao_do_contrato_esta_no_catalogo_como_o_contrato_diz():
    linhas = _linhas(_secao("## 1. As verificações"))
    assert len(linhas) == 26
    do_contrato = {
        linha[0].strip("`"): {
            "nome": linha[1],
            "grupo": linha[2],
            "criticidade": CRITICIDADE[linha[3]],
            "aplicabilidade": APLICABILIDADE[linha[4]],
            "continua": linha[5] == "sim",
            "nivel": NIVEL[linha[6]],
            "validade": VALIDADE[linha[7]],
            "responsavel": RESPONSAVEL[linha[8]],
        }
        for linha in linhas
    }
    do_codigo = {
        v.codigo: {
            "nome": v.nome,
            "grupo": v.grupo,
            "criticidade": v.criticidade,
            "aplicabilidade": v.aplicabilidade,
            "continua": v.continua,
            "nivel": v.nivel,
            "validade": v.validade,
            "responsavel": v.responsavel,
        }
        for v in catalogo.VERIFICACOES
    }
    assert do_codigo == do_contrato


def test_a_dependencia_das_capacidades_e_a_tabela_do_contrato():
    secao = _secao("## 3. As capacidades")
    cabecalho = next(linha for linha in secao.splitlines() if linha.startswith("| Verificação |"))
    capacidades = [celula.strip() for celula in cabecalho.strip().strip("|").split("|")][1:]
    assert capacidades == [nome for _, nome, _ in catalogo.CAPACIDADES]

    do_contrato = {nome: set() for nome in capacidades}
    for linha in _linhas(secao):
        for nome, marca in zip(capacidades, linha[1:], strict=True):
            if marca == "●":
                do_contrato[nome].add(linha[0].strip("`"))
    do_codigo = {nome: set(verificacoes) for _, nome, verificacoes in catalogo.CAPACIDADES}
    assert do_codigo == do_contrato


def test_sao_oito_capacidades_com_os_codigos_do_contrato_de_saida():
    assert [codigo for codigo, _, _ in catalogo.CAPACIDADES] == [
        "inscricao-de-candidatos",
        "acesso-da-equipe-institucional",
        "submissao-de-documentos",
        "avaliacao-e-classificacao",
        "geracao-de-publicacoes",
        "convocacao-e-notificacoes",
        "formalizacao",
        "recuperacao-de-dados",
    ]


def test_toda_capacidade_depende_so_de_verificacao_que_existe():
    for _, nome, verificacoes in catalogo.CAPACIDADES:
        assert set(verificacoes) <= set(catalogo.POR_CODIGO), nome
        assert len(set(verificacoes)) == len(verificacoes), nome


def test_toda_verificacao_tem_os_dois_textos_e_uma_sonda_que_existe():
    """FR-12406: o que deixa de funcionar e o que fazer, em toda entrada do catálogo."""
    for verificacao in catalogo.VERIFICACOES:
        assert verificacao.depende.strip().endswith("."), verificacao.codigo
        assert verificacao.o_que_fazer.strip().endswith("."), verificacao.codigo
        assert callable(import_string(verificacao.sonda)), verificacao.codigo
        assert verificacao.grupo in catalogo.GRUPOS


def test_as_evidencias_da_infraestrutura_nao_sao_verificacao_do_gps():
    """FR-12441: a origem as distingue, e elas não têm nível de evidência."""
    da_infraestrutura = [v for v in catalogo.VERIFICACOES if v.origem == nomes.INFRAESTRUTURA]
    assert [v.codigo for v in da_infraestrutura] == [
        "evidencia-backup",
        "evidencia-restauracao",
        "evidencia-certificado",
        "evidencia-verificacao-externa",
    ]
    assert all(v.nivel == "" and v.grupo == catalogo.G_INFRA for v in da_infraestrutura)


def test_a_continua_nao_le_arquivo_de_candidato_nem_consulta_terceiro():
    """FR-12415, FR-12424, FR-12433: a amostra e a fonte do sorteio ficam fora da contínua."""
    continuas = {v.codigo for v in catalogo.do_conjunto(nomes.CONTINUA)}
    assert "documentos-integridade" not in continuas
    assert "fonte-do-sorteio" not in continuas
    assert "rotina-verificacao-continua" not in continuas
    assert len(catalogo.do_conjunto(nomes.COMPLETA)) == 26
    assert len(continuas) == 23
