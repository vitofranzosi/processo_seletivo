"""A exclusão dos registros do piloto, 90 dias depois do relatório final (071, T061, `R-021`).

As datas são relativas a hoje, na zona institucional: o comando lê o relógio, e a suíte não tem
`freezegun`.
"""

import json
import uuid
from datetime import datetime, time, timedelta
from io import StringIO

import pytest
from django.core.management import CommandError, call_command
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.duvidas.domain.estruturas_do_piloto import (
    AVALIACAO,
    EXPERIMENTO,
    ORIGENS,
    PAGINA,
    RESPONDIDA_E_CONFERIDA,
    TELA,
)
from processo_seletivo.duvidas.management.commands.excluir_registros_do_piloto import OPERACAO
from processo_seletivo.duvidas.models import TrocaDoPiloto
from processo_seletivo.processos.models import Edital
from processo_seletivo.shared.tempo import ZONA

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


def _troca(edital, criada_em, origem=TELA):
    troca = TrocaDoPiloto.objects.create(
        conversa=uuid.uuid4(),
        ordem=1,
        edital=edital,
        instante=criada_em,
        origem=origem,
        pergunta="Quantas vagas há?",
        estado=RESPONDIDA_E_CONFERIDA,
        servico="ollama",
        modelo_configurado="modelo/de-teste",
        versao_das_instrucoes="1",
    )
    # `auto_now_add` não aceita a data na criação.
    TrocaDoPiloto.objects.filter(pk=troca.pk).update(criada_em=criada_em)
    return troca


@pytest.fixture
def hoje():
    return timezone.now().astimezone(ZONA).date()


@pytest.fixture
def edital(edital_a):
    return Edital.objects.first()


def _excluir(relatorio):
    saida = StringIO()
    call_command(
        "excluir_registros_do_piloto", "--relatorio-final-em", str(relatorio), stdout=saida
    )
    return saida.getvalue()


def test_antes_de_90_dias_recusa_e_nada_sai(edital, hoje):
    _troca(edital, timezone.now() - timedelta(days=200))

    with pytest.raises(CommandError, match="90 dias depois"):
        _excluir(hoje - timedelta(days=89))
    assert TrocaDoPiloto.objects.count() == 1
    assert not RegistroAuditoria.objects.filter(operation=OPERACAO).exists()


def test_depois_so_as_trocas_ate_a_data_e_so_a_tabela_do_piloto(edital, hoje):
    relatorio = hoje - timedelta(days=90)
    ultimo_instante = datetime.combine(relatorio, time(23, 59), tzinfo=ZONA)
    _troca(edital, ultimo_instante - timedelta(days=10))
    _troca(edital, ultimo_instante)
    depois = _troca(edital, ultimo_instante + timedelta(minutes=2))  # o dia seguinte

    with CaptureQueriesContext(connection) as consultas:
        saida = _excluir(relatorio)

    assert saida.strip() == "2 trocas excluídas"
    assert list(TrocaDoPiloto.objects.values_list("pk", flat=True)) == [depois.pk]
    assert Edital.objects.filter(pk=edital.pk).exists()
    exclusoes = [c["sql"] for c in consultas.captured_queries if c["sql"].startswith("DELETE")]
    # A das medidas do experimento (253) entra por referência, e nada tem do piloto.
    assert exclusoes and all('"duvidas_trocado' in sql for sql in exclusoes)


def test_a_exclusao_fica_na_trilha_com_a_contagem_e_o_relatorio(edital, hoje):
    """A saída do comando some com o terminal; a trilha é o que diz quando e sob qual relatório."""
    relatorio = hoje - timedelta(days=95)
    _troca(edital, timezone.now() - timedelta(days=200))
    _troca(edital, timezone.now() - timedelta(days=150))
    _troca(edital, timezone.now())  # depois do relatório: fica, e não entra na contagem

    _excluir(relatorio)

    evento = RegistroAuditoria.objects.get(operation=OPERACAO)
    assert evento.actor_subject == "implantacao"
    assert evento.institution_scope == edital.institution_scope
    assert evento.aggregate_type == "Unidade"
    assert evento.detalhe == {"trocas_excluidas": 2, "relatorio_final_em": relatorio.isoformat()}


def test_sem_troca_a_excluir_nada_vai_para_a_trilha(edital, hoje):
    assert _excluir(hoje - timedelta(days=90)).strip() == "0 trocas excluídas"
    assert not RegistroAuditoria.objects.filter(operation=OPERACAO).exists()


def test_a_exclusao_nao_alcanca_a_pagina_publica_nem_o_experimentar(edital, hoje):
    """256, FR-16103: as perguntas de candidatos não saem pelo prazo do piloto."""
    antiga = timezone.now() - timedelta(days=200)
    for origem in ORIGENS:
        _troca(edital, antiga, origem=origem)

    assert _excluir(hoje - timedelta(days=95)).strip() == "2 trocas excluídas"

    ficaram = set(TrocaDoPiloto.objects.values_list("origem", flat=True))
    assert ficaram == {PAGINA, EXPERIMENTO} == set(ORIGENS) - {TELA, AVALIACAO}


def test_a_exportacao_do_piloto_nao_traz_a_pagina_publica(edital, tmp_path):
    """256, FR-16104: o arquivo vai para a máquina da equipe, e não leva pergunta de candidato."""
    agora = timezone.now()
    do_piloto = _troca(edital, agora)
    for origem in (AVALIACAO, EXPERIMENTO, PAGINA):
        _troca(edital, agora, origem=origem)

    call_command(
        "avaliar_assistente", "--saida", str(tmp_path), "--exportar-conversas", stdout=StringIO()
    )

    trocas = json.loads((tmp_path / "conversas.json").read_text(encoding="utf-8"))
    assert [troca["conversa"] for troca in trocas] == [str(do_piloto.conversa)]


def test_data_invalida_recusa(edital):
    with pytest.raises(CommandError, match="AAAA-MM-DD"):
        _excluir("13/10/2026")
