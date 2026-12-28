"""Junta os e-mails, a folha real do portal e o modelo num arquivo só: `prototipos.html`.

    python3 doc/estudo-carta-da-convocacao-2026-12-27/reproducao/montar.py   (depois de `emails.py`)
"""

import json
from pathlib import Path

AQUI = Path(__file__).resolve().parent
APP = AQUI.parents[2] / "backend/processo_seletivo"


def js(texto):
    return json.dumps(texto, ensure_ascii=False).replace("</", "<\\/")


tokens = (APP / "shared/static/shared/tokens.css").read_text()
css = tokens + (APP / "portal/static/portal/portal.css").read_text() + (AQUI / "portal.css").read_text()
logo = (APP / "shared/static/shared/marca/gps.svg").read_text()
pagina = (AQUI / "modelo.html").read_text()
pagina = pagina.replace("/*TOKENS*/", tokens).replace("<!--LOGO-->", logo)
pagina = pagina.replace("/*EMAILS*/", js(json.loads((AQUI / "emails.json").read_text())))
pagina = pagina.replace("/*CSS*/", js(css)).replace("/*LOGOJS*/", js(logo.replace("<svg ", '<svg class="logo-do-gps" ', 1)))
(AQUI.parent / "prototipos.html").write_text(pagina)
print(f"prototipos.html: {len(pagina.encode()) // 1024} KB")
