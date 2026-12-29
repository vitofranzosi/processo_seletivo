"""O apoio registra e mostra; **nada do certame decide por ele** (235, plano, *Dependência*).

Uma regra que lesse a tentativa ou o envio faria a decisão mudar quando o registro vencesse, ou
quando ele falhasse ao gravar — e ele pode falhar, por construção. Quem envolve um ato ou envia uma
mensagem importa a porta de escrever; os modelos e a leitura ficam para a apresentação.
"""

import ast
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1] / "processo_seletivo"
APP = "processo_seletivo.apoio"

#: O que se pode importar de fora do app, e nada mais: os dois verbos de escrever e os nomes.
ESCREVER = {"application.tentativas", "application.envios", "domain.nomes"}
#: A limpeza diária usa o prazo, e a tela é a única que lê.
EXCECOES = {
    "seguranca/management/commands/limpar_registros_expirados.py": {"application.retencao"},
    "identidade/application/desafio.py": {"application.retencao"},
}


def _importados(caminho):
    for no in ast.walk(ast.parse(caminho.read_text(encoding="utf-8"))):
        if isinstance(no, ast.Import):
            yield from (alias.name for alias in no.names if alias.name.startswith(APP))
        elif isinstance(no, ast.ImportFrom) and (no.module or "").startswith(APP):
            for alias in no.names:
                yield f"{no.module}.{alias.name}"


def test_fora_do_app_so_se_escreve():
    culpados = []
    for caminho in RAIZ.rglob("*.py"):
        relativo = caminho.relative_to(RAIZ)
        if relativo.parts[0] == "apoio":
            continue
        permitido = ESCREVER | EXCECOES.get(str(relativo), set())
        for nome in _importados(caminho):
            dentro = nome.removeprefix(f"{APP}.")
            if not any(dentro == item or dentro.startswith(f"{item}.") for item in permitido):
                culpados.append(f"{relativo}: {nome}")
    assert culpados == []
