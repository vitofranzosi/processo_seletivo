"""O contato do Edital (238, FR-14000).

Três colunas com padrão constante, sem `UPDATE` de linha: o Edital que existe fica "não declarado",
que é a verdade sobre ele.
"""

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("processos", "0008_lugar_da_convocacao")]

    operations = [
        migrations.AddField(
            model_name="edital",
            name="contato_email",
            field=models.CharField(blank=True, default="", max_length=254),
        ),
        migrations.AddField(
            model_name="edital",
            name="contato_telefone",
            field=models.CharField(blank=True, default="", max_length=20),
        ),
        migrations.AddField(
            model_name="edital",
            name="contato_whatsapp",
            field=models.BooleanField(default=False),
        ),
    ]
