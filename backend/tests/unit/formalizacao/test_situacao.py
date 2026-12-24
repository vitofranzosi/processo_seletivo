"""Em que situação está cada pessoa para o setor (218, FR-12200 a FR-12207).

Lê o banco, como `test_conjunto.py`, e sem tela: cada pessoa numa situação só, a razão de quem
voltou, a razão de quem saiu e o recorte pela designação.
"""

from datetime import timedelta

import pytest
from django.utils import timezone

from processo_seletivo.formalizacao.application import definir, situacao
from processo_seletivo.formalizacao.application import passagem as pa
from tests.fixtures.documentos_da_convocacao import CERTIDAO, HISTORICO, IDENTIDADE, RESIDENCIA
from tests.fixtures.edital import PROFILE_ID
from tests.fixtures.formalizacao import (
    apta_noutro_perfil,
    definir_documentos,
    designar_direto,
    gerar_pacote,
    montar_cenario_da_formalizacao,
    tirar_a_aptidao,
)

pytestmark = [pytest.mark.integration, pytest.mark.django_db]

OUTRO_PERFIL = "00000000-0000-0000-0000-00000000abcd"


def ler(cenario, **kwargs):
    return situacao.ler(cenario.edital, definicao=definir.vigente(cenario.edital), **kwargs)


def contagens(leitura):
    return {s: leitura.quantas(s) for s in situacao.SITUACOES}


@pytest.fixture
def pronto(cenario, gestor):
    definir_documentos(cenario.edital, gestor)
    designar_direto(cenario.edital, "rui")
    return cenario


def test_sem_definicao_ninguem_tem_documento_a_exportar(cenario):
    """FR-12203: as aptas estão todas num grupo só, e não em *a exportar*."""
    assert contagens(ler(cenario)) == {
        situacao.A_EXPORTAR: 0,
        situacao.JA_EXPORTADAS: 0,
        situacao.SEM_DOCUMENTO: 5,
        situacao.DEIXARAM: 0,
    }


def test_cada_pessoa_em_uma_situacao_so(pronto, gestor):
    """FR-12200 a FR-12202; SC-5920: a soma é a das aptas, e quem saiu não está entre elas."""
    alice, bruno, *_ = pronto.aptas
    gerar_pacote(pronto.edital, alice[0], bruno[0])
    tirar_a_aptidao(pronto.edital, gestor, alice[1])
    leitura = ler(pronto)

    assert contagens(leitura) == {
        situacao.A_EXPORTAR: 3,
        situacao.JA_EXPORTADAS: 1,
        situacao.SEM_DOCUMENTO: 0,
        situacao.DEIXARAM: 1,
    }
    assert sum(leitura.quantas(s) for s in situacao.DAS_APTAS) == len(leitura.pessoas) == 4
    assert str(alice[0].id) not in leitura.situacoes


def test_o_documento_acrescentado_devolve_a_pessoa_com_a_razao(pronto, gestor):
    """FR-12201 e FR-12205: volta quem tem o documento, e a razão o nomeia, com a data."""
    inscricao = pronto.inscricoes_aptas[0]
    gerar_pacote(pronto.edital, inscricao)
    nova = definir_documentos(
        pronto.edital, gestor, requisitos=[IDENTIDADE, CERTIDAO, HISTORICO, RESIDENCIA]
    )
    leitura = ler(pronto)

    assert leitura.situacoes[str(inscricao.id)] == situacao.A_EXPORTAR
    (falta,) = leitura.faltas[str(inscricao.id)]
    assert (falta.nome, falta.entrou_em) == ("Comprovante de residência", nova.definido_em)
    # Quem nunca saiu não tem razão nenhuma: é novo.
    assert set(leitura.faltas) == {str(inscricao.id)}


def test_a_definicao_que_encolhe_ou_se_repete_nao_devolve_ninguem(pronto, gestor):
    """D-002: o ruído que a `153` temia não existe."""
    inscricao = pronto.inscricoes_aptas[0]
    gerar_pacote(pronto.edital, inscricao)
    definir_documentos(pronto.edital, gestor, requisitos=[IDENTIDADE], motivo="Só a identidade")
    assert ler(pronto).situacoes[str(inscricao.id)] == situacao.JA_EXPORTADAS
    definir_documentos(pronto.edital, gestor, requisitos=[], motivo="Nenhum documento")
    leitura = ler(pronto)
    assert leitura.situacoes[str(inscricao.id)] == situacao.JA_EXPORTADAS
    assert leitura.quantas(situacao.SEM_DOCUMENTO) == 4


def test_quem_saiu_e_dito_com_o_que_houve_e_o_pacote(pronto, gestor):
    """FR-12204: o rótulo do desfecho e a data dele, e nunca o que a comissão escreveu."""
    inscricao, convocacao = pronto.aptas[0]
    primeiro, segundo = gerar_pacote(pronto.edital, inscricao, inscricao)
    tirar_a_aptidao(pronto.edital, gestor, convocacao)
    (saida,) = ler(pronto).saidas

    assert (saida.protocolo, saida.nome) == (inscricao.protocolo, inscricao.nome)
    assert saida.razao == "desistência expressa"
    assert saida.pacote_em == segundo.exportado_em
    assert saida.outros_pacotes == 1
    assert primeiro.exportado_em < segundo.exportado_em < saida.em
    assert "Carta" not in repr(saida)


def test_a_ordem_dos_nomes_ignora_acento(
    db, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos
):
    """FR-12213: pelo código do caractere, "Álvaro" ficava depois de "Zélia"."""
    montado = montar_cenario_da_formalizacao(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        aptas=4,
        nomes=["Zélia", "Álvaro", "bruno", "Ana"],
        prefixo="ordem-218",
    )
    assert [p.nome for p in ler(montado).pessoas] == ["Álvaro", "Ana", "bruno", "Zélia"]


def test_quem_saiu_sem_ter_sido_exportado_nao_aparece(pronto, gestor):
    tirar_a_aptidao(pronto.edital, gestor, pronto.aptas[0][1])
    leitura = ler(pronto)
    assert leitura.saidas == []
    assert leitura.quantas(situacao.A_EXPORTAR) == 4


def test_a_renuncia_a_espera_e_dita_como_ela_e(pronto, gestor, monkeypatch):
    """R-003 e FR-11236 da `208`: quem já saiu num pacote está no aviso, e não na nota."""
    from types import SimpleNamespace

    from processo_seletivo.convocacao.application import renuncia

    exportada, outra = pronto.inscricoes_aptas[:2]
    gerar_pacote(pronto.edital, exportada)
    agora = timezone.now()

    def a_espera(ids):
        return {
            i.id: SimpleNamespace(inscricao=i, confirmada_em=agora)
            for i in (exportada, outra)
            if i.id in set(ids)
        }

    monkeypatch.setattr(renuncia, "a_espera", a_espera)
    leitura = ler(pronto)

    (saida,) = leitura.saidas
    assert (saida.razao, saida.em) == (situacao.RENUNCIA, agora)
    assert leitura.renunciaram == [(outra.protocolo, outra.nome)]


def test_a_atividade_tem_prazo_e_a_pagina_nao(pronto, gestor):
    """FR-12242, D-003: sessenta dias nas atividades; a leitura continua trazendo a pessoa."""
    inscricao, convocacao = pronto.aptas[0]
    gerar_pacote(pronto.edital, inscricao)
    tirar_a_aptidao(pronto.edital, gestor, convocacao)
    (saida,) = ler(pronto).saidas
    assert saida.recente(saida.em + timedelta(days=60))
    assert not saida.recente(saida.em + timedelta(days=60, seconds=1))


def test_o_alcance_da_designacao_corta_as_pessoas_e_as_saidas(pronto, gestor):
    """FR-12206: nada do outro Perfil, nem por contagem, pela consulta e pela memória."""
    do_outro, convocacao = apta_noutro_perfil(pronto, gestor, 50, perfil_id=OUTRO_PERFIL)
    ainda_apta, _ = apta_noutro_perfil(pronto, gestor, 51, perfil_id=OUTRO_PERFIL)
    gerar_pacote(pronto.edital, do_outro)
    tirar_a_aptidao(pronto.edital, gestor, convocacao)
    so_a_primeira = designar_direto(pronto.edital, "bia", perfis=[PROFILE_ID])
    so_a_segunda = designar_direto(pronto.edital, "caio", perfis=[OUTRO_PERFIL])
    inteira = ler(pronto)

    for designacao, aptas, saidas in ((so_a_primeira, 5, 0), (so_a_segunda, 1, 1)):
        for leitura in (ler(pronto, perfis=designacao.perfis), inteira.no_alcance(designacao)):
            assert (len(leitura.pessoas), len(leitura.saidas)) == (aptas, saidas)
            assert sum(leitura.quantas(s) for s in situacao.DAS_APTAS) == aptas
    assert [p.inscricao_id for p in inteira.no_alcance(so_a_segunda).pessoas] == [
        str(ainda_apta.id)
    ]


def test_a_passagem_conta_pela_mesma_regra(pronto, gestor):
    """FR-12207: o documento novo devolve a pessoa às pendentes, e a soma continua a das aptas."""
    from processo_seletivo.formalizacao.domain import nomes
    from tests.seguranca.apoio import pessoa, vincular

    com_papel = pessoa("rui", nome="Rui", email="rui@ifes.edu.br")
    vincular(com_papel, "cefor", nomes.PAPEL)
    designar_direto(pronto.edital, com_papel.username)
    gerar_pacote(pronto.edital, *pronto.inscricoes_aptas)
    assert pa.da_passagem(pronto.edital).completa

    definir_documentos(pronto.edital, gestor, requisitos=[IDENTIDADE, RESIDENCIA])
    passagem = pa.da_passagem(pronto.edital)
    assert passagem.causas == ((pa.A_EXPORTAR, 5),)
    assert (passagem.disponibilizadas, passagem.com_documento_novo) == (0, 5)
