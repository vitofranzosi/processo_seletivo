"""A regra de validade do processo seletivo (187, FR-8900, T-001).

Uma coluna anulável, sem `UPDATE` de linha: todo Edital existente fica "não estruturado", que é a
verdade sobre ele — a capacidade não existia. Nada é inferido do texto da seção (FR-8903).
"""

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("processos", "0005_escopo_imutavel")]

    operations = [
        migrations.AddField(
            model_name="edital",
            name="validade",
            field=models.JSONField(blank=True, default=None, null=True),
        ),
    ]
