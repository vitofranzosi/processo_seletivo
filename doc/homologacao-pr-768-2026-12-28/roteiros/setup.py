import django
django.setup()
from datetime import date
from processo_seletivo.unidades.models import *
from django.utils import timezone
n=timezone.now()
u,_=Unidade.objects.get_or_create(codigo="serra",defaults=dict(sigla="Serra",nome="Campus Serra (homologação)",cabecalho=["Campus Serra"],local="Serra (ES)",registrada_em=n))
for un in Unidade.objects.all():
    if not un.autoridades.exists():
        AutoridadeHabilitada.objects.create(unidade=un,cargo="Diretor-Geral (fictício)",inicio_vigencia=date(2026,1,1),cadastrada_por="homologacao",cadastrada_em=n)
