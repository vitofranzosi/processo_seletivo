"""Como a pessoa convocada atende, por Perfil (217, FR-12002, FR-12004).

Duas colunas com padrão constante, sem `UPDATE` de linha: o Perfil que existe fica "não declarado".
"""

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("editais", "0039_grupos_de_prioridade")]

    operations = [
        migrations.AddField(
            model_name="perfilvaga",
            name="atendimento_da_convocacao",
            field=models.CharField(
                blank=True,
                choices=[
                    ("VIA_GPS", "Pelo GPS"),
                    ("IN_PERSON", "Pessoalmente"),
                    ("OTHER_CHANNEL", "Por outro canal"),
                    ("NOTHING", "Nada a fazer"),
                    ("STATED_IN_CALL", "A comissão diz em cada convocação"),
                ],
                default="",
                max_length=32,
            ),
        ),
        migrations.AddField(
            model_name="perfilvaga",
            name="evento_do_atendimento",
            field=models.UUIDField(blank=True, null=True),
        ),
    ]
