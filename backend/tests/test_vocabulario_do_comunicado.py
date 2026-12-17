"""Nenhuma tela do comunicado o diz vigente, retificado, revogado ou assinado (192, UX-1205, T-021).

**"Sem efeito" é palavra, e os que valem não levam marca** (UX-1205). Um comunicado não é norma:
dizê-lo "vigente" ou "em vigor" o poria na cadeia normativa, que é o contrário da FR-9401;
"retificado" e "revogado" são atos do Edital; e o documento identifica a autoridade
responsável, sem assinatura digital nem eletrônica (FR-9426). **Nenhum botão nem link de
suspensão** (FR-9415): o GPS não tem o ato, e a orientação o diz como fato — em texto, e nunca
como ação.

**A lista é literal**, como nas outras varreduras: tela nova escaparia dela em silêncio.
"""

import re
from pathlib import Path

import pytest

from processo_seletivo.comunicados.domain.nomes import CARATER_INFORMATIVO
from tests.test_vocabulario_da_convocacao import visivel

RAIZ = Path(__file__).resolve().parents[1] / "processo_seletivo"
TEMPLATES = RAIZ / "interface/templates/interface"
PORTAL = RAIZ / "portal/templates/portal"

DA_192 = [
    TEMPLATES / "_comunicados_no_centro.html",
    TEMPLATES / "comunicados.html",
    TEMPLATES / "comunicado_rascunho.html",
    TEMPLATES / "comunicado_detalhe.html",
    TEMPLATES / "comunicado_sem_efeito.html",
    PORTAL / "comunicado.html",
    PORTAL / "_documentos_do_edital.html",
    RAIZ / "comunicados/infrastructure/documento.py",
]

PROIBIDOS = {
    r"vigente": "o comunicado não é norma: nada nele vige (UX-1205)",
    r"em vigor": "idem",
    r"revogad": "revogar é ato normativo; o comunicado fica sem efeito (D-003)",
    r"retificad": "retificar é do Edital; o comunicado não se retifica (UX-1205)",
    r"assinado digitalmente": "o GPS não assina documentos digitalmente (FR-9426)",
    r"assinatura eletr[ôo]nica": "idem",
    r"assinatura digital": "idem",
}

#: O cancelamento de que as telas falam é o do **Edital** (FR-9433), e só nesta frase.
CANCELADO_PERMITIDO = re.compile(r"(este )?edital foi cancelado", re.I)

#: A lista pública compartilhada fala da vigência das Retificações, e não do comunicado: ali só
#: o trecho dos comunicados é varrido.
TRECHO_DO_COMUNICADO = re.compile(r"\{% for comunicado in comunicados %\}.*?\{% endfor %\}", re.S)


def _texto(caminho):
    corpo = visivel(caminho)
    if caminho.name == "_documentos_do_edital.html":
        corpo = " ".join(TRECHO_DO_COMUNICADO.findall(corpo))
    return corpo


@pytest.mark.parametrize("caminho", DA_192, ids=lambda item: f"{item.parent.name}/{item.name}")
def test_nenhuma_tela_do_comunicado_o_diz_norma_nem_assinado(caminho):
    corpo = _texto(caminho).lower()
    achados = [
        f"{termo!r} — {porque}" for termo, porque in PROIBIDOS.items() if re.search(termo, corpo)
    ]
    if "cancelad" in CANCELADO_PERMITIDO.sub("", corpo):
        achados.append("'cancelad' — o comunicado não se cancela; só o Edital (UX-1205)")
    assert achados == [], f"{caminho.name}: " + "; ".join(achados)


@pytest.mark.parametrize("caminho", DA_192, ids=lambda item: f"{item.parent.name}/{item.name}")
def test_nenhum_botao_nem_link_de_suspensao_alem_do_que_leva_ao_ato(caminho):
    """FR-9415, revista pela FR-9690 da `194`: a suspensão não é ação do comunicado.

    Desde a `194` o GPS tem o ato, e a orientação leva a ele — um link só, para a tela de suspender.
    Qualquer outro botão ou link com "suspen" numa tela do comunicado seria oferecer como ação do
    comunicado o que ele não faz.
    """
    corpo = _texto(caminho)
    acoes = re.findall(r"<(?:button|a)\b([^>]*)>(.*?)</(?:button|a)>", corpo, re.S | re.I)
    assert not [
        rotulo
        for atributos, rotulo in acoes
        if re.search(r"suspen", rotulo, re.I) and "interface:suspender-inscricoes" not in atributos
    ]


def test_a_frase_do_carater_informativo_e_a_da_spec():
    assert CARATER_INFORMATIVO == (
        "Este comunicado tem caráter exclusivamente informativo e não altera o Edital, o seu "
        "Cronograma nem os atos do processo seletivo."
    )


@pytest.mark.parametrize(
    "caminho", [PORTAL / "comunicado.html", RAIZ / "comunicados/infrastructure/documento.py"]
)
def test_a_pagina_e_o_documento_trazem_a_frase(caminho):
    assert "caraterInformativo" in visivel(caminho)


def test_a_orientacao_diz_que_o_comunicado_nao_interrompe_e_aponta_o_ato():
    """FR-9690 da `194`: o fato continua, e o caminho é o ato de suspensão."""
    texto = visivel(TEMPLATES / "comunicado_rascunho.html")
    assert "Um comunicado não interrompe as inscrições." in texto
    assert "O GPS não tem ato de suspensão" not in texto
