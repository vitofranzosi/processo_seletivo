"""Gera a base de CEP que vai dentro do sistema (245, FR-14701, FR-14704).

**Não se roda no servidor.** Quem desenvolve o GPS roda isto uma vez, quando a fonte publica dados
novos, e entrega o resultado como qualquer mudança do sistema: a atualização leva a base junto.

    python scripts/atualizar_base_de_cep.py <pasta ou .zip da fonte> --instantaneo 2025-09-28

A fonte é o banco de CEPs do Confea (github.com/gpfconfea/banco-ceps, licença MIT), um JSON por CEP.
Latitude e longitude são descartadas na leitura, pela razão da D-008 da `029`.

**O mesmo conteúdo dá o mesmo arquivo**, byte a byte: ordem fixa e data fixa em cada entrada. Rodar
de novo sem dado novo não cria mudança para revisar.
"""

import argparse
import json
import sys
import zipfile
from collections import defaultdict
from pathlib import Path

DESTINO = (
    Path(__file__).resolve().parents[1] / "processo_seletivo" / "requerimentos" / "dados/ceps.zip"
)
FONTE = "github.com/gpfconfea/banco-ceps"


def _textos(origem: Path):
    if zipfile.is_zipfile(origem):
        with zipfile.ZipFile(origem) as arquivo:
            for nome in arquivo.namelist():
                if nome.endswith(".json"):
                    yield arquivo.read(nome).decode("utf-8")
        return
    for caminho in origem.rglob("*.json"):
        yield caminho.read_text(encoding="utf-8")


def _limpo(valor) -> str:
    # A tabulação separa as colunas e a quebra separa os CEPs: nenhuma das duas cabe num valor.
    return " ".join(str(valor or "").split())


def ler(origem: Path) -> dict[str, tuple]:
    ceps = {}
    for texto in _textos(origem):
        try:
            registro = json.loads(texto)
        except json.JSONDecodeError:
            # A fonte é montada por raspagem, e publica a lista dos que falharam: um registro
            # ilegível não derruba os outros.
            continue
        cep = "".join(c for c in str(registro.get("cep") or "") if c.isdigit())
        # `99999999` vem na fonte com um endereço inventado: é o que se digita para passar da tela.
        if len(cep) != 8 or len(set(cep)) == 1:
            continue
        ceps[cep] = (
            _limpo(registro.get("logradouro")),
            _limpo(registro.get("bairro")),
            _limpo(registro.get("localidade")),
            _limpo(registro.get("uf")),
            _limpo(registro.get("ibge")),
        )
    return ceps


def gravar(ceps: dict[str, tuple], instantaneo: str, destino: Path = DESTINO) -> None:
    """Uma entrada por começo de CEP: a consulta abre só a dela, e não o arquivo inteiro."""
    faixas = defaultdict(list)
    for cep in sorted(ceps):
        faixas[cep[:3]].append("\t".join((cep, *ceps[cep])))
    ficha = {"fonte": FONTE, "instantaneo": instantaneo, "ceps": len(ceps)}
    destino.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as arquivo:

        def por(nome, texto):
            entrada = zipfile.ZipInfo(nome, date_time=(1980, 1, 1, 0, 0, 0))
            entrada.compress_type = zipfile.ZIP_DEFLATED
            arquivo.writestr(entrada, texto.encode("utf-8"), compresslevel=9)

        por("ficha.json", json.dumps(ficha, ensure_ascii=False, sort_keys=True))
        for faixa in sorted(faixas):
            por(f"{faixa}.tsv", "\n".join(faixas[faixa]))


def main():
    leitor = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    leitor.add_argument("origem", type=Path)
    leitor.add_argument("--instantaneo", required=True, help="a data dos dados, em aaaa-mm-dd")
    opcoes = leitor.parse_args()
    ceps = ler(opcoes.origem)
    if len(ceps) < 1_000_000:
        # O país tem mais de um milhão: menos que isso é arquivo errado ou pela metade.
        sys.exit(f"Só {len(ceps)} CEPs lidos. Nada foi gravado.")
    gravar(ceps, opcoes.instantaneo)
    print(f"{len(ceps)} CEPs em {DESTINO} ({DESTINO.stat().st_size / 1e6:.1f} MB).")


if __name__ == "__main__":
    main()
