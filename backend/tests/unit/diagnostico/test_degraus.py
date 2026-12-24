"""A situação dos degraus três e quatro, linha a linha da tabela (223, FR-12535, FR-12546).

A tabela é a do data-model da `223`, §2. Função pura: nada aqui toca banco.
"""

from datetime import UTC, datetime, timedelta

import pytest

from processo_seletivo.diagnostico.domain import degraus, limites, nomes

AGORA = datetime(2026, 12, 24, 15, 0, tzinfo=UTC)


def _teste(**campos):
    campos.setdefault("pedida_em", AGORA - timedelta(hours=1))
    campos.setdefault("envio", degraus.ACEITA)
    return degraus.Teste(**campos)


def _situacoes(teste, *, entrega=True):
    terceiro, quarto = degraus.dos_testes(teste, agora=AGORA, correio_entrega=entrega)
    return terceiro.situacao, quarto.situacao


def test_o_correio_que_nao_entrega_deixa_o_terceiro_como_nao_configurado():
    """FR-12539: não há o que testar, e isso não é o mesmo que "ninguém testou"."""
    assert _situacoes(None, entrega=False) == (nomes.NAO_CONFIGURADO, nomes.NAO_VERIFICADO)
    # Nem um teste antigo e aceito muda isso: o ambiente de agora não entrega.
    assert _situacoes(_teste(), entrega=False) == (nomes.NAO_CONFIGURADO, nomes.NAO_VERIFICADO)


def test_sem_teste_nenhum_os_dois_sao_nao_verificado():
    assert _situacoes(None) == (nomes.NAO_VERIFICADO, nomes.NAO_VERIFICADO)


def test_o_teste_vencido_por_um_segundo_volta_a_nao_verificado_com_a_data():
    """FR-12546: sete dias a contar do pedido, e nem um segundo a mais."""
    no_limite = _teste(pedida_em=AGORA - limites.VALIDADE_DO_TESTE)
    assert _situacoes(no_limite) == (nomes.OPERACIONAL, nomes.NAO_VERIFICADO)

    vencido = _teste(
        pedida_em=AGORA - limites.VALIDADE_DO_TESTE - timedelta(seconds=1),
        recebimento=degraus.CAIXA_DE_ENTRADA,
        recebimento_em=AGORA - timedelta(days=6),
    )
    terceiro, quarto = degraus.dos_testes(vencido, agora=AGORA, correio_entrega=True)
    assert (terceiro.situacao, quarto.situacao) == (nomes.NAO_VERIFICADO, nomes.NAO_VERIFICADO)
    assert "O último teste foi em 17/12/2026" in terceiro.evidencia


@pytest.mark.parametrize("recusa", degraus.RECUSAS)
def test_a_mensagem_nao_aceita_e_falha_com_a_classe_da_recusa(recusa):
    teste = _teste(envio=degraus.NAO_ACEITA, recusa=recusa)
    terceiro, quarto = degraus.dos_testes(teste, agora=AGORA, correio_entrega=True)

    assert (terceiro.situacao, quarto.situacao) == (nomes.FALHA, nomes.NAO_VERIFICADO)
    assert degraus.FRASE_DA_RECUSA[recusa] in terceiro.evidencia


def test_aceita_e_sem_recebimento_aguarda_quem_pediu():
    terceiro, quarto = degraus.dos_testes(_teste(), agora=AGORA, correio_entrega=True)

    assert (terceiro.situacao, terceiro.nivel) == (nomes.OPERACIONAL, nomes.TESTADO)
    assert quarto.situacao == nomes.NAO_VERIFICADO
    assert quarto.evidencia == "Aguarda o recebimento de quem pediu."


@pytest.mark.parametrize(
    ("resposta", "situacao", "nivel"),
    [
        (degraus.CAIXA_DE_ENTRADA, nomes.OPERACIONAL, nomes.CONFIRMADO_POR_PESSOA),
        (degraus.LIXO_ELETRONICO, nomes.ATENCAO, ""),
        (degraus.NAO_CHEGOU, nomes.FALHA, ""),
    ],
)
def test_as_tres_respostas_do_recebimento(resposta, situacao, nivel):
    """FR-12535: caixa de entrada é o único "confirmado por pessoa"; lixo eletrônico é atenção."""
    teste = _teste(recebimento=resposta, recebimento_em=AGORA - timedelta(minutes=5))
    terceiro, quarto = degraus.dos_testes(teste, agora=AGORA, correio_entrega=True)

    assert terceiro.situacao == nomes.OPERACIONAL
    assert (quarto.situacao, quarto.nivel) == (situacao, nivel)
    assert "Quem pediu informou" in quarto.evidencia


def test_vale_a_mais_recente_e_nao_a_melhor():
    """Um teste aceito na segunda e um recusado na quarta dão falha: é o estado de agora.

    A função recebe só a mais recente — é quem a chama que a escolhe —, e não tem como "lembrar"
    de um teste melhor. O caso fixa isso: o recusado de hoje é falha, sem ressalva.
    """
    recusado_hoje = _teste(envio=degraus.NAO_ACEITA, recusa=degraus.AUTENTICACAO)
    assert _situacoes(recusado_hoje)[0] == nomes.FALHA


def test_os_valores_fechados_sao_os_do_contrato():
    assert degraus.ENVIOS == ("aceita", "nao-aceita")
    assert degraus.RECUSAS == (
        "autenticacao",
        "remetente",
        "destinatario",
        "conexao",
        "tempo-esgotado",
        "outra",
    )
    assert degraus.RECEBIMENTOS == ("caixa-de-entrada", "lixo-eletronico", "nao-chegou")
    assert "10 segundos" in degraus.FRASE_DA_RECUSA[degraus.TEMPO_ESGOTADO]


def test_os_limites_sao_os_da_spec():
    """A tabela "Limites desta spec": proposta, à espera de confirmação — e é o que o código usa."""
    assert limites.INTERVALO_ENTRE_VERIFICACOES == timedelta(minutes=5)
    assert (limites.MENSAGENS_POR_JANELA, limites.JANELA_DAS_MENSAGENS) == (3, timedelta(hours=1))
    assert limites.VALIDADE_DO_TESTE == timedelta(days=7)
    assert limites.TEMPO_DO_ENVIO == timedelta(seconds=10)
    assert (limites.FATOS_DO_HISTORICO, limites.JANELA_DO_HISTORICO) == (20, timedelta(days=90))
    assert limites.RETENCAO_DAS_MENSAGENS == timedelta(days=90)
