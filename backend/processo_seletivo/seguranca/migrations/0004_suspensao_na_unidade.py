"""A suspensão na unidade e a reversão dela, append-only nas duas camadas (249, `D-006`).

Duas tabelas novas, e nenhuma linha existente tocada. Entram em
`seguranca/papeis.py::TABELAS_APPEND_ONLY`, levando o total de 100 para 102: numa base já
provisionada é preciso rodar o comando de novo depois desta migration.
"""

import uuid

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models

PROTEGER = """
CREATE TRIGGER suspensao_na_unidade_append_only
BEFORE UPDATE OR DELETE ON seguranca_suspensaonaunidade
FOR EACH ROW EXECUTE FUNCTION rejeitar_mutacao_do_acesso();

CREATE TRIGGER reversao_de_suspensao_na_unidade_append_only
BEFORE UPDATE OR DELETE ON seguranca_reversaodesuspensaonaunidade
FOR EACH ROW EXECUTE FUNCTION rejeitar_mutacao_do_acesso();
"""

DESPROTEGER = """
DROP TRIGGER IF EXISTS reversao_de_suspensao_na_unidade_append_only
    ON seguranca_reversaodesuspensaonaunidade;
DROP TRIGGER IF EXISTS suspensao_na_unidade_append_only ON seguranca_suspensaonaunidade;
"""


def proteger(apps, schema_editor):
    if schema_editor.connection.vendor == "postgresql":
        schema_editor.execute(PROTEGER)


def desproteger(apps, schema_editor):
    if schema_editor.connection.vendor == "postgresql":
        schema_editor.execute(DESPROTEGER)


class Migration(migrations.Migration):
    dependencies = [
        ("seguranca", "0003_reserva_de_tentativa_institucional"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="SuspensaoNaUnidade",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                ("escopo", models.CharField(max_length=100)),
                ("suspensa_em", models.DateTimeField()),
                ("suspensa_por", models.CharField(max_length=255)),
                ("motivo", models.TextField()),
                (
                    "pessoa",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="suspensoes_na_unidade",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
        ),
        migrations.CreateModel(
            name="ReversaoDeSuspensaoNaUnidade",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                ("revertida_em", models.DateTimeField()),
                ("revertida_por", models.CharField(max_length=255)),
                ("motivo", models.TextField()),
                (
                    "suspensao",
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="reversao",
                        to="seguranca.suspensaonaunidade",
                    ),
                ),
            ],
            options={
                "abstract": False,
            },
        ),
        migrations.AddIndex(
            model_name="suspensaonaunidade",
            index=models.Index(fields=["pessoa", "escopo"], name="suspensao_na_unidade"),
        ),
        migrations.RunPython(proteger, desproteger),
    ]
