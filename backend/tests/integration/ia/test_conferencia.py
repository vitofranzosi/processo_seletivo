"""A conferência do modelo, contra o serviço simulado (252, FR-15622 a FR-15632)."""

import pytest

from processo_seletivo.ia.application import conferencia, configuracao
from processo_seletivo.ia.domain import falhas, nomes
from processo_seletivo.ia.infrastructure import contagem
from processo_seletivo.ia.models import ConferenciaDoServico
from processo_seletivo.shared.api.problems import DomainError
from tests.fixtures.ia_configurada import conferir
from tests.fixtures.servico_de_ia import CHAVE

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.integration,
    pytest.mark.usefixtures("cofre_do_caso"),
]


def _resultados(conferida):
    return {item: dados["resultado"] for item, dados in conferida.itens.items()}


def test_o_modelo_que_atende_passa_nos_seis(litellm, ator):
    pytest.importorskip("tokenizers")
    conferida = conferir(ator, litellm)
    assert conferida.estado == nomes.APROVADA
    assert _resultados(conferida) == dict.fromkeys(nomes.ITENS, nomes.APROVADO)
    assert conferida.andamento["contexto"] == 32768
    assert conferida.andamento["tokenizer"] == "qwen3.8-27b"
    assert conferida.andamento["instalacoes"] == ["inst-a"]
    # Uma do formato e uma da leitura: nenhuma conversa a mais disputa a GPU.
    assert len(litellm.conversas) == 2


def test_cada_passo_faz_no_maximo_uma_conversa(litellm, ator):
    chave = configuracao.conectar(ator, endereco=litellm.endereco, chave=CHAVE)
    atual = conferencia.iniciar(ator, chave=chave, modelo="conversa-27b")
    assert litellm.conversas == []
    for _ in range(2):
        antes = len(litellm.conversas)
        atual = conferencia.avancar(ator, atual.id)
        assert len(litellm.conversas) == antes + 1
    # Terminada, chamar de novo não conversa.
    conferencia.avancar(ator, atual.id)
    assert len(litellm.conversas) == 2


def test_quem_ignora_o_formato_reprova_e_o_recado_nao_traz_a_chave(litellm, ator):
    litellm.obedece_ao_esquema = False
    conferida = conferir(ator, litellm)
    assert conferida.estado == nomes.REPROVADA
    assert _resultados(conferida)[nomes.FORMATO] == nomes.REPROVADO
    assert _resultados(conferida)[nomes.LEITURA] == nomes.NAO_COMPROVADO
    recado = conferencia.recado(conferida)
    assert "json_schema" in recado and "inst-a" in recado
    assert CHAVE not in recado


def test_quem_corta_sem_avisar_reprova(litellm, ator):
    litellm.corta_em = 16_000
    conferida = conferir(ator, litellm)
    assert _resultados(conferida)[nomes.LEITURA] == nomes.REPROVADO
    assert "Cortou o texto" in conferida.itens[nomes.LEITURA]["evidencia"]


def test_quem_corta_no_contexto_maior_e_provado_no_menor(litellm, ator):
    litellm.modelos["conversa-27b"]["max_input_tokens"] = 131072
    litellm.corta_em = 35_000
    conferida = conferir(ator, litellm)
    assert conferida.estado == nomes.APROVADA
    assert conferida.andamento["contexto"] == 32768


def test_o_maior_contexto_que_passar_e_o_que_vale(litellm, ator):
    litellm.modelos["conversa-27b"]["max_input_tokens"] = 131072
    conferida = conferir(ator, litellm)
    assert conferida.andamento["contexto"] == 131072


def test_sem_contexto_declarado_a_recusa_por_tamanho_leva_ao_menor(litellm, ator):
    litellm.com_detalhes = False
    litellm.recusa_acima_de = 40_000
    conferida = conferir(ator, litellm)
    assert conferida.estado == nomes.APROVADA
    assert conferida.andamento["contexto"] == 32768


def test_contexto_pequeno_demais_reprova_sem_ler(litellm, ator):
    litellm.modelos["conversa-27b"]["max_input_tokens"] = 16384
    conferida = conferir(ator, litellm)
    assert conferida.estado == nomes.REPROVADA
    assert "16 mil" in conferida.itens[nomes.LEITURA]["evidencia"]
    assert len(litellm.conversas) == 1


@pytest.mark.parametrize(
    ("campo", "jeito"), [("chat_template_kwargs", "molde"), ("reasoning_effort", "esforco")]
)
def test_o_jeito_de_calar_o_raciocinio_e_descoberto(litellm, ator, campo, jeito):
    litellm.raciocina_sem = (campo,)
    conferida = conferir(ator, litellm)
    assert conferida.andamento["raciocinio"] == jeito


def test_quem_so_raciocina_serve_e_isso_e_dito(litellm, ator):
    litellm.raciocina_sem = ("campo-que-ninguem-manda",)
    conferida = conferir(ator, litellm)
    assert conferida.estado == nomes.APROVADA
    assert "raciocina antes" in conferida.itens[nomes.FORMATO]["evidencia"]


def test_substituto_reprova(litellm, ator):
    litellm.substitutos = 1
    conferida = conferir(ator, litellm)
    assert _resultados(conferida)[nomes.MESMO_MODELO] == nomes.REPROVADO


def test_o_que_o_servico_nao_informa_fica_nao_comprovado_e_nao_impede(litellm, ator):
    litellm.instalacao = litellm.servidor_do_modelo = None
    conferida = conferir(ator, litellm)
    assert conferida.estado == nomes.APROVADA
    assert _resultados(conferida)[nomes.MESMO_MODELO] == nomes.NAO_COMPROVADO
    assert _resultados(conferida)[nomes.NO_IFES] == nomes.NAO_COMPROVADO
    assert conferida.andamento["instalacoes"] == []


def test_processamento_fora_do_ifes_reprova(litellm, ator):
    litellm.servidor_do_modelo = "https://api.nuvem.exemplo.com/v1"
    conferida = conferir(ator, litellm)
    assert conferida.estado == nomes.REPROVADA
    assert "api.nuvem.exemplo.com" in conferida.itens[nomes.NO_IFES]["evidencia"]


@pytest.mark.parametrize("servidor", ["http://10.0.0.7:8000", "http://vllm:8000", "http://ollama"])
def test_a_rede_interna_vale_como_do_ifes(litellm, ator, servidor):
    litellm.servidor_do_modelo = servidor
    assert _resultados(conferir(ator, litellm))[nomes.NO_IFES] == nomes.APROVADO


def test_modelo_de_outra_familia_conta_por_estimativa_so_fora_de_producao(
    litellm, ator, settings, monkeypatch
):
    monkeypatch.setattr(contagem, "reconhecer", lambda mensagens, informados: ("", 0))
    conferida = conferir(ator, litellm)
    assert conferida.estado == nomes.APROVADA
    assert _resultados(conferida)[nomes.CONTAGEM] == nomes.NAO_COMPROVADO
    assert 0.2 < conferida.andamento["proporcao"] < 0.5

    settings.AMBIENTE_DE_PRODUCAO = True
    monkeypatch.setattr("processo_seletivo.ia.domain.destino._em_producao", lambda: False)
    conferida = conferir(ator, litellm)
    assert conferida.estado == nomes.REPROVADA


@pytest.mark.parametrize(
    ("falha", "codigo"),
    [
        ((429, "throttling_error"), falhas.LIMITE_DO_SERVICO),
        ((503, ""), falhas.INDISPONIVEL),
        ((401, "auth_error"), falhas.CHAVE_RECUSADA),
    ],
)
def test_falha_de_operacao_interrompe_e_continua_de_onde_parou(litellm, ator, falha, codigo):
    chave = configuracao.conectar(ator, endereco=litellm.endereco, chave=CHAVE)
    atual = conferencia.iniciar(ator, chave=chave, modelo="conversa-27b")
    atual = conferencia.avancar(ator, atual.id)
    litellm.falha = falha
    atual = conferencia.avancar(ator, atual.id)
    assert (atual.estado, atual.falha) == (nomes.INTERROMPIDA, codigo)
    litellm.falha = None
    atual = conferencia.avancar(ator, atual.id)
    assert atual.estado == nomes.APROVADA


def test_modelo_que_nao_conversa_ou_nao_existe_e_recusado(litellm, ator):
    chave = configuracao.conectar(ator, endereco=litellm.endereco, chave=CHAVE)
    for modelo in ("busca", "inexistente", ""):
        with pytest.raises(DomainError) as recusa:
            conferencia.iniciar(ator, chave=chave, modelo=modelo)
        assert recusa.value.code == nomes.MODELO_INVALIDO
    assert not ConferenciaDoServico.objects.exists()


def test_tempo_esgotado_no_formato_interrompe_e_nao_reprova(litellm, ator):
    chave = configuracao.conectar(ator, endereco=litellm.endereco, chave=CHAVE)
    atual = conferencia.iniciar(ator, chave=chave, modelo="conversa-27b")
    litellm.falha = (504, "")
    atual = conferencia.avancar(ator, atual.id)
    assert (atual.estado, atual.falha) == (nomes.INTERROMPIDA, falhas.TEMPO_ESGOTADO)
    assert atual.itens == {}


def test_tempo_esgotado_no_contexto_maior_leva_ao_menor(litellm, ator):
    litellm.modelos["conversa-27b"]["max_input_tokens"] = 65536
    chave = configuracao.conectar(ator, endereco=litellm.endereco, chave=CHAVE)
    atual = conferencia.iniciar(ator, chave=chave, modelo="conversa-27b")
    atual = conferencia.avancar(ator, atual.id)
    litellm.falha = (504, "")
    atual = conferencia.avancar(ator, atual.id)
    assert atual.estado == nomes.EM_CURSO
    litellm.falha = None
    atual = conferencia.avancar(ator, atual.id)
    assert (atual.estado, atual.andamento["contexto"]) == (nomes.APROVADA, 49152)


@pytest.mark.parametrize(
    ("declarado", "primeiro"),
    [
        (24_576, 24_576),
        (32_768, 32_768),
        (64_000, 64_000),
        (98_304, 98_304),
        (100_000, 100_000),
        (128_000, 128_000),
        (131_072, 131_072),
        # Acima do máximo de segurança, prova-se até ele.
        (262_144, 131_072),
    ],
)
def test_a_primeira_prova_e_a_da_capacidade_declarada(declarado, primeiro):
    niveis = conferencia._contextos(declarado)
    assert niveis[0] == primeiro
    assert niveis == sorted(set(niveis), reverse=True)


def test_o_modelo_de_128_mil_atende_o_edital_de_81_mil(litellm, ator):
    """O caso que motivou a correção: arredondado para baixo, ele parava em 65 mil."""
    from processo_seletivo.duvidas.domain.mensagens import orcamento_de_entrada

    litellm.modelos["conversa-27b"]["max_input_tokens"] = 128_000
    conferida = conferir(ator, litellm)
    assert conferida.andamento["contexto"] == 128_000
    assert orcamento_de_entrada(128_000, conferencia.SAIDA) > 81_000
    assert orcamento_de_entrada(65_536, conferencia.SAIDA) < 81_000


def test_quem_declara_a_mais_e_provado_no_degrau_que_aguenta(litellm, ator):
    litellm.modelos["conversa-27b"]["max_input_tokens"] = 131_072
    litellm.recusa_acima_de = 100_000
    conferida = conferir(ator, litellm)
    assert conferida.andamento["contexto"] == 98_304


def test_o_limite_da_resposta_nao_se_confunde_com_o_contexto(litellm, ator):
    """`max_tokens` é da saída: um modelo grande não pode ser reprovado por ele."""
    litellm.modelos["conversa-27b"] = {"mode": "chat", "max_tokens": 4096, "id": "inst-a"}
    conferida = conferir(ator, litellm)
    assert conferida.oferta["contexto"] is None
    assert conferida.andamento["contexto"] == 131_072


def test_o_que_o_servico_acrescenta_nao_faz_a_prova_valer_mais_do_que_leu(litellm, ator):
    """Com muitos tokens próprios do serviço, o texto da prova encolhe: vale o que foi lido."""
    litellm.sobrecarga = 1_500
    conferida = conferir(ator, litellm)
    provado = conferida.andamento["contexto"]
    lidos = conferida.andamento["lidos"]
    assert provado < 32_768
    assert provado * (1 - conferencia.FOLGA) - conferencia.SAIDA <= lidos + 1


def test_o_texto_da_prova_nunca_passa_do_contexto_declarado(litellm, ator):
    """Passando, um modelo que atende seria reprovado ou provado abaixo do que lê."""
    for declarado in (24_576, 64_000, 128_000):
        litellm.modelos["conversa-27b"]["max_input_tokens"] = declarado
        litellm.recusa_acima_de = declarado - conferencia.SAIDA
        assert conferir(ator, litellm).andamento["contexto"] == declarado
