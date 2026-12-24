from datetime import date,timedelta
from processo_seletivo.processos.management.commands.seed_demo import ator, cadastrar_autoridade, GERIR_AUTORIDADES, CARGO_DO_EDITAL, CARGO_DO_RESULTADO
for c in (CARGO_DO_EDITAL,CARGO_DO_RESULTADO):
    print(cadastrar_autoridade(actor=ator("gabriel.gestor",GERIR_AUTORIDADES),cargo=c,inicio_vigencia=date.today()-timedelta(days=365),idempotency_key="aud-"+c[:20],correlation_id="aud").pk)
