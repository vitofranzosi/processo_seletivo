"""A base de CEP que vem com o sistema (245, FR-14700 a FR-14706)."""

import importlib.util
import json
import zipfile
from pathlib import Path

import pytest
from django.apps import apps

from processo_seletivo.requerimentos.domain.endereco import referencia_de_cep
from processo_seletivo.requerimentos.infrastructure import referencia_embutida

RAIZ = Path(__file__).resolve().parents[3]


@pytest.fixture
def gerador():
    caminho = RAIZ / "scripts" / "atualizar_base_de_cep.py"
    especificacao = importlib.util.spec_from_file_location("atualizar_base_de_cep", caminho)
    modulo = importlib.util.module_from_spec(especificacao)
    especificacao.loader.exec_module(modulo)
    return modulo


@pytest.mark.parametrize(
    ("cep", "logradouro", "municipio", "uf", "ibge"),
    [
        ("29040-860", "Rua Barão de Mauá", "Vitória", "ES", "3205309"),
        ("01001000", "Praça da Sé", "São Paulo", "SP", "3550308"),
        ("30.130-010", "Praça Sete de Setembro", "Belo Horizonte", "MG", "3106200"),
        # CEP da cidade inteira: sem rua, e o resto responde.
        ("29185000", "", "Fundão", "ES", "3202207"),
    ],
)
def test_responde_sem_banco_e_sem_carga(cep, logradouro, municipio, uf, ibge):
    """SC-8000: nenhum banco é tocado, e por isso o caso nem leva o marcador."""
    achado = referencia_de_cep(cep)
    assert (achado.logradouro, achado.municipio, achado.uf, achado.codigo_ibge) == (
        logradouro,
        municipio,
        uf,
        ibge,
    )


@pytest.mark.parametrize("cep", ["00000000", "99999999", "29000001", "2904086", ""])
def test_o_que_nao_existe_e_nada(cep):
    """`99999999` vinha na fonte com um endereço inventado, e é o que se digita para passar."""
    assert referencia_de_cep(cep) is None


def test_a_base_inteira_esta_ali_na_forma_esperada():
    """FR-14701: a quantidade da ficha é a do arquivo, cada linha tem seis colunas, e nada mais."""
    ficha, linhas = referencia_embutida.ficha(), 0
    with zipfile.ZipFile(referencia_embutida.ARQUIVO) as base:
        for nome in base.namelist():
            if nome == "ficha.json":
                continue
            for linha in base.read(nome).decode("utf-8").split("\n"):
                linhas += 1
                assert linha.count("\t") == 5 and linha[:3] == nome[:3], nome
    assert linhas == ficha["ceps"] > 1_200_000
    assert "MIT License" in (
        referencia_embutida.ARQUIVO.parent / "LICENCA-DA-BASE-DE-CEP.txt"
    ).read_text(encoding="utf-8")


def test_base_ilegivel_nao_impede_e_o_log_nao_leva_o_cep(monkeypatch, tmp_path):
    """FR-14705, FR-14706."""
    arquivo = tmp_path / "ceps.zip"
    arquivo.write_bytes(b"pela metade")
    monkeypatch.setattr(referencia_embutida, "ARQUIVO", arquivo)
    escritos = []
    monkeypatch.setattr(referencia_embutida.logger, "error", lambda *args: escritos.append(args))
    assert referencia_de_cep("29040860") is None
    assert escritos == [("A base de CEP não pôde ser lida: %s", "BadZipFile")]


def test_o_gerador_da_o_mesmo_arquivo_para_os_mesmos_dados(gerador, tmp_path, monkeypatch):
    """FR-14704, e o que ele lê da fonte e o que descarta."""
    fonte = tmp_path / "fonte"
    fonte.mkdir()
    registros = {
        "a": {"cep": "29040-860", "logradouro": "Rua\tBarão  de Mauá", "localidade": "Vitória"},
        "b": {"cep": "99999999", "localidade": "Inventada"},
        "c": {"cep": "123"},
    }
    for nome, registro in registros.items():
        (fonte / f"{nome}.json").write_text(
            json.dumps({**registro, "uf": "ES", "ibge": "3205309", "latitude": "-20.3"})
        )
    (fonte / "d.json").write_text("{quebrado")
    ceps = gerador.ler(fonte)
    assert ceps == {"29040860": ("Rua Barão de Mauá", "", "Vitória", "ES", "3205309")}

    um, outro = tmp_path / "1.zip", tmp_path / "2.zip"
    gerador.gravar(ceps, "2026-01-01", um)
    gerador.gravar(ceps, "2026-01-01", outro)
    assert um.read_bytes() == outro.read_bytes()
    monkeypatch.setattr(referencia_embutida, "ARQUIVO", um)
    assert referencia_de_cep("29040860").logradouro == "Rua Barão de Mauá"


def test_nao_sobrou_tabela_nem_comando_nem_temporizador():
    """FR-14703: duas respostas possíveis para o mesmo CEP seriam piores que nenhuma."""
    modelos = {modelo.__name__ for modelo in apps.get_app_config("requerimentos").get_models()}
    assert modelos == {"RequerimentoDeMatricula"}
    comandos = RAIZ / "processo_seletivo/requerimentos/management/commands"
    assert not [c.name for c in comandos.glob("*cep*")]
    assert not list((RAIZ.parent / "implantacao/systemd").glob("*cep*"))
