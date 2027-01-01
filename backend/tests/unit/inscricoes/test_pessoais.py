"""CPF e telefone — o que é aceito, e por quê."""

import pytest

from processo_seletivo.inscricoes.domain.pessoais import (
    DDDS,
    cpf_valido,
    formatar_cpf,
    formatar_telefone,
    telefone_serve_para_enviar,
    telefone_valido,
)


@pytest.mark.parametrize("valor", ["123.456.789-09", "12345678909", "987.654.321-00"])
def test_cpf_com_verificadores_corretos_e_aceito(valor):
    assert cpf_valido(valor)


@pytest.mark.parametrize(
    "valor",
    [
        "11111111111",
        "00000000000",
        "99999999999",
        "12345678900",
        "123",
        "",
        "abcdefghijk",
        # `str.isdigit` aceita os dois: o expoente derrubava o cálculo, e os algarismos de outro
        # alfabeto passavam e eram gravados assim.
        "²2345678909",
        "١٢٣٤٥٦٧٨٩٠٩",
    ],
)
def test_cpf_inventado_e_recusado(valor):
    """Contar onze dígitos aceitava qualquer número.

    Sequências de dígito repetido passam no cálculo dos verificadores e nunca foram atribuídas a
    ninguém — por isso são recusadas à parte.
    """
    assert not cpf_valido(valor)


def test_o_cpf_e_guardado_numa_forma_so():
    assert formatar_cpf("12345678909") == "123.456.789-09"
    assert formatar_cpf("123.456.789-09") == "123.456.789-09"
    assert formatar_cpf("123 456 789 09") == "123.456.789-09"


@pytest.mark.parametrize("valor", ["", "  ", "27999990000", "(27) 99999-0000", "2733334444"])
def test_telefone_vazio_ou_com_ddd_e_aceito(valor):
    assert telefone_valido(valor)


@pytest.mark.parametrize("valor", ["28934", "9" * 200, "999999999"])
def test_o_que_nao_e_telefone_e_recusado(valor):
    assert not telefone_valido(valor)


def test_o_telefone_e_guardado_numa_forma_so():
    assert formatar_telefone("27999990000") == "(27) 99999-0000"
    assert formatar_telefone("2733334444") == "(27) 3333-4444"


# --- 206: o telefone passou a ser exigido no envio ------------------------------------------------


def test_sao_sessenta_e_sete_codigos_de_area():
    """A contagem prende a lista: um DDD a mais ou a menos é erro de digitação, e não novidade."""
    assert len(DDDS) == 67


@pytest.mark.parametrize("ddd", sorted(DDDS))
def test_todo_ddd_da_lista_e_aceito_no_fixo_e_no_celular(ddd):
    assert telefone_valido(f"{ddd}999990000")
    assert telefone_valido(f"{ddd}33334444")


@pytest.mark.parametrize(
    "valor", ["(00) 99999-0000", "(20) 3333-4444", "(10) 99999-0000", "2399990000"]
)
def test_ddd_que_nao_existe_e_recusado(valor):
    """FR-11006: o número inventado mais comum é o de DDD inventado."""
    assert not telefone_valido(valor)


def test_o_celular_de_onze_digitos_comeca_por_nove():
    """FR-11006: com onze dígitos, o primeiro depois do DDD é 9."""
    assert telefone_valido("(27) 99999-0000")
    assert not telefone_valido("(27) 89999-0000")
    assert not telefone_valido("(27) 39999-0000")


@pytest.mark.parametrize("valor", ["(27) 99999-9999", "(27) 3333-3333", "(11) 0000-0000"])
def test_digitos_todos_iguais_depois_do_ddd_sao_recusados(valor):
    """FR-11007: `99999-9999` é o que se digita para passar de um campo obrigatório."""
    assert not telefone_valido(valor)


def test_o_fixo_continua_aceito():
    """FR-11010: a finalidade é a comissão conseguir ligar, e um fixo atende."""
    assert telefone_valido("(27) 3333-4444")
    assert telefone_serve_para_enviar("(27) 3333-4444")


@pytest.mark.parametrize("valor", ["+351 912 345 678", "+1 415 555 2671", "001 415 555 2671"])
def test_numero_de_fora_do_brasil_nao_e_aceito(valor):
    """FR-11006: só número brasileiro — a decisão e o custo estão na spec da `206`."""
    assert not telefone_valido(valor)


@pytest.mark.parametrize(
    "valor",
    ["+55 27 99999-0000", "+5527999990000", "+55 (27) 99999-0000", " +55 27 3333-4444"],
)
def test_o_brasileiro_escrito_com_o_codigo_do_pais_e_aceito(valor):
    """É como a agenda do celular e o autopreenchimento entregam o número. Recusá-lo obrigaria a
    pessoa a redigitar um telefone que estava certo, num campo que passou a ser obrigatório."""
    assert telefone_valido(valor)
    assert telefone_serve_para_enviar(valor)


def test_o_codigo_do_pais_nao_e_guardado():
    """FR-11009: a forma guardada continua uma só."""
    assert formatar_telefone("+55 27 99999-0000") == "(27) 99999-0000"
    assert formatar_telefone("+55 (27) 3333-4444") == "(27) 3333-4444"


def test_sem_o_mais_o_55_e_o_ddd_do_rio_grande_do_sul():
    """Só o `+` diz que aqueles dois dígitos são o país.

    Tirar o 55 de qualquer número comprido trocaria, em silêncio, o telefone de quem é do DDD 55 e
    esbarrou numa tecla a mais — que hoje é recusado, como deve.
    """
    assert telefone_valido("(55) 99999-0000")
    assert formatar_telefone("55999990000") == "(55) 99999-0000"
    assert not telefone_valido("559999900001"), "doze dígitos sem o +: recusado, e não reescrito"
    assert not telefone_valido("5527999990000"), "treze dígitos sem o +: idem"


def test_o_que_vem_depois_do_codigo_do_pais_passa_pelas_mesmas_regras():
    assert not telefone_valido("+55 00 99999-0000"), "DDD que não existe"
    assert not telefone_valido("+55 27 99999-9999"), "dígitos todos iguais"
    assert not telefone_valido("+55 27 9999"), "pela metade"


@pytest.mark.parametrize("valor", ["", "   ", None])
def test_vazio_serve_para_o_rascunho_e_nao_para_o_envio(valor):
    """FR-11000 e FR-11002: são duas perguntas, e o vazio responde diferente a cada uma."""
    assert telefone_valido(valor or "")
    assert not telefone_serve_para_enviar(valor)


def test_o_que_o_rascunho_recusa_o_envio_tambem_recusa():
    assert not telefone_serve_para_enviar("28934")
    assert not telefone_serve_para_enviar("(00) 99999-0000")
    assert telefone_serve_para_enviar("27999990000")


def test_a_forma_guardada_nao_mudou_com_a_validacao():
    """FR-11009."""
    assert formatar_telefone("(27)99999-0000") == "(27) 99999-0000"
    assert formatar_telefone("27 3333 4444") == "(27) 3333-4444"


def test_o_codigo_de_verificacao_muda_quando_o_comprovante_muda():
    """O código responde por **este** papel.

    Um comprovante é um HTML impresso: qualquer pessoa edita a página antes de imprimir e troca o
    nome, o protocolo ou a lista de documentos. Se o código não mudasse junto, não provaria nada.
    """
    from types import SimpleNamespace

    from processo_seletivo.inscricoes.domain.autenticidade import codigo_de_verificacao

    def inscricao(protocolo="INS-2026-AAAA1111", modalidade="m1"):
        return SimpleNamespace(
            protocolo=protocolo,
            identity_subject="demo:abc",
            submitted_at=None,
            edital_id="e1",
            profile_id="p1",
            modality_id=modalidade,
            comprovante_com_dados=False,
        )

    documento = SimpleNamespace(requirement_id="r1", content_hash="a" * 64)
    outro = SimpleNamespace(requirement_id="r1", content_hash="b" * 64)
    base = codigo_de_verificacao(inscricao(), [documento])

    assert base == codigo_de_verificacao(inscricao(), [documento]), "mesmo fato, mesmo código"
    assert base != codigo_de_verificacao(inscricao(protocolo="INS-2026-BBBB2222"), [documento])
    assert base != codigo_de_verificacao(inscricao(modalidade="m2"), [documento])
    assert base != codigo_de_verificacao(inscricao(), [outro]), "trocar o arquivo muda o código"
    assert len(base) == 19 and base.count("-") == 3, "legível para transcrição humana"
