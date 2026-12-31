"""A retenção das perguntas da página pública: o texto sai, e os números ficam (258).

O que se prova aqui é a conta: os totais são os mesmos antes e depois de limpar, de limpar de novo,
de limpar duas vezes ao mesmo tempo e de uma limpeza que cai no meio.
"""

import threading
import uuid
from datetime import UTC, date, datetime, timedelta
from io import StringIO

import pytest
from django.core.management import call_command
from django.db import connection, transaction
from django.utils import timezone

from processo_seletivo.duvidas.application import esclarecimento, uso
from processo_seletivo.duvidas.domain import retencao
from processo_seletivo.duvidas.domain.estruturas import NAO_INFORMA, RESPONDIDA
from processo_seletivo.duvidas.domain.estruturas_do_piloto import (
    INDISPONIVEL,
    ORIGENS,
    PAGINA,
    RESPONDIDA_E_CONFERIDA,
    RESPOSTA_DA_SUGESTAO,
)
from processo_seletivo.duvidas.models import ParteConsultada, TrocaDoPiloto, UsoDoAssistente
from processo_seletivo.processos.models import Edital
from tests.fixtures.papel_de_producao import como_producao  # noqa: F401

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.integration,
    pytest.mark.skipif(connection.vendor != "postgresql", reason="a soma é SQL do PostgreSQL"),
]

RECURSOS = {"natureza": "Texto do Edital", "lugar": "Seção “Recursos”"}
PRAZO = {"natureza": "DADO", "localizacao": "Cronograma — evento “Inscrições”"}


@pytest.fixture
def edital(edital_a):
    return Edital.objects.first()


def _troca(edital, *, ha, conversa=None, ordem=1, origem=PAGINA, **campos):
    dados = {
        "estado": RESPONDIDA_E_CONFERIDA,
        "tipo": RESPONDIDA,
        "pergunta": "Posso recorrer?",
        "fontes_citadas": [RECURSOS],
        **campos,
    }
    quando = timezone.now() - ha
    troca = TrocaDoPiloto.objects.create(
        conversa=conversa or uuid.uuid4(),
        ordem=ordem,
        edital=edital,
        instante=quando,
        origem=origem,
        servico="litellm",
        modelo_configurado="modelo/de-teste",
        versao_das_instrucoes="1",
        **dados,
    )
    TrocaDoPiloto.objects.filter(pk=troca.pk).update(criada_em=quando)  # `auto_now_add`
    return troca


def _povoar(edital):
    """Trinta conversas que atravessam o corte, com todo estado e toda avaliação."""
    estados = (
        {"estado": RESPONDIDA_E_CONFERIDA, "tipo": RESPONDIDA, "fontes_citadas": [RECURSOS, PRAZO]},
        {"estado": RESPONDIDA_E_CONFERIDA, "tipo": NAO_INFORMA, "fontes_citadas": []},
        {"estado": RESPOSTA_DA_SUGESTAO, "tipo": RESPONDIDA, "fontes_citadas": [PRAZO]},
        {"estado": INDISPONIVEL, "tipo": "", "fontes_citadas": None},
    )
    for n in range(30):
        conversa = uuid.uuid4()
        for ordem in range(1, 2 + n % 4):
            campos = estados[(n + ordem) % 4]
            avaliacao = None if campos["estado"] == INDISPONIVEL else (True, False, None)[n % 3]
            _troca(
                edital,
                ha=timedelta(days=80 + n, hours=-ordem),
                conversa=conversa,
                ordem=ordem,
                esclareceu=avaliacao,
                **campos,
            )


def _retrato(edital):
    return uso.numeros(edital.pk), uso.partes_mais_citadas(edital.pk)


def test_os_numeros_sao_os_mesmos_depois_de_limpar_e_de_limpar_de_novo(edital):
    _povoar(edital)
    antes = _retrato(edital)
    numeros = antes[0]
    assert numeros.conversas == 30
    assert numeros.perguntas == TrocaDoPiloto.objects.count()
    assert numeros.mostradas + numeros.sem_resposta == numeros.perguntas
    assert numeros.escritas + numeros.sugeridas == numeros.perguntas
    assert numeros.esclareceu and numeros.nao_esclareceu and numeros.sem_resposta

    saiu = uso.apagar_vencidas()
    assert 0 < saiu < numeros.perguntas
    assert _retrato(edital) == antes
    assert uso.apagar_vencidas() == 0
    assert _retrato(edital) == antes

    # Dia a dia, até não restar pergunta nenhuma.
    for dia in range(1, 40):
        uso.apagar_vencidas(agora=timezone.now() + timedelta(days=dia))
        assert _retrato(edital) == antes
    assert not TrocaDoPiloto.objects.exists()


def test_a_conversa_que_atravessa_o_corte_conta_uma_vez(edital):
    conversa = uuid.uuid4()
    _troca(edital, ha=timedelta(days=95), conversa=conversa, ordem=1)
    _troca(edital, ha=timedelta(days=10), conversa=conversa, ordem=2)

    assert uso.apagar_vencidas() == 1

    assert uso.numeros(edital.pk).conversas == 1
    assert uso.numeros(edital.pk).perguntas == 2
    assert UsoDoAssistente.objects.get().conversas == 1
    assert TrocaDoPiloto.objects.get().ordem == 2


def test_so_a_pagina_publica_e_so_o_que_passou_do_corte(edital):
    for origem in ORIGENS:
        _troca(edital, ha=timedelta(days=200), origem=origem)
    hoje = timezone.now()
    fica = _troca(edital, ha=retencao.CORTE - timedelta(minutes=5))

    assert uso.apagar_vencidas(agora=hoje) == 1

    assert TrocaDoPiloto.objects.filter(origem=PAGINA).get() == fica
    assert set(TrocaDoPiloto.objects.values_list("origem", flat=True)) == set(ORIGENS)


def test_com_a_rotina_diaria_nada_passa_do_que_se_diz_ao_candidato():
    """FR-16201: o corte mais o intervalo da rotina é o prazo."""
    assert retencao.CORTE + timedelta(days=1) == retencao.PRAZO
    assert retencao.VALIDADE_DA_CONVERSA < retencao.CORTE


def test_a_parte_conta_uma_vez_por_resposta_e_so_o_que_e_do_edital(edital):
    calculada = {"natureza": "Calculado pelo sistema no instante", "lugar": "Desfecho"}
    explicacao = {"natureza": "EXPLICACAO", "localizacao": "Explicação produzida pelo sistema"}
    aviso = {"natureza": "Texto do Edital", "lugar": "Seção “X”", "aviso_da_aplicacao": True}
    _troca(
        edital,
        ha=timedelta(days=100),
        fontes_citadas=[RECURSOS, RECURSOS, PRAZO, calculada, explicacao, aviso],
    )
    _troca(edital, ha=timedelta(days=1), fontes_citadas=[PRAZO])
    # O que ninguém leu não conta.
    _troca(edital, ha=timedelta(days=100), estado="NAO_PASSOU_NA_CONFERENCIA")
    esperado = [(PRAZO["localizacao"], 2), (RECURSOS["lugar"], 1)]
    assert uso.partes_mais_citadas(edital.pk) == esperado

    uso.apagar_vencidas()

    assert uso.partes_mais_citadas(edital.pk) == esperado
    assert uso.partes_mais_citadas(edital.pk, limite=1) == esperado[:1]


def test_o_mes_e_o_da_zona_institucional_e_os_editais_nao_se_misturam(edital, edital_b):
    outro = Edital.objects.exclude(pk=edital.pk).first()
    troca = _troca(edital, ha=timedelta(days=100))
    # 01/03 às 01h em UTC ainda é 28/02 em Vitória.
    TrocaDoPiloto.objects.filter(pk=troca.pk).update(criada_em=datetime(2026, 3, 1, 1, tzinfo=UTC))
    _troca(outro, ha=timedelta(days=100))

    uso.apagar_vencidas()

    assert UsoDoAssistente.objects.get(edital=edital).mes == date(2026, 2, 1)
    assert uso.numeros(edital.pk).perguntas == uso.numeros(outro.pk).perguntas == 1


def test_a_limpeza_que_cai_no_meio_nao_muda_nada(edital):
    _povoar(edital)
    antes, quantas = _retrato(edital), TrocaDoPiloto.objects.count()

    with pytest.raises(RuntimeError), transaction.atomic():
        assert uso.apagar_vencidas() > 0
        raise RuntimeError("a máquina caiu")

    assert TrocaDoPiloto.objects.count() == quantas
    assert not UsoDoAssistente.objects.exists() and not ParteConsultada.objects.exists()
    assert _retrato(edital) == antes


def test_as_contagens_nao_levam_a_uma_pergunta():
    """SC-9202: nem texto, nem chave de conversa, nem instante."""
    campos = {campo.name for m in (UsoDoAssistente, ParteConsultada) for campo in m._meta.fields}
    assert campos == {
        *("id", "edital", "mes", "estado", "tipo", "perguntas", "conversas"),
        *("esclareceu", "nao_esclareceu", "parte", "respostas"),
    }


def test_a_rotina_diaria_limpa_com_a_role_de_producao(edital, como_producao):  # noqa: F811
    _troca(edital, ha=timedelta(days=100))
    _troca(edital, ha=timedelta(days=100))
    saida = StringIO()
    with como_producao():
        uso.apagar_vencidas()
        _troca(edital, ha=timedelta(days=100))
        uso.apagar_vencidas()  # soma na linha que já existe
        assert uso.numeros(edital.pk).perguntas == 3

    banco = str(connection.settings_dict["NAME"])
    call_command("limpar_registros_expirados", "--banco", banco, stdout=saida)
    assert "0 perguntas de visitantes" in saida.getvalue()


def _em_paralelo(*funcoes):
    erros = []

    def rodar(funcao):
        try:
            funcao()
        except Exception as erro:  # noqa: BLE001 — a thread não derruba o caso sozinha
            erros.append(erro)
        finally:
            connection.close()

    linhas = [threading.Thread(target=rodar, args=(funcao,)) for funcao in funcoes]
    for linha in linhas:
        linha.start()
    for linha in linhas:
        linha.join(timeout=30)
    assert not any(linha.is_alive() for linha in linhas)
    assert erros == []


@pytest.mark.django_db(transaction=True)
def test_duas_limpezas_ao_mesmo_tempo_somam_uma_vez(edital):
    _povoar(edital)
    antes, largada, saidas = _retrato(edital), threading.Barrier(3), []

    def limpar():
        largada.wait(timeout=10)
        saidas.append(uso.apagar_vencidas())

    _em_paralelo(limpar, limpar, limpar)

    assert sorted(saidas)[:2] == [0, 0] and max(saidas) > 0
    assert _retrato(edital) == antes


@pytest.mark.django_db(transaction=True)
def test_quem_le_durante_a_limpeza_ve_os_mesmos_numeros(edital):
    """FR-16210: antes do `COMMIT` da limpeza e depois dele."""
    _povoar(edital)
    antes = _retrato(edital)
    apagou, pode_terminar = threading.Event(), threading.Event()
    durante = []

    def limpar():
        with transaction.atomic():
            uso.apagar_vencidas()
            apagou.set()
            assert pode_terminar.wait(timeout=10)

    def ler():
        assert apagou.wait(timeout=10)
        durante.append(_retrato(edital))
        pode_terminar.set()

    _em_paralelo(limpar, ler)

    assert durante == [antes]
    assert _retrato(edital) == antes


@pytest.mark.django_db(transaction=True)
def test_a_avaliacao_no_instante_da_limpeza_conta_ou_nao_e_registrada(edital):
    troca = _troca(edital, ha=timedelta(days=100))
    apagou, avaliando = threading.Event(), threading.Event()
    marcadas = []

    def limpar():
        with transaction.atomic():
            uso.apagar_vencidas()
            apagou.set()
            avaliando.wait(timeout=10)

    def avaliar():
        assert apagou.wait(timeout=10)
        avaliando.set()
        marcadas.append(
            esclarecimento.registrar(
                edital_id=edital.pk, conversa=troca.conversa, troca=troca.pk, valor="sim"
            )
        )

    _em_paralelo(limpar, avaliar)

    assert marcadas == [None]
    assert uso.numeros(edital.pk).esclareceu == 0
    assert uso.numeros(edital.pk).perguntas == 1
