"""O documento do comunicado (192, FR-9422 a FR-9427, FR-9443, T-007, T-010)."""

import re
import time

from processo_seletivo.comunicados.domain.nomes import CARATER_INFORMATIVO
from processo_seletivo.comunicados.infrastructure.documento import (
    enderecos_sem_link,
    render_comunicado_pdf,
)

from .conteudos import conteudo


def _texto_do_pdf(documento):
    """O texto desenhado, aproximado: os literais dos operadores `Tj`, sem escapes."""
    import zlib

    pedacos = []
    for fluxo in re.findall(rb"stream\n(.*?)\nendstream", documento, re.S):
        try:
            fluxo = zlib.decompress(fluxo)
        except zlib.error:
            pass
        pedacos.extend(re.findall(rb"\((.*?)\) ?Tj", fluxo))
    return b" ".join(pedacos).decode("cp1252", "replace").replace("\\(", "(").replace("\\)", ")")


def test_e_deterministico():
    assert render_comunicado_pdf(conteudo()) == render_comunicado_pdf(conteudo())


def test_tem_a_frase_do_carater_informativo_e_nao_fala_de_assinatura():
    desenhado = _texto_do_pdf(render_comunicado_pdf(conteudo()))

    assert "caráter exclusivamente informativo" in desenhado
    assert "assinad" not in desenhado.lower()
    assert "Autoridade responsável" in desenhado
    assert "Fulana de Tal" in desenhado
    assert CARATER_INFORMATIVO.startswith("Este comunicado tem caráter")


def test_os_itens_tem_o_marcador():
    desenhado = _texto_do_pdf(render_comunicado_pdf(conteudo()))

    assert "• Quem tem matrícula homologada" in desenhado
    assert "• Dúvidas:" in desenhado


def test_os_links_sao_os_enderecos_que_cabem_numa_linha():
    documento = render_comunicado_pdf(conteudo())

    uris = re.findall(rb"/URI \((.*?)\)", documento)
    assert b"https://www.youtube.com/@cefor" in uris
    assert b"mailto:coordenacao@cefor.ifes.edu.br" in uris
    assert all(b"orientacoes-para-o-ambiente" not in uri for uri in uris)
    # O link é imprimível, como o PDF/A exige (`/F 4`).
    assert documento.count(b"/Subtype /Link") == len(uris) == 2
    assert b"/F 4" in documento


def test_os_enderecos_sem_link_sao_os_que_a_previa_lista():
    sem_link = enderecos_sem_link(conteudo())

    assert len(sem_link) == 1
    assert "orientacoes-para-o-ambiente" in sem_link[0]


def test_a_previa_tem_a_marca_e_nao_tem_a_linha_de_integridade():
    previa = _texto_do_pdf(render_comunicado_pdf(conteudo(), previa=True))
    publicado = _texto_do_pdf(render_comunicado_pdf(conteudo()))

    assert "PRÉVIA" in previa
    assert "sem valor de publicação" in previa
    assert "SHA-256" not in previa
    assert "SHA-256" in publicado


def test_o_substituto_diz_o_que_torna_sem_efeito_antes_do_texto():
    sem_efeito = {
        "numero": 1,
        "titulo": "Manutenção",
        "publicadoEm": "2026-06-09T10:00:00-03:00",
        "motivo": "O texto citava a data errada.",
        "so": False,
    }
    desenhado = _texto_do_pdf(render_comunicado_pdf(conteudo(sem_efeito=sem_efeito)))

    frase = desenhado.index("torna sem efeito o Comunicado nº 1, de 09/06/2026")
    assert frase < desenhado.index("A aula inaugural")


def test_seis_mil_caracteres_em_menos_de_um_segundo():
    longo = ("Parágrafo de texto corrido com palavras comuns. " * 12 + "\n\n") * 10
    longo = longo[:6000]
    inicio = time.perf_counter()
    render_comunicado_pdf(conteudo(longo))

    assert time.perf_counter() - inicio < 1.0


def test_a_previa_mostra_o_caractere_sem_grafia_em_vez_de_falhar():
    """FR-9454: a prévia aponta `[U+2265]`; o documento publicado, estrito, continua recusando."""
    import pytest

    from processo_seletivo.publicacoes.infrastructure.pdf import CaractereSemGrafia

    previa = _texto_do_pdf(render_comunicado_pdf(conteudo(titulo="Nota ≥ 7"), previa=True))

    assert "[U+2265]" in previa
    with pytest.raises(CaractereSemGrafia):
        render_comunicado_pdf(conteudo(titulo="Nota ≥ 7"))
