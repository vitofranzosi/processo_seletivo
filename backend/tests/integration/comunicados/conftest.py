"""O Edital publicado, os atores e o percurso inteiro de um comunicado (192)."""

from itertools import count

import pytest

from processo_seletivo.comunicados.application import publicar as publicacao
from processo_seletivo.comunicados.application import rascunhos
from tests.conftest import ator_institucional
from tests.fixtures.autoridades import AUTORIDADE_DA_SUITE
from tests.fixtures.publicacao import publish_original

AUTORIDADE = str(AUTORIDADE_DA_SUITE)
_CHAVES = count(1)


def chave(prefixo="c"):
    return f"{prefixo}-{next(_CHAVES):08d}"


@pytest.fixture
def edital(api_client, manager_headers, process_payload):
    return publish_original(api_client, manager_headers, process_payload)


@pytest.fixture
def ambos():
    """Quem elabora e publica: a equipe pequena acumula os papéis (D-006)."""
    return ator_institucional("carla.publicadora", "comunicado:elaborar", "comunicado:publicar")


@pytest.fixture
def elaboradora():
    return ator_institucional("ana.elaboradora", "comunicado:elaborar")


@pytest.fixture
def publicadora():
    return ator_institucional("paulo.publicador", "comunicado:publicar")


def novo_rascunho(ator, edital, titulo="Aula inaugural", texto="Será no dia 03/09/2026."):
    criado = rascunhos.criar_rascunho(actor=ator, edital_id=edital.id, idempotency_key=chave())
    rascunhos.gravar_rascunho(
        actor=ator,
        edital_id=edital.id,
        rascunho_id=criado["id"],
        revisao_lida=1,
        titulo=titulo,
        texto=texto,
        autoridade_id=AUTORIDADE,
    )
    return criado["id"]


def publicar_rascunho(ator, edital, rascunho_id, *, chave_do_pedido=None):
    previa = publicacao.previa(actor=ator, edital_id=edital.id, rascunho_id=rascunho_id)
    return publicacao.publicar(
        actor=ator,
        edital_id=edital.id,
        rascunho_id=rascunho_id,
        assinatura_da_previa=previa.assinatura,
        declaracao_marcada=True,
        autoridade_id=AUTORIDADE,
        idempotency_key=chave_do_pedido or chave("p"),
    )


def publicar_comunicado(ator, edital, titulo="Aula inaugural", texto="Será no dia 03/09/2026."):
    return publicar_rascunho(ator, edital, novo_rascunho(ator, edital, titulo, texto))
