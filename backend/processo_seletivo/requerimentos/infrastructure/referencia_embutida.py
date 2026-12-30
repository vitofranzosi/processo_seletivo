"""A porta do endereço sobre a base de CEP que vem dentro do sistema (245, FR-14700 a FR-14703).

**Não há carga, nem tabela, nem rotina.** A base é um arquivo do repositório, `dados/ceps.zip`, e
chega ao servidor com o código. A versão anterior a guardava em tabela, carregada por comando a
partir de um arquivo de 379 MB que alguém precisava baixar, pôr no servidor e repor todo mês: na
prática, nenhum ambiente a tinha, e o campo de CEP não preenchia nada.

**A consulta abre só a faixa do CEP.** O arquivo tem uma entrada para cada começo de três números
(`290.tsv`), e a leitura custa cerca de 2 ms. Nada fica na memória do processo.

**Arquivo ausente ou ilegível é "não encontrei"**, e não erro (`FR-390`): a pessoa digita o endereço
e envia. Quem percebe a falta é o diagnóstico do ambiente, pela `ficha`.
"""

import json
import logging
import zipfile
import zlib
from pathlib import Path

from processo_seletivo.requerimentos.domain.endereco import EnderecoDeReferencia

ARQUIVO = Path(__file__).resolve().parents[1] / "dados" / "ceps.zip"

logger = logging.getLogger(__name__)


def buscar(cep_normalizado: str) -> EnderecoDeReferencia | None:
    try:
        with zipfile.ZipFile(ARQUIVO) as base:
            faixa = base.read(f"{cep_normalizado[:3]}.tsv").decode("utf-8")
    except KeyError:
        return None  # nenhum CEP começa assim
    except (OSError, zipfile.BadZipFile, zlib.error, UnicodeDecodeError) as erro:
        # Sem o CEP no log: ele é de quem está preenchendo.
        logger.error("A base de CEP não pôde ser lida: %s", type(erro).__name__)
        return None
    for linha in faixa.split("\n"):
        if linha.startswith(cep_normalizado):
            return EnderecoDeReferencia(*linha.split("\t"))
    return None


def ficha() -> dict:
    """De quando são os dados e quantos são. Levanta exceção se a base não puder ser lida."""
    with zipfile.ZipFile(ARQUIVO) as base:
        return json.loads(base.read("ficha.json"))
