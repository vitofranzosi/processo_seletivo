"""Os recursos da skill oficial não divergem do GPS (183, D-012; FR-8552 a FR-8554, FR-8559).

Quatro coisas precisam dizer o mesmo: o esquema, o núcleo de instruções, os exemplos e a tradução.
Um documento de contrato é a coisa mais fácil de deixar para trás — renomeia-se uma chave, e a
instrução continua parecendo certa. Estes casos as prendem umas às outras.
"""

import io
import json
import re
import zipfile
from pathlib import Path

import pytest

from processo_seletivo.editais.importacao import ESQUEMA, RECURSOS, leitura, pacote
from processo_seletivo.editais.importacao.traducao import traduzir

EXEMPLOS = RECURSOS / "exemplos"
INVALIDOS = EXEMPLOS / "invalidos"


def _tabela_dos_invalidos():
    linhas = (INVALIDOS / "LEIA-ME.md").read_text(encoding="utf-8").splitlines()
    tabela = {}
    for linha in linhas:
        partes = [p.strip() for p in linha.strip().strip("|").split("|")]
        if len(partes) == 3 and partes[0].endswith(".json"):
            tabela[partes[0]] = (partes[1], partes[2])
    return tabela


def _ler(caminho):
    return leitura.ler(caminho.read_bytes(), limite_bytes=1 << 20, profundidade=32)


@pytest.mark.parametrize(
    "caminho", sorted((EXEMPLOS / "validos").glob("*.json")), ids=lambda p: p.name
)
def test_todo_exemplo_valido_passa_pela_leitura_e_pela_traducao(caminho):
    traducao = traduzir(_ler(caminho), {})
    assert not traducao.bloqueios


def test_todo_invalido_esta_na_tabela_e_toda_linha_tem_arquivo():
    arquivos = {p.name for p in INVALIDOS.glob("*.json")}
    assert arquivos == set(_tabela_dos_invalidos())


@pytest.mark.parametrize("nome", sorted(_tabela_dos_invalidos()))
def test_invalido_de_leitura_ou_traducao_e_recusado_como_a_tabela_diz(nome):
    camada, trecho = _tabela_dos_invalidos()[nome]
    if camada == "dominio":
        pytest.skip(
            "a recusa do domínio é conferida contra o banco, em tests/importacao/test_exemplos.py"
        )
    if camada == "leitura":
        with pytest.raises(leitura.Recusa) as erro:
            _ler(INVALIDOS / nome)
        mensagens = " ".join(p.mensagem for p in erro.value.problemas)
    else:
        traducao = traduzir(_ler(INVALIDOS / nome), {})
        mensagens = " ".join(b["texto"] for b in traducao.bloqueios)
    assert trecho in mensagens


def test_o_nucleo_cita_as_chaves_do_esquema_e_nada_alem():
    """Guardião de deriva: cada chave de seção e cada vocabulário que o núcleo ensina existe."""
    esquema = json.loads(ESQUEMA.read_text(encoding="utf-8"))
    nucleo = (RECURSOS / "NUCLEO.md").read_text(encoding="utf-8")
    chaves = esquema["$defs"]["secao"]["properties"]["chave"]["enum"]
    # O trecho que ensina as chaves, e só ele: as `ref` de exemplo também têm hífen.
    trecho = nucleo.split("numa das 17 chaves:", 1)[1].split("\n  - ", 1)[0]
    assert set(re.findall(r"`([a-z]+(?:-[a-z]+)*)`", trecho)) == set(chaves)
    assert len(chaves) == 17
    assert (
        "gps.edital.configuracao/1" in nucleo
        and esquema["properties"]["contrato"]["const"] in nucleo
    )
    for tipo in esquema["$defs"]["pendencia"]["properties"]["tipo"]["enum"]:
        assert tipo in nucleo or tipo in (RECURSOS / "ambiguidades.md").read_text(
            encoding="utf-8"
        ), tipo


def test_o_zip_tem_os_recursos_e_a_embalagem_gerada():
    with zipfile.ZipFile(io.BytesIO(pacote.zip_da_skill())) as zip_:
        nomes = set(zip_.namelist())
        raiz = pacote.PASTA_NO_PACOTE
        esperados = {
            f"{raiz}/{c.relative_to(RECURSOS).as_posix()}" for c in pacote.arquivos_dos_recursos()
        } | {f"{raiz}/embalagens/skill/SKILL.md"}
        assert nomes == esperados
        assert zip_.read(f"{raiz}/esquema.json") == ESQUEMA.read_bytes()
        skill = zip_.read(f"{raiz}/embalagens/skill/SKILL.md").decode("utf-8")
        assert skill.startswith("---\nname: gps-arquivo-de-configuracao")
        assert skill.endswith((RECURSOS / "NUCLEO.md").read_text(encoding="utf-8"))
        assert f"{raiz}/embalagens/skill/SKILL.cabecalho.md" not in nomes


def test_o_zip_e_deterministico():
    pacote.zip_da_skill.cache_clear()
    primeiro = pacote.zip_da_skill()
    pacote.zip_da_skill.cache_clear()
    assert pacote.zip_da_skill() == primeiro


def test_os_baixaveis_sao_a_lista_literal():
    assert set(pacote.baixaveis()) == {
        "skill-gps-edital.zip",
        "esquema-gps-edital-1.json",
        "exemplo-gps-edital-1.json",
    }


def test_o_esquema_e_json_schema_valido():
    from jsonschema import Draft202012Validator

    Draft202012Validator.check_schema(json.loads(Path(ESQUEMA).read_text(encoding="utf-8")))
