"""Um servidor descartável, com um Edital fictício, para percorrer à mão (não é teste da suíte)."""
import os, time
from datetime import timedelta
from pathlib import Path
import pytest
from django.core import mail
from django.utils import timezone
from tests.fixtures.edital import identificador
from tests.fixtures.publicacao import retify
from tests.fixtures.selecao import publicar_selecao, rascunho_aberto_com_documentos
pytestmark = pytest.mark.django_db(transaction=True)
S = Path(os.environ["PASTA"])

def test_servir(live_server, settings, raiz_de_arquivos, api_client, manager_headers, process_payload):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    r = rascunho_aberto_com_documentos(timezone.now() - timedelta(seconds=1))
    p = r["profiles"][0]
    p["competitionModalities"][0]["description"] = ""
    p["competitionModalities"][1]["description"] = "Para quem se autodeclara preto, pardo ou indígena. Você envia a autodeclaração na inscrição."
    p["declaredFacts"] = [
        {"id": str(identificador(950, 1)), "code": "MESES", "label": "Experiência docente, em meses", "type": "INTEIRO"},
        {"id": str(identificador(950, 2)), "code": "NASC", "label": "Data de nascimento", "type": "NASCIMENTO"},
    ]
    process_payload["title"] = "Especialização em Informática na Educação"
    edital = publicar_selecao(api_client, manager_headers, process_payload, rascunho=r)
    (S / "servidor.txt").write_text(f"{live_server.url}/selecoes/{edital.id}/\n")
    vistos = 0
    fim = time.time() + 3600
    while not (S / "parar").exists() and time.time() < fim:
        if len(mail.outbox) > vistos:
            vistos = len(mail.outbox)
            (S / "mensagens.txt").write_text("\n=====\n".join(f"{m.to} {m.subject}\n{m.body}" for m in mail.outbox))
        time.sleep(0.5)
