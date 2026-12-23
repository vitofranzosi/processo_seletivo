"""O recebimento presencial, como conferência sem arquivo (217, FR-12062, D-007).

A coluna entra com padrão constante, sem reescrever linha: a tabela é append-only, e toda
conferência anterior julgou um arquivo ou registrou pendência. A restrição de *conforme* passa a
admitir a marca, e uma segunda impede que a marca acompanhe arquivo.
"""

from django.db import migrations, models
from django.db.models import Q


class Migration(migrations.Migration):
    dependencies = [("convocacao", "0012_orientacao_do_edital")]

    operations = [
        migrations.AddField(
            model_name="conferenciadedocumento",
            name="recebido_pessoalmente",
            field=models.BooleanField(default=False),
        ),
        migrations.RemoveConstraint(
            model_name="conferenciadedocumento", name="ck_conferencia_conforme_com_apresentacao"
        ),
        migrations.AddConstraint(
            model_name="conferenciadedocumento",
            constraint=models.CheckConstraint(
                condition=Q(
                    Q(("resultado", "CONFORME"), _negated=True),
                    ("apresentacao__isnull", False),
                    ("recebido_pessoalmente", True),
                    _connector="OR",
                ),
                name="ck_conferencia_conforme_com_apresentacao",
            ),
        ),
        migrations.AddConstraint(
            model_name="conferenciadedocumento",
            constraint=models.CheckConstraint(
                condition=Q(
                    ("recebido_pessoalmente", False),
                    ("apresentacao__isnull", True),
                    _connector="OR",
                ),
                name="ck_conferencia_pessoal_sem_arquivo",
            ),
        ),
    ]
