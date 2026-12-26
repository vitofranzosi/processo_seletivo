"""Diz o que as capturas precisam saber de um momento do certame: os identificadores do Edital, das
Etapas, dos marcos e da inscrição de cada pessoa, e uma sessão de candidato já aberta no portal.

O código de acesso do portal só chega por e-mail, e o relógio do servidor está deslocado; a sessão
é criada aqui, com o mesmo relógio, como o roteiro do estudo de 07/11 já fazia.

    RELOGIO=2026-12-09T14:00 uv run python ../filme-de-lancamento/gps-2026-12/certame/momento.py C01 > ids.json
"""

import json
import os
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.development")
import django  # noqa: E402

django.setup()

from django.contrib.sessions.backends.db import SessionStore  # noqa: E402

import reproduzir as r  # noqa: E402
from tests.fixtures.relatorio import em  # noqa: E402

instante = datetime.fromisoformat(os.environ["RELOGIO"]).replace(tzinfo=ZoneInfo("America/Sao_Paulo"))
saida = {"edital": str(r.edital().id), "processo": str(r.edital().processo_id), "perfil": r.PERFIL_ID,
         "etapas": {"REQ": r.REQ, "CUR": r.CUR, "PRO": r.PRO, "ENT": r.ENT}, "marcos": [r.M1, r.M2], "pessoas": {}}
with em(instante):
    for codigo in sys.argv[1:]:
        from processo_seletivo.identidade.models import CandidateIdentity
        from processo_seletivo.inscricoes.models import Inscricao

        quem = r.identidade(codigo)
        registro = CandidateIdentity.objects.get(subject=quem.subject)
        sessao = SessionStore()
        sessao["portal_identidade"] = str(registro.pk)
        sessao.save()
        ins = Inscricao.objects.filter(edital=r.edital(), identity_subject=quem.subject).order_by("-id").first()
        saida["pessoas"][codigo] = {"nome": quem.nome, "sessao": sessao.session_key, "inscricao": str(ins.id) if ins else None}
print(json.dumps(saida, indent=1))
