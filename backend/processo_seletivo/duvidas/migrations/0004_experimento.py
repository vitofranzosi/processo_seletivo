"""A experimentação (253): a conversa de um administrador e o que se mediu em cada troca.

Nenhuma das duas é append-only: some 30 dias depois de começada (FR-15720).
"""

import uuid

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("duvidas", "0003_habilitacao_do_assistente"),
        ("processos", "0010_horario_do_contato"),
    ]

    operations = [
        migrations.CreateModel(
            name="Experimento",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                ("autor", models.CharField(db_index=True, max_length=255)),
                ("instante", models.DateTimeField(blank=True, null=True)),
                ("endereco", models.CharField(blank=True, max_length=500)),
                ("modelo", models.CharField(max_length=200)),
                ("contexto", models.PositiveIntegerField()),
                ("repeticao", models.BooleanField(default=False)),
                ("criado_em", models.DateTimeField(db_index=True)),
            ],
            options={
                "ordering": ("-criado_em",),
            },
        ),
        migrations.CreateModel(
            name="TrocaDoExperimento",
            fields=[
                (
                    "troca",
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.CASCADE,
                        primary_key=True,
                        related_name="experimento",
                        serialize=False,
                        to="duvidas.trocadopiloto",
                    ),
                ),
                ("copiada", models.BooleanField(default=False)),
                ("raiz", models.UUIDField(db_index=True)),
                ("segundos", models.FloatField(blank=True, null=True)),
                ("tokens_medidos", models.PositiveIntegerField(blank=True, null=True)),
                ("tokens_lidos", models.PositiveIntegerField(blank=True, null=True)),
                ("tokens_escritos", models.PositiveIntegerField(blank=True, null=True)),
                ("instalacao", models.CharField(blank=True, max_length=128)),
            ],
        ),
        migrations.RemoveConstraint(
            model_name="trocadopiloto",
            name="ck_troca_origem",
        ),
        migrations.AddConstraint(
            model_name="trocadopiloto",
            constraint=models.CheckConstraint(
                condition=models.Q(("origem__in", ("TELA", "AVALIACAO", "EXPERIMENTO"))),
                name="ck_troca_origem",
            ),
        ),
        migrations.AddField(
            model_name="experimento",
            name="edital",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT, related_name="+", to="processos.edital"
            ),
        ),
    ]
