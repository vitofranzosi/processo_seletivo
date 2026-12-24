"""O tipo da orientação quando a forma de atender é a que o Edital declara (217, FR-12031).

A linha guarda só o que a comissão acrescentou. Nenhuma linha existente muda: a restrição só admite
um valor a mais.
"""

from django.db import migrations, models
from django.db.models import Q


class Migration(migrations.Migration):
    dependencies = [("convocacao", "0011_aviso_ao_candidato")]

    operations = [
        migrations.AlterField(
            model_name="orientacaodeatendimento",
            name="tipo",
            field=models.CharField(
                choices=[
                    ("PRESENCIAL", "Pessoalmente"),
                    ("OUTRO_CANAL", "Por outro meio"),
                    ("NADA_A_FAZER", "Nada a fazer"),
                    ("DO_EDITAL", "Como o Edital define"),
                ],
                max_length=16,
            ),
        ),
        migrations.RemoveConstraint(
            model_name="orientacaodeatendimento", name="ck_orientacao_tipo"
        ),
        migrations.AddConstraint(
            model_name="orientacaodeatendimento",
            constraint=models.CheckConstraint(
                condition=Q(
                    ("tipo__in", ("PRESENCIAL", "OUTRO_CANAL", "NADA_A_FAZER", "DO_EDITAL"))
                ),
                name="ck_orientacao_tipo",
            ),
        ),
    ]
