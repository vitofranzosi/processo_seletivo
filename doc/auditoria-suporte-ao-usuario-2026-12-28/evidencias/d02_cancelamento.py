import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent))
from sup import Pessoa, recados, sql, ultimo_codigo
from processo_seletivo.identidade.models import DesafioDeAcesso
from django.utils import timezone; from datetime import timedelta
e="lia.brandao@exemplo.test"
velho=lambda: DesafioDeAcesso.objects.filter(email_canonico=e).update(criado_em=timezone.now()-timedelta(minutes=5))
velho(); lia=Pessoa(e); lia.entrar(); velho()
i=sql("select id from inscricoes_inscricao where email=%s",[e])[0]["id"]
lia.post(f"/selecoes/inscricoes/{i}/cancelar", {"motivo": ""})
r=lia.post(f"/selecoes/inscricoes/{i}/cancelar/confirmar", {"codigo": ultimo_codigo(e), "ciente": "sim"}); print(r.status_code, recados(r))
