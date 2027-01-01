"""O PDF que nenhum leitor abre é recusado, e o bom nunca (285).

Os protegidos em `tests/fixtures/pdfs_protegidos/` foram cifrados pelo qpdf, um por revisão do
formato, com e sem senha de abertura. A comparação com os leitores de verdade, em 465 arquivos,
está em `doc/estudo-integridade-dos-pdfs-2027-01-01.md`.
"""

import time
from pathlib import Path

import pytest

from processo_seletivo.shared import pdf_que_abre
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.arquivos import aceitar
from processo_seletivo.shared.pdf_que_abre import ABRE, DUVIDA, INCOMPLETO, PEDE_SENHA, conferir
from tests.fixtures.arquivo_pdf import pdf_de
from tests.unit.test_arquivos import LIMITE, Arquivo

PROTEGIDOS = Path(__file__).resolve().parents[1] / "fixtures" / "pdfs_protegidos"
BOM = pdf_de(b"x" * 3000)


def protegido(nome):
    return (PROTEGIDOS / f"{nome}.pdf").read_bytes()


def test_o_bom_abre():
    from processo_seletivo.treinamento.construcao import pdf_ficticio

    assert conferir(BOM) == ABRE
    assert conferir(pdf_ficticio("Diploma")) == ABRE


@pytest.mark.parametrize("quanto", [1, 10, 50, 90, 97])
def test_o_cortado_e_incompleto(quanto):
    assert conferir(BOM[: len(BOM) * quanto // 100]) == INCOMPLETO


@pytest.mark.parametrize(
    "conteudo",
    [
        b"%PDF-1.4\n",
        b"%PDF-1.4\nconteudo",
        b"%PDF-1.4\n" + b"\0" * 5000,
        BOM.replace(b"/Page ", b"/Outro "),
    ],
    ids=["só o começo", "17 bytes", "zeros", "sem página"],
)
def test_sem_pagina_e_incompleto(conteudo):
    assert conferir(conteudo) == INCOMPLETO


@pytest.mark.parametrize(
    "conteudo",
    [
        BOM.replace(b"startxref\n", b"startxref\n9"),
        BOM[: BOM.index(b"startxref")],
        b"%PDF-1.4\n" + b"% linha a mais\n" + BOM[9:],
    ],
    ids=["índice no lugar errado", "sem as últimas linhas", "deslocado"],
)
def test_o_final_errado_deixa_duvida_e_nao_recusa(conteudo):
    assert conferir(conteudo) == DUVIDA
    aceitar(Arquivo(conteudo), nome_original="a.pdf", limite_em_bytes=LIMITE)


@pytest.mark.parametrize("revisao", [2, 3, 4, 5, 6])
def test_so_a_senha_de_abertura_recusa(revisao):
    assert conferir(protegido(f"r{revisao}-abre")) == ABRE, "só restringe copiar, e abre"
    assert conferir(protegido(f"r{revisao}-pede-senha")) == PEDE_SENHA


@pytest.mark.parametrize(
    "troca",
    [
        (b"/Standard", b"/Certific"),
        (b"/R 3", b"/R 9"),
        (b"/Length 128", b"/Length 000"),
        (b"/P -", b"/Q -"),
    ],
    ids=["por certificado", "revisão desconhecida", "chave de tamanho zero", "sem permissões"],
)
def test_protecao_que_nao_se_sabe_conferir_deixa_duvida(troca):
    conteudo = protegido("r3-pede-senha")
    assert troca[0] in conteudo

    assert conferir(conteudo.replace(*troca)) == DUVIDA


@pytest.mark.parametrize(
    ("conteudo", "codigo", "trecho"),
    [
        (BOM[:1500], "file_incomplete", "está incompleto e não abre"),
        (protegido("r6-pede-senha"), "file_needs_password", "pede senha para abrir"),
    ],
)
def test_a_recusa_diz_o_que_fazer_e_deixa_o_arquivo_onde_estava(conteudo, codigo, trecho):
    arquivo = Arquivo(conteudo)

    with pytest.raises(DomainError) as recusa:
        aceitar(arquivo, nome_original="a.pdf", limite_em_bytes=LIMITE)

    assert recusa.value.code == codigo and trecho in recusa.value.detail
    assert recusa.value.status == 422
    assert arquivo.tell() == 0


@pytest.mark.parametrize(
    "miolo",
    [
        b"trailer" * 1_400_000,
        b"/Type /Encrypt 1 0 R 1 0 obj " * 340_000,
        b"/Encrypt 1 0 R 1 0 obj /Standard /R 3 /U (",
        b"/ID [(" + b"(" * 9_000_000,
        b"startxref " * 1_000_000,
    ],
    ids=["trailers", "proteções", "cadeia sem fim", "identificador sem fim", "finais"],
)
def test_o_arquivo_hostil_nao_segura_o_atendimento(miolo):
    """O GPS tem cinco processos de atendimento, e a conferência roda dentro de um deles."""
    cabeca = b"%PDF-1.4\n1 0 obj /Type /Page /Encrypt 1 0 R /Standard /R 3 /U (a) /O (b) /P 1\n"
    alvo = len(cabeca) + len(miolo) + 1
    hostil = cabeca + miolo + b"\nxref\nstartxref\n%d\n" % alvo

    comeco = time.perf_counter()
    conferir(hostil)

    assert time.perf_counter() - comeco < 2


def test_toda_situacao_ruim_tem_frase_em_cada_lugar():
    """A recusa nova aparece no Apoio e na recuperação de acesso em palavras, e não em código."""
    from processo_seletivo.apoio.domain import frases
    from processo_seletivo.identidade.application import recuperacao
    from processo_seletivo.shared.arquivos import NAO_ABRE

    assert set(NAO_ABRE) == {pdf_que_abre.INCOMPLETO, pdf_que_abre.PEDE_SENHA}
    texto_do_apoio = Path(frases.__file__).read_text()
    for codigo, _ in NAO_ABRE.values():
        assert f'"{codigo}"' in texto_do_apoio
        assert codigo in recuperacao._ARQUIVO_QUE_NAO_SERVE
