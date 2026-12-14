"""Reserva atômica das tentativas de entrada institucional (186, FR-8826–FR-8828)."""

from __future__ import annotations

import hashlib
import hmac
import math
import unicodedata
from dataclasses import dataclass
from datetime import timedelta

from django.conf import settings
from django.db import connection, transaction
from django.utils import timezone

from processo_seletivo.seguranca.models import ReservaDeTentativaInstitucional


@dataclass(frozen=True)
class Reserva:
    aceita: bool
    espera_segundos: int = 0


def normalizar_login(valor: str) -> str:
    login = unicodedata.normalize("NFKC", valor or "").strip().casefold()
    if (
        not login
        or len(login) > 254
        or any(unicodedata.category(caractere).startswith("C") for caractere in login)
    ):
        return ""
    return login


def _resumo(finalidade: str, valor: str) -> str:
    chave = settings.SECRET_KEY.encode()
    mensagem = f"entrada-institucional:{finalidade}\0{valor}".encode()
    return hmac.new(chave, mensagem, hashlib.sha256).hexdigest()


def _chave_da_trava(resumo: str) -> int:
    inteiro = int.from_bytes(bytes.fromhex(resumo[:16]), "big", signed=False)
    return inteiro - (1 << 64) if inteiro >= 1 << 63 else inteiro


def _travar(resumos):
    if connection.vendor != "postgresql":
        return
    chaves = sorted({_chave_da_trava(resumo) for resumo in resumos})
    with connection.cursor() as cursor:
        for chave in chaves:
            cursor.execute("SELECT pg_advisory_xact_lock(%s)", [chave])


def _espera(queryset, *, agora, janela):
    primeira = queryset.order_by("reservada_em").values_list("reservada_em", flat=True).first()
    if primeira is None:
        return 1
    return max(1, math.ceil((primeira + janela - agora).total_seconds()))


def reservar(*, login: str, origem: str, agora=None) -> Reserva:
    """Reserva as duas cotas antes do LDAP; os valores brutos não chegam ao banco."""
    agora = agora or timezone.now()
    janela = timedelta(seconds=int(settings.LDAP_IFES_JANELA_SEGUNDOS))
    inicio = agora - janela
    login_resumo = _resumo("login", login)
    origem_resumo = _resumo("origem", origem or "origem-ausente")
    with transaction.atomic():
        _travar((login_resumo, origem_resumo))
        do_login = ReservaDeTentativaInstitucional.objects.filter(
            login_resumo=login_resumo, reservada_em__gt=inicio
        )
        da_origem = ReservaDeTentativaInstitucional.objects.filter(
            origem_resumo=origem_resumo, reservada_em__gt=inicio
        )
        login_cheio = do_login.count() >= int(settings.LDAP_IFES_LIMITE_LOGIN)
        origem_cheia = da_origem.count() >= int(settings.LDAP_IFES_LIMITE_ORIGEM)
        if login_cheio or origem_cheia:
            esperas = []
            if login_cheio:
                esperas.append(_espera(do_login, agora=agora, janela=janela))
            if origem_cheia:
                esperas.append(_espera(da_origem, agora=agora, janela=janela))
            return Reserva(False, max(esperas))
        ReservaDeTentativaInstitucional.objects.create(
            login_resumo=login_resumo,
            origem_resumo=origem_resumo,
            reservada_em=agora,
        )
    return Reserva(True)
