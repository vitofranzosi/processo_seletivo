"""Onde a convocação do Edital é publicada (217, FR-12006).

Duas colunas com padrão constante, sem `UPDATE` de linha: o Edital que existe fica "não declarado",
que é a verdade sobre ele.
"""

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("processos", "0007_solicita_municipio")]

    operations = [
        migrations.AddField(
            model_name="edital",
            name="lugar_da_convocacao",
            field=models.CharField(
                blank=True,
                choices=[
                    ("GPS", "Na página desta seleção, no GPS"),
                    ("OTHER", "Em outro endereço oficial"),
                ],
                default="",
                max_length=16,
            ),
        ),
        migrations.AddField(
            model_name="edital",
            name="endereco_da_convocacao",
            field=models.CharField(blank=True, default="", max_length=500),
        ),
    ]
