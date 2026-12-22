"""Se o Edital pergunta o município de residência do candidato (205, FR-10900).

Uma coluna com padrão constante, sem `UPDATE` de linha: todo Edital existente fica com "não", que é
a verdade sobre ele — a pergunta não existia.
"""

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("processos", "0006_validade")]

    operations = [
        migrations.AddField(
            model_name="edital",
            name="solicita_municipio",
            field=models.BooleanField(default=False),
        ),
    ]
