"""O terceiro tipo de dado exigido: a data de nascimento que o cadastro já tem (281, FR-18600).

Só a lista de escolhas do modelo muda, e nenhuma linha: o Edital que pede a data à mão continua a
pedi-la.
"""

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("editais", "0041_assinatura_do_responsavel"),
    ]

    operations = [
        migrations.AlterField(
            model_name="fatodeclarado",
            name="tipo",
            field=models.CharField(
                choices=[
                    ("DATA", "Data"),
                    ("INTEIRO", "Inteiro"),
                    ("NASCIMENTO", "Nascimento"),
                ],
                max_length=20,
            ),
        ),
    ]
