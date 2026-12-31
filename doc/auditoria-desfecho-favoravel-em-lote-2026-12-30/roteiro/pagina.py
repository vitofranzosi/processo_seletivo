import os, sys, time
sys.path.insert(0, os.path.dirname(__file__))
import pytest
from django.urls import reverse
from comum import *
from tests.fixtures.atendimento import documentos_na_convocacao, semear_comunicadas
pytestmark = pytest.mark.django_db(transaction=True)
@pytest.mark.parametrize("n", [int(os.environ.get("N", "300"))])
def test_pagina(n, client, settings, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    edital = d.montar(gestor, api_client, manager_headers, process_payload, documentos=documentos_na_convocacao(2), prefixo="pg")[0]
    semear_comunicadas(edital, n, vencimento=timezone.now() - timedelta(days=1))
    client.post(reverse("interface:identificar"), {"subject": "carlos", "papeis": ["gestor"]})
    for rota in ("convocacao", "nao-atendimento-dos-vencidos"):
        t = time.time(); r = client.get(reverse("interface:" + rota, args=[edital.id, MARCO])); 
        print(f"\n## n={n} {rota}: {r.status_code} {time.time()-t:.2f}s {len(r.content)/1024:.0f} KB")
