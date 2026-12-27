"""Ajustes só do estudo: relógio deslocado, lido do ambiente. Fora do repositório."""
import os
from datetime import datetime, timezone as _tz
from config.settings.development import *  # noqa
import django.utils.timezone as _t
_alvo = os.environ.get("EXP_AGORA")
if _alvo:
    _inicio = datetime.now(_tz.utc); _base = datetime.fromisoformat(_alvo)
    _t.now = lambda: _base + (datetime.now(_tz.utc) - _inicio)
