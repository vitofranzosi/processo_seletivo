"""O texto da comissão para depois da vaga confirmada (241), append-only como as da `019`.

Reusa `reject_call_mutation()`, da `0001_initial`, e entra em `TABELAS_APPEND_ONLY` na mesma leva.
"""

import uuid

import django.db.models.deletion
from django.db import migrations, models

PROTEGER = """
CREATE TRIGGER texto_depois_da_vaga_append_only
BEFORE UPDATE OR DELETE ON convocacao_textodepoisdavaga
FOR EACH ROW EXECUTE FUNCTION reject_call_mutation();
"""

DESPROTEGER = """
DROP TRIGGER IF EXISTS texto_depois_da_vaga_append_only ON convocacao_textodepoisdavaga;
"""


def proteger(apps, schema_editor):
    if schema_editor.connection.vendor == "postgresql":
        schema_editor.execute(PROTEGER)


def desproteger(apps, schema_editor):
    if schema_editor.connection.vendor == "postgresql":
        schema_editor.execute(DESPROTEGER)


class Migration(migrations.Migration):
    dependencies = [
        ("convocacao", "0014_revisao_do_nao_atendimento"),
        ("processos", "0010_horario_do_contato"),
    ]

    operations = [
        migrations.CreateModel(
            name="TextoDepoisDaVaga",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                ("perfil_id", models.UUIDField()),
                ("texto", models.TextField(blank=True, default="")),
                ("criado_por", models.CharField(max_length=255)),
                ("criado_em", models.DateTimeField()),
                (
                    "edital",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="textos_depois_da_vaga",
                        to="processos.edital",
                    ),
                ),
            ],
            options={
                "indexes": [
                    models.Index(
                        fields=["edital", "perfil_id", "-criado_em"],
                        name="ix_depois_da_vaga_vigente",
                    )
                ],
            },
        ),
        migrations.RunPython(proteger, desproteger),
    ]
