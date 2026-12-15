"""O Modelo de Edital (188): metadados que apontam uma versão publicada.

**O gatilho é a segunda camada contra a exclusão**, como o do modelo de aviso (`avisos/0001`): o
modelo muda e nunca se exclui, e a role de runtime tem `DELETE` porque `provisionar_papeis` só sabe
revogar `UPDATE` e `DELETE` juntos. Sem o gatilho, só o `delete()` do modelo protegeria a linha — e
um `QuerySet.delete()` passa por cima dele.
"""

import uuid

import django.db.models.deletion
import django.db.models.functions.text
from django.db import migrations, models

PROTEGER = """
CREATE FUNCTION rejeitar_exclusao_do_modelo_de_edital() RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION 'modelo de Edital não se exclui: descontinue-o';
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER modelo_de_edital_nao_se_exclui
BEFORE DELETE ON editais_modelodeedital
FOR EACH ROW EXECUTE FUNCTION rejeitar_exclusao_do_modelo_de_edital();
"""

DESPROTEGER = """
DROP TRIGGER IF EXISTS modelo_de_edital_nao_se_exclui ON editais_modelodeedital;
DROP FUNCTION IF EXISTS rejeitar_exclusao_do_modelo_de_edital();
"""


def _proteger(apps, schema_editor):
    # Só no PostgreSQL: o SQLite da suíte sem variável não conhece `plpgsql`, e o gatilho é
    # garantia que aquele modo nunca teve (CLAUDE.md, a suíte em SQLite).
    if schema_editor.connection.vendor == "postgresql":
        schema_editor.execute(PROTEGER)


def _desproteger(apps, schema_editor):
    if schema_editor.connection.vendor == "postgresql":
        schema_editor.execute(DESPROTEGER)


class Migration(migrations.Migration):
    dependencies = [
        ("editais", "0036_eventos_da_publicacao_propria"),
        ("publicacoes", "0012_imutabilidade_da_homologacao"),
    ]

    operations = [
        migrations.CreateModel(
            name="ModeloDeEdital",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                ("nome", models.CharField(max_length=120)),
                ("finalidade", models.CharField(max_length=600)),
                (
                    "categoria",
                    models.CharField(
                        choices=[
                            ("ESTUDANTES", "Estudantes"),
                            ("BOLSISTAS", "Bolsistas"),
                            ("TUTORES", "Tutores"),
                            ("PROFISSIONAIS", "Profissionais e servidores"),
                            ("OUTRAS", "Outras seleções"),
                        ],
                        max_length=20,
                    ),
                ),
                (
                    "situacao",
                    models.CharField(
                        choices=[("DISPONIVEL", "Disponível"), ("DESCONTINUADO", "Descontinuado")],
                        default="DISPONIVEL",
                        max_length=20,
                    ),
                ),
                ("revision", models.PositiveIntegerField(default=1)),
                ("criado_por", models.CharField(max_length=255)),
                ("criado_em", models.DateTimeField()),
                ("alterado_por", models.CharField(blank=True, default="", max_length=255)),
                ("alterado_em", models.DateTimeField(blank=True, null=True)),
                (
                    "versao",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="+",
                        to="publicacoes.versaoconsolidada",
                    ),
                ),
            ],
            options={
                "constraints": [
                    models.UniqueConstraint(
                        django.db.models.functions.text.Lower("nome"),
                        name="uq_modelo_de_edital_nome",
                    ),
                    models.CheckConstraint(
                        condition=models.Q(("nome", ""), _negated=True),
                        name="ck_modelo_de_edital_nome_nao_vazio",
                    ),
                ],
            },
        ),
        migrations.RunPython(_proteger, _desproteger),
    ]
