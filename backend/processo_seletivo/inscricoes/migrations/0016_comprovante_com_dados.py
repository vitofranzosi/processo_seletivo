"""O comprovante passa a trazer os dados que o Edital exigiu (282, FR-18706).

As existentes ficam com `False`, pelo padrão do primeiro passo, e sem percorrer linha: o comprovante
delas já teve o resumo e o código mostrados ao candidato, e continua o de antes, byte a byte. Toda
linha criada depois nasce com `True`, e o envio o grava de novo: o rascunho de antes, enviado
depois, ainda não tinha mostrado comprovante nenhum.
"""

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("inscricoes", "0015_fatos_do_rascunho"),
    ]

    operations = [
        migrations.AddField(
            model_name="inscricao",
            name="comprovante_com_dados",
            field=models.BooleanField(default=False),
        ),
        migrations.AlterField(
            model_name="inscricao",
            name="comprovante_com_dados",
            field=models.BooleanField(default=True),
        ),
    ]
