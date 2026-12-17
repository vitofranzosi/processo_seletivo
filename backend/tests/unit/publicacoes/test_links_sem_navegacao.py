"""Os links da família de atos, opt-in em `render_documento` (192, D-004, FR-9422, T-010).

Com `com_links=True`, os endereços escritos inteiros numa linha viram `/Link` imprimível; o partido
pelo refluxo não. Sem a opção, nenhum byte muda: as fixtures de contrato dos demais atos o provam, e
este teste o confere sobre a mesma composição.
"""

import re

import pytest

from processo_seletivo.publicacoes.infrastructure.pdf import (
    METRICA_DO_EDITAL,
    Composicao,
    render_documento,
)

LONGO = "https://exemplo.ifes.edu.br/" + "segmento-de-caminho-bem-comprido/" * 6 + "fim"


def _composicao():
    composicao = Composicao(metrica=METRICA_DO_EDITAL)
    composicao.escrever(
        "Acesse https://cefor.ifes.edu.br/ava ou escreva para ava@cefor.ifes.edu.br."
    )
    composicao.escrever(f"Endereço longo: {LONGO}")
    return composicao


def test_com_links_anota_o_endereco_da_web_e_o_de_email():
    documento = render_documento(_composicao(), identificacao="Teste", com_links=True)

    uris = re.findall(rb"/URI \((.*?)\)", documento)
    assert sorted(uris) == [b"https://cefor.ifes.edu.br/ava", b"mailto:ava@cefor.ifes.edu.br"]
    assert documento.count(b"/Subtype /Link") == 2
    assert documento.count(b"/F 4") == 2
    assert b"/Annots [" in documento


def test_o_endereco_partido_fica_sem_link():
    documento = render_documento(_composicao(), identificacao="Teste", com_links=True)

    assert b"segmento-de-caminho" not in b"".join(re.findall(rb"/URI \((.*?)\)", documento))


def test_sem_a_opcao_nada_muda():
    sem = render_documento(_composicao(), identificacao="Teste")

    assert b"/Annots" not in sem
    assert b"/Subtype /Link" not in sem
    assert sem == render_documento(_composicao(), identificacao="Teste", com_links=False)


def test_os_bytes_da_prorrogacao_nao_mudam():
    """O documento de um ato existente da família, composto como antes, sem anotação nenhuma."""
    from tests.pdfa.exemplares import EXEMPLARES

    exemplares = {exemplar.nome: exemplar for exemplar in EXEMPLARES}
    for nome in ("resultado", "convocados", "cancelamento"):
        documento = exemplares[nome].compor()
        assert b"/Subtype /Link" not in documento, nome


def test_o_escritor_congelado_recusa_os_links():
    with pytest.raises(ValueError, match="PDF/A"):
        render_documento(_composicao(), identificacao="Teste", pdfa=False, com_links=True)
