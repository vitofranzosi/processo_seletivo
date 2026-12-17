"""O documento da suspensão e o da retomada (194, FR-9640 a FR-9643, T-009).

O texto é montado pelo GPS a partir dos fatos, e o que ele não diz é tão normativo quanto o que diz:
a suspensão não encerra nem cancela nada, e a retomada não prorroga.
"""

import time
from datetime import datetime, timedelta
from types import SimpleNamespace

import pytest

from processo_seletivo.inscricoes.domain.periodo import Periodo
from processo_seletivo.inscricoes.infrastructure import documento_da_suspensao as documento
from processo_seletivo.shared.tempo import ZONA

AGORA = datetime(2027, 1, 8, 14, 30, tzinfo=ZONA)
EDITAL = SimpleNamespace(number="28", year=2026, id="e")
VERSAO = SimpleNamespace(content={"number": "28", "year": 2026, "processoTitle": "Seleção"})
ASSINANTE = SimpleNamespace(nome="Fulana de Tal", cargo="Diretora-Geral", ato_de_nomeacao="")
UNIDADE = SimpleNamespace(cabecalho=("Instituto Federal",), local="Vitória", sigla="CEFOR", nome="")
VEDADAS = ("encerrad", "prorrogad", "cancelado")


@pytest.fixture(autouse=True)
def _edital_por_extenso(monkeypatch):
    monkeypatch.setattr(
        "processo_seletivo.classificacao.domain.nomes.edital_por_extenso",
        lambda conteudo, edital: "Edital nº 28/2026",
    )


def _suspensao(inicio_dias=-3):
    periodo = Periodo("aberto", AGORA + timedelta(days=inicio_dias), AGORA + timedelta(days=12))
    return documento.conteudo_da_suspensao(
        edital=EDITAL,
        versao=VERSAO,
        numero=1,
        agora=AGORA,
        periodo=periodo,
        motivo="Reavaliação da viabilidade de um polo.",
        assinante=ASSINANTE,
        unidade=UNIDADE,
    )


def _retomada(retificacao_em=None):
    return documento.conteudo_da_retomada(
        edital=EDITAL,
        versao=VERSAO,
        numero=1,
        agora=AGORA,
        termino=AGORA + timedelta(days=12),
        retificacao_em=retificacao_em,
        motivo="Polo confirmado pela direção.",
        assinante=ASSINANTE,
        unidade=UNIDADE,
    )


def test_os_titulos_levam_o_mesmo_numero():
    """`QE-5` da 194: a retomada nº N é a da suspensão nº N."""
    assert documento.titulo("suspensao", 2) == "Suspensão das inscrições nº 2"
    assert documento.titulo("retomada", 2) == "Retomada das inscrições nº 2"


def test_a_suspensao_diz_o_instante_os_rascunhos_e_que_nada_muda():
    texto = " ".join(documento.frases_da_suspensao(_suspensao()))

    assert "a partir de 08/01/2027, às 14:30" in texto
    assert "rascunhos de inscrição ficam guardados" in texto
    assert "continuam enviadas" in texto
    assert "Nenhuma data do Cronograma muda" in texto
    assert not any(palavra in texto.lower() for palavra in VEDADAS)


def test_a_suspensao_antes_da_abertura_o_diz():
    texto = " ".join(documento.frases_da_suspensao(_suspensao(inicio_dias=3)))

    assert "não se abre enquanto durar a suspensão" in texto


def test_a_retomada_diz_o_termino_e_a_retificacao_quando_houve():
    sem = " ".join(documento.frases_da_retomada(_retomada()))
    com = " ".join(documento.frases_da_retomada(_retomada(retificacao_em=AGORA)))

    assert "término publicado no Edital" in sem
    assert "Retificação publicada em 08/01/2027" in com
    for texto in (sem, com):
        assert "suspenso pela Suspensão das inscrições nº 1" in texto
        assert not any(palavra in texto.lower() for palavra in VEDADAS)


def test_o_documento_e_deterministico_e_rapido():
    conteudo = _suspensao()
    inicio = time.perf_counter()
    primeiro = documento.render_pdf(conteudo)
    decorrido = time.perf_counter() - inicio

    assert primeiro == documento.render_pdf(conteudo)
    assert primeiro.startswith(b"%PDF")
    assert decorrido < 1.0


def test_a_previa_e_marcada():
    previa = documento.render_pdf(_retomada(), previa=True)

    assert previa != documento.render_pdf(_retomada())


def test_a_retomada_diz_o_instante_dela_antes_de_citar_a_suspensao():
    """O instante no fim, depois de "suspenso pela Suspensão nº N", se lia como o da suspensão."""
    from tests.unit.inscricoes import conteudos_da_suspensao

    primeira = documento.frases_da_retomada(conteudos_da_suspensao.retomada())[0]

    assert primeira == (
        "A partir de 10/01/2027, às 10:00, fica retomado o recebimento de inscrições do Edital "
        "nº 28/2026, suspenso pela Suspensão das inscrições nº 1."
    )
