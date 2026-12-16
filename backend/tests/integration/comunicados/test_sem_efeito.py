"""Tornar sem efeito, com e sem substituto (192, FR-9440 a FR-9449, FR-9458, SC-3204)."""

import pytest

from processo_seletivo.comunicados.application import leitura, rascunhos
from processo_seletivo.comunicados.application import publicar as publicacao
from processo_seletivo.comunicados.domain import nomes
from processo_seletivo.comunicados.models import Comunicado, RascunhoDeComunicado
from processo_seletivo.shared.api.problems import DomainError

from .conftest import AUTORIDADE, chave, publicar_comunicado, publicar_rascunho

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

MOTIVO = "O texto citava a data errada da aula."


def _situacao(edital, numero):
    return next(c for c in leitura.publicos_do_edital(edital.id) if c.numero == numero).situacao


def _so_sem_efeito(ator, edital, numero, motivo=MOTIVO):
    previa = publicacao.previa_do_sem_efeito(
        actor=ator, edital_id=edital.id, numero=numero, motivo=motivo, autoridade_id=AUTORIDADE
    )
    return publicacao.publicar_sem_efeito(
        actor=ator,
        edital_id=edital.id,
        numero=numero,
        motivo=motivo,
        assinatura_da_previa=previa.assinatura,
        declaracao_marcada=True,
        autoridade_id=AUTORIDADE,
        idempotency_key=chave(),
    )


def _substituto(ator, edital, numero, motivo=MOTIVO):
    return rascunhos.preparar_substituto(
        actor=ator, edital_id=edital.id, numero=numero, motivo=motivo, idempotency_key=chave()
    )["id"]


def test_o_substituto_so_marca_na_publicacao(edital, ambos):
    publicar_comunicado(ambos, edital, titulo="Aula inaugural", texto="Dia 03/09.\n\n• item")
    rascunho_id = _substituto(ambos, edital, 1)

    rascunho = RascunhoDeComunicado.objects.get(pk=rascunho_id)
    assert rascunho.titulo == "Aula inaugural"
    assert rascunho.texto == "Dia 03/09.\n\n• item"
    assert _situacao(edital, 1).sem_efeito is False

    publicar_rascunho(ambos, edital, rascunho_id)

    situacao = _situacao(edital, 1)
    assert situacao.sem_efeito is True
    assert situacao.numero == 2
    assert situacao.motivo == MOTIVO


def test_os_bytes_e_o_resumo_do_alvo_nao_mudam(edital, ambos):
    """SC-3204, FR-9444: o alvo é append-only, e a situação é derivada."""
    publicar_comunicado(ambos, edital)
    alvo = Comunicado.objects.get(numero=1)
    antes = (bytes(alvo.documento), alvo.documento_hash, alvo.conteudo_publico_hash)

    _so_sem_efeito(ambos, edital, 1)

    alvo = Comunicado.objects.get(numero=1)
    assert (bytes(alvo.documento), alvo.documento_hash, alvo.conteudo_publico_hash) == antes


def test_o_so_sem_efeito_tem_o_texto_gerado(edital, ambos):
    publicar_comunicado(ambos, edital, titulo="Manutenção dos sistemas")

    _so_sem_efeito(ambos, edital, 1)

    gerado = Comunicado.objects.get(numero=2)
    assert gerado.titulo == "Fica sem efeito o Comunicado nº 1"
    assert gerado.so_sem_efeito is True
    import json

    conteudo = json.loads(bytes(gerado.conteudo_publico))
    assert conteudo["blocos"][0]["paragrafo"].startswith(
        "Fica sem efeito o Comunicado nº 1, «Manutenção dos sistemas», publicado em "
    )
    assert MOTIVO in conteudo["blocos"][0]["paragrafo"]


def test_o_so_sem_efeito_nao_pode_ser_alvo(edital, ambos):
    """FR-9446: o restabelecimento de um comunicado não tem significado no domínio."""
    publicar_comunicado(ambos, edital)
    _so_sem_efeito(ambos, edital, 1)

    with pytest.raises(DomainError) as erro:
        _so_sem_efeito(ambos, edital, 2)
    assert erro.value.code == nomes.ALVO_SO_SEM_EFEITO
    with pytest.raises(DomainError) as erro:
        _substituto(ambos, edital, 2)
    assert erro.value.code == nomes.ALVO_SO_SEM_EFEITO


def test_o_sem_efeito_e_unico(edital, ambos):
    publicar_comunicado(ambos, edital)
    _so_sem_efeito(ambos, edital, 1)

    with pytest.raises(DomainError) as erro:
        _so_sem_efeito(ambos, edital, 1)

    assert erro.value.code == nomes.JA_SEM_EFEITO
    assert "Comunicado nº 2" in erro.value.detail


def test_o_substituto_tornado_sem_efeito_nao_restabelece(edital, ambos):
    publicar_comunicado(ambos, edital)
    publicar_rascunho(ambos, edital, _substituto(ambos, edital, 1))

    _so_sem_efeito(ambos, edital, 2)

    assert _situacao(edital, 2).sem_efeito is True
    assert _situacao(edital, 1).sem_efeito is True
    assert _situacao(edital, 1).numero == 2


def test_rascunho_orfao_e_recusado_e_pode_ser_desligado(edital, ambos):
    """FR-9458: o alvo ficou sem efeito por outro ato no meio."""
    publicar_comunicado(ambos, edital)
    orfao = _substituto(ambos, edital, 1)
    _so_sem_efeito(ambos, edital, 1)

    with pytest.raises(DomainError) as erro:
        publicar_rascunho(ambos, edital, orfao)
    assert erro.value.code == nomes.JA_SEM_EFEITO
    assert RascunhoDeComunicado.objects.get(pk=orfao).aberto

    revisao = RascunhoDeComunicado.objects.get(pk=orfao).revisao
    rascunhos.desligar_do_alvo(
        actor=ambos, edital_id=edital.id, rascunho_id=orfao, revisao_lida=revisao
    )
    publicado = publicar_rascunho(ambos, edital, orfao)

    ato = Comunicado.objects.get(pk=publicado["id"])
    assert ato.torna_sem_efeito_id is None
    assert ato.numero == 3


def test_quem_so_publica_torna_sem_efeito_sem_rascunho(edital, ambos, publicadora):
    """FR-9442: o caminho sem substituto exige só publicar, e não deixa rascunho para trás."""
    publicar_comunicado(ambos, edital)
    antes = RascunhoDeComunicado.objects.count()

    _so_sem_efeito(publicadora, edital, 1)

    assert RascunhoDeComunicado.objects.count() == antes
    assert Comunicado.objects.get(numero=2).publicado_por == "paulo.publicador"


def test_quem_so_elabora_nao_torna_sem_efeito_sozinho(edital, ambos, elaboradora):
    publicar_comunicado(ambos, edital)

    with pytest.raises(DomainError) as erro:
        publicacao.previa_do_sem_efeito(
            actor=elaboradora, edital_id=edital.id, numero=1, motivo=MOTIVO
        )

    assert erro.value.status == 403


@pytest.mark.parametrize("motivo", ["", "curto", "a" * 1001])
def test_motivo_fora_de_dez_a_mil(edital, ambos, motivo):
    publicar_comunicado(ambos, edital)

    with pytest.raises(DomainError) as erro:
        _substituto(ambos, edital, 1, motivo=motivo)

    assert erro.value.code == nomes.MOTIVO_INVALIDO


def test_o_documento_do_substituto_diz_o_que_torna_sem_efeito(edital, ambos):
    import json

    publicar_comunicado(ambos, edital)
    publicar_rascunho(ambos, edital, _substituto(ambos, edital, 1))

    conteudo = json.loads(bytes(Comunicado.objects.get(numero=2).conteudo_publico))
    assert conteudo["semEfeito"]["numero"] == 1
    assert conteudo["semEfeito"]["motivo"] == MOTIVO
    assert conteudo["semEfeito"]["so"] is False


def test_apagar_o_motivo_do_substituto_grava_e_a_publicacao_recusa(edital, ambos):
    """Revisão de 16/12: o motivo apagado não é mantido em silêncio; o aviso aparece."""
    publicar_comunicado(ambos, edital)
    rascunho_id = _substituto(ambos, edital, 1)
    revisao = RascunhoDeComunicado.objects.get(pk=rascunho_id).revisao

    gravado = rascunhos.gravar_rascunho(
        actor=ambos,
        edital_id=edital.id,
        rascunho_id=rascunho_id,
        revisao_lida=revisao,
        titulo="Aula inaugural",
        texto="Texto corrigido.",
        autoridade_id=AUTORIDADE,
        motivo_do_sem_efeito="",
    )

    assert RascunhoDeComunicado.objects.get(pk=rascunho_id).motivo_do_sem_efeito == ""
    assert nomes.MOTIVO_INVALIDO in {p.codigo for p in gravado["problemas"]}
    with pytest.raises(DomainError) as erro:
        publicar_rascunho(ambos, edital, rascunho_id)
    assert erro.value.code == nomes.MOTIVO_INVALIDO
