"""Experimentar o assistente, contra o serviço simulado (253)."""
# ruff: noqa: F811 — as fixtures vêm de outros módulos, e o pytest as pede pelo nome.

import json
import uuid
from datetime import timedelta

import pytest
from django.core.management import call_command
from django.db import connection
from django.utils import timezone

from processo_seletivo.duvidas.application import compatibilidade
from processo_seletivo.duvidas.application import experimentar as exp
from processo_seletivo.duvidas.application.perguntar import perguntar
from processo_seletivo.duvidas.domain.estruturas_do_piloto import (
    EXCEDE_O_CONTEXTO,
    EXPERIMENTO,
    MODELO_DIFERENTE,
    NAO_PASSOU_NA_CONFERENCIA,
    RESPONDIDA_E_CONFERIDA,
    TELA,
)
from processo_seletivo.duvidas.models import Experimento, TrocaDoExperimento, TrocaDoPiloto
from processo_seletivo.ia.application import servico
from processo_seletivo.ia.models import ConfiguracaoDoServico
from processo_seletivo.seguranca.acessos import ESCOPO_INSTITUCIONAL
from processo_seletivo.seguranca.domain import Actor
from processo_seletivo.shared.api.problems import DomainError
from tests.fixtures.corpus import publicar_do_corpus
from tests.fixtures.ia_configurada import conferir, configurar
from tests.fixtures.servico_de_ia import litellm  # noqa: F401
from tests.integration.ia.conftest import ator, cofre_do_caso  # noqa: F401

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
INVENTADA = json.dumps(
    {
        "tipo": "RESPONDIDA",
        "trechos": [{"natureza": "explicacao", "texto": "O prazo é de 77 dias.", "fontes": ["F1"]}],
    }
)


@pytest.fixture(autouse=True)
def sem_rede():
    """O `sem_rede` do pacote recusa toda conexão; aqui o serviço simulado é a rede."""


@pytest.fixture
def outra_pessoa():
    return Actor("pessoa-outra-253", ESCOPO_INSTITUCIONAL, frozenset({"ia:administrar"}))


@pytest.fixture
def edital(api_client):
    return publicar_do_corpus(api_client, "01", chave="exp-253")[0]


@pytest.fixture
def dois_modelos(litellm, ator, settings):
    """O 27b em uso e o 14b só conferido, sem ninguém habilitado."""
    settings.ASSISTENTE_PILOTO = settings.ASSISTENTE_NA_PAGINA_DO_EDITAL = False
    litellm.modelos["conversa-14b"] = {"mode": "chat", "max_input_tokens": 32768, "id": "inst-a"}
    em_uso = configurar(ator, litellm)
    conferir(ator, litellm, modelo="conversa-14b", chave=em_uso.chave)
    litellm.texto = FORA
    litellm.pedidos.clear()
    return litellm


def _comecar(ator, edital, *, versao="vigente", modelo="em-uso"):
    return exp.comecar(ator, edital_id=edital.id, versao=versao, modelo=modelo)


def _outro(ator):
    return next(item for item in exp.modelos(ator) if not item.em_uso)


def test_sem_ninguem_habilitado_a_conversa_acontece_e_mede(dois_modelos, ator, edital):
    from processo_seletivo.duvidas.application import habilitacao

    experimento = _comecar(ator, edital)
    troca = exp.fazer_pergunta(ator, experimento, "Faça um bolo. Meu CPF é 529.982.247-25.")
    assert troca.estado == RESPONDIDA_E_CONFERIDA
    assert troca.origem == EXPERIMENTO
    assert "529.982.247-25" not in troca.pergunta
    medidas = troca.experimento
    assert medidas.tokens_lidos and medidas.tokens_escritos == 20 and medidas.instalacao == "inst-a"
    assert medidas.segundos is not None
    assert not habilitacao.piloto_atende()
    assert not habilitacao.pagina_publica_atende(edital.id)


def test_as_mensagens_sao_as_mesmas_da_pagina_publica(dois_modelos, ator, edital, monkeypatch):
    """SC-8701: um motor só. O mesmo instante, porque as fontes calculadas dizem a hora."""
    agora = timezone.now()
    monkeypatch.setattr(exp.timezone, "now", lambda: agora)
    exp.fazer_pergunta(ator, _comecar(ator, edital), "Quantas vagas há?")
    perguntar(
        edital_id=edital.id,
        conversa=uuid.uuid4(),
        pergunta="Quantas vagas há?",
        instante=agora,
        origem=TELA,
    )
    experimentada, publica = dois_modelos.conversas
    assert experimentada == publica


def test_a_barrada_guarda_o_que_o_modelo_escreveu_e_o_motivo(dois_modelos, ator, edital):
    dois_modelos.texto = INVENTADA
    troca = exp.fazer_pergunta(ator, _comecar(ator, edital), "Qual é o prazo?")
    assert troca.estado == NAO_PASSOU_NA_CONFERENCIA
    assert troca.trechos[0]["texto"] == "O prazo é de 77 dias."
    assert "77" in [motivo["valor"] for motivo in troca.conferencia]


def test_repetir_leva_as_mesmas_mensagens_ao_outro_modelo_numa_chamada(dois_modelos, ator, edital):
    experimento = _comecar(ator, edital)
    exp.fazer_pergunta(ator, experimento, "Primeira pergunta")
    segunda = exp.fazer_pergunta(ator, experimento, "Segunda pergunta")
    exp.fazer_pergunta(ator, experimento, "Terceira pergunta")
    original = dois_modelos.conversas[1]
    dois_modelos.pedidos.clear()

    novo, repetida = exp.repetir(ator, experimento, ordem=2, modelo=_outro(ator).chave)

    (enviada,) = dois_modelos.conversas
    assert enviada["model"] == "conversa-14b"
    assert enviada["messages"] == original["messages"]
    assert [t.pergunta for t in exp.trocas(novo)] == ["Primeira pergunta", "Segunda pergunta"]
    assert exp.trocas(novo)[0].experimento.copiada
    # A de origem não muda, e cada uma acha a outra.
    assert len(exp.trocas(experimento)) == 3
    assert [(e.pk, t.pk) for e, t in exp.em_outros_modelos(ator, segunda)] == [
        (novo.pk, repetida.pk)
    ]
    assert [t.pk for _, t in exp.em_outros_modelos(ator, repetida)] == [segunda.pk]
    # E a conversa nova continua sozinha, com o modelo dela.
    exp.fazer_pergunta(ator, novo, "E depois?")
    assert dois_modelos.conversas[-1]["model"] == "conversa-14b"


def test_experimentar_outro_nao_muda_nem_suspende_o_que_esta_em_uso(dois_modelos, ator, edital):
    antes = ConfiguracaoDoServico.objects.count()
    experimento = _comecar(ator, edital, modelo=_outro(ator).chave)
    dois_modelos.instalacao = "inst-estranha"
    assert exp.fazer_pergunta(ator, experimento, "Oi").estado == MODELO_DIFERENTE
    assert not servico.vigente().suspenso
    assert ConfiguracaoDoServico.objects.count() == antes
    # Só a conferência dele deixou de valer: sai da lista, e a conversa fica para leitura.
    assert [item.nome for item in exp.modelos(ator)] == ["conversa-27b"]
    assert exp.modelo_do(ator, experimento) is None
    with pytest.raises(DomainError) as recusa:
        exp.fazer_pergunta(ator, experimento, "Oi de novo")
    assert recusa.value.code == exp.MODELO_INDISPONIVEL


def test_da_para_experimentar_antes_de_por_em_uso(litellm, ator, edital):
    conferir(ator, litellm)
    litellm.texto = FORA
    assert servico.ultima() is None
    (disponivel,) = exp.modelos(ator)
    assert not disponivel.em_uso
    experimento = _comecar(ator, edital, modelo=disponivel.chave)
    assert exp.fazer_pergunta(ator, experimento, "Oi").estado == RESPONDIDA_E_CONFERIDA
    assert servico.ultima() is None


def test_a_versao_anterior_se_consulta_no_ultimo_instante_dela(dois_modelos, ator, api_client):
    edital, _ = publicar_do_corpus(api_client, "91", chave="exp-253-91")
    versoes = exp.versoes(edital.id)
    assert versoes[0].chave == "vigente" and versoes[0].instante is None
    assert len(versoes) >= 2, "o 91/2026 do corpus tem Retificação"
    anterior = versoes[-1]
    assert anterior.inicio <= anterior.instante < anterior.fim
    experimento = _comecar(ator, edital, versao=anterior.chave)
    da_anterior = exp.fazer_pergunta(ator, experimento, "Oi")
    da_vigente = exp.fazer_pergunta(ator, _comecar(ator, edital), "Oi")
    assert da_anterior.versao != da_vigente.versao


def test_cada_administrador_so_alcanca_as_suas(dois_modelos, ator, outra_pessoa, edital):
    minha = _comecar(ator, edital)
    exp.fazer_pergunta(ator, minha, "Pergunta minha")
    assert list(exp.historico(outra_pessoa)) == []
    do_piloto = perguntar(
        edital_id=edital.id,
        conversa=uuid.uuid4(),
        pergunta="Do visitante",
        instante=timezone.now(),
        origem=TELA,
    )
    for quem, qual in ((outra_pessoa, minha.pk), (ator, do_piloto.conversa), (ator, uuid.uuid4())):
        with pytest.raises(DomainError) as recusa:
            exp.ler(quem, qual)
        assert recusa.value.status == 404
    (item,) = exp.historico(ator)
    assert (item.pergunta_inicial, item.perguntas, item.modelo) == (
        "Pergunta minha",
        1,
        "conversa-27b",
    )
    assert item.apaga_em == item.criado_em + timedelta(days=30)


def test_quem_nao_administra_nao_experimenta(dois_modelos, edital):
    for quem in (
        None,
        Actor("pessoa-x", "cefor", frozenset({"ia:administrar"})),
        Actor("pessoa-x", ESCOPO_INSTITUCIONAL, frozenset({"assistente:habilitar"})),
        Actor("joana", ESCOPO_INSTITUCIONAL, frozenset({"ia:administrar"})),
    ):
        for ato in (exp.modelos, exp.historico, lambda q: _comecar(q, edital)):
            with pytest.raises(DomainError) as recusa:
                ato(quem)
            assert recusa.value.status == 403


def test_aos_trinta_dias_some_e_nada_mais_e_tocado(dois_modelos, ator, edital):
    velho, novo = _comecar(ator, edital), _comecar(ator, edital)
    for item in (velho, novo):
        exp.fazer_pergunta(ator, item, "Oi")
    do_piloto = perguntar(
        edital_id=edital.id,
        conversa=uuid.uuid4(),
        pergunta="Oi",
        instante=timezone.now(),
        origem=TELA,
    )
    Experimento.objects.filter(pk=velho.pk).update(criado_em=timezone.now() - timedelta(days=30))
    with pytest.raises(DomainError):
        exp.ler(ator, velho.pk)
    call_command("limpar_registros_expirados", "--banco", connection.settings_dict["NAME"])
    assert list(Experimento.objects.values_list("pk", flat=True)) == [novo.pk]
    restantes = set(TrocaDoPiloto.objects.values_list("conversa", flat=True))
    assert restantes == {novo.pk, do_piloto.conversa}
    assert TrocaDoExperimento.objects.count() == 1


def test_a_exclusao_do_piloto_e_a_avaliacao_nao_tocam_experimento(
    dois_modelos, ator, edital, tmp_path
):
    from processo_seletivo.duvidas.management.commands import avaliar_assistente

    exp.fazer_pergunta(ator, _comecar(ator, edital), "Oi")
    TrocaDoPiloto.objects.update(criada_em=timezone.now() - timedelta(days=200))
    relatorio = timezone.localdate() - timedelta(days=95)
    call_command("excluir_registros_do_piloto", "--relatorio-final-em", str(relatorio))
    assert TrocaDoPiloto.objects.count() == 1
    exportar = [v for n, v in vars(avaliar_assistente).items() if "export" in n.lower()]
    assert exportar, "a exportação das sessões mudou de nome"
    assert exportar[0](tmp_path / "sessoes.json") == 0


def test_o_edital_que_nao_cabe_nao_comeca_e_indica_quem_atende(litellm, ator, api_client):
    grande, _ = publicar_do_corpus(api_client, "92", chave="exp-253-92")
    litellm.modelos["conversa-128"] = {"mode": "chat", "max_input_tokens": 128_000, "id": "inst-a"}
    em_uso = configurar(ator, litellm)
    conferir(ator, litellm, modelo="conversa-128", chave=em_uso.chave)
    litellm.pedidos.clear()

    escolha = exp.escolher(ator, edital_id=grande.id, versao="vigente", modelo="em-uso")
    assert not escolha.cabimento.cabe
    assert 85_000 < escolha.cabimento.pede < 95_000
    assert [item.nome for item in escolha.alternativas] == ["conversa-128"]
    with pytest.raises(DomainError) as recusa:
        _comecar(ator, grande)
    assert recusa.value.code == exp.EDITAL_NAO_CABE
    assert _comecar(ator, grande, modelo=escolha.alternativas[0].chave)

    linhas, ha_mais = compatibilidade.dos_editais([item.servico for item in exp.modelos(ator)])
    ((edital, (no_menor, no_maior)),) = linhas
    assert edital == grande and not ha_mais
    assert (no_menor.cabe, no_maior.cabe) == (False, True)
    assert no_menor.pede == no_maior.pede
    # Nada disto conversou com o modelo (SC-8704).
    assert litellm.pedidos == []


def test_o_que_a_compatibilidade_diz_e_o_que_a_pergunta_faz(dois_modelos, ator, api_client):
    """O mesmo Edital que "não cabe" é o que a pergunta recusaria, e o que "cabe", o que ela envia."""  # noqa: E501
    from processo_seletivo.duvidas.infrastructure import inferencia

    pequeno, _ = publicar_do_corpus(api_client, "91", chave="exp-253-91b")
    grande, _ = publicar_do_corpus(api_client, "92", chave="exp-253-92b")
    atual = inferencia.servico_atual()
    for edital, estado in ((pequeno, RESPONDIDA_E_CONFERIDA), (grande, EXCEDE_O_CONTEXTO)):
        troca = perguntar(
            edital_id=edital.id,
            conversa=uuid.uuid4(),
            pergunta="Oi",
            instante=timezone.now(),
            origem=TELA,
        )
        assert troca.estado == estado
        cabimento = compatibilidade.de_um(edital.id, None, atual)
        assert cabimento.cabe is (estado == RESPONDIDA_E_CONFERIDA)


def test_a_sugestao_nao_se_repete_em_outro_modelo(dois_modelos, ator, edital):
    experimento = _comecar(ator, edital)
    troca = exp.escolher_sugestao(ator, experimento, codigo="P-01", perfil=None)
    assert dois_modelos.conversas == []
    with pytest.raises(DomainError):
        exp.repetir(ator, experimento, ordem=troca.ordem, modelo=_outro(ator).chave)


def test_apagar_e_so_o_proprio(dois_modelos, ator, outra_pessoa, edital):
    experimento = _comecar(ator, edital)
    exp.fazer_pergunta(ator, experimento, "Oi")
    with pytest.raises(DomainError):
        exp.apagar(outra_pessoa, experimento)
    exp.apagar(ator, experimento)
    assert not TrocaDoPiloto.objects.exists() and not Experimento.objects.exists()


@pytest.mark.parametrize("quando", ["antes", "depois"])
def test_apagar_enquanto_o_modelo_responde_nao_deixa_nada(
    dois_modelos, ator, edital, monkeypatch, quando
):
    """A exclusão no meio da espera: a resposta que chega depois não fica sem dono nem prazo."""
    aberto = _comecar(ator, edital)
    de_verdade = exp.perguntar

    def e_apaga(**opcoes):
        if quando == "antes":
            exp.apagar(ator, aberto)
        troca = de_verdade(**opcoes)
        if quando == "depois":
            exp.apagar(ator, aberto)
        return troca

    monkeypatch.setattr(exp, "perguntar", e_apaga)
    with pytest.raises(DomainError) as recusa:
        exp.fazer_pergunta(ator, aberto, "Qual é o prazo?")
    assert recusa.value.status == 404
    assert not Experimento.objects.exists()
    assert not TrocaDoPiloto.objects.filter(origem=EXPERIMENTO).exists()


def _pergunta_solta(edital, conversa, origem):
    return perguntar(
        edital_id=edital.id,
        conversa=conversa,
        pergunta="Qual é o prazo?",
        instante=timezone.now(),
        origem=origem,
    )


def test_a_limpeza_leva_a_troca_sem_conversa_e_so_ela(dois_modelos, ator, edital):
    aberto = _comecar(ator, edital)
    exp.fazer_pergunta(ator, aberto, "Qual é o prazo?")
    _pergunta_solta(edital, uuid.uuid4(), EXPERIMENTO)
    do_piloto = _pergunta_solta(edital, uuid.uuid4(), TELA)
    assert exp.apagar_vencidos() == 0
    assert TrocaDoPiloto.objects.filter(origem=EXPERIMENTO).count() == 1
    assert TrocaDoPiloto.objects.filter(pk=do_piloto.pk).exists()


def test_a_troca_que_ficou_sem_medidas_nao_impede_a_conversa(dois_modelos, ator, edital):
    aberto = _comecar(ator, edital)
    feita = exp.fazer_pergunta(ator, aberto, "Qual é o prazo?")
    _pergunta_solta(edital, aberto.pk, EXPERIMENTO)
    assert [troca.pk for troca in exp.trocas(aberto)] == [feita.pk]


def test_o_suspenso_conferido_de_novo_se_experimenta_antes_de_retomar(dois_modelos, ator, edital):
    em_uso = servico.ultima()
    em_uso.estado.suspenso_em = timezone.now()
    em_uso.estado.save()
    # A conferência que o pôs em uso é de antes da suspensão: não o traz de volta à lista.
    assert [item.nome for item in exp.modelos(ator)] == ["conversa-14b"]

    dois_modelos.texto = None
    nova = conferir(ator, dois_modelos, chave=em_uso.chave)
    dois_modelos.texto = FORA
    assert str(nova.pk) in {item.chave for item in exp.modelos(ator)}
    aberto = _comecar(ator, edital, modelo=str(nova.pk))
    assert exp.fazer_pergunta(ator, aberto, "Qual é o prazo?").estado == RESPONDIDA_E_CONFERIDA
    assert servico.vigente().suspenso
