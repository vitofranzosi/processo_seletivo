"""As rotinas gravam que rodaram, e a limpeza virou um comando só (222, FR-12434 a FR-12439).

A lacuna que isto fecha é a L-01 da auditoria de 24/12/2026: uma rotina que roda sem trabalho a
fazer não deixava rastro, e por isso não se distinguia da rotina parada.
"""

from datetime import timedelta
from io import StringIO

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.utils import timezone

from processo_seletivo.diagnostico.domain import nomes
from processo_seletivo.diagnostico.models import ExecucaoDeRotina, ExecucaoDoDiagnostico

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


def _registro(rotina):
    return ExecucaoDeRotina.objects.filter(rotina=rotina).first()


# --- O despacho dos avisos ---------------------------------------------------------------------


def test_o_despacho_sem_avisos_na_fila_deixa_registro(settings):
    """FR-12434: é o caso que não deixava rastro nenhum."""
    settings.AVISOS_AOS_CANDIDATOS = True
    call_command("despachar_avisos", stdout=StringIO())
    registro = _registro(nomes.ROTINA_DESPACHO)
    assert registro.desfecho == nomes.SUCESSO and registro.ultimo_sucesso_em is not None


def test_o_despacho_desligado_nao_registra(settings):
    settings.AVISOS_AOS_CANDIDATOS = False
    call_command("despachar_avisos", stdout=StringIO())
    assert _registro(nomes.ROTINA_DESPACHO) is None


def test_o_despacho_que_nao_abriu_a_conexao_registra_a_falha_e_continua_saindo_com_erro(
    settings, monkeypatch
):
    from processo_seletivo.avisos.application.despacho import ConexaoNaoAbriu
    from processo_seletivo.avisos.management.commands import despachar_avisos

    def sem_correio(**opcoes):
        raise ConexaoNaoAbriu("SMTPAuthenticationError: a conexão não se abriu")

    monkeypatch.setattr(despachar_avisos, "despachar", sem_correio)
    with pytest.raises(CommandError):
        call_command("despachar_avisos", stdout=StringIO())
    registro = _registro(nomes.ROTINA_DESPACHO)
    assert registro.desfecho == nomes.FALHOU and registro.ultimo_sucesso_em is None


def test_a_falha_do_registro_nao_muda_o_desfecho_do_despacho(settings, monkeypatch):
    """FR-12435."""
    from processo_seletivo.diagnostico import rotinas

    settings.AVISOS_AOS_CANDIDATOS = True
    # Um defeito qualquer dentro da gravação: o limite do resumo deixa de ser um número.
    monkeypatch.setattr(rotinas, "RESUMO_MAXIMO", "duzentos")
    saida_padrao = StringIO()
    call_command("despachar_avisos", stdout=saida_padrao)
    assert "Despacho de avisos:" in saida_padrao.getvalue()
    assert _registro(nomes.ROTINA_DESPACHO) is None


# --- O envio ao ifes-ads -----------------------------------------------------------------------


def test_o_envio_desligado_nao_registra(settings):
    settings.INTEGRACAO_IFES_ADS = False
    call_command("enviar_eventos_ao_ifes_ads", stdout=StringIO())
    assert _registro(nomes.ROTINA_EVENTOS) is None


def test_o_envio_ligado_registra_mesmo_sem_evento(monkeypatch):
    from processo_seletivo.integracao_ifes_ads.application.envio import Resumo
    from processo_seletivo.integracao_ifes_ads.management.commands import (
        enviar_eventos_ao_ifes_ads as comando,
    )

    monkeypatch.setattr(comando, "enviar_eventos", lambda **opcoes: Resumo())
    call_command("enviar_eventos_ao_ifes_ads", stdout=StringIO())
    assert _registro(nomes.ROTINA_EVENTOS).desfecho == nomes.SUCESSO


def test_o_envio_com_configuracao_incompleta_registra_a_falha(monkeypatch):
    from processo_seletivo.integracao_ifes_ads.application.configuracao import (
        ConfiguracaoIncompleta,
    )
    from processo_seletivo.integracao_ifes_ads.management.commands import (
        enviar_eventos_ao_ifes_ads as comando,
    )

    def incompleta(**opcoes):
        raise ConfiguracaoIncompleta("INTEGRACAO_IFES_ADS_URL")

    monkeypatch.setattr(comando, "enviar_eventos", incompleta)
    with pytest.raises(CommandError):
        call_command("enviar_eventos_ao_ifes_ads", stdout=StringIO())
    assert _registro(nomes.ROTINA_EVENTOS).desfecho == nomes.FALHOU


# --- A carga de CEP ----------------------------------------------------------------------------


def test_a_carga_de_cep_registra_inclusive_o_arquivo_sem_mudanca(monkeypatch, tmp_path):
    """FR-12436: a execução de todo mês em que ninguém repôs o arquivo passa a deixar rastro."""
    from processo_seletivo.requerimentos.management.commands import carregar_ceps

    monkeypatch.setattr(
        carregar_ceps.Command, "_executar", lambda self, opcoes: "arquivo sem mudança"
    )
    call_command("carregar_ceps", str(tmp_path / "ceps.zip"), stdout=StringIO())
    registro = _registro(nomes.ROTINA_CEP)
    assert (registro.desfecho, registro.resumo) == (nomes.SUCESSO, "arquivo sem mudança")


def test_a_carga_de_cep_que_falha_registra_e_continua_falhando(tmp_path):
    with pytest.raises(CommandError):
        call_command("carregar_ceps", str(tmp_path / "nao-existe.zip"), stdout=StringIO())
    assert _registro(nomes.ROTINA_CEP).desfecho == nomes.FALHOU


# --- A limpeza ---------------------------------------------------------------------------------


@pytest.fixture
def banco(settings):
    return str(settings.DATABASES["default"]["NAME"])


def test_a_limpeza_roda_as_sete_partes_e_registra(banco):
    """FR-12439; a quinta é a das mensagens de teste (224), e as duas últimas, do apoio (235)."""
    saida_padrao = StringIO()
    call_command("limpar_registros_expirados", "--banco", banco, stdout=saida_padrao)
    registro = _registro(nomes.ROTINA_LIMPEZA)
    assert registro.desfecho == nomes.SUCESSO
    for parte in (
        "sessões expiradas",
        "pedidos de código",
        "reservas de entrada",
        "diagnósticos",
        "mensagens de teste",
        "tentativas não concluídas",
        "registros de envio",
    ):
        assert parte in registro.resumo
    assert "Limpeza: removidos:" in saida_padrao.getvalue()


def test_a_limpeza_exige_o_nome_do_banco_conectado():
    with pytest.raises(CommandError, match="banco conectado"):
        call_command("limpar_registros_expirados", "--banco", "outro_banco", stdout=StringIO())
    assert _registro(nomes.ROTINA_LIMPEZA) is None


def test_a_falha_de_uma_parte_nao_impede_as_outras_e_o_registro_diz_qual(banco, monkeypatch):
    """FR-12439, e a L-11 da auditoria: antes, a primeira falha parava a corrente."""
    from processo_seletivo.seguranca.management.commands import (
        limpar_registros_expirados as comando,
    )

    feitas = []

    def quebrada():
        raise RuntimeError("senha=segredo")

    monkeypatch.setattr(
        comando,
        "PARTES",
        (
            ("sessões", quebrada),
            ("pedidos de código", lambda: feitas.append("pedidos") or "0 pedidos de código"),
            ("reservas de entrada", lambda: feitas.append("reservas") or "0 reservas de entrada"),
        ),
    )
    erro_padrao = StringIO()
    with pytest.raises(CommandError, match="sessões"):
        call_command(
            "limpar_registros_expirados", "--banco", banco, stdout=StringIO(), stderr=erro_padrao
        )
    assert feitas == ["pedidos", "reservas"]
    registro = _registro(nomes.ROTINA_LIMPEZA)
    assert registro.desfecho == nomes.FALHOU
    assert "falhou: sessões (RuntimeError)" in registro.resumo
    assert "segredo" not in registro.resumo and "segredo" not in erro_padrao.getvalue()


def test_a_limpeza_apaga_os_pedidos_de_codigo_encerrados(banco):
    from processo_seletivo.identidade.models import DesafioDeAcesso

    agora = timezone.now()
    DesafioDeAcesso.objects.create(
        email_canonico="antiga@exemplo.test",
        finalidade=DesafioDeAcesso.Finalidade.ENTRAR,
        codigo_hash="x",
        expira_em=agora - timedelta(days=31),
        criado_em=agora - timedelta(days=31),
    )
    call_command("limpar_registros_expirados", "--banco", banco, stdout=StringIO())
    assert not DesafioDeAcesso.objects.exists()


def test_a_limpeza_apaga_os_diagnosticos_antigos_e_preserva_os_dois_mais_recentes(banco):
    """FR-12454: 90 dias, salvo as duas mais recentes de cada conjunto."""
    agora = timezone.now()

    def execucao(conjunto, dias):
        return ExecucaoDoDiagnostico.objects.create(
            conjunto=conjunto,
            origem=nomes.DA_ROTINA,
            iniciada_em=agora - timedelta(days=dias),
            duracao_ms=1,
            ambiente=nomes.PRODUCAO,
            veredito=nomes.PRONTO,
        )

    antigas = [execucao(nomes.CONTINUA, dias) for dias in (200, 150, 120, 100)]
    recentes = [execucao(nomes.CONTINUA, dias) for dias in (10, 1)]
    # Da completa só existem velhas: as duas mais recentes ficam, com qualquer idade.
    completas = [execucao(nomes.COMPLETA, dias) for dias in (300, 250, 200)]

    call_command("limpar_registros_expirados", "--banco", banco, stdout=StringIO())

    restantes = set(ExecucaoDoDiagnostico.objects.values_list("id", flat=True))
    assert restantes == {e.id for e in recentes} | {completas[1].id, completas[2].id}
    assert not restantes & {e.id for e in antigas}


def test_a_limpeza_apaga_as_mensagens_de_teste_antigas_e_deixa_a_trilha(banco):
    """224, FR-12660: 90 dias, como o registro das execuções; os eventos da trilha ficam."""
    from processo_seletivo.auditoria.models import RegistroAuditoria
    from processo_seletivo.diagnostico.application import mensagem_de_teste
    from processo_seletivo.diagnostico.domain import degraus
    from processo_seletivo.diagnostico.models import MensagemDeTeste
    from tests.fixtures.diagnostico import administradora, ator_de, gravar_mensagem

    ines = administradora()
    antigas = [gravar_mensagem(ines, ha=timedelta(days=dias)) for dias in (91, 200)]
    recentes = [gravar_mensagem(ines, ha=timedelta(days=dias)) for dias in (89, 0)]
    mensagem_de_teste.informar_recebimento(ator_de(ines), recentes[1].id, degraus.CAIXA_DE_ENTRADA)
    eventos = RegistroAuditoria.objects.count()
    assert eventos == 1

    saida_padrao = StringIO()
    call_command("limpar_registros_expirados", "--banco", banco, stdout=saida_padrao)

    assert set(MensagemDeTeste.objects.values_list("id", flat=True)) == {m.id for m in recentes}
    assert not MensagemDeTeste.objects.filter(id__in=[m.id for m in antigas]).exists()
    assert "2 mensagens de teste antigas" in saida_padrao.getvalue()
    assert RegistroAuditoria.objects.count() == eventos, "a trilha não é tocada pela limpeza"
