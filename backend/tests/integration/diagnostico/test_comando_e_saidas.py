"""O comando, as duas saídas e o endereço de monitoramento (222, FR-12456 a FR-12464).

O contrato é `specs/222-diagnostico-do-ambiente/contracts/saidas.md`.
"""

import json
from datetime import timedelta
from io import StringIO

import pytest
from django.core.management import call_command
from django.utils import timezone

from processo_seletivo.diagnostico import catalogo
from processo_seletivo.diagnostico.application import executar, saida
from processo_seletivo.diagnostico.domain import nomes
from processo_seletivo.diagnostico.models import ExecucaoDoDiagnostico
from tests.integration.diagnostico.conftest import so_no_postgresql

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


def _rodar(*argumentos):
    """`(código de saída, stdout, stderr)` do comando."""
    saida_padrao, erro_padrao = StringIO(), StringIO()
    with pytest.raises(SystemExit) as fim:
        call_command("diagnosticar_ambiente", *argumentos, stdout=saida_padrao, stderr=erro_padrao)
    return fim.value.code, saida_padrao.getvalue(), erro_padrao.getvalue()


def _dados(veredito, **situacoes):
    """Um resultado montado à mão: o catálogo inteiro operacional, salvo o que o caso disser."""
    agora = timezone.now()
    resultados = []
    for verificacao in catalogo.VERIFICACOES:
        situacao = situacoes.get(verificacao.codigo.replace("-", "_"), nomes.OPERACIONAL)
        resultados.append(
            executar._resultado(
                verificacao,
                situacao,
                f"Evidência de {verificacao.nome}.",
                verificado_em=agora,
                duracao_ms=1,
            )
        )
    conclusao, capacidades = executar.consolidar(resultados)
    assert conclusao.veredito == veredito
    return {
        "esquema": 1,
        "ambiente": nomes.PRODUCAO,
        "versao": {"commit": "2e4eab76a1c3", "construida_em": "2026-12-22T14:10:00-03:00"},
        "execucao": {
            "id": "x",
            "conjunto": nomes.COMPLETA,
            "origem": nomes.DO_COMANDO,
            "iniciada_em": agora.isoformat(),
            "duracao_ms": 3412,
        },
        "veredito": conclusao.veredito,
        "pesam": list(conclusao.pesam),
        "capacidades": capacidades,
        "verificacoes": resultados,
    }


# --- Os códigos de saída ------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("veredito", "situacoes", "codigo"),
    [
        (nomes.PRONTO, {}, 0),
        (nomes.PRONTO_COM_RESSALVAS, {"versao": nomes.NAO_VERIFICADO}, 0),
        (nomes.NAO_COMPROVADO, {"evidencia_restauracao": nomes.NAO_VERIFICADO}, 1),
        (nomes.COMPROMETIDO, {"correio_conexao": nomes.FALHA}, 2),
    ],
)
def test_o_codigo_de_saida_distingue_os_vereditos(monkeypatch, veredito, situacoes, codigo):
    """FR-12459, D-015."""
    dados = _dados(veredito, **situacoes)
    monkeypatch.setattr(executar, "executar", lambda **opcoes: executar.Resultado(dados=dados))
    saiu, texto, _ = _rodar()
    assert saiu == codigo
    assert f"VEREDITO: {nomes.ROTULO_DO_VEREDITO[veredito].upper()}" in texto


@pytest.mark.parametrize(
    "erro", [executar.EmCurso("outra"), executar.Impossivel("OperationalError")]
)
def test_execucao_impossivel_sai_com_tres_e_nao_mostra_nada_como_operacional(monkeypatch, erro):
    """Os casos-limite "execução simultânea" e "banco indisponível"."""

    def falhar(**opcoes):
        raise erro

    monkeypatch.setattr(executar, "executar", falhar)
    saiu, texto, mensagem = _rodar()
    assert saiu == 3
    assert texto == "" and "operacional" not in mensagem


def test_um_erro_inesperado_tambem_sai_com_tres(monkeypatch):
    """`1` e `2` são vereditos: o comando que quebrou não pode ser lido como um deles."""

    def quebrar(**opcoes):
        raise RuntimeError("segredo-na-mensagem")

    monkeypatch.setattr(executar, "executar", quebrar)
    saiu, _, mensagem = _rodar()
    assert saiu == 3
    assert "RuntimeError" in mensagem and "segredo-na-mensagem" not in mensagem


@so_no_postgresql
def test_o_banco_recem_preparado_e_nao_comprovado(como_producao, raiz_de_arquivos):
    """O caso-limite "primeiro dia" e o quickstart A: sem histórico, falta evidência."""
    with como_producao():
        saiu, texto, _ = _rodar("--completo")
    assert saiu == 1
    assert "VEREDITO: NÃO COMPROVADO" in texto
    assert "Proteção dos registros imutáveis (crítica)" in texto
    registro = ExecucaoDoDiagnostico.objects.get()
    assert (registro.conjunto, registro.origem) == (nomes.COMPLETA, nomes.DO_COMANDO)


def test_o_comando_aceita_a_origem_da_rotina(raiz_de_arquivos):
    _rodar("--origem", "rotina")
    assert ExecucaoDoDiagnostico.objects.get().origem == nomes.DA_ROTINA


# --- A saída legível ---------------------------------------------------------------------------


def test_a_saida_legivel_segue_a_ordem_do_contrato():
    """FR-12457."""
    texto = saida.legivel(
        _dados(
            nomes.COMPROMETIDO,
            rotina_despacho_dos_avisos=nomes.FALHA,
            evidencia_restauracao=nomes.NAO_VERIFICADO,
            rotina_limpeza=nomes.ATENCAO,
        )
    )
    marcos = [
        "Diagnóstico do ambiente — verificação completa",
        "Ambiente: produção · versão 2e4eab76a1c3",
        "VEREDITO: COMPROMETIDO",
        "CAPACIDADES",
        "AMBIENTE",
        "BANCO DE DADOS",
        "DOCUMENTOS E ARQUIVOS",
        "CORREIO",
        "ENTRADA DA EQUIPE",
        "ROTINAS AGENDADAS",
        "SORTEIO",
        "INFRAESTRUTURA — fornecido pela infraestrutura",
    ]
    posicoes = [texto.index(marco) for marco in marcos]
    assert posicoes == sorted(posicoes)


def test_o_veredito_diz_o_que_pesou_e_nunca_a_contagem_do_que_esta_bom():
    """FR-12448: a frase sob o veredito nomeia a falha crítica, e não as verificações boas."""
    texto = saida.legivel(_dados(nomes.COMPROMETIDO, rotina_despacho_dos_avisos=nomes.FALHA))
    linha = texto.split("VEREDITO: COMPROMETIDO\n")[1].splitlines()[0]
    assert linha.strip() == "1 verificação crítica em falha"


def test_as_capacidades_vem_com_a_declaracao_de_que_sao_evidencia_tecnica():
    """FR-12449, FR-12451."""
    texto = saida.legivel(_dados(nomes.COMPROMETIDO, rotina_despacho_dos_avisos=nomes.FALHA))
    bloco = texto.split("CAPACIDADES\n")[1].split("\n\n")[0]
    for _, nome, _ in catalogo.CAPACIDADES:
        assert nome in bloco
    assert "Convocação e notificações          COMPROMETIDA" in bloco
    assert "evidência técnica disponível" in " ".join(bloco.split())
    assert "certificação de um fluxo funcional completo" in " ".join(bloco.split())


def test_dentro_do_grupo_a_falha_vem_antes_e_so_ela_traz_o_que_fazer():
    texto = saida.legivel(
        _dados(
            nomes.COMPROMETIDO,
            rotina_despacho_dos_avisos=nomes.FALHA,
            rotina_limpeza=nomes.ATENCAO,
            rotina_eventos_de_conversao=nomes.NAO_SE_APLICA,
        )
    )
    grupo = texto.split("ROTINAS AGENDADAS\n")[1].split("\nSORTEIO")[0]
    nomes_na_ordem = ("Despacho dos avisos", "Limpeza", "Verificação contínua")
    ordem = [grupo.index(nome) for nome in nomes_na_ordem]
    assert ordem == sorted(ordem)
    assert grupo.index("Verificação contínua") < grupo.index("Envio dos eventos de conversão")
    # A falha e a atenção trazem os dois textos; o operacional e o que não se aplica, não.
    assert grupo.count("O que depende disso:") == 2
    assert grupo.count("O que fazer:") == 2
    assert "Despacho dos avisos (crítica)" in grupo
    assert "Limpeza (crítica)" not in grupo


def test_a_saida_diz_de_que_processo_e_a_configuracao():
    """FR-12460: a leitura é a do processo que executou, e não a dos que já estavam no ar."""
    texto = " ".join(saida.legivel(_dados(nomes.PRONTO)).split())
    assert "A configuração lida é a deste processo" in texto
    assert "este ambiente não é de produção" not in texto.lower()


def test_fora_de_producao_a_saida_avisa_que_o_veredito_nao_vale_como_prontidao():
    dados = _dados(nomes.PRONTO)
    dados["ambiente"] = nomes.DESENVOLVIMENTO
    texto = " ".join(saida.legivel(dados).split())
    assert "Ambiente: desenvolvimento" in texto
    assert "o veredito não vale como prontidão de produção" in texto


def test_a_infraestrutura_e_apresentada_como_fornecida():
    """FR-12441."""
    texto = saida.legivel(_dados(nomes.PRONTO))
    assert "INFRAESTRUTURA — fornecido pela infraestrutura, e não verificado pelo GPS" in texto


# --- A saída estruturada -----------------------------------------------------------------------


def test_a_saida_estruturada_tem_os_campos_do_contrato(raiz_de_arquivos):
    """FR-12458."""
    saiu, texto, _ = _rodar("--completo", "--json")
    dados = json.loads(texto)
    assert saiu in (0, 1, 2)
    assert dados["esquema"] == 1
    assert set(dados) >= {
        "ambiente",
        "versao",
        "execucao",
        "veredito",
        "capacidades",
        "verificacoes",
    }
    assert set(dados["execucao"]) == {"id", "conjunto", "origem", "iniciada_em", "duracao_ms"}
    verificacao = dados["verificacoes"][0]
    assert set(verificacao) == {
        "codigo",
        "nome",
        "grupo",
        "criticidade",
        "aplicabilidade",
        "situacao",
        "nivel",
        "origem",
        "evidencia",
        "depende",
        "o_que_fazer",
        "responsavel",
        "verificado_em",
        "vale_ate",
        "duracao_ms",
    }
    assert {c["situacao"] for c in dados["capacidades"]} <= set(nomes.SITUACOES_DE_CAPACIDADE)
    assert {v["situacao"] for v in dados["verificacoes"]} <= set(nomes.SITUACOES)
    assert dados["veredito"] in nomes.VEREDITOS


# --- O endereço de monitoramento ---------------------------------------------------------------


def _continua(veredito, *, ha=timedelta(minutes=2)):
    return ExecucaoDoDiagnostico.objects.create(
        conjunto=nomes.CONTINUA,
        origem=nomes.DA_ROTINA,
        iniciada_em=timezone.now() - ha,
        duracao_ms=1,
        ambiente=nomes.PRODUCAO,
        veredito=veredito,
        resultados=[{"codigo": "correio-conexao", "evidencia": "smtp.interno.exemplo:587"}],
    )


@pytest.mark.parametrize(
    ("veredito", "codigo"),
    [
        (nomes.PRONTO, 200),
        (nomes.PRONTO_COM_RESSALVAS, 200),
        (nomes.NAO_COMPROVADO, 503),
        (nomes.COMPROMETIDO, 503),
    ],
)
def test_o_endereco_responde_o_veredito_da_ultima_continua(client, veredito, codigo):
    """FR-12461: duas chaves, e nada do que as verificações disseram."""
    _continua(veredito)
    resposta = client.get("/diagnostico")
    assert resposta.status_code == codigo
    corpo = resposta.json()
    assert set(corpo) == {"veredito", "idade_segundos"}
    assert corpo["veredito"] == veredito
    assert 100 <= corpo["idade_segundos"] <= 140
    assert b"smtp.interno" not in resposta.content and b"correio" not in resposta.content


def test_a_continua_vencida_responde_nao_comprovado_mesmo_que_o_ultimo_fosse_bom(client):
    """FR-12462: se a verificação parar, o silêncio também alerta."""
    _continua(nomes.PRONTO, ha=timedelta(minutes=45))
    resposta = client.get("/diagnostico")
    assert resposta.status_code == 503
    assert resposta.json()["veredito"] == nomes.NAO_COMPROVADO
    assert resposta.json()["idade_segundos"] >= 2700


def test_sem_execucao_continua_o_endereco_responde_nao_comprovado(client):
    ExecucaoDoDiagnostico.objects.create(
        conjunto=nomes.COMPLETA,
        origem=nomes.DO_COMANDO,
        iniciada_em=timezone.now(),
        duracao_ms=1,
        ambiente=nomes.PRODUCAO,
        veredito=nomes.PRONTO,
    )
    resposta = client.get("/diagnostico")
    assert resposta.status_code == 503
    assert resposta.json() == {"veredito": nomes.NAO_COMPROVADO, "idade_segundos": None}


def test_com_o_banco_fora_do_ar_o_endereco_responde_sem_quebrar(client, monkeypatch):
    from processo_seletivo.diagnostico.application import leitura

    def sem_banco(**opcoes):
        raise ConnectionError("senha=segredo")

    monkeypatch.setattr(leitura, "para_o_monitoramento", sem_banco)
    resposta = client.get("/diagnostico")
    assert resposta.status_code == 503
    assert resposta.json() == {"veredito": nomes.NAO_COMPROVADO, "idade_segundos": None}


def test_a_consulta_do_monitor_nao_executa_verificacao(client, monkeypatch):
    """FR-12461: lê o registro; quem executa é a rotina."""
    monkeypatch.setattr(
        executar, "executar", lambda **opcoes: pytest.fail("o endereço executou uma verificação")
    )
    _continua(nomes.PRONTO)
    client.get("/diagnostico")
    assert ExecucaoDoDiagnostico.objects.count() == 1
