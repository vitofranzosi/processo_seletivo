"""O grupo de prioridade declarado na Inscrição (204, FR-10807, FR-10808).

Coluna nula, sem percorrer linha: o gatilho da enviada (`0007`) não dispara. As existentes ficam sem
grupo, que é a verdade sobre elas — nenhum Edital os declarava. O gatilho compara a linha inteira, e
por isso já protege a coluna nova na inscrição enviada.
"""

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("inscricoes", "0012_residencia"),
    ]

    operations = [
        migrations.AddField(
            model_name="inscricao",
            name="grupo_id",
            field=models.UUIDField(blank=True, null=True),
        ),
    ]
