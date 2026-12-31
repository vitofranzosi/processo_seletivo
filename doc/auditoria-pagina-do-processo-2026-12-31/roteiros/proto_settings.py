import os
from config.settings.development import *  # noqa
import sys
AQUI = os.path.join(os.path.dirname(__file__), "prototipo")
sys.path.insert(0, AQUI)
GESTAO_PROVEDOR_INSTITUCIONAL = "tests.fixtures.provedor_simulado.ProvedorSimulado"
if os.environ.get("PROTO") == "depois":
    TEMPLATES[0]["DIRS"] = [os.path.join(AQUI, "templates"), *TEMPLATES[0]["DIRS"]]
    STATICFILES_DIRS = [*STATICFILES_DIRS, os.path.join(AQUI, "static")]
    INSTALLED_APPS = [*INSTALLED_APPS, "proto_app"]
# O banco de referência é de 11/11/2026: o relógio volta para lá, e os períodos continuam abertos.
from datetime import datetime, timedelta, timezone as _tz
from django.utils import timezone as _dj
_real = _dj.now
_desvio = _real() - datetime(2026, 11, 11, 17, 0, tzinfo=_tz.utc)
_dj.now = lambda: _real() - _desvio
