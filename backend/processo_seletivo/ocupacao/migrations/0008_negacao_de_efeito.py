"""A negação de um efeito de ocupação (212, D-003).

A coluna entra nula e nenhuma linha é reescrita: o efeito negado continua como foi gravado.
"""

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("ocupacao", "0007_alcance_do_efeito"),
        ("processos", "0008_lugar_da_convocacao"),
    ]

    operations = [
        migrations.RemoveConstraint(
            model_name="efeitodeocupacao",
            name="ck_efeito_especie",
        ),
        migrations.AddField(
            model_name="efeitodeocupacao",
            name="nega",
            field=models.OneToOneField(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="negado_por",
                to="ocupacao.efeitodeocupacao",
            ),
        ),
        migrations.AlterField(
            model_name="efeitodeocupacao",
            name="especie",
            field=models.CharField(
                choices=[
                    ("EXCLUSAO", "Exclusão do conjunto de ocupantes"),
                    ("INCLUSAO", "Inclusão no conjunto de ocupantes"),
                    ("NEGACAO", "Negação de um efeito registrado"),
                ],
                max_length=16,
            ),
        ),
        migrations.AddConstraint(
            model_name="efeitodeocupacao",
            constraint=models.CheckConstraint(
                condition=models.Q(("especie__in", ["EXCLUSAO", "INCLUSAO", "NEGACAO"])),
                name="ck_efeito_especie",
            ),
        ),
        migrations.AddConstraint(
            model_name="efeitodeocupacao",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    models.Q(("especie", "NEGACAO"), ("nega__isnull", False)),
                    models.Q(
                        models.Q(("especie", "NEGACAO"), _negated=True), ("nega__isnull", True)
                    ),
                    _connector="OR",
                ),
                name="ck_efeito_negacao_cita",
            ),
        ),
    ]
