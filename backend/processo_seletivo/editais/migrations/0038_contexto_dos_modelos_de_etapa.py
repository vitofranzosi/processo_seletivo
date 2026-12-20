"""O contexto dos modelos de etapa (199, FR-10141): tabela nova, só de rascunho.

Não toca linha existente, não é append-only e não tem gatilho: o contexto muda a cada gravação do
passo Etapas, e não é dado normativo.
"""

import uuid

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("editais", "0037_modelo_de_edital"),
        ("processos", "0006_validade"),
    ]

    operations = [
        migrations.CreateModel(
            name="ContextoDosModelosDeEtapa",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                ("etapas", models.JSONField(default=dict)),
                ("atualizado_em", models.DateTimeField(auto_now=True)),
                (
                    "edital",
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="contexto_dos_modelos_de_etapa",
                        to="processos.edital",
                    ),
                ),
            ],
            options={
                "db_table": "editais_contextodosmodelosdeetapa",
            },
        ),
    ]
