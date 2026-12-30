"""As contagens que ficam quando as perguntas da página pública saem (258).

Nenhuma das duas é append-only: a limpeza diária soma nelas.
"""

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("duvidas", "0006_esclareceu"),
        ("processos", "0010_horario_do_contato"),
    ]

    operations = [
        migrations.CreateModel(
            name="ParteConsultada",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                ("mes", models.DateField()),
                ("parte", models.CharField(max_length=300)),
                ("respostas", models.PositiveIntegerField()),
                (
                    "edital",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="+",
                        to="processos.edital",
                    ),
                ),
            ],
            options={
                "constraints": [
                    models.UniqueConstraint(
                        fields=("edital", "mes", "parte"), name="uq_parte_edital_mes_parte"
                    )
                ],
            },
        ),
        migrations.CreateModel(
            name="UsoDoAssistente",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                ("mes", models.DateField()),
                ("estado", models.CharField(max_length=40)),
                ("tipo", models.CharField(blank=True, max_length=40)),
                ("perguntas", models.PositiveIntegerField()),
                ("conversas", models.PositiveIntegerField()),
                ("esclareceu", models.PositiveIntegerField()),
                ("nao_esclareceu", models.PositiveIntegerField()),
                (
                    "edital",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="+",
                        to="processos.edital",
                    ),
                ),
            ],
            options={
                "constraints": [
                    models.UniqueConstraint(
                        fields=("edital", "mes", "estado", "tipo"),
                        name="uq_uso_edital_mes_estado_tipo",
                    )
                ],
            },
        ),
    ]
