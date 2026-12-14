from datetime import timedelta
from io import StringIO

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.utils import timezone

from processo_seletivo.seguranca.models import ReservaDeTentativaInstitucional
from processo_seletivo.seguranca.provedores.ldap_ifes import (
    CategoriaLDAP,
    ResultadoDiagnosticoLDAP,
)

pytestmark = pytest.mark.django_db


def test_diagnostico_nomeia_so_posicao_e_categoria(settings, monkeypatch):
    settings.LDAP_IFES_URIS = ("ldaps://segredo-um.test", "ldaps://segredo-dois.test")
    monkeypatch.setattr(
        "processo_seletivo.seguranca.management.commands.verificar_ldap_institucional.verificar_endpoint",
        lambda indice, uri: (
            ResultadoDiagnosticoLDAP(aprovado=True)
            if indice == 1
            else ResultadoDiagnosticoLDAP(
                aprovado=False,
                etapa="tls",
                categoria=CategoriaLDAP.CONFIANCA_RECUSADA,
            )
        ),
    )
    saida, erro = StringIO(), StringIO()
    with pytest.raises(CommandError):
        call_command("verificar_ldap_institucional", stdout=saida, stderr=erro)
    texto = saida.getvalue() + erro.getvalue()
    assert "Endpoint 1" in texto and "Endpoint 2" in texto
    assert "tls" in texto and "confianca_recusada" in texto
    assert "segredo-um" not in texto and "segredo-dois" not in texto


def test_limpeza_exige_banco_exato_e_e_idempotente(settings):
    settings.LDAP_IFES_JANELA_SEGUNDOS = 900
    agora = timezone.now()
    ReservaDeTentativaInstitucional.objects.create(
        login_resumo="a" * 64,
        origem_resumo="b" * 64,
        reservada_em=agora - timedelta(seconds=901),
    )
    ReservaDeTentativaInstitucional.objects.create(
        login_resumo="c" * 64,
        origem_resumo="d" * 64,
        reservada_em=agora,
    )
    with pytest.raises(CommandError):
        call_command("limpar_reservas_de_entrada", banco="outro")
    banco = settings.DATABASES["default"]["NAME"]
    saida = StringIO()
    call_command("limpar_reservas_de_entrada", banco=banco, stdout=saida)
    assert ReservaDeTentativaInstitucional.objects.count() == 1
    call_command("limpar_reservas_de_entrada", banco=banco, stdout=saida)
    assert "Reservas de entrada removidas: 0" in saida.getvalue()
