"""O Requerimento de Matrícula em PDF, sem banco (221, FR-12320 a FR-12324)."""

from datetime import date

from processo_seletivo.formalizacao.domain.nomes import CAMPOS_FORA_DO_SETOR
from processo_seletivo.requerimentos.infrastructure.documento import render_pdf
from tests.pdfa import leitura
from tests.unit.publicacoes.test_pdf import texto_de
from tests.unit.requerimentos.conteudo_do_documento import argumentos, requerimento


def texto(**ajustes):
    return " ".join(texto_de(render_pdf(requerimento(**ajustes), **argumentos())).split())


def test_traz_quem_e_o_que_declarou_e_quando():
    lido = texto()
    for esperado in (
        "REQUERIMENTO DE MATRÍCULA",
        "Edital",
        "01/2026",
        "Técnico em Logística",
        "Bernardo Lima",
        "INS-2026-F0002",
        "111.444.777-35",
        "14/03/1990",
        "Maria da Silva",
        "SSP-ES",
        "29040-860",
        "24/12/2026, às 07h39",
        "A comissão não os confere",
    ):
        assert esperado in lido, esperado


def test_nao_traz_os_tres_dados_e_diz_quais_sao():
    """FR-12321, SC-5961: os valores não estão, e a ausência é dita."""
    lido = texto(cor_raca="INDIGENA", necessidade_especifica="Intérprete de Libras")
    assert "Indígena" not in lido
    assert "Libras" not in lido
    assert "salário" not in lido
    assert (
        "Não constam deste documento: cor ou raça, necessidade específica de atendimento e faixa "
        "de renda da família, por pessoa." in lido
    )
    # Nenhum grupo fica com o título e sem campo.
    assert "Atendimento durante o curso" not in lido
    assert "Renda" not in lido


def test_a_renda_declarada_como_soma_e_nomeada_como_soma():
    """242, FR-14432: o PDF do que foi enviado antes diz a medida que a pessoa respondeu."""
    lido = texto(renda_por_pessoa_faixa="", renda_familiar_faixa="ATE_0_5")
    assert "faixa de renda somada da família." in lido
    assert "por pessoa" not in lido


def test_sem_rg_o_documento_diz_nao_informado():
    lido = texto(rg="", rg_orgao_emissor="", rg_expedido_em=None)
    assert "Número do documento de identidade não informado" in lido


def test_o_estrangeiro_tem_pais_e_nao_tem_uf_de_nascimento():
    lido = texto(nacionalidade="ESTRANGEIRA", pais_da_nacionalidade="PT", uf_natal="")
    assert "País da nacionalidade Portugal" in lido
    assert "UF onde nasceu" not in lido


def test_o_que_a_pessoa_nao_declarou_sai_como_nao_informado():
    assert "Nome do pai não informado" in texto(nome_do_pai="")


def test_o_mesmo_requerimento_da_sempre_o_mesmo_arquivo():
    """FR-12323, SC-5962."""
    assert render_pdf(requerimento(), **argumentos()) == render_pdf(requerimento(), **argumentos())
    outro = requerimento(logradouro="Rua Nova", rg_expedido_em=date(2020, 1, 1))
    assert render_pdf(requerimento(), **argumentos()) != render_pdf(outro, **argumentos())


def test_o_caractere_sem_grafia_nao_impede_o_documento():
    assert texto(logradouro="Rua 🌻 Azul")


def test_os_campos_de_fora_existem():
    from processo_seletivo.requerimentos.domain.rotulos import ROTULOS

    assert set(CAMPOS_FORA_DO_SETOR) <= set(ROTULOS)


def test_cabe_numa_pagina_com_o_protocolo_no_rodape():
    documento = render_pdf(requerimento(), **argumentos())
    assert len(leitura.paginas(documento)) == 1
    assert "Requerimento de Matrícula · INS-2026-F0002" in texto_de(documento)


def test_o_tamanho_previsto_cobre_o_real():
    """FR-12334: o limite da exportação se confere antes de gerar, e não pode contar a menos."""
    from processo_seletivo.formalizacao.application.requerimento import TAMANHO_PREVISTO

    longo = {campo: "Rua Barão de Mauá, próximo à praça " * 3 for campo in ("logradouro", "bairro")}
    assert len(render_pdf(requerimento(**longo), **argumentos())) < TAMANHO_PREVISTO


def test_o_do_menor_traz_o_responsavel_e_o_campo_de_assinatura():
    """242, FR-14453, FR-14454: quem assina, o aceite do estudante e a que envio corresponde."""
    from processo_seletivo.requerimentos.infrastructure.documento import Assinatura

    menor = requerimento(
        responsavel_nome="Helena Prado Nunes",
        responsavel_cpf="39053344705",
        responsavel_vinculo="MAE",
        responsavel_telefone="(27) 98888-0000",
    )
    assinatura = Assinatura(
        declaracao="Declaro que é verdade.",
        estudante="Bernardo Lima",
        aceita_em="24/12/2026, às 07h39",
        responsavel="Helena Prado Nunes",
        cpf="390.533.447-05",
        vinculo="Mãe",
        codigo="2CDCE440",
    )
    lido = " ".join(texto_de(render_pdf(menor, **argumentos(), assinatura=assinatura)).split())
    for esperado in (
        "CPF do responsável legal 390.533.447-05",
        "Assinatura do responsável legal Declaro que é verdade.",
        "Bernardo Lima aceitou esta declaração em 24/12/2026, às 07h39.",
        "Mãe · CPF 390.533.447-05",
        "Vale para o envio 2CDCE440.",
    ):
        assert esperado in lido, esperado
    # O do maior, e o que vai ao setor, não têm o campo (FR-14453).
    assert "Assinatura do responsável" not in texto()
