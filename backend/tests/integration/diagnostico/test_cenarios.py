"""Os cenários que motivaram a feature, de ponta a ponta (222, SC-6001, SC-6004).

- **O da auditoria de 24/12/2026**: correio e diretório configurados e inalcançáveis. O sistema
  respondia "pronto"; o diagnóstico tem de responder "comprometido".
- **A rotina parada**: o despacho dos avisos sem execução além da tolerância muda o que o monitor
  externo lê, com o correio fora do ar o tempo todo — o alerta não depende dele.
- **As capacidades**: a falha de uma verificação compromete só as que dependem dela.
- **As evidências gravadas pelos scripts do servidor** são lidas pela aplicação sem recusa.
"""

import os
import subprocess
from datetime import timedelta
from pathlib import Path

import pytest
from django.utils import timezone

from processo_seletivo.diagnostico.application import executar, leitura
from processo_seletivo.diagnostico.domain import evidencia, nomes, tolerancias
from processo_seletivo.diagnostico.models import ExecucaoDeRotina
from tests.integration.diagnostico.conftest import so_no_postgresql

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

SBIN = Path(__file__).resolve().parents[4] / "implantacao" / "sbin"


def _situacoes(dados):
    return {v["codigo"]: v["situacao"] for v in dados["verificacoes"]}


def _capacidades(dados):
    return {c["codigo"]: c["situacao"] for c in dados["capacidades"]}


def _correio_e_diretorio_inalcancaveis(settings):
    settings.AMBIENTE_DE_PRODUCAO = True
    settings.EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
    settings.EMAIL_HOST = "smtp.exemplo.invalid"
    settings.EMAIL_PORT = 587
    settings.EMAIL_USE_TLS = True
    settings.EMAIL_HOST_USER = "gps"
    settings.EMAIL_HOST_PASSWORD = "senha"
    settings.EMAIL_TIMEOUT = 2
    settings.DEFAULT_FROM_EMAIL = "selecao@exemplo.test"
    settings.GESTAO_PROVEDOR_INSTITUCIONAL = (
        "processo_seletivo.seguranca.provedores.ldap_ifes.ProvedorLDAPIfes"
    )
    settings.LDAP_IFES_URIS = ("ldaps://ldap.exemplo.invalid:636",)


@so_no_postgresql
def test_o_cenario_da_auditoria_agora_responde_comprometido(
    settings,
    raiz_de_arquivos,
    como_producao,
    client,
):
    """SC-6001: correio e diretório fictícios — antes "pronto", agora "comprometido"."""
    _correio_e_diretorio_inalcancaveis(settings)
    with como_producao():
        dados = executar.executar(conjunto=nomes.CONTINUA, origem=nomes.DA_ROTINA).dados

    situacoes = _situacoes(dados)
    assert situacoes["correio-configuracao"] == nomes.OPERACIONAL  # configurado não é disponível
    assert situacoes["correio-conexao"] == nomes.FALHA
    assert situacoes["diretorio-institucional"] == nomes.FALHA
    assert situacoes["banco"] == nomes.OPERACIONAL
    assert situacoes["registros-imutaveis"] == nomes.OPERACIONAL
    assert dados["veredito"] == nomes.COMPROMETIDO
    assert set(dados["pesam"]) == {"correio-conexao", "diretorio-institucional"}

    capacidades = _capacidades(dados)
    assert capacidades["inscricao-de-candidatos"] == nomes.CAPACIDADE_COMPROMETIDA
    assert capacidades["acesso-da-equipe-institucional"] == nomes.CAPACIDADE_COMPROMETIDA
    assert capacidades["convocacao-e-notificacoes"] == nomes.CAPACIDADE_COMPROMETIDA
    # O que o monitor externo lê, sem mensagem nenhuma ter saído.
    resposta = client.get("/diagnostico")
    assert resposta.status_code == 503
    assert resposta.json()["veredito"] == nomes.COMPROMETIDO


@so_no_postgresql
def test_a_rotina_parada_muda_o_que_o_monitor_le_com_o_correio_fora_do_ar(
    settings,
    raiz_de_arquivos,
    como_producao,
    client,
    correio_falso,
):
    """SC-6004, FR-12464: o alerta chega pelo monitor, e não pelo correio que caiu."""
    correio_falso(aceita_a_conta=False)
    settings.EMAIL_USE_TLS = False
    settings.AVISOS_AOS_CANDIDATOS = True
    agora = timezone.now()
    tolerancia = tolerancias.DAS_ROTINAS[nomes.ROTINA_DESPACHO]
    ExecucaoDeRotina.objects.create(
        rotina=nomes.ROTINA_DESPACHO,
        iniciada_em=agora,
        concluida_em=agora,
        desfecho=nomes.SUCESSO,
        ultimo_sucesso_em=agora - tolerancia.falha - timedelta(minutes=1),
        registrada_desde=agora - timedelta(days=3),
    )
    with como_producao():
        dados = executar.executar(conjunto=nomes.CONTINUA, origem=nomes.DA_ROTINA).dados

    assert _situacoes(dados)["rotina-despacho-dos-avisos"] == nomes.FALHA
    assert "rotina-despacho-dos-avisos" in dados["pesam"]
    assert _capacidades(dados)["convocacao-e-notificacoes"] == nomes.CAPACIDADE_COMPROMETIDA
    assert client.get("/diagnostico").json()["veredito"] == nomes.COMPROMETIDO


@so_no_postgresql
def test_a_falha_do_despacho_compromete_so_a_convocacao(
    settings,
    raiz_de_arquivos,
    como_producao,
):
    """FR-12450: as outras sete capacidades ficam como estavam."""
    settings.AVISOS_AOS_CANDIDATOS = True
    with como_producao():
        antes = _capacidades(
            executar.executar(conjunto=nomes.CONTINUA, origem=nomes.DA_ROTINA).dados
        )
    agora = timezone.now()
    ExecucaoDeRotina.objects.create(
        rotina=nomes.ROTINA_DESPACHO,
        iniciada_em=agora,
        concluida_em=agora,
        desfecho=nomes.FALHOU,
        ultimo_sucesso_em=agora - timedelta(hours=3),
        registrada_desde=agora - timedelta(days=3),
    )
    with como_producao():
        depois = _capacidades(
            executar.executar(conjunto=nomes.CONTINUA, origem=nomes.DA_ROTINA).dados
        )

    assert depois["convocacao-e-notificacoes"] == nomes.CAPACIDADE_COMPROMETIDA
    for capacidade, situacao in antes.items():
        if capacidade != "convocacao-e-notificacoes":
            assert depois[capacidade] == situacao, capacidade


def test_sem_evidencia_de_backup_nem_de_restauracao_a_recuperacao_nao_esta_comprovada(
    settings, raiz_de_arquivos
):
    """A história 4, cenário 4: é o estado esperado até o primeiro ensaio de restauração."""
    settings.DIAGNOSTICO_EVIDENCIAS_DIR = ""
    dados = executar.executar(conjunto=nomes.CONTINUA, origem=nomes.DA_ROTINA).dados
    assert _capacidades(dados)["recuperacao-de-dados"] == nomes.CAPACIDADE_NAO_COMPROVADA


def test_a_leitura_consolidada_e_a_execucao_dao_o_mesmo_veredito(raiz_de_arquivos):
    """FR-12452: a conta é feita num lugar só; quem lê depois chega à mesma conclusão."""
    dados = executar.executar(conjunto=nomes.COMPLETA, origem=nomes.DO_COMANDO).dados
    lido = leitura.consolidada()
    assert lido["veredito"] == dados["veredito"]
    assert _capacidades(lido) == _capacidades(dados)
    assert lido["pesam"] == dados["pesam"]


# --- O que os scripts do servidor gravam, a aplicação lê ---------------------------------------


def _gravar(script, pasta, *argumentos):
    return subprocess.run(  # noqa: S603 — script do próprio repositório, com argumentos fixos
        [str(SBIN / script), *argumentos],
        env={
            **os.environ,
            "PS_EVIDENCIAS_DIR": str(pasta),
            "PS_EVIDENCIAS_ENV": str(pasta / "nao-existe.env"),
            "SUDO_USER": "fulano.admin",
        },
        capture_output=True,
        text=True,
        check=False,
    )


def _como_a_implantacao_entrega(pasta):
    for arquivo in pasta.iterdir():
        os.chmod(arquivo, 0o440)
    os.chmod(pasta, 0o550)


@pytest.mark.skipif(os.geteuid() == 0, reason="como root a recusa por escrita vale sempre")
def test_a_evidencia_gravada_pelos_scripts_e_lida_sem_recusa(tmp_path):
    """FR-12468: o contrato entre `implantacao/` e a aplicação, exercitado dos dois lados."""
    pasta = tmp_path / "evidencias"
    pasta.mkdir()
    agora = timezone.now()
    vence = (agora + timedelta(days=60)).replace(microsecond=0).isoformat()

    chamadas = [
        _gravar("ps-gravar-evidencia", pasta, "backup", "resumo=banco e documentos enviados"),
        _gravar("ps-gravar-evidencia", pasta, "certificado", f"valida_ate={vence}"),
        _gravar("ps-gravar-evidencia", pasta, "verificacao-externa"),
        _gravar("ps-registrar-restauracao", pasta, "restauração em VM descartável, 47 min"),
    ]
    assert [c.returncode for c in chamadas] == [0, 0, 0, 0], [c.stderr for c in chamadas]
    _como_a_implantacao_entrega(pasta)
    try:
        lidas = {
            nome: evidencia.ler(str(pasta), nome, agora=timezone.now()) for nome in evidencia.NOMES
        }
    finally:
        os.chmod(pasta, 0o750)

    assert lidas["backup"].resumo == "banco e documentos enviados"
    assert lidas["certificado"].valida_ate is not None
    assert lidas["restauracao"].resumo.startswith("restauração em VM")
    assert all(lida.responsavel == "Infraestrutura" for lida in lidas.values())
    assert all(agora - lida.obtida_em < timedelta(minutes=1) for lida in lidas.values())


def test_o_script_recusa_evidencia_que_a_aplicacao_recusaria(tmp_path):
    pasta = tmp_path / "evidencias"
    pasta.mkdir()
    assert _gravar("ps-gravar-evidencia", pasta, "outra-coisa").returncode != 0
    assert _gravar("ps-gravar-evidencia", pasta, "certificado").returncode != 0
    sem_fuso = _gravar("ps-gravar-evidencia", pasta, "backup", "obtida_em=2026-12-24T02:41:07")
    assert sem_fuso.returncode != 0
    assert list(pasta.iterdir()) == []
