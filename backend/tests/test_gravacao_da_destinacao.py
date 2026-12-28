"""Só os caminhos permitidos gravam movimento ou vaga não preenchida (155, SC-2103, FR-6323).

**Por que existe.** A `155` nasceu de uma reversão que acontecia como efeito de outro ato: a emissão
da apuração gravava o movimento sem que quem a emitia confirmasse a cessão. Um caminho novo que
gravasse movimento ou declaração fora dos atos com conferência repetiria o defeito sem que teste de
comportamento algum o notasse, porque a quantidade sairia certa.

**O que se permite, e por quê.**

- `ocupacao/application/destinacao.py`: a destinação, a declaração de vaga não preenchida e o
  desfazimento de cada uma, com prévia assinada e conferência. É o único lugar que grava
  `VagaNaoPreenchida`.
- `ocupacao/application/movimento.py::gravar_reversao`: a reversão por saldo, que a emissão da
  apuração ainda grava até a decisão do usuário sobre a condição dela (D-015). Quem a chama também é
  contado: só a emissão e o auxiliar de teste `reverter_cota`.

A varredura lê o texto do código, e não executa nada.
"""

import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1] / "processo_seletivo"


def _gravacao(modelo):
    return re.compile(rf"\b{modelo}(\.objects\.(create|bulk_create|get_or_create)|\()")


GRAVACAO_DE_MOVIMENTO = _gravacao("MovimentoDeVaga")
GRAVACAO_DE_NAO_PREENCHIDA = _gravacao("VagaNaoPreenchida")
CHAMADA_DA_REVERSAO = re.compile(r"\bgravar_reversao\(")

QUEM_GRAVA_MOVIMENTO = {
    "ocupacao/application/destinacao.py",
    "ocupacao/application/movimento.py",
}
QUEM_GRAVA_NAO_PREENCHIDA = {"ocupacao/application/destinacao.py"}
QUEM_CHAMA_A_REVERSAO = {
    "ocupacao/application/emissao.py",
    "ocupacao/application/movimento.py",
}


def _fontes():
    for arquivo in sorted(RAIZ.rglob("*.py")):
        if "migrations" in arquivo.parts or arquivo.name == "models.py":
            continue
        yield arquivo.relative_to(RAIZ).as_posix(), arquivo.read_text(encoding="utf-8")


def _fora(padrao, permitidos):
    return sorted(
        caminho
        for caminho, texto in _fontes()
        if padrao.search(texto) and caminho not in permitidos
    )


def test_so_a_declaracao_grava_vaga_nao_preenchida():
    fora = _fora(GRAVACAO_DE_NAO_PREENCHIDA, QUEM_GRAVA_NAO_PREENCHIDA)
    assert not fora, f"gravação de vaga não preenchida fora do ato próprio: {fora}"


def test_so_a_destinacao_e_a_reversao_por_saldo_gravam_movimento():
    fora = _fora(GRAVACAO_DE_MOVIMENTO, QUEM_GRAVA_MOVIMENTO)
    assert not fora, f"gravação de movimento de vaga fora dos dois caminhos: {fora}"


def test_a_reversao_so_e_gravada_pela_emissao():
    fora = sorted(
        caminho
        for caminho, texto in _fontes()
        if CHAMADA_DA_REVERSAO.search(texto.replace("def gravar_reversao(", ""))
        and caminho not in QUEM_CHAMA_A_REVERSAO
    )
    assert not fora, f"gravar_reversao chamada fora da emissão: {fora}"


def test_a_varredura_reconhece_uma_gravacao():
    """Sem este caso, um padrão quebrado deixaria os de cima verdes para sempre."""
    assert GRAVACAO_DE_MOVIMENTO.search("MovimentoDeVaga.objects.create(")
    assert GRAVACAO_DE_NAO_PREENCHIDA.search("VagaNaoPreenchida(especie=...)")
    assert not GRAVACAO_DE_MOVIMENTO.search("MovimentoDeVaga.objects.filter(")
