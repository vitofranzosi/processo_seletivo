"""O horário de atendimento do contato do Edital (238, FR-14009).

Uma coluna com padrão constante, sem `UPDATE` de linha: vazio é "não informado".
"""

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("processos", "0009_contato_do_edital")]

    operations = [
        migrations.AddField(
            model_name="edital",
            name="contato_horario",
            field=models.CharField(blank=True, default="", max_length=150),
        ),
    ]
