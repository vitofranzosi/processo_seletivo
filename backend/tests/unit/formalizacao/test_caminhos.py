"""Os nomes do pacote e as células dos índices contra nomes hostis (117, FR-3712, SC-1114; 220).

O ZIP é aberto num computador do setor e a relação numa planilha: um nome que sai da pasta da
pessoa, um nome reservado do Windows ou uma célula que começa uma fórmula são o vetor, e não um caso
raro. Os casos daqui são os da spec — `../x`, `CON`, `=1+1`, controle, 300 caracteres e duas chaves
que viram o mesmo nome depois da normalização.
"""

import unicodedata
from datetime import datetime
from uuid import uuid4

import pytest

from processo_seletivo.formalizacao.domain import caminhos

HOSTIS = [
    "../x",
    "..",
    ".",
    "CON",
    "con.txt",
    "LPT9",
    "=1+1",
    "a\x00b\x1fc",
    "nome​com‎formatação",
    "x" * 300,
    "  . espaço e ponto .  ",
    'a/b\\c:d*e?f"g<h>i|j',
    "",
]


@pytest.mark.parametrize("texto", HOSTIS)
def test_nenhum_componente_carrega_separador_controle_ou_reservado(texto):
    nome = caminhos.componente(texto)

    assert nome
    assert len(nome) <= caminhos.LIMITE
    assert not any(c in nome for c in '/\\:*?"<>|')
    assert all(unicodedata.category(c) not in ("Cc", "Cf") for c in nome)
    assert nome not in (".", "..")
    assert not nome.startswith((".", " ")) and not nome.endswith((".", " "))
    assert nome.split(".", 1)[0].upper() not in caminhos.RESERVADOS


def test_o_vazio_e_o_ponto_viram_sem_nome():
    assert caminhos.componente("") == "sem-nome"
    assert caminhos.componente("..") == "sem-nome"
    assert caminhos.componente(None) == "sem-nome"


def test_nfc_iguala_as_duas_grafias_do_mesmo_acento():
    composto = unicodedata.normalize("NFC", "Conceição")
    decomposto = unicodedata.normalize("NFD", "Conceição")
    assert composto != decomposto
    assert caminhos.componente(composto) == caminhos.componente(decomposto)


PROTOCOLO = "INS-2026-MNBV2ZHS"
UM = "00000000-0000-0000-0000-000000000001"
DOIS = "00000000-0000-0000-0000-000000000002"
TRES = "00000000-0000-0000-0000-000000000003"
#: O maior começo de caminho que a conta do limite cobre: um usuário de 20 caracteres (220, D-003).
DOWNLOADS = "C:\\Users\\" + "u" * 20 + "\\Downloads\\"


def _entrada(perfil, nome, documento, *, protocolo=PROTOCOLO):
    """O caminho de um documento num Edital de dois Perfis, como a exportação o monta."""
    perfis = caminhos.pastas_dos_perfis([(UM, perfil), (DOIS, "Outro")])
    pasta = caminhos.caminho(perfis[UM], caminhos.pasta_da_pessoa(nome, protocolo))
    arquivos = caminhos.arquivos_da_pessoa(nome, [(TRES, documento)], pasta=pasta)
    return caminhos.caminho(pasta, arquivos[TRES])


@pytest.mark.parametrize("hostil", HOSTIS)
def test_nenhuma_entrada_sai_da_pasta_da_pessoa(hostil):
    """O nome hostil nos três níveis: Perfil, pessoa e documento (SC-5953)."""
    entrada = _entrada(hostil, hostil, hostil)

    partes = entrada.split("/")
    assert len(partes) == 3
    assert all(parte not in ("", ".", "..") for parte in partes)
    assert all(parte.split(".", 1)[0].upper() not in caminhos.RESERVADOS for parte in partes)
    assert all(not parte.endswith((".", " ")) for parte in partes)
    assert not entrada.startswith("/")
    assert "\\" not in entrada
    assert partes[1].endswith(f" ({PROTOCOLO})")
    assert len(entrada) <= caminhos.LIMITE_DO_CAMINHO


def test_o_caminho_completo_cabe_no_windows_com_tudo_no_maximo():
    """FR-12292: 259 com o usuário, a pasta do pacote e o caminho interno, os três no máximo."""
    instante = datetime(2026, 12, 24, 7, 46)
    pacote = caminhos.nome_do_pacote("SIM-TREINAMENTO-007-R2/2026", instante, TRES, parcial=True)
    pasta_do_pacote = pacote.removesuffix(".zip")
    # O protocolo ausente dá lugar ao identificador da inscrição, que é o mais longo dos dois.
    interno = _entrada("P" * 300, "n" * 300, "d" * 300, protocolo=UM)

    assert len(pasta_do_pacote) <= 58
    assert len(interno) <= 160
    assert len(DOWNLOADS + pasta_do_pacote + "\\" + interno) <= 259


def test_o_emoji_que_o_windows_conta_em_dobro_nao_entra_no_nome():
    assert caminhos.componente("Ana \U0001f600") == "Ana -"


def test_a_pasta_traz_o_protocolo_inteiro_mesmo_com_o_nome_cortado():
    pasta = caminhos.pasta_da_pessoa("Maria " * 60, PROTOCOLO)
    assert pasta.startswith("Maria Maria")
    assert pasta.endswith(f"… ({PROTOCOLO})")
    assert len(pasta) <= caminhos.LIMITE_DA_PESSOA


def test_homonimos_tem_pastas_diferentes():
    assert caminhos.pasta_da_pessoa("Ana Souza", "INS-1") == "Ana Souza (INS-1)"
    assert caminhos.pasta_da_pessoa("Ana Souza", "INS-2") == "Ana Souza (INS-2)"


def test_o_edital_de_um_perfil_so_nao_ganha_a_pasta_dele():
    assert caminhos.pastas_dos_perfis([(UM, "Logística")]) == {UM: ""}
    assert caminhos.caminho("", "Ana (INS-1)", "Ana - CPF.pdf") == "Ana (INS-1)/Ana - CPF.pdf"


def test_perfis_que_viram_a_mesma_pasta_recebem_sufixo_na_ordem_do_edital():
    pastas = caminhos.pastas_dos_perfis([(DOIS, "Tutor/EaD"), (UM, "tutor:ead"), (TRES, "Outro")])
    assert pastas == {DOIS: "Tutor-EaD", UM: "tutor-ead-2", TRES: "Outro"}


def test_nenhuma_pasta_de_perfil_toma_o_nome_de_um_arquivo_da_raiz():
    pastas = caminhos.pastas_dos_perfis(
        [(UM, "conferência técnica.csv"), (DOIS, "Outro")], da_raiz=("Conferência técnica.csv",)
    )
    assert pastas[UM] == "conferência técnica.csv-2"


def test_o_perfil_longo_conserva_o_fim_que_o_distingue():
    curso = "Curso Técnico Subsequente em Informática para Internet"
    pastas = caminhos.pastas_dos_perfis(
        [(UM, f"{curso} — Noturno"), (DOIS, f"{curso} — Vespertino")]
    )
    assert pastas[UM].endswith("— Noturno") and pastas[DOIS].endswith("— Vespertino")
    assert "…" in pastas[UM]
    assert all(len(pasta) <= caminhos.LIMITE_DO_PERFIL for pasta in pastas.values())


def test_o_arquivo_diz_de_quem_e_e_o_que_e():
    assert caminhos.arquivos_da_pessoa("Alice Souza", [(UM, "Histórico escolar")]) == {
        UM: "Alice Souza - Histórico escolar.pdf"
    }


def test_sem_espaco_o_documento_cede_antes_e_nenhum_dos_dois_some():
    """FR-12285: os nomes de documento do Cefor passam de cem caracteres."""
    pessoa = "Maria Aparecida dos Santos Oliveira"
    documento = "Certidão de Nascimento ou Casamento ou Certidão de Averbação ou Declaração"
    inteiro = caminhos.arquivos_da_pessoa(pessoa, [(UM, documento)])[UM]
    assert inteiro.startswith(f"{pessoa} - Certidão de Nascimento") and inteiro.endswith("….pdf")
    assert len(inteiro) == caminhos.LIMITE

    apertado = caminhos.arquivos_da_pessoa(pessoa, [(UM, documento)], pasta="p" * 111)[UM]
    assert apertado == "Maria Aparecida dos… - Certidão de Nascime….pdf"


def test_dois_documentos_que_viram_o_mesmo_nome_recebem_sufixo_na_ordem_do_requisito():
    documentos = [(TRES, "cpf"), (UM, "CPF"), (DOIS, "cpf.")]
    nomes = caminhos.arquivos_da_pessoa("Ana", documentos)

    assert nomes[UM] == "Ana - CPF.pdf"
    assert nomes[DOIS] == "Ana - cpf-2.pdf"
    assert nomes[TRES] == "Ana - cpf-3.pdf"
    assert len({nome.casefold() for nome in nomes.values()}) == 3
    # Determinístico: a ordem da lista não muda os nomes (SC-1108).
    assert caminhos.arquivos_da_pessoa("Ana", list(reversed(documentos))) == nomes


@pytest.mark.parametrize("pasta", ["", "p" * 111])
def test_o_sufixo_cabe_no_limite_mesmo_com_o_nome_longo(pasta):
    documentos = [(f"00000000-0000-0000-0000-00000000000{n}", "x" * 300) for n in range(1, 4)]
    nomes = caminhos.arquivos_da_pessoa("n" * 300, documentos, pasta=pasta)

    assert len(set(nomes.values())) == 3
    assert all(len(nome) <= caminhos.LIMITE for nome in nomes.values())
    assert all(len(f"{pasta}/{nome}") <= caminhos.LIMITE_DO_CAMINHO for nome in nomes.values())
    assert all(nome.endswith(".pdf") for nome in nomes.values())


def test_o_download_individual_usa_a_pessoa_e_o_documento():
    assert (
        caminhos.nome_do_download_individual("Alice Souza", "Certificado do curso")
        == "Alice Souza - Certificado do curso.pdf"
    )
    assert "/" not in caminhos.nome_do_download_individual("../../etc", "../../etc")
    assert len(caminhos.nome_do_download_individual("n" * 300, "d" * 300)) <= caminhos.LIMITE


def test_o_nome_do_pacote_nao_tem_dado_pessoal_e_diz_parcial():
    instante = datetime(2026, 11, 4, 9, 5)
    exportacao = "b8af8c67-4d02-4cc0-ac37-dcf2be33f87f"
    assert caminhos.nome_do_pacote("72/2026", instante, exportacao, parcial=False) == (
        "formalizacao-72-2026-20261104-0905-b8af8c.zip"
    )
    parcial = caminhos.nome_do_pacote("72/2026", instante, exportacao, parcial=True)
    assert parcial.endswith("-b8af8c-parcial.zip")


def test_dois_pacotes_do_mesmo_minuto_tem_nomes_diferentes():
    """FR-12300: o mesmo Edital, no mesmo instante; só a exportação muda."""
    instante = datetime(2026, 11, 4, 9, 5)
    assert caminhos.nome_do_pacote("72/2026", instante, uuid4(), parcial=False) != (
        caminhos.nome_do_pacote("72/2026", instante, uuid4(), parcial=False)
    )


@pytest.mark.parametrize("celula", ["=1+1", "+55", "-2", "@soma", "\tx", "\rx"])
def test_a_celula_que_comecaria_uma_formula_ganha_apostrofo(celula):
    assert caminhos.neutralizar(celula) == f"'{celula}"


@pytest.mark.parametrize("celula", ["Maria", "INS-2026-0001", "", "a=b"])
def test_a_celula_comum_nao_muda(celula):
    assert caminhos.neutralizar(celula) == celula
