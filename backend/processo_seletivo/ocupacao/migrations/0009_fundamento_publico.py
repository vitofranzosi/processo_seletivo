"""Se o fundamento da declaração de vaga não preenchida vai a público (155, FR-6337).

As declarações que já existem ficam com `False`, que é o que elas são: foram escritas sem o aviso de
que o texto apareceria na página da seleção, e dela o público lê só o fato.
"""

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("ocupacao", "0008_destinacao_da_vaga"),
    ]

    operations = [
        migrations.AddField(
            model_name="vaganaopreenchida",
            name="fundamento_publico",
            field=models.BooleanField(default=False),
        ),
    ]
