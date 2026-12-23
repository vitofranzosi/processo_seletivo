"""A assinatura, a classificação das respostas e a configuração (210, FR-11414, FR-11415, FR-11422).

A assinatura é conferida contra a fórmula da H17 escrita à parte, e não contra o próprio cliente: o
teste que usa a função testada para gerar o esperado passa com qualquer fórmula.
"""

import hashlib
import hmac
import json

import pytest

from processo_seletivo.integracao_ifes_ads.application import configuracao
from processo_seletivo.integracao_ifes_ads.domain import nomes
from processo_seletivo.integracao_ifes_ads.infrastructure import cliente

SEGREDO = "s" * 40


def _como_o_ifes_ads_confere(segredo, timestamp, corpo):
    """A `assinar` da H17, transcrita.

    `apps/ifes_ads_integracao_processo_seletivo/services/assinatura.py`, no ifes-ads.
    """
    mensagem = timestamp.encode("ascii") + b"." + corpo
    return "v1=" + hmac.new(segredo, mensagem, hashlib.sha256).hexdigest()


def test_a_assinatura_e_a_que_o_ifes_ads_confere():
    corpo = cliente.corpo({"versao": 1, "tipo": "edital_atualizado", "titulo": "Técnico"})
    assinatura = cliente.assinar(SEGREDO.encode(), 1766487790, corpo)
    assert assinatura == _como_o_ifes_ads_confere(SEGREDO.encode(), "1766487790", corpo)
    assert assinatura.startswith("v1=") and len(assinatura) == 3 + 64


def test_o_corpo_e_json_compacto_em_utf8():
    corpo = cliente.corpo({"titulo": "Edição", "ano": 2027})
    assert corpo == '{"titulo":"Edição","ano":2027}'.encode()
    assert json.loads(corpo) == {"titulo": "Edição", "ano": 2027}


def _r(dados):
    return json.dumps(dados).encode()


@pytest.mark.parametrize(
    ("codigo", "corpo", "resultado", "erro"),
    [
        (202, _r({"situacao": "aceito"}), nomes.ACEITO, ""),
        (200, _r({"situacao": "ja_recebido"}), nomes.JA_RECEBIDO, ""),
        (
            401,
            _r({"erro": "horario_fora_da_janela"}),
            nomes.FORA_DA_JANELA,
            "horario_fora_da_janela",
        ),
        (401, _r({"erro": "assinatura_invalida"}), nomes.RECUSADO, "assinatura_invalida"),
        (
            400,
            _r({"erro": "payload_invalido", "campos": ["x"]}),
            nomes.RECUSADO,
            "payload_invalido",
        ),
        (413, _r({"erro": "corpo_grande_demais"}), nomes.RECUSADO, "corpo_grande_demais"),
        (503, _r({"erro": "integracao_desligada"}), nomes.INDISPONIVEL, "integracao_desligada"),
        (500, b"<html>erro</html>", nomes.INDISPONIVEL, ""),
        (502, b"", nomes.INDISPONIVEL, ""),
    ],
)
def test_cada_linha_da_tabela_de_respostas(codigo, corpo, resultado, erro):
    resposta = cliente.classificar(codigo, corpo)
    assert (resposta.resultado, resposta.codigo_http, resposta.codigo_erro) == (
        resultado,
        codigo,
        erro,
    )


@pytest.mark.parametrize(
    ("codigo", "corpo"),
    [
        # Um 200 sem a resposta do contrato pode ser um portal de proxy: não é entrega.
        (200, b"<html>bem-vindo</html>"),
        (202, _r({"situacao": "outra"})),
        (404, b"nao encontrado"),
        (301, b""),
        (401, b""),
        (201, _r({"situacao": "aceito"})),
    ],
)
def test_o_que_o_contrato_nao_preve_e_falha_definitiva(codigo, corpo):
    resposta = cliente.classificar(codigo, corpo)
    assert resposta.resultado == nomes.RECUSADO
    assert resposta.codigo_erro == nomes.ERRO_RESPOSTA_FORA_DO_CONTRATO


# ---------------------------------------------------------------------------
# A configuração (FR-11421, FR-11422)
# ---------------------------------------------------------------------------


@pytest.fixture
def ligada(settings, tmp_path):
    arquivo = tmp_path / "segredo"
    arquivo.write_text(SEGREDO + "\n", encoding="utf-8")
    settings.IFES_ADS_CONVERSOES = True
    settings.IFES_ADS_CONVERSOES_URL = "https://ifes-ads.exemplo/api/v1/processo-seletivo/eventos/"
    settings.IFES_ADS_CONVERSOES_SEGREDO_ARQUIVO = str(arquivo)
    settings.IFES_ADS_CONVERSOES_DESDE = "2027-01-01T00:00:00-03:00"
    return arquivo


def test_desligada_por_padrao_nada_e_exigido(settings):
    settings.IFES_ADS_CONVERSOES = False
    settings.IFES_ADS_CONVERSOES_URL = ""
    assert configuracao.ler() is None


def test_ligada_e_completa(ligada):
    lida = configuracao.ler()
    assert lida.segredo == SEGREDO.encode(), "sem a quebra de linha, como o ifes-ads"
    assert lida.desde.utcoffset().total_seconds() == -3 * 3600
    assert lida.intervalos == (1, 5, 15, 30, 60, 120, 360)
    assert SEGREDO not in repr(lida), "o segredo não aparece na representação"


@pytest.mark.parametrize(
    ("variavel", "valor", "nomeado"),
    [
        ("IFES_ADS_CONVERSOES_URL", "", "IFES_ADS_CONVERSOES_URL"),
        ("IFES_ADS_CONVERSOES_URL", "ftp://x", "IFES_ADS_CONVERSOES_URL"),
        ("IFES_ADS_CONVERSOES_SEGREDO_ARQUIVO", "", "IFES_ADS_CONVERSOES_SEGREDO_ARQUIVO"),
        ("IFES_ADS_CONVERSOES_DESDE", "", "IFES_ADS_CONVERSOES_DESDE"),
        ("IFES_ADS_CONVERSOES_DESDE", "2027-01-01T00:00:00", "IFES_ADS_CONVERSOES_DESDE"),
    ],
)
def test_ligada_e_incompleta_nomeia_o_item(ligada, settings, variavel, valor, nomeado):
    setattr(settings, variavel, valor)
    with pytest.raises(configuracao.ConfiguracaoIncompleta) as recusa:
        configuracao.ler()
    assert nomeado in str(recusa.value)


@pytest.mark.parametrize(
    ("conteudo", "motivo"),
    [("", "arquivo vazio"), ("curto", "menos de 32 bytes")],
)
def test_o_segredo_curto_ou_vazio_e_recusado_sem_mostrar_o_valor(ligada, conteudo, motivo):
    ligada.write_text(conteudo, encoding="utf-8")
    with pytest.raises(configuracao.ConfiguracaoIncompleta) as recusa:
        configuracao.ler()
    assert motivo in str(recusa.value)
    if conteudo:
        assert conteudo not in str(recusa.value)


def test_arquivo_ausente(ligada):
    ligada.unlink()
    with pytest.raises(configuracao.ConfiguracaoIncompleta) as recusa:
        configuracao.ler()
    assert "ausente ou ilegível" in str(recusa.value)


def test_o_segredo_e_relido_a_cada_execucao(ligada):
    """A troca do segredo não pede reinício (quickstart, §5)."""
    assert configuracao.ler().segredo == SEGREDO.encode()
    ligada.write_text("n" * 40, encoding="utf-8")
    assert configuracao.ler().segredo == b"n" * 40
