"""Se a resposta esclareceu, na página pública da seleção (257).

Sem script: é o envio do formulário e a página de volta. O que o script faz por cima está em
`tests/navegador/test_jornada_do_esclareceu.py`.
"""

import re

import pytest
from django.test import Client
from django.urls import reverse

from processo_seletivo.duvidas.domain.estruturas_do_piloto import TELA
from processo_seletivo.duvidas.models import TrocaDoPiloto
from tests.fixtures.corpus import publicar_do_corpus
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

PERGUNTA = "Essa resposta esclareceu sua dúvida?"


@pytest.fixture(autouse=True)
def _ambiente(sem_rede, settings):
    settings.ASSISTENTE_NA_PAGINA_DO_EDITAL = True


@pytest.fixture
def edital(api_client):
    return publicar_do_corpus(api_client, "91", chave="esclareceu91")[0]


def _rota(edital, nome):
    return reverse(f"portal:assistente-{nome}", args=[edital.id])


def _sugestao(client, edital):
    client.post(_rota(edital, "sugestao"), {"sugestao": "P-05", "perfil": "INF-BJN"})
    return TrocaDoPiloto.objects.order_by("-criada_em").first()


def _dizer(client, edital, troca, valor):
    return client.post(
        _rota(edital, "esclareceu"), {"troca": getattr(troca, "pk", troca), "esclareceu": valor}
    )


def _painel(client, edital):
    corpo = client.get(reverse("portal:selecao", args=[edital.id]) + "?painel=1").content.decode()
    painel = re.search(r'<dialog id="pd-painel".*?</dialog>', corpo, re.S).group(0)
    return re.sub(r"\s+", " ", painel)


def test_sim_agradece_e_da_para_mudar_para_nao(client, edital):
    troca = _sugestao(client, edital)
    antes = _painel(client, edital)
    assert PERGUNTA in antes and "Alterar" not in antes

    resposta = _dizer(client, edital, troca, "sim")

    assert resposta.url.endswith("?painel=1#troca-1")
    troca.refresh_from_db()
    assert troca.esclareceu is True
    depois = _painel(client, edital)
    assert "Obrigado pela avaliação!" in depois and "Alterar" in depois
    assert 'value="sim" aria-pressed="true"' in depois

    _dizer(client, edital, troca, "nao")

    troca.refresh_from_db()
    assert troca.esclareceu is False
    assert "Obrigado pela avaliação!" not in _painel(client, edital)


def test_nao_mostra_o_contato_do_rodape(client, edital):
    """O canal é o do Edital, o mesmo do rodapé, e não um endereço escrito no template."""
    _dizer(client, edital, _sugestao(client, edital), "nao")

    painel = _painel(client, edital)
    trecho = re.search(r'<div class="pd-esclareceu".*?</div>', painel).group(0)
    rodape = painel[painel.index('class="pd-rodape"') :]
    assert "entre em contato com a comissão" in trecho
    enderecos = re.findall(r'<a href="([^"]+)"', trecho)
    assert enderecos
    assert all(f'<a href="{endereco}"' in rodape for endereco in enderecos)


def test_outra_sessao_nao_marca_a_resposta_de_ninguem(client, edital):
    troca = _sugestao(client, edital)
    outra = Client()
    _dizer(outra, edital, troca, "nao")  # sem conversa nenhuma
    outra.post(_rota(edital, "sugestao"), {"sugestao": "P-05", "perfil": "INF-BJN"})
    _dizer(outra, edital, troca, "nao")  # com a conversa dela

    assert not TrocaDoPiloto.objects.exclude(esclareceu=None).exists()


def test_conversa_nova_noutra_aba_nao_leva_a_marca_da_antiga(client, edital):
    """Pela ordem, a resposta 1 da conversa antiga marcaria a resposta 1 da nova."""
    antiga = _sugestao(client, edital)
    client.post(_rota(edital, "nova"))
    _sugestao(client, edital)

    resposta = _dizer(client, edital, antiga, "sim")

    assert resposta.url.endswith("?painel=1")
    assert not TrocaDoPiloto.objects.exclude(esclareceu=None).exists()


@pytest.mark.parametrize("valor", ["", "talvez", "True", "1"])
def test_valor_forjado_nao_grava(client, edital, valor):
    troca = _sugestao(client, edital)
    assert _dizer(client, edital, troca, valor).status_code == 302
    troca.refresh_from_db()
    assert troca.esclareceu is None


# O UUID é fixo: sorteado, o nome do caso mudaria de um worker a outro, e o xdist recusa a coleta.
@pytest.mark.parametrize("troca", ["", "1", "nao-e-uuid", "00000000-0000-4000-8000-000000000000"])
def test_resposta_que_nao_existe_nao_grava(client, edital, troca):
    _sugestao(client, edital)
    assert _dizer(client, edital, troca, "sim").status_code == 302
    assert not TrocaDoPiloto.objects.exclude(esclareceu=None).exists()


def test_falha_nao_pergunta_nem_aceita(client, edital, porta_falsa):
    """A pergunta vazia termina recusada, sem resposta a avaliar (FR-16106)."""
    porta_falsa()
    client.post(_rota(edital, "perguntar"), {"pergunta": " "})
    falha = TrocaDoPiloto.objects.get()

    assert PERGUNTA not in _painel(client, edital)
    _dizer(client, edital, falha, "sim")
    falha.refresh_from_db()
    assert falha.esclareceu is None


def test_dizer_nao_chama_o_modelo_nem_conta_turno(client, edital, porta_falsa):
    porta = porta_falsa()
    troca = _sugestao(client, edital)
    _dizer(client, edital, troca, "nao")

    assert porta.chamadas == []
    assert TrocaDoPiloto.objects.count() == 1
    assert client.get(_rota(edital, "esclareceu")).status_code == 405


def test_encerrado_no_meio_da_conversa_leva_ao_aviso(client, edital, settings):
    troca = _sugestao(client, edital)
    settings.ASSISTENTE_NA_PAGINA_DO_EDITAL = False

    assert "assistente=encerrado" in _dizer(client, edital, troca, "sim").url
    assert _dizer(Client(), edital, troca, "sim").status_code == 404
    troca.refresh_from_db()
    assert troca.esclareceu is None


def test_o_prototipo_da_gestao_nao_pergunta(client, edital, seletor_ligado):
    identificar(client, "pessoa", ["gestor", "participante-piloto-assistente"])
    rota = "interface:assistente-prototipo"
    client.post(
        reverse(f"{rota}-sugestao", args=[edital.id]), {"sugestao": "P-05", "perfil": "INF-BJN"}
    )
    assert TrocaDoPiloto.objects.get().origem == TELA

    corpo = client.get(reverse(rota, args=[edital.id]) + "?painel=1").content.decode()
    assert "Que documentos preciso enviar?" in corpo
    assert PERGUNTA not in corpo


# ---- as mensagens da 258 ---------------------------------------------------------------------


def test_o_painel_orienta_sobre_dados_pessoais_e_diz_o_prazo_da_retencao(client, edital):
    from processo_seletivo.duvidas.domain import retencao

    painel = _painel(client, edital)

    assert (
        "Não informe seu nome, CPF ou outros dados pessoais. Suas perguntas podem ser consultadas "
        "pela equipe responsável pela seleção e ficam armazenadas por até "
        f"{retencao.PRAZO.days} dias." in painel
    )
    assert "anônim" not in painel.lower() and "sem identificação" not in painel


def test_o_prototipo_da_gestao_nao_diz_o_prazo_da_pagina_publica(client, edital, seletor_ligado):
    identificar(client, "pessoa", ["gestor", "participante-piloto-assistente"])
    corpo = client.get(
        reverse("interface:assistente-prototipo", args=[edital.id]) + "?painel=1"
    ).content.decode()
    assert "pd-painel" in corpo and "ficam armazenadas" not in corpo


def test_sem_informacao_o_assistente_fala_por_si_e_nao_pelo_edital(client, edital):
    from processo_seletivo.duvidas.domain.estruturas import NAO_INFORMA

    _sugestao(client, edital)
    TrocaDoPiloto.objects.update(tipo=NAO_INFORMA)

    painel = _painel(client, edital)
    assert "Não encontrei essa informação no Edital." in painel
    assert "O Edital não traz esta informação" not in painel
