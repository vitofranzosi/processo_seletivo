"""O assistente no serviço do Ifes: a conversa, a suspensão e o que ela não afeta (252)."""

import json
import uuid

import pytest
from django.utils import timezone

from processo_seletivo.duvidas.application.perguntar import perguntar
from processo_seletivo.duvidas.domain.estruturas_do_piloto import (
    EXCEDE_O_CONTEXTO,
    INDISPONIVEL,
    MODELO_DIFERENTE,
    POSSIVEL_CORTE,
    RESPONDIDA_E_CONFERIDA,
    TELA,
)
from processo_seletivo.duvidas.infrastructure import inferencia
from processo_seletivo.ia.application import servico
from processo_seletivo.ia.domain import falhas
from processo_seletivo.ia.infrastructure import cofre
from tests.fixtures.corpus import publicar_do_corpus
from tests.fixtures.ia_configurada import configurar
from tests.fixtures.inferencia import log_do_projeto  # noqa: F401
from tests.fixtures.servico_de_ia import CHAVE

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.integration,
    pytest.mark.usefixtures("cofre_do_caso"),
]
FORA = json.dumps(
    {
        "tipo": "FORA_DO_ESCOPO",
        "trechos": [
            {"natureza": "explicacao", "texto": "Só respondo sobre este Edital.", "fontes": []}
        ],
    }
)


@pytest.fixture
def edital(api_client):
    return publicar_do_corpus(api_client, "01", chave="ia-252")[0]


@pytest.fixture
def configurado(litellm, ator):
    configurar(ator, litellm)
    litellm.texto = FORA
    litellm.pedidos.clear()
    return litellm


def _perguntar(edital, texto="Faça uma receita de bolo."):
    return perguntar(
        edital_id=edital.id,
        conversa=uuid.uuid4(),
        pergunta=texto,
        instante=timezone.now(),
        origem=TELA,
    )


def test_sem_configuracao_vale_o_ambiente_e_com_ela_a_da_interface(litellm, ator, settings):
    settings.ASSISTENTE_SERVICO = "ollama"
    assert inferencia.servico_atual().nome == "ollama"
    configurar(ator, litellm)
    atual = inferencia.servico_atual()
    assert (atual.nome, atual.modelo, atual.externo) == ("litellm", "conversa-27b", False)


def test_a_pergunta_vai_ao_servico_da_interface(configurado, edital):
    troca = _perguntar(edital)
    assert troca.estado == RESPONDIDA_E_CONFERIDA
    assert (troca.servico, troca.modelo_que_respondeu) == ("litellm", "conversa-27b")
    assert len(configurado.conversas) == 1
    assert configurado.conversas[0]["response_format"]["json_schema"]["schema"]["required"] == [
        "tipo",
        "trechos",
    ]


@pytest.mark.parametrize("estranheza", ["outra", "sem-identificacao", "substituto"])
def test_quem_nao_foi_conferido_suspende_e_nada_mais_chega_ao_modelo(
    configurado,
    edital,
    estranheza,
    log_do_projeto,  # noqa: F811
):
    if estranheza == "outra":
        configurado.instalacao = "inst-nova"
    elif estranheza == "sem-identificacao":
        configurado.instalacao = None
    else:
        configurado.substitutos = 1

    troca = _perguntar(edital)
    assert troca.estado == MODELO_DIFERENTE
    assert troca.trechos is None
    assert servico.vigente().suspenso
    assert any("servico_de_ia_suspenso" in linha for linha in log_do_projeto)

    # De volta à instalação conhecida, continua suspenso: só a conferência retoma.
    configurado.instalacao, configurado.substitutos = "inst-a", 0
    configurado.pedidos.clear()
    assert _perguntar(edital).estado == INDISPONIVEL
    assert configurado.pedidos == []


def test_o_nome_do_servidor_do_modelo_e_reconhecido_e_a_troca_dele_suspende(litellm, ator, edital):
    """Uma versão do LiteLLM que não reescreve o nome atende igual, e ainda acusa a troca."""
    litellm.nome_devolvido = "hosted_vllm/modelo-a"
    nova = configurar(ator, litellm)
    assert nova.respondeu_como == ["conversa-27b", "hosted_vllm/modelo-a"]
    litellm.texto = FORA
    assert _perguntar(edital).estado == RESPONDIDA_E_CONFERIDA
    litellm.nome_devolvido = "hosted_vllm/modelo-b"
    assert _perguntar(edital).estado == MODELO_DIFERENTE
    assert servico.vigente().suspenso


def test_conferir_de_novo_retoma_com_a_instalacao_nova_e_a_conhecida(configurado, edital, ator):
    configurado.instalacao = "inst-nova"
    _perguntar(edital)
    configurado.texto = None
    configurado.modelos["conversa-27b"]["id"] = "inst-nova"
    nova = configurar(ator, configurado)
    assert nova.instalacoes == ["inst-a", "inst-nova"]
    configurado.texto = FORA
    assert _perguntar(edital).estado == RESPONDIDA_E_CONFERIDA


@pytest.mark.parametrize(
    ("falha", "codigo"),
    [((401, "auth_error"), falhas.CHAVE_RECUSADA), ((503, ""), falhas.INDISPONIVEL)],
)
def test_chave_recusada_ou_servico_fora_nao_suspende_e_volta_sozinho(
    configurado, edital, falha, codigo
):
    configurado.falha = falha
    assert _perguntar(edital).estado == INDISPONIVEL
    atual = servico.vigente()
    assert not atual.suspenso
    assert atual.configuracao.estado.falha == codigo
    configurado.falha = None
    assert _perguntar(edital).estado == RESPONDIDA_E_CONFERIDA
    assert servico.ultima().estado.falha == ""


def test_corte_silencioso_descarta_a_resposta(configurado, edital):
    configurado.corta_em = 3_000
    assert _perguntar(edital).estado == POSSIVEL_CORTE


def test_o_edital_que_nao_cabe_no_contexto_provado_nao_e_enviado(configurado, api_client):
    grande, _ = publicar_do_corpus(api_client, "92", chave="ia-252-92")
    assert _perguntar(grande).estado == EXCEDE_O_CONTEXTO
    assert configurado.conversas == []


def test_a_estimativa_tambem_atende(litellm, ator, edital, monkeypatch):
    from processo_seletivo.ia.infrastructure import contagem

    monkeypatch.setattr(contagem, "reconhecer", lambda mensagens, informados: ("", 0))
    configurar(ator, litellm)
    litellm.texto = FORA
    assert inferencia.servico_atual().contador.estimada
    assert _perguntar(edital).estado == RESPONDIDA_E_CONFERIDA


def test_a_chave_ilegivel_nao_derruba_a_pergunta(configurado, edital, settings):
    settings.IA_CHAVE_DE_CIFRA_ARQUIVO = ""
    assert not cofre.disponivel()
    assert _perguntar(edital).estado == INDISPONIVEL
    assert configurado.pedidos == []
    configuracao = inferencia.configuracao_do_servico()
    assert (configuracao["completa"], configuracao["faltas"]) == (False, ["chave_ilegivel"])


@pytest.mark.parametrize(
    "falha", [None, (401, "x"), (403, "x"), (429, "budget_exceeded"), (500, "x")]
)
def test_a_chave_nao_aparece_no_log_nem_na_troca(
    configurado,
    edital,
    falha,
    log_do_projeto,  # noqa: F811
):
    configurado.falha = falha
    troca = _perguntar(edital)
    assert CHAVE not in "\n".join(log_do_projeto)
    assert CHAVE not in str(vars(troca))
    assert CHAVE not in repr(servico.vigente())
