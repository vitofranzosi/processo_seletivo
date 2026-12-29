"""O pedido de código dura mais que uma noite, e tudo tem prazo (235, US2 e FR-13740)."""

import subprocess
import sys
from datetime import timedelta
from io import StringIO
from pathlib import Path

import pytest
from django.core.management import call_command
from django.utils import timezone

from processo_seletivo.apoio.domain import nomes
from processo_seletivo.apoio.models import EnvioDeMensagem, TentativaNaoConcluida
from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.identidade.application import desafio as servico
from processo_seletivo.identidade.application.associacao import criar_identidade_com
from processo_seletivo.identidade.models import DesafioDeAcesso

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

ENTRAR = DesafioDeAcesso.Finalidade.ENTRAR


def _pedido(endereco, *, dias, usado=False):
    quando = timezone.now() - timedelta(days=dias)
    return DesafioDeAcesso.objects.create(
        email_canonico=endereco,
        finalidade=ENTRAR,
        codigo_hash="resumo-do-codigo",
        origem_hash="resumo-da-origem",
        envio="aceito",
        expira_em=quando + timedelta(minutes=10),
        consumido_em=quando if usado else None,
        criado_em=quando,
    )


def _limpar(settings):
    call_command(
        "limpar_registros_expirados",
        "--banco",
        str(settings.DATABASES["default"]["NAME"]),
        stdout=StringIO(),
    )


def test_o_pedido_de_ontem_continua_la_sem_o_que_confere_o_codigo(settings):
    pedido = _pedido("maria@exemplo.test", dias=1)
    _limpar(settings)
    pedido.refresh_from_db()
    assert (pedido.email_canonico, pedido.envio) == ("maria@exemplo.test", "aceito")
    assert pedido.codigo_hash == pedido.origem_hash == ""
    assert (
        servico.validar(email_canonico="maria@exemplo.test", finalidade=ENTRAR, codigo="123456")
        is None
    )


def test_o_pedido_vivo_nao_perde_nada(settings):
    servico.solicitar(email_canonico="a@exemplo.test", finalidade=ENTRAR, origem="10.0.0.1")
    _limpar(settings)
    pedido = DesafioDeAcesso.objects.get()
    assert pedido.codigo_hash and pedido.origem_hash


def test_os_dois_prazos_e_quem_cai_em_cada_um(settings):
    criar_identidade_com("conta@exemplo.test", "conta@exemplo.test")
    ficam = [
        _pedido("ninguem@exemplo.test", dias=59),
        _pedido("conta@exemplo.test", dias=364),
        # Já usou um código, e saiu da conta depois: concluiu a autenticação (decisão 008).
        _pedido("removida@exemplo.test", dias=100, usado=True),
        _pedido("removida@exemplo.test", dias=101),
    ]
    _pedido("ninguem@exemplo.test", dias=61)
    _pedido("conta@exemplo.test", dias=366)
    _limpar(settings)
    assert set(DesafioDeAcesso.objects.values_list("pk", flat=True)) == {p.pk for p in ficam}


@pytest.mark.parametrize("modelo", [TentativaNaoConcluida, EnvioDeMensagem])
def test_tentativas_e_envios_vencem_pelos_mesmos_prazos(settings, modelo):
    instante = "ocorrida_em" if modelo is TentativaNaoConcluida else "iniciado_em"
    proprios = (
        {"ato": nomes.PEDIR_CODIGO, "natureza": nomes.RECUSA, "motivo": "x"}
        if modelo is TentativaNaoConcluida
        else {"tipo": nomes.CODIGO_DE_ACESSO}
    )

    def criar(dias, **campos):
        quando = timezone.now() - timedelta(days=dias)
        return modelo.objects.create(**{instante: quando}, **proprios, **campos)

    ficam = {
        criar(364, pessoa="cand:1", endereco="x@exemplo.test").pk,
        criar(59, endereco="x@exemplo.test").pk,
    }
    criar(366, pessoa="cand:1", endereco="x@exemplo.test")
    criar(61, endereco="x@exemplo.test")
    eventos = RegistroAuditoria.objects.count()
    _limpar(settings)
    assert set(modelo.objects.values_list("pk", flat=True)) == ficam
    assert RegistroAuditoria.objects.count() == eventos, "a trilha não vence"


def test_o_prazo_e_configuravel(settings):
    settings.APOIO_RETENCAO_DIAS = 5
    settings.APOIO_RETENCAO_SEM_CONTA_DIAS = 2
    _pedido("ninguem@exemplo.test", dias=3)
    _limpar(settings)
    assert not DesafioDeAcesso.objects.exists()


def test_o_prazo_geral_vale_mesmo_menor_que_o_de_quem_nao_tem_conta(settings):
    settings.APOIO_RETENCAO_DIAS = 10
    settings.APOIO_RETENCAO_SEM_CONTA_DIAS = 30
    criar_identidade_com("conta@exemplo.test", "conta@exemplo.test")
    fica = _pedido("conta@exemplo.test", dias=9)
    _pedido("conta@exemplo.test", dias=20)
    _limpar(settings)
    assert DesafioDeAcesso.objects.get().pk == fica.pk


@pytest.mark.parametrize(("valor", "sobe"), [("", True), ("90", True), ("0", False), ("-1", False)])
def test_o_ambiente_nao_desliga_o_descarte(valor, sobe):
    import os

    feito = subprocess.run(
        [
            sys.executable,
            "-c",
            "from config.settings import base; print(base.APOIO_RETENCAO_DIAS)",
        ],
        cwd=Path(__file__).resolve().parents[3],
        env={**os.environ, "APOIO_RETENCAO_DIAS": valor},
        capture_output=True,
        text=True,
    )
    assert (feito.returncode == 0) is sobe, feito.stderr
    if sobe:
        assert feito.stdout.strip() == (valor or "365")


# --- O pedido barrado -------------------------------------------------------------------------


def test_o_pedido_barrado_fica_registrado_e_nao_conta_para_o_limite(tentativas):
    endereco = "sala@exemplo.test"
    servico.solicitar(email_canonico=endereco, finalidade=ENTRAR)
    for _ in range(6):
        recibo, codigo = servico.solicitar(email_canonico=endereco, finalidade=ENTRAR)
        assert (recibo.bloqueio.motivo, codigo) == (servico.EM_ESPERA, "")
    registros = tentativas()
    assert {(r.ato, r.motivo, r.endereco, r.pessoa) for r in registros} == {
        (nomes.PEDIR_CODIGO, servico.EM_ESPERA, endereco, "")
    }
    assert len(registros) == 6
    assert DesafioDeAcesso.objects.count() == 1
    # Passada a espera, o endereço ainda tem quatro pedidos: os barrados não gastaram nenhum.
    DesafioDeAcesso.objects.update(criado_em=timezone.now() - timedelta(minutes=5))
    recibo, codigo = servico.solicitar(email_canonico=endereco, finalidade=ENTRAR)
    assert recibo.bloqueio is None and codigo


def test_guardar_pedidos_antigos_nao_mexe_no_limite():
    for _ in range(10):
        _pedido("a@exemplo.test", dias=2)
    recibo, codigo = servico.solicitar(email_canonico="a@exemplo.test", finalidade=ENTRAR)
    assert recibo.bloqueio is None and codigo
