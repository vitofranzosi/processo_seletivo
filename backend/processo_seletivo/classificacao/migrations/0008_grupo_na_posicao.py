"""O grupo considerado em cada posição da ordem (204, FR-10818, FR-10822).

`ADD COLUMN` nulo numa tabela append-only: os gatilhos não o veem, e as posições já gravadas ficam
sem grupo, que é o que elas consideraram.
"""

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("classificacao", "0007_desempate_por_etapa_nao_enumerada"),
    ]

    operations = [
        migrations.AddField(
            model_name="posicaonaordem",
            name="grupo_id",
            field=models.UUIDField(blank=True, null=True),
        ),
    ]
