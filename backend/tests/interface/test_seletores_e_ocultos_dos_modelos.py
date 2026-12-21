"""Nenhum seletor por sufixo de nome alcança os ocultos do cartão de modelo (199).

**O defeito que este guardião prende** (teste visual do #657, 20/12). A regra da folha que esconde
os efeitos na pontuada sem "Eliminatória" marcada lia `input[name$="-eliminatory"]:not(:checked)`,
e o oculto `etapa-N-contexto-eliminatory`, que a 199 acrescentou, termina em `-eliminatory` — e
oculto nunca está marcado. Em todo cartão pontuado de modelo os efeitos sumiam, o aviso cobrava o
que não se via, e o Edital não submetia. Nenhum teste de tela o pegava, porque nenhum lê a folha.

A regra: um seletor `[name$="-X"]` da folha ou dos scripts da interface, sem restrição de `type`,
não pode casar com o nome de um oculto do cartão de modelo. O `-order` e o `-id` ficam de fora: são
ocultos de sempre, e os seletores que os leem os procuram de propósito.
"""

import re
from pathlib import Path

INTERFACE = Path(__file__).resolve().parents[2] / "processo_seletivo/interface"
ESTATICOS = INTERFACE / "static/interface"
TEMPLATES = INTERFACE / "templates/interface"

#: Os ocultos que o cartão de modelo acrescentou (199): o modelo e o contexto de cada decisão.
OCULTO = re.compile(r'type="hidden" name="etapa-\{\{ indice \}\}-((?:modelo|contexto-\w+))"')
#: Um seletor composto de `input` com sufixo de nome, e o que mais ele restringe.
SELETOR = re.compile(r"input((?:\[[^\]]+\])+)")
SUFIXO = re.compile(r'name\$=["\']?(-[\w-]+)["\']?')


def _ocultos():
    nomes = set()
    for arquivo in ("_etapa.html", "_estado_do_modelo.html"):
        nomes.update(OCULTO.findall((TEMPLATES / arquivo).read_text()))
    return {f"etapa-0-{nome}" for nome in nomes}


def _seletores():
    for arquivo in sorted(ESTATICOS.rglob("*")):
        if arquivo.suffix not in (".css", ".js") or arquivo.name == "htmx.min.js":
            continue
        for composto in SELETOR.findall(arquivo.read_text()):
            sufixo = SUFIXO.search(composto)
            if sufixo and "type=" not in composto:
                yield arquivo.name, sufixo.group(1), composto


def test_os_ocultos_do_modelo_existem_para_o_guardiao_ler():
    """Sem isto, um template renomeado esvaziaria o guardião em silêncio."""
    assert {
        "etapa-0-modelo",
        "etapa-0-contexto-eliminatory",
        "etapa-0-contexto-unfavorableOutcomeEffect",
        "etapa-0-contexto-absenceEffect",
    } <= _ocultos()


def test_nenhum_seletor_por_sufixo_alcanca_um_oculto_do_modelo():
    ocultos = _ocultos()
    colisoes = [
        f"{arquivo}: input{composto} casa com {nome}"
        for arquivo, sufixo, composto in _seletores()
        for nome in ocultos
        if nome.endswith(sufixo)
    ]
    assert not colisoes, colisoes
