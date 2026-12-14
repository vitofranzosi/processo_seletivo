"""Origem de rede confiável, interpretada uma vez para portal e gestão (184, D-009)."""

from django.conf import settings


def origem_confiavel(request) -> str:
    """Usa o cabeçalho somente atrás do proxy que a implantação declarou."""
    if getattr(settings, "PORTAL_ATRAS_DE_PROXY", False):
        encaminhado = request.META.get("HTTP_X_FORWARDED_FOR", "")
        if encaminhado:
            return encaminhado.split(",", 1)[0].strip()
    return request.META.get("REMOTE_ADDR", "")
