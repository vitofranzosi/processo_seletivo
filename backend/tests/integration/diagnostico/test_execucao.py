"""A execução: limites, exceção, trava, registro e validade (222, FR-12411 a FR-12415, FR-12453).

Os casos-limite da spec que moram aqui: a própria verificação quebra, o tempo se esgota, a execução
simultânea e o resultado vencido.
"""

import time
from datetime import timedelta

import pytest
from django.db import connection
from django.utils import timezone

from processo_seletivo.diagnostico import catalogo
from processo_seletivo.diagnostico.application import executar, leitura
from processo_seletivo.diagnostico.domain import nomes
from processo_seletivo.diagnostico.models import ExecucaoDoDiagnostico
from processo_seletivo.diagnostico.sondas.base import Leitura

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


def _por_codigo(dados):
    return {v["codigo"]: v for v in dados["verificacoes"]}


def _trocar_a_sonda(monkeypatch, codigo, funcao):
    """Troca a sonda de uma verificação, deixando o resto do catálogo como é."""
    original = executar.import_string

    def importar(caminho):
        return funcao if caminho == catalogo.POR_CODIGO[codigo].sonda else original(caminho)

    monkeypatch.setattr(executar, "import_string", importar)


def test_a_execucao_roda_o_conjunto_consolida_e_grava(raiz_de_arquivos):
    resultado = executar.executar(conjunto=nomes.COMPLETA, origem=nomes.DO_COMANDO)

    dados = resultado.dados
    assert len(dados["verificacoes"]) == 26
    assert [c["codigo"] for c in dados["capacidades"]] == [c for c, _, _ in catalogo.CAPACIDADES]
    assert dados["veredito"] in nomes.VEREDITOS

    registro = ExecucaoDoDiagnostico.objects.get()
    assert registro == resultado.registro
    assert (registro.conjunto, registro.origem, registro.autor) == (
        nomes.COMPLETA,
        nomes.DO_COMANDO,
        None,
    )
    assert registro.veredito == dados["veredito"]
    assert registro.resultados == dados["verificacoes"]


def test_a_continua_roda_so_as_verificacoes_leves(raiz_de_arquivos):
    dados = executar.executar(conjunto=nomes.CONTINUA, origem=nomes.DA_ROTINA).dados
    codigos = set(_por_codigo(dados))
    assert len(codigos) == 23
    assert "documentos-integridade" not in codigos and "fonte-do-sorteio" not in codigos


def test_a_verificacao_que_quebra_e_nao_verificada_e_so_diz_a_classe_do_erro(
    raiz_de_arquivos, monkeypatch, logs
):
    """FR-12411, FR-12403: a mensagem da exceção pode trazer segredo; a classe, não."""

    def quebrada(contexto):
        raise RuntimeError("senha=segredo-que-nao-pode-sair")

    _trocar_a_sonda(monkeypatch, "banco", quebrada)
    dados = executar.executar(conjunto=nomes.CONTINUA, origem=nomes.DO_COMANDO).dados

    banco = _por_codigo(dados)["banco"]
    assert banco["situacao"] == nomes.NAO_VERIFICADO
    assert "RuntimeError" in banco["evidencia"]
    assert "segredo-que-nao-pode-sair" not in str(dados)
    registrado = "\n".join(logs)
    assert "segredo-que-nao-pode-sair" not in registrado
    assert "RuntimeError em test_execucao.py" in registrado
    # Sem evidência, e não falha: "banco" está entre as que tiram a prontidão, e não entre as que
    # a comprometem.
    assert "banco" not in dados["pesam"] or dados["veredito"] != nomes.COMPROMETIDO


def test_a_verificacao_que_passa_do_tempo_nao_vira_verde(raiz_de_arquivos, monkeypatch):
    """FR-12411, FR-12413: o resultado que chegou tarde não vale como evidência."""
    monkeypatch.setattr(
        catalogo.POR_CODIGO["banco"].__class__,
        "tempo",
        property(lambda self: timedelta(milliseconds=20)),
    )

    def lenta(contexto):
        time.sleep(0.06)
        return Leitura(nomes.OPERACIONAL, "respondeu, tarde")

    _trocar_a_sonda(monkeypatch, "banco", lenta)
    dados = executar.executar(conjunto=nomes.CONTINUA, origem=nomes.DO_COMANDO).dados

    banco = _por_codigo(dados)["banco"]
    assert banco["situacao"] == nomes.NAO_VERIFICADO
    assert "tempo-limite" in banco["evidencia"]


def test_esgotado_o_tempo_da_execucao_o_resto_fica_nao_verificado(raiz_de_arquivos, monkeypatch):
    """FR-12413."""
    from processo_seletivo.diagnostico.domain import tolerancias

    monkeypatch.setattr(tolerancias, "TEMPO_DA_EXECUCAO", timedelta(0))
    dados = executar.executar(conjunto=nomes.CONTINUA, origem=nomes.DO_COMANDO).dados

    assert {v["situacao"] for v in dados["verificacoes"]} == {nomes.NAO_VERIFICADO}
    assert all("tempo da execução" in v["evidencia"] for v in dados["verificacoes"])


def test_a_situacao_fora_do_vocabulario_e_nao_verificada(raiz_de_arquivos, monkeypatch):
    _trocar_a_sonda(monkeypatch, "banco", lambda contexto: Leitura("verde", "inventada"))
    dados = executar.executar(conjunto=nomes.CONTINUA, origem=nomes.DO_COMANDO).dados
    assert _por_codigo(dados)["banco"]["situacao"] == nomes.NAO_VERIFICADO


@pytest.mark.skipif(connection.vendor != "postgresql", reason="trava consultiva do PostgreSQL")
@pytest.mark.django_db(transaction=True)
def test_a_segunda_execucao_nao_espera_nem_grava(raiz_de_arquivos):
    """FR-12414: uma execução por vez; a que não obtém a vez termina sem registro."""
    from django.db import connections

    outra = connections.create_connection("default")
    try:
        with outra.cursor() as cursor:
            cursor.execute("SELECT pg_advisory_lock(%s)", [executar.TRAVA])
        inicio = time.monotonic()
        with pytest.raises(executar.EmCurso):
            executar.executar(conjunto=nomes.CONTINUA, origem=nomes.DO_COMANDO)
        assert time.monotonic() - inicio < 1
        assert not ExecucaoDoDiagnostico.objects.exists()
    finally:
        outra.close()


def test_o_banco_fora_do_ar_torna_a_execucao_impossivel(raiz_de_arquivos, monkeypatch):
    """O caso-limite "banco indisponível": nada é mostrado como operacional."""

    def sem_banco(*args, **kwargs):
        raise ConnectionError("o banco não respondeu")

    monkeypatch.setattr(ExecucaoDoDiagnostico.objects, "create", sem_banco)
    with pytest.raises(executar.Impossivel):
        executar.executar(conjunto=nomes.CONTINUA, origem=nomes.DO_COMANDO)


def test_conjunto_ou_origem_desconhecidos_sao_erro_de_quem_chama():
    with pytest.raises(ValueError, match="vocabulário"):
        executar.executar(conjunto="rapida", origem=nomes.DO_COMANDO)


def test_o_autor_so_existe_quando_uma_pessoa_pediu(raiz_de_arquivos, django_user_model):
    """A restrição do banco: execução da rotina com autor seria uma assinatura que ninguém deu."""
    from django.db import IntegrityError, transaction

    pessoa = django_user_model.objects.create(username="ines")
    comum = {
        "conjunto": nomes.CONTINUA,
        "iniciada_em": timezone.now(),
        "duracao_ms": 1,
        "ambiente": nomes.DESENVOLVIMENTO,
        "veredito": nomes.PRONTO,
    }
    ExecucaoDoDiagnostico.objects.create(origem=nomes.DE_PESSOA, autor=pessoa, **comum)
    for origem, autor in ((nomes.DA_ROTINA, pessoa), (nomes.DE_PESSOA, None)):
        with pytest.raises(IntegrityError), transaction.atomic():
            ExecucaoDoDiagnostico.objects.create(origem=origem, autor=autor, **comum)


# --- A leitura, com a validade ----------------------------------------------------------------


def test_sem_execucao_nenhuma_nao_ha_o_que_ler():
    assert leitura.consolidada() is None
    assert leitura.para_o_monitoramento() == (nomes.NAO_COMPROVADO, None)


def test_o_resultado_vencido_vira_nao_verificado_e_o_veredito_e_refeito(raiz_de_arquivos):
    """FR-12455, e o caso-limite "resultado vencido"."""
    executar.executar(conjunto=nomes.CONTINUA, origem=nomes.DA_ROTINA)

    em_dia = leitura.consolidada()
    assert _por_codigo(em_dia)["banco"]["situacao"] != nomes.NAO_VERIFICADO

    depois = leitura.consolidada(agora=timezone.now() + timedelta(minutes=16))
    banco = _por_codigo(depois)["banco"]
    assert banco["situacao"] == nomes.NAO_VERIFICADO
    assert "venceu" in banco["evidencia"]
    # Vencido, o que era bom deixa de contar: nenhuma verificação da contínua segue operacional.
    assert nomes.OPERACIONAL not in {v["situacao"] for v in depois["verificacoes"]}
    assert depois["veredito"] in (nomes.NAO_COMPROVADO, nomes.COMPROMETIDO)


def test_a_leitura_junta_a_ultima_continua_e_a_ultima_completa(raiz_de_arquivos):
    executar.executar(conjunto=nomes.COMPLETA, origem=nomes.DO_COMANDO)
    executar.executar(conjunto=nomes.CONTINUA, origem=nomes.DA_ROTINA)

    lido = leitura.consolidada()
    assert len(lido["verificacoes"]) == 26
    assert set(lido["execucoes"]) == {nomes.CONTINUA, nomes.COMPLETA}
    assert all(lido["execucoes"].values())


def test_o_que_nao_se_aplica_nao_vence(raiz_de_arquivos):
    executar.executar(conjunto=nomes.CONTINUA, origem=nomes.DA_ROTINA)
    depois = leitura.consolidada(agora=timezone.now() + timedelta(days=2))
    assert _por_codigo(depois)["rotina-eventos-de-conversao"]["situacao"] == nomes.NAO_SE_APLICA


# --- Achados da revisão de código de 24/12/2026 -------------------------------------------------


def test_a_falha_constatada_depois_do_tempo_continua_sendo_falha(raiz_de_arquivos, monkeypatch):
    """O correio que descarta pacotes responde por tempo esgotado: é falha, e não falta de prova.

    Só o resultado **positivo** atrasado é anulado (FR-12411). Rebaixar a falha trocaria
    "comprometido" por "não comprovado" no caso mais comum de queda.
    """
    monkeypatch.setattr(
        catalogo.POR_CODIGO["correio-conexao"].__class__,
        "tempo",
        property(lambda self: timedelta(milliseconds=20)),
    )

    def caiu_por_tempo(contexto):
        time.sleep(0.06)
        return Leitura(nomes.FALHA, "o servidor não respondeu no tempo")

    _trocar_a_sonda(monkeypatch, "correio-conexao", caiu_por_tempo)
    dados = executar.executar(conjunto=nomes.CONTINUA, origem=nomes.DO_COMANDO).dados

    assert _por_codigo(dados)["correio-conexao"]["situacao"] == nomes.FALHA
    assert dados["veredito"] == nomes.COMPROMETIDO
    assert "correio-conexao" in dados["pesam"]


@pytest.mark.skipif(connection.vendor != "postgresql", reason="transação abortada é do PostgreSQL")
def test_o_erro_de_banco_de_uma_sonda_nao_derruba_as_outras(raiz_de_arquivos, monkeypatch):
    """Dentro da transação de quem chamou, cada sonda roda num ponto de salvamento."""
    assert connection.in_atomic_block  # o caso roda numa transação, como a página rodará

    def consulta_quebrada(contexto):
        with connection.cursor() as cursor:
            cursor.execute("SELECT * FROM tabela_que_nao_existe")

    _trocar_a_sonda(monkeypatch, "data-e-hora", consulta_quebrada)
    resultado = executar.executar(conjunto=nomes.CONTINUA, origem=nomes.DO_COMANDO)

    situacoes = {v["codigo"]: v["situacao"] for v in resultado.dados["verificacoes"]}
    assert situacoes["data-e-hora"] == nomes.NAO_VERIFICADO
    # As que vêm depois na ordem do catálogo, e falam com o banco, continuam respondendo.
    assert situacoes["banco"] == nomes.OPERACIONAL
    assert situacoes["estrutura"] == nomes.OPERACIONAL
    assert ExecucaoDoDiagnostico.objects.filter(id=resultado.registro.id).exists()
