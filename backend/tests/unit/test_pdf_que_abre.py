"""O PDF que nenhum leitor abre é recusado, e o bom nunca (285).

Os protegidos em `tests/fixtures/pdfs_protegidos/` foram cifrados pelo qpdf, um por revisão do
formato, com e sem senha de abertura. A comparação com os leitores de verdade, em 465 arquivos,
está em `doc/estudo-integridade-dos-pdfs-2027-01-01.md`.
"""

import random
import re
import time
from pathlib import Path

import pytest

from processo_seletivo.shared import pdf_que_abre
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.arquivos import aceitar
from processo_seletivo.shared.pdf_que_abre import ABRE, DUVIDA, INCOMPLETO, PEDE_SENHA, conferir
from tests.fixtures.arquivo_pdf import pdf_de
from tests.unit.test_arquivos import LIMITE, Arquivo

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"
PROTEGIDOS, LEGITIMOS = FIXTURES / "pdfs_protegidos", FIXTURES / "pdfs_legitimos"
BOM = pdf_de(b"x" * 3000)


def protegido(nome):
    return (PROTEGIDOS / f"{nome}.pdf").read_bytes()


def test_o_bom_abre():
    from processo_seletivo.treinamento.construcao import pdf_ficticio

    assert conferir(BOM) == ABRE
    assert conferir(pdf_ficticio("Diploma")) == ABRE


@pytest.mark.parametrize("arquivo", sorted(LEGITIMOS.glob("*.pdf")), ids=lambda f: f.stem)
def test_os_legitimos_passam_sem_aviso(arquivo):
    """Assinados, com índice comprimido, para a internet, e o da foto que vira PDF (284)."""
    assert conferir(arquivo.read_bytes()) == ABRE


def com_o_indice_no_lugar(conteudo):
    """Depois de trocar um trecho por outro de tamanho diferente."""
    onde = conteudo.rindex(b"xref\n0")
    return re.sub(rb"startxref\n\d+", b"startxref\n%d" % onde, conteudo)


@pytest.mark.parametrize(
    ("escrita", "situacao"),
    [
        (b"/Type      /Page ", ABRE),
        (b"/Type\r\n\t\t\t/Page ", ABRE),
        (b"/Type %nota\n /Page ", DUVIDA),
        (b"/Type /#50age ", DUVIDA),
        (b"", DUVIDA),
    ],
    ids=["espaços", "quebra de linha", "comentário", "nome escapado", "sem o tipo"],
)
def test_a_pagina_escrita_de_um_jeito_incomum_nunca_e_recusada(escrita, situacao):
    """Os leitores abrem todas: o que o GPS não reconhece é dúvida, e não recusa."""
    conteudo = BOM.replace(b"/Type /Page ", escrita)
    assert conteudo != BOM

    assert conferir(com_o_indice_no_lugar(conteudo)) == situacao


def test_o_protegido_anexado_dentro_de_outro_nao_protege_o_de_fora():
    assert conferir(pdf_de(protegido("r6-pede-senha"))) == ABRE


@pytest.mark.parametrize("quanto", [1, 10, 50, 90, 97])
def test_o_cortado_e_incompleto(quanto):
    assert conferir(BOM[: len(BOM) * quanto // 100]) == INCOMPLETO


@pytest.mark.parametrize(
    "conteudo",
    [
        b"%PDF-1.4\n",
        b"%PDF-1.4\nconteudo",
        b"%PDF-1.4\n" + b"\0" * 5000,
        BOM.replace(b"/Page ", b"/Nada ").replace(b"/Kids", b"/Nada"),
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
        (b"/P -", b"/X -"),
        (b"/U ", b"/X "),
        (b"/O ", b"/X "),
        (b"/ID [", b"/ID %"),
    ],
    ids=[
        "certificado",
        "revisão",
        "tamanho zero",
        "permissões",
        "usuário",
        "dono",
        "identificador",
    ],
)
def test_protecao_que_nao_se_soube_ler_deixa_duvida(troca):
    """Recusa só quando a conta inteira foi lida, e nunca uma exceção: ela derrubaria a página."""
    conteudo = protegido("r3-pede-senha")
    assert troca[0] in conteudo

    assert conferir(conteudo.replace(*troca)) == DUVIDA


def test_nenhum_arquivo_estragado_derruba_a_pagina():
    sorte = random.Random(285)
    bases = [f.read_bytes() for f in sorted(PROTEGIDOS.glob("*.pdf"))] + [BOM]
    for _ in range(4000):
        estragado = bytearray(sorte.choice(bases))
        for _ in range(sorte.randint(1, 6)):
            estragado[sorte.randrange(9, len(estragado))] = sorte.randrange(256)
        assert conferir(bytes(estragado)) in {ABRE, DUVIDA, INCOMPLETO, PEDE_SENHA}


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
    ("miolo", "com_final"),
    [
        (b"trailer" * 1_400_000, False),
        (b"/Type" + b" " * 70, True),
        (b"1 0 obj /Standard /V 2 /R 3 /U (", True),
        (b"startxref ", True),
        (b"1 0 o", True),
        (b"1", True),
    ],
    ids=["finais perdidos", "espaços", "cadeia sem fim", "startxref", "quase objeto", "dígitos"],
)
def test_o_arquivo_hostil_nao_segura_o_atendimento(miolo, com_final):
    """O GPS tem cinco processos de atendimento, e a conferência roda dentro de um deles."""
    cabeca = b"%PDF-1.4\n1 0 obj /Type /Page /Standard /V 2 /R 3 /U (a) /O (b) /P 1\n"
    hostil = cabeca + miolo * max(1, 9_500_000 // len(miolo))
    if com_final:
        hostil += b"\nxref\ntrailer /Encrypt 1 0 R /ID [(a\nstartxref\n%d\n" % (len(hostil) + 1)

    comeco = time.perf_counter()
    situacao = conferir(hostil)

    assert time.perf_counter() - comeco < 2
    assert situacao == DUVIDA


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
