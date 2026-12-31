"""Fixtures da importação por arquivo (183): atores, Edital vazio e os arquivos de regressão."""

import json
import time
from pathlib import Path

import pytest

from processo_seletivo.editais.importacao import leitura
from processo_seletivo.editais.importacao.traducao import traduzir
from tests.conftest import ator_institucional

ARQUIVOS = Path(__file__).parent / "arquivos"
EDITAIS_DA_PROVA = ("e76", "e77", "e28", "e14", "e173")


@pytest.fixture
def criador():
    return ator_institucional("ana.gestora", "processo:criar", "edital:criar")


@pytest.fixture
def elaborador():
    return ator_institucional("bruno.elaborador", "edital:elaborar", "edital:submeter")


def novo_edital(criador, *, numero=None, ano=2027):
    from processo_seletivo.processos.application.commands import create_process_with_first_edital

    marca = f"{time.time_ns()}"[-12:]
    processo, _ = create_process_with_first_edital(
        actor=criador,
        data={
            "institutionalCode": f"IMP-{marca}",
            "title": "Processo para importar",
            "firstEdital": {
                "number": numero or marca,
                "year": ano,
                "contactEmail": "selecao@exemplo.test",
                "title": "Edital para importar",
            },
        },
        idempotency_key=f"criar-{marca}-importacao",
        correlation_id="teste-183",
    )
    return processo.editais.get()


@pytest.fixture
def edital_vazio(db, criador):
    return novo_edital(criador)


def conteudo(nome) -> bytes:
    return (ARQUIVOS / f"{nome}.json").read_bytes()


def documento(nome) -> dict:
    return json.loads(conteudo(nome))


def decisoes_completas(doc_ou_bytes, *, hora_inicio="09:00", hora_fim="18:00") -> dict:
    """Uma resposta para toda decisão obrigatória: o que a conferência pediria e a pessoa daria."""
    doc = (
        leitura.ler(doc_ou_bytes, limite_bytes=1 << 20, profundidade=32)
        if isinstance(doc_ou_bytes, bytes)
        else doc_ou_bytes
    )
    respostas = {}
    for pedida in traduzir(doc, {}).pedidas:
        if not pedida.obrigatoria:
            continue
        if pedida.tipo == "hora":
            respostas[pedida.chave] = hora_inicio if pedida.chave.endswith(":inicio") else hora_fim
        elif pedida.tipo == "reserva":
            respostas[pedida.chave] = "nenhum"
        elif pedida.tipo in ("eliminatoria", "classificatoria"):
            respostas[pedida.chave] = "sim"
        elif pedida.tipo == "forma":
            respostas[pedida.chave] = "decisoria"
    return respostas


def importar(edital, ator, conteudo_bytes, decisoes=None, *, chave=None, nome="arquivo.json"):
    from processo_seletivo.editais.application.importacao import importar_configuracao

    return importar_configuracao(
        actor=ator,
        edital_id=edital.pk,
        expected_revision=edital.revision,
        conteudo=conteudo_bytes,
        decisoes=decisoes if decisoes is not None else decisoes_completas(conteudo_bytes),
        nome_do_arquivo=nome,
        idempotency_key=chave or f"importar-{time.time_ns()}",
        correlation_id="teste-183",
    )
