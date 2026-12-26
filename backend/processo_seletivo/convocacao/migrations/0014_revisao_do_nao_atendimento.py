"""A revisão do não atendimento (212), append-only como as da `019`.

Reusa `reject_call_mutation()`, da `0001_initial`, e entra em `TABELAS_APPEND_ONLY` na mesma leva.
"""

import uuid

import django.db.models.deletion
from django.db import migrations, models

PROTEGER = """
CREATE TRIGGER revisao_do_nao_atendimento_append_only
BEFORE UPDATE OR DELETE ON convocacao_revisaodonaoatendimento
FOR EACH ROW EXECUTE FUNCTION reject_call_mutation();
"""

DESPROTEGER = """
DROP TRIGGER IF EXISTS revisao_do_nao_atendimento_append_only
ON convocacao_revisaodonaoatendimento;
"""


def proteger(apps, schema_editor):
    if schema_editor.connection.vendor == "postgresql":
        schema_editor.execute(PROTEGER)


def desproteger(apps, schema_editor):
    if schema_editor.connection.vendor == "postgresql":
        schema_editor.execute(DESPROTEGER)


class Migration(migrations.Migration):
    dependencies = [
        ("convocacao", "0013_recebimento_pessoal"),
        ("ocupacao", "0008_negacao_de_efeito"),
    ]

    operations = [
        migrations.AlterModelOptions(
            name="desfechodaconvocacao",
            options={"base_manager_name": "objects"},
        ),
        migrations.CreateModel(
            name="RevisaoDoNaoAtendimento",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                (
                    "decisao",
                    models.CharField(
                        choices=[
                            ("SEM_EFEITO", "Tornado sem efeito"),
                            ("CONFIRMADO", "Confirmado"),
                        ],
                        max_length=12,
                    ),
                ),
                (
                    "hipotese",
                    models.CharField(
                        blank=True,
                        choices=[
                            ("RESPONDEU", "A pessoa tinha respondido"),
                            ("ERRO", "Erro de registro"),
                            ("DECISAO", "Decisão administrativa ou de recurso"),
                        ],
                        default="",
                        max_length=12,
                    ),
                ),
                ("motivo", models.TextField()),
                ("registrada_por", models.CharField(max_length=255)),
                ("registrada_em", models.DateTimeField()),
                (
                    "desfecho",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="revisoes",
                        to="convocacao.desfechodaconvocacao",
                    ),
                ),
                (
                    "efeito",
                    models.OneToOneField(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="revisao",
                        to="ocupacao.efeitodeocupacao",
                    ),
                ),
            ],
            options={
                "constraints": [
                    models.UniqueConstraint(
                        fields=("desfecho", "decisao"), name="uq_revisao_por_decisao"
                    ),
                    models.CheckConstraint(
                        condition=models.Q(("decisao__in", ["SEM_EFEITO", "CONFIRMADO"])),
                        name="ck_revisao_decisao",
                    ),
                    models.CheckConstraint(
                        condition=models.Q(("motivo", ""), _negated=True),
                        name="ck_revisao_com_motivo",
                    ),
                    models.CheckConstraint(
                        condition=models.Q(
                            models.Q(
                                ("decisao", "SEM_EFEITO"),
                                ("efeito__isnull", False),
                                ("hipotese__in", ["RESPONDEU", "ERRO", "DECISAO"]),
                            ),
                            models.Q(
                                ("decisao", "CONFIRMADO"),
                                ("efeito__isnull", True),
                                ("hipotese", ""),
                            ),
                            _connector="OR",
                        ),
                        name="ck_revisao_sem_efeito_nega_o_efeito",
                    ),
                ],
            },
        ),
        migrations.RunPython(proteger, desproteger),
    ]
