"""O trabalho de cada pessoa do setor: atividades, lista de Editais e entrada (218, parte E).

Duas pessoas, cada uma com um Perfil do mesmo Edital: o que é de uma não chega à outra, nem por
contagem, e o Centro continua somando o Edital inteiro.
"""

import re
from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.formalizacao.application import passagem as pa
from processo_seletivo.formalizacao.application import situacao
from processo_seletivo.formalizacao.domain import nomes
from processo_seletivo.interface import andamento
from processo_seletivo.processos.models import Edital
from processo_seletivo.seguranca.domain import Actor
from tests.fixtures.documentos_da_convocacao import IDENTIDADE, RESIDENCIA
from tests.fixtures.edital import PROFILE_ID
from tests.fixtures.formalizacao import (
    apta_noutro_perfil,
    definir_documentos,
    designar_direto,
    gerar_pacote,
    montar_cenario_da_formalizacao,
    tirar_a_aptidao,
)
from tests.interface.conftest import identificar
from tests.seguranca.apoio import pessoa, vincular

pytestmark = [pytest.mark.integration, pytest.mark.django_db]

OUTRO_PERFIL = "00000000-0000-0000-0000-00000000abcd"
EXPORTAR = "Exportar os documentos das pessoas aptas"
VER = "Ver quem deixou de ser apto depois de exportado"


def do_setor(subject, nome):
    alguem = pessoa(subject, nome=nome, email=f"{subject}@ifes.edu.br")
    vincular(alguem, "cefor", nomes.PAPEL)
    return alguem.username


@pytest.fixture
def cenario(gestor, api_client, manager_headers, process_payload, raiz_de_arquivos, seletor_ligado):
    """Três aptas no Perfil de Bia e uma no de Caio."""
    montado = montar_cenario_da_formalizacao(
        gestor, api_client, manager_headers, process_payload, aptas=3, prefixo="atividades-218"
    )
    montado.de_caio = apta_noutro_perfil(montado, gestor, 60, perfil_id=OUTRO_PERFIL)
    definir_documentos(montado.edital, gestor)
    montado.bia = do_setor("bia", "Bia Registro")
    montado.caio = do_setor("caio", "Caio Logística")
    designar_direto(montado.edital, montado.bia, perfis=[PROFILE_ID])
    designar_direto(montado.edital, montado.caio, perfis=[OUTRO_PERFIL])
    return montado


def ator(subject):
    return Actor(subject, "cefor", frozenset({nomes.CAPACIDADE}))


def providencias(cenario, quem):
    lido = andamento.do_edital(cenario.edital, quem)
    return [x for x in lido.providencias if x.natureza == andamento.FORMALIZACAO]


def texto(resposta):
    corpo = resposta.content.decode().split("<main", 1)[1]
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", corpo))


def atividades(client, subject):
    identificar(client, subject, ["formalizacao"])
    return texto(client.get(reverse("interface:minhas-etapas")))


def test_cada_uma_conta_so_as_pessoas_dela(client, cenario):
    """US4, cenários 1 e 2; FR-12240, FR-12241; SC-5925."""
    minha, de_outros = providencias(cenario, ator(cenario.bia))
    assert (minha.ato, minha.sua, minha.contagem) == (EXPORTAR, True, 3)
    assert minha.url == reverse("interface:formalizacao-edital", args=[cenario.edital.id])
    assert (de_outros.ato, de_outros.sua, de_outros.contagem, de_outros.url) == (
        EXPORTAR,
        False,
        1,
        "",
    )
    assert minha.contagem + de_outros.contagem == pa.da_passagem(cenario.edital).total_pendentes
    assert "3 pessoas aptas nos Perfis que você atende ainda sem documentos" in atividades(
        client, cenario.bia
    )

    # Exportada a única de Caio, a atividade é só de Bia, e nada o chama.
    gerar_pacote(cenario.edital, cenario.de_caio[0], por=cenario.caio)
    (so_de_bia,) = providencias(cenario, ator(cenario.caio))
    assert (so_de_bia.sua, so_de_bia.contagem, so_de_bia.url) == (False, 3, "")
    assert EXPORTAR not in atividades(client, cenario.caio)


def test_quem_deixou_de_ser_apto_e_atividade_de_quem_atende_o_perfil(client, cenario, gestor):
    """US1, cenários 2 e 3; FR-12242; SC-5921."""
    inscricao, convocacao = cenario.aptas[0]
    gerar_pacote(cenario.edital, inscricao, por=cenario.bia)
    tirar_a_aptidao(cenario.edital, gestor, convocacao)

    ver = next(x for x in providencias(cenario, ator(cenario.bia)) if x.ato == VER)
    assert (ver.sua, ver.contagem) == (True, 1)
    assert ver.url.endswith("?grupo=deixaram#relacao")
    assert inscricao.nome not in ver.onde and inscricao.protocolo not in ver.onde
    lido = atividades(client, cenario.bia)
    assert VER in lido and "1 pessoa deixou de ser apta; a última, em" in lido
    assert VER not in atividades(client, cenario.caio)
    # A presidência não a recebe: o aviso é de quem tem os documentos.
    assert VER not in [x.ato for x in providencias(cenario, Actor("maria", "cefor", frozenset()))]


def test_ela_existe_mesmo_sem_ninguem_apto_e_sai_em_sessenta_dias(cenario, gestor):
    """FR-12242, D-003; a passagem some, e a notícia fica."""
    inscricao, convocacao = cenario.de_caio
    gerar_pacote(cenario.edital, inscricao, por=cenario.caio)
    tirar_a_aptidao(cenario.edital, gestor, convocacao)
    for n, (_, chamada) in enumerate(cenario.aptas):
        tirar_a_aptidao(cenario.edital, gestor, chamada, chave=f"sai-{n}")
    assert pa.da_passagem(cenario.edital) is None
    assert [x.ato for x in providencias(cenario, ator(cenario.caio))] == [VER]

    depois = timezone.now() + timedelta(days=situacao.DIAS_NAS_ATIVIDADES, minutes=1)
    lido = andamento.do_edital(cenario.edital, ator(cenario.caio), agora=depois)
    assert not [x for x in lido.providencias if x.natureza == andamento.FORMALIZACAO]


def test_o_documento_novo_nao_e_dito_como_falta_de_todos(client, cenario, gestor):
    """FR-12207: no Centro e no relatório, a frase vale para quem já tem parte dos documentos."""
    from processo_seletivo.interface import relatorio_do_edital as rel

    gerar_pacote(cenario.edital, *cenario.inscricoes_aptas, por=cenario.bia)
    gerar_pacote(cenario.edital, cenario.de_caio[0], por=cenario.caio)
    definir_documentos(cenario.edital, gestor, requisitos=[IDENTIDADE, RESIDENCIA])
    (providencia,) = providencias(cenario, Actor("maria", "cefor", frozenset()))
    assert providencia.onde == "4 pessoas aptas ainda sem todos os documentos disponibilizados"
    (pendencia,) = rel._pendencia_da_passagem(cenario.edital)
    assert "ainda sem todos os documentos disponibilizados ao setor" in rel.texto_da_pendencia(
        pendencia
    )


def test_a_lista_de_editais_diz_o_mesmo_numero(client, cenario, gestor):
    """FR-12243; SC-5925: a da atividade, a da lista e a do grupo."""
    lista = reverse("interface:formalizacao")
    for quem, quantas in ((cenario.bia, "3 pessoas"), (cenario.caio, "1 pessoa")):
        identificar(client, quem, ["formalizacao"])
        assert f"{quantas} a exportar" in texto(client.get(lista))
    pagina = client.get(reverse("interface:formalizacao-edital", args=[cenario.edital.id]))
    assert pagina.context["quadro"].grupos[0]["quantas"] == 1

    gerar_pacote(cenario.edital, cenario.de_caio[0], por=cenario.caio)
    tirar_a_aptidao(cenario.edital, gestor, cenario.de_caio[1])
    lido = texto(client.get(lista))
    assert "Nada a exportar · 1 pessoa deixou de ser apta depois de exportada" in lido


def test_a_entrada_leva_ao_trabalho_quando_ha_trabalho(client, cenario):
    """US4, cenário 5; FR-12244, D-011."""
    minhas, processos = reverse("interface:minhas-etapas"), reverse("interface:lista")
    assert identificar(client, cenario.caio, ["formalizacao"])["Location"] == minhas
    gerar_pacote(cenario.edital, cenario.de_caio[0], por=cenario.caio)
    assert identificar(client, cenario.caio, ["formalizacao"])["Location"] == processos
    # O papel sem designação, e quem não tem o papel, caem onde caíam; o destino pedido vence.
    assert identificar(client, "nova", ["formalizacao"])["Location"] == processos
    assert identificar(client, cenario.bia, ["gestor"])["Location"] == processos
    pedido = client.post(
        reverse("interface:identificar"),
        {"subject": cenario.bia, "papeis": ["formalizacao"], "proximo": processos},
    )
    assert pedido["Location"] == processos


def test_a_entrada_nao_leva_a_uma_pagina_que_nao_mostra_o_trabalho(client, cenario):
    """O Processo encerrado fica fora de "Minhas atividades": ir para lá diria que não há nada."""
    from processo_seletivo.interface.views_formalizacao import tem_trabalho_do_setor
    from processo_seletivo.processos.models import ProcessoSeletivo

    assert tem_trabalho_do_setor(ator(cenario.bia))
    ProcessoSeletivo.objects.filter(pk=cenario.edital.processo_id).update(
        status=ProcessoSeletivo.Status.ENCERRADO
    )
    assert not tem_trabalho_do_setor(ator(cenario.bia))
    # O trabalho continua contado onde a pessoa cai: a seção do setor.
    assert "3 pessoas a exportar" in texto(
        client_do_setor(client, cenario.bia).get(reverse("interface:formalizacao"))
    )


def client_do_setor(client, subject):
    identificar(client, subject, ["formalizacao"])
    return client


def test_sem_o_papel_a_entrada_nao_consulta_nada(django_assert_num_queries):
    from processo_seletivo.interface.views_formalizacao import destino_da_entrada

    with django_assert_num_queries(0):
        assert destino_da_entrada(Actor("ana", "cefor", frozenset()), "/x") == "/x"
        assert destino_da_entrada(None, "/x") == "/x"


def test_a_conclusao_esta_em_curso_com_a_primeira_pessoa_apta(client, cenario):
    """US6, cenário 6; FR-12253, D-009: e o encerrado continua concluído."""
    identificar(client, "maria", [])
    url = reverse("interface:detalhe", args=[cenario.edital.id])
    fases = {f.chave: f for f in client.get(url).context["centro"].fases}
    assert fases["conclusao"].em_curso
    assert "Há pessoas aptas para formalização" in texto(client.get(url))

    Edital.objects.filter(pk=cenario.edital.pk).update(status=Edital.Status.ENCERRADO)
    fases = {f.chave: f for f in client.get(url).context["centro"].fases}
    assert not fases["conclusao"].em_curso
