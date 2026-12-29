"""O nome social da conta, e desde quando vale (243, FR-14500, FR-14505).

A coluna que já existia passa a se chamar `nome_civil`, com os valores que tem. `nome` volta como
coluna **calculada**: o social, ou o civil de quem não tem. Nenhuma conta nasce com nome social, e
por isso `nome` devolve a todas o que devolvia (SC-7901).

O histórico é append-only nas duas camadas: o gatilho daqui e o privilégio ausente
(`seguranca/papeis.py::TABELAS_APPEND_ONLY`).
"""

import uuid

import django.db.models.functions.comparison
from django.db import migrations, models

PROTEGER = """
CREATE FUNCTION recusar_alteracao_do_nome_social() RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION 'o histórico do nome social é append-only';
END;
$$ LANGUAGE plpgsql;
CREATE TRIGGER nome_social_registrado_append_only
BEFORE UPDATE OR DELETE ON identidade_nomesocialregistrado
FOR EACH ROW EXECUTE FUNCTION recusar_alteracao_do_nome_social();
"""

DESPROTEGER = """
DROP TRIGGER IF EXISTS nome_social_registrado_append_only ON identidade_nomesocialregistrado;
DROP FUNCTION IF EXISTS recusar_alteracao_do_nome_social();
"""


def proteger(apps, schema_editor):
    if schema_editor.connection.vendor == "postgresql":
        schema_editor.execute(PROTEGER)


def desproteger(apps, schema_editor):
    if schema_editor.connection.vendor == "postgresql":
        schema_editor.execute(DESPROTEGER)


class Migration(migrations.Migration):
    dependencies = [("identidade", "0011_requerimento_assinado")]

    operations = [
        migrations.RenameField("candidateidentity", "nome", "nome_civil"),
        migrations.AddField(
            model_name="candidateidentity",
            name="nome_social",
            field=models.CharField(blank=True, default="", max_length=255),
        ),
        migrations.AddField(
            model_name="candidateidentity",
            name="nome",
            field=models.GeneratedField(
                db_persist=True,
                expression=django.db.models.functions.comparison.Coalesce(
                    django.db.models.functions.comparison.NullIf(
                        models.F("nome_social"), models.Value("")
                    ),
                    models.F("nome_civil"),
                ),
                output_field=models.CharField(max_length=255),
            ),
        ),
        migrations.CreateModel(
            name="NomeSocialRegistrado",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                ("subject", models.CharField(max_length=255)),
                ("nome_social", models.CharField(blank=True, default="", max_length=255)),
                ("responsavel", models.CharField(blank=True, default="", max_length=255)),
                ("registrado_em", models.DateTimeField()),
            ],
            options={
                "indexes": [
                    models.Index(
                        fields=["subject", "registrado_em"], name="identidade__subject_6ee9fc_idx"
                    )
                ]
            },
        ),
        migrations.RunPython(proteger, desproteger),
    ]
