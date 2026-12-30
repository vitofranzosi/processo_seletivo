"""O serviço de IA institucional (252): a chave cifrada, a conferência, a configuração e o estado.

Só a configuração é append-only, com as duas travas de sempre: o gatilho daqui e o privilégio
ausente, pela entrada em `seguranca/papeis.py::TABELAS_APPEND_ONLY`. A chave precisa poder ser
apagada.
"""

import uuid

import django.db.models.deletion
from django.db import migrations, models

TABELA = "ia_configuracaodoservico"
GATILHO = "configuracao_de_ia_append_only"

FUNCAO = """
CREATE OR REPLACE FUNCTION reject_ai_service_configuration_mutation() RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION 'AI service configuration records are append-only';
END;
$$ LANGUAGE plpgsql;
"""


def proteger(apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return
    schema_editor.execute(FUNCAO)
    schema_editor.execute(
        f"CREATE TRIGGER {GATILHO} BEFORE UPDATE OR DELETE ON {TABELA} "
        "FOR EACH ROW EXECUTE FUNCTION reject_ai_service_configuration_mutation();"
    )


def desproteger(apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return
    schema_editor.execute(f"DROP TRIGGER IF EXISTS {GATILHO} ON {TABELA};")
    schema_editor.execute("DROP FUNCTION IF EXISTS reject_ai_service_configuration_mutation();")


class Migration(migrations.Migration):
    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="ConfiguracaoDoServico",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                ("ordem", models.PositiveIntegerField(unique=True)),
                ("operacao", models.CharField(max_length=32)),
                ("endereco", models.CharField(max_length=500)),
                ("modelo", models.CharField(max_length=200)),
                ("instalacoes", models.JSONField(default=list)),
                ("respondeu_como", models.JSONField(default=list)),
                ("contexto", models.PositiveIntegerField()),
                ("raciocinio", models.CharField(blank=True, max_length=16)),
                ("tokenizer", models.CharField(blank=True, max_length=64)),
                ("proporcao", models.FloatField(default=0)),
                ("por_chamada", models.PositiveIntegerField(default=0)),
                ("espera", models.PositiveSmallIntegerField()),
                ("simultaneas", models.PositiveSmallIntegerField()),
                ("itens", models.JSONField(default=dict)),
                ("conferida_em", models.DateTimeField()),
                ("conferida_por", models.CharField(max_length=255)),
                ("confirmacao", models.TextField(blank=True)),
                ("motivo", models.TextField()),
                ("autor", models.CharField(max_length=255)),
                ("criado_em", models.DateTimeField()),
            ],
            options={
                "ordering": ("ordem",),
            },
        ),
        migrations.CreateModel(
            name="ChaveDoServico",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                ("endereco", models.CharField(max_length=500)),
                ("cifrada", models.TextField(blank=True)),
                ("autor", models.CharField(max_length=255)),
                ("criada_em", models.DateTimeField()),
                ("apagada_em", models.DateTimeField(blank=True, null=True)),
            ],
            options={
                "constraints": [
                    models.CheckConstraint(
                        condition=models.Q(
                            models.Q(
                                ("apagada_em__isnull", True),
                                models.Q(("cifrada", ""), _negated=True),
                            ),
                            models.Q(("apagada_em__isnull", False), ("cifrada", "")),
                            _connector="OR",
                        ),
                        name="ck_chave_de_ia_apagada_sem_valor",
                    )
                ],
            },
        ),
        migrations.CreateModel(
            name="ConferenciaDoServico",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                ("modelo", models.CharField(max_length=200)),
                ("estado", models.CharField(default="EM_CURSO", max_length=16)),
                ("oferta", models.JSONField(default=dict)),
                ("andamento", models.JSONField(default=dict)),
                ("itens", models.JSONField(default=dict)),
                ("falha", models.CharField(blank=True, max_length=32)),
                ("autor", models.CharField(max_length=255)),
                ("criada_em", models.DateTimeField()),
                ("concluida_em", models.DateTimeField(blank=True, null=True)),
                (
                    "chave",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="+",
                        to="ia.chavedoservico",
                    ),
                ),
            ],
        ),
        migrations.CreateModel(
            name="EstadoDoServico",
            fields=[
                (
                    "configuracao",
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.PROTECT,
                        primary_key=True,
                        related_name="estado",
                        serialize=False,
                        to="ia.configuracaodoservico",
                    ),
                ),
                ("suspenso_em", models.DateTimeField(blank=True, null=True)),
                ("instalacao_estranha", models.CharField(blank=True, max_length=128)),
                ("falha", models.CharField(blank=True, max_length=32)),
                ("falha_em", models.DateTimeField(blank=True, null=True)),
            ],
        ),
        migrations.AddField(
            model_name="configuracaodoservico",
            name="chave",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name="+",
                to="ia.chavedoservico",
            ),
        ),
        migrations.AddConstraint(
            model_name="configuracaodoservico",
            constraint=models.CheckConstraint(
                condition=models.Q(("motivo__regex", "^\\s*$"), _negated=True),
                name="ck_config_de_ia_motivo_preenchido",
            ),
        ),
        migrations.AddConstraint(
            model_name="configuracaodoservico",
            constraint=models.CheckConstraint(
                condition=models.Q(("ordem__gte", 1)), name="ck_config_de_ia_ordem"
            ),
        ),
        migrations.AddConstraint(
            model_name="configuracaodoservico",
            constraint=models.CheckConstraint(
                condition=models.Q(("espera__gte", 10), ("espera__lte", 110)),
                name="ck_config_de_ia_espera",
            ),
        ),
        migrations.AddConstraint(
            model_name="configuracaodoservico",
            constraint=models.CheckConstraint(
                condition=models.Q(("simultaneas__gte", 1), ("simultaneas__lte", 3)),
                name="ck_config_de_ia_simultaneas",
            ),
        ),
        migrations.RunPython(proteger, desproteger),
    ]
