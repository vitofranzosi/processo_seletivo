"""Os dados fictícios e os atores do gerador de cenários (134, FR-4630 a FR-4632, FR-4642)."""

import pytest

from processo_seletivo.inscricoes.domain.pessoais import cpf_valido
from processo_seletivo.interface.identidade import PAPEIS
from processo_seletivo.treinamento import construcao, identificadores
from processo_seletivo.treinamento.catalogo import CENARIOS


def test_o_cpf_gerado_e_valido_comeca_por_000_e_nao_se_repete_entre_cenarios_nem_rodadas():
    """A rodada 11 repetia os CPFs da 1, quando o número levava só o último dígito da rodada."""
    rodadas = (1, 2, 11, 21, 500)
    gerados = {
        identificadores.cpf(cenario.codigo, rodada, ordem)
        for cenario in CENARIOS
        for rodada in rodadas
        for ordem in range(1, identificadores.PESSOAS_POR_RODADA + 1)
    }
    assert len(gerados) == len(CENARIOS) * len(rodadas) * identificadores.PESSOAS_POR_RODADA
    for numero in gerados:
        assert cpf_valido(numero), numero
        assert numero.startswith("000.")


def test_a_pessoa_ficticia_se_denuncia_no_nome_e_no_e_mail_reservado():
    pessoa = identificadores.pessoa("cefor", "C07", 1, 3)
    assert "Treinamento" in pessoa["nome"]
    assert pessoa["email"].endswith(".test")
    assert pessoa["subject"].startswith("cand:treinamento-")


def test_remapear_troca_so_os_identificadores_do_molde_e_distingue_as_rodadas():
    molde = {"id": identificadores.do_molde("b1"), "outro": "00000000-0000-0000-0001-0000000000b1"}
    primeira = identificadores.remapear(molde, "cefor", "C07", 1)
    segunda = identificadores.remapear(molde, "cefor", "C07", 2)
    outra_unidade = identificadores.remapear(molde, "campus-serra", "C07", 1)
    assert primeira["outro"] == molde["outro"], "identificador que não é do molde fica"
    assert primeira["id"] != molde["id"]
    assert primeira["id"] != segunda["id"], "cada rodada tem o seu espaço"
    assert primeira["id"] != outra_unidade["id"], "e cada unidade também"
    assert primeira == identificadores.remapear(molde, "cefor", "C07", 1), "e é estável"


def test_pessoa_e_concurso_distinguem_a_unidade():
    from processo_seletivo.treinamento.catalogo import concurso_da_rodada

    cefor = identificadores.pessoa("cefor", "C07", 1, 3)
    serra = identificadores.pessoa("campus-serra", "C07", 1, 3)
    assert cefor["email"] != serra["email"] and cefor["subject"] != serra["subject"]
    assert concurso_da_rodada("cefor", "C07", 1) != concurso_da_rodada("campus-serra", "C07", 1)
    assert concurso_da_rodada("cefor", "C07", 100) != concurso_da_rodada("cefor", "C07", 10)
    assert int(concurso_da_rodada("cefor", "C07", 1)) > 5000, "a fonte o dá por não realizado"


def test_a_etiqueta_da_unidade_cabe_na_correlacao():
    assert identificadores.etiqueta("cefor") == "cefor"
    longa = identificadores.etiqueta("Unidade Com Nome Livre E Muito Comprido" * 2)
    assert len(longa) <= 24 and longa == identificadores.etiqueta(
        "Unidade Com Nome Livre E Muito Comprido" * 2
    )


def test_o_ano_do_edital_e_o_de_brasilia_na_noite_de_31_de_dezembro():
    from datetime import UTC, datetime

    assert construcao.ano_local(datetime(2026, 1, 1, 1, 30, tzinfo=UTC)) == 2025


def test_o_pdf_ficticio_e_pdf_e_carrega_a_marca_de_treinamento():
    corpo = construcao.pdf_ficticio("Identificação")
    assert corpo.startswith(b"%PDF-1.4")
    assert corpo.rstrip().endswith(b"%%EOF")
    assert b"TREINAMENTO - DADO" in corpo, "o travessão não sai como interrogação"


# A equipe do gerador e o papel do seletor a que cada um corresponde. Presidir e avaliar não são
# papéis — a base é a comissão —, e por isso esses três não têm permissão nenhuma.
PAPEL_DE = {
    construcao.GESTAO: "gestor",
    construcao.ELABORACAO: "elaborador",
    construcao.HOMOLOGACAO: "homologador",
    construcao.PUBLICACAO: "publicador",
    construcao.JULGAMENTO: "julgador",
}


@pytest.mark.parametrize("subject", construcao.EQUIPE)
def test_nenhum_ator_do_gerador_tem_permissao_que_o_papel_dele_nao_da(subject):
    """FR-4642: o gerador não amplia capacidade — quem publica não homologa, e assim por diante."""
    permissoes = set(construcao._PERMISSOES[subject])
    if subject not in PAPEL_DE:
        assert permissoes == set()
        return
    assert permissoes <= set(PAPEIS[PAPEL_DE[subject]][1])


def test_nenhum_ator_do_gerador_tem_o_formato_do_identificador_institucional():
    assert not any(subject.startswith("pessoa-") for subject in construcao.EQUIPE)


def test_toda_ficha_do_catalogo_tem_os_campos_da_especificacao():
    codigos = [cenario.codigo for cenario in CENARIOS]
    assert codigos == sorted(set(codigos))
    for cenario in CENARIOS:
        for campo in (
            "nome",
            "objetivo",
            "tipo_de_selecao",
            "metodo",
            "estado_inicial",
            "proxima_acao",
            "resultado_esperado",
            "restauracao",
        ):
            assert getattr(cenario, campo), (cenario.codigo, campo)
        assert cenario.papeis, cenario.codigo


def test_os_atores_do_gerador_nao_sao_sugeridos_a_equipe_na_pagina_de_acesso():
    """Sem isto, quinze cenários punham "Publicador como treino.publicacao" na entrada."""
    from processo_seletivo.interface import demonstracao

    assert all(subject.startswith(demonstracao._FORA_DA_EQUIPE) for subject in construcao.EQUIPE)


def test_quem_concede_e_designa_tem_so_o_papel_de_administrar_os_acessos_da_unidade():
    """FR-6724: a exceção à FR-4642 é o Administrador de acessos do catálogo, e nada além dele."""
    from processo_seletivo.seguranca.acessos import ADMINISTRADOR_DE_ACESSOS, PAPEIS_DE_ACESSO

    permissoes = set(construcao._PERMISSOES[construcao.ACESSOS])
    assert permissoes == set(PAPEIS_DE_ACESSO[ADMINISTRADOR_DE_ACESSOS][1])


def test_a_pessoa_do_setor_e_quem_a_designa_ficam_fora_das_sugestoes_e_do_formato_institucional():
    """FR-6721, FR-6727: nem a busca da gestão de acessos nem a página de acesso as oferecem."""
    from processo_seletivo.interface import demonstracao

    for subject in (construcao.ACESSOS, construcao.FORMALIZACAO):
        assert subject.startswith(demonstracao._FORA_DA_EQUIPE)
        assert not subject.startswith("pessoa-")


def test_so_os_cenarios_da_formalizacao_provisionam():
    """FR-4615: a exceção é nomeada — o C16, o C17 e, com a `225`, o C26, e nenhum outro."""
    assert [c.codigo for c in CENARIOS if c.provisiona_formalizacao] == ["C16", "C17", "C26"]
