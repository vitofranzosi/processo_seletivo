"""O início e as prorrogações da validade do processo seletivo (187, FR-8934).

Só cria: duas tabelas append-only, nenhuma coluna em tabela existente, nenhuma linha percorrida. A
proteção são as três camadas de sempre — `save`/`delete` recusados no modelo, o gatilho daqui e o
privilégio que o provisionamento retira (`seguranca/papeis.py`). O gatilho reaproveita a função que
a
`0005` criou para a publicação das inscrições: recusar `UPDATE` e `DELETE` não depende da tabela.
"""

import uuid

import django.db.models.deletion
from django.db import migrations, models

TABELAS = ("divulgacao_iniciodavalidade", "divulgacao_prorrogacaodavalidade")


def proteger(apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return
    for tabela in TABELAS:
        schema_editor.execute(
            f"CREATE TRIGGER validade_append_only "
            f"BEFORE UPDATE OR DELETE ON {tabela} "
            f"FOR EACH ROW EXECUTE FUNCTION reject_inscriptions_publication_mutation()"
        )


def retirar_gatilhos(apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return
    for tabela in TABELAS:
        schema_editor.execute(f"DROP TRIGGER IF EXISTS validade_append_only ON {tabela}")


class Migration(migrations.Migration):
    dependencies = [
        ("divulgacao", "0008_publicacao_da_etapa"),
        ("processos", "0006_validade"),
        ("publicacoes", "0012_imutabilidade_da_homologacao"),
    ]

    operations = [
        migrations.CreateModel(
            name="InicioDaValidade",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                (
                    "fundamento",
                    models.CharField(
                        choices=[
                            ("PUBLICACAO", "Resultado definitivo publicado"),
                            ("ATO_EXTERNO", "Ato externo"),
                        ],
                        max_length=20,
                    ),
                ),
                (
                    "ato_externo_identificacao",
                    models.CharField(blank=True, default="", max_length=255),
                ),
                (
                    "ato_externo_referencia",
                    models.CharField(blank=True, default="", max_length=500),
                ),
                ("data_do_inicio", models.DateField()),
                ("motivo", models.TextField(blank=True, default="")),
                ("registrado_por", models.CharField(max_length=255)),
                ("registrado_em", models.DateTimeField()),
                (
                    "anterior",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="sucessoras",
                        to="divulgacao.iniciodavalidade",
                    ),
                ),
                (
                    "edital",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="inicios_da_validade",
                        to="processos.edital",
                    ),
                ),
                (
                    "publicacao",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="inicios_da_validade",
                        to="divulgacao.publicacaoresultado",
                    ),
                ),
                (
                    "versao",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="inicios_da_validade",
                        to="publicacoes.versaoconsolidada",
                    ),
                ),
            ],
        ),
        migrations.CreateModel(
            name="ProrrogacaoDaValidade",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                ("numero", models.PositiveIntegerField()),
                ("termino_anterior", models.DateField()),
                ("termino_novo", models.DateField()),
                ("motivo", models.TextField()),
                ("conteudo_publico", models.BinaryField()),
                ("conteudo_publico_hash", models.CharField(max_length=64)),
                ("documento", models.BinaryField()),
                ("documento_hash", models.CharField(max_length=64)),
                ("publicado_por", models.CharField(max_length=255)),
                ("publicado_em", models.DateTimeField()),
                ("signatario_id", models.UUIDField()),
                ("signatario_nome", models.CharField(max_length=255)),
                ("signatario_cargo", models.CharField(max_length=255)),
                (
                    "signatario_ato_de_nomeacao",
                    models.CharField(blank=True, default="", max_length=255),
                ),
                ("unidade_codigo", models.CharField(blank=True, default="", max_length=100)),
                ("unidade_sigla", models.CharField(blank=True, default="", max_length=30)),
                ("unidade_nome", models.CharField(blank=True, default="", max_length=255)),
                ("unidade_cabecalho", models.JSONField(default=list)),
                ("unidade_local", models.CharField(blank=True, default="", max_length=120)),
                (
                    "edital",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="prorrogacoes_da_validade",
                        to="processos.edital",
                    ),
                ),
                (
                    "inicio",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="prorrogacoes",
                        to="divulgacao.iniciodavalidade",
                    ),
                ),
                (
                    "versao",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="prorrogacoes_da_validade",
                        to="publicacoes.versaoconsolidada",
                    ),
                ),
            ],
        ),
        migrations.AddConstraint(
            model_name="iniciodavalidade",
            constraint=models.UniqueConstraint(
                condition=models.Q(("anterior__isnull", True)),
                fields=("edital",),
                name="uq_inicio_da_validade_raiz",
            ),
        ),
        migrations.AddConstraint(
            model_name="iniciodavalidade",
            constraint=models.UniqueConstraint(
                condition=models.Q(("anterior__isnull", False)),
                fields=("anterior",),
                name="uq_inicio_da_validade_sucessora",
            ),
        ),
        migrations.AddConstraint(
            model_name="iniciodavalidade",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    models.Q(("fundamento", "PUBLICACAO"), ("publicacao__isnull", False)),
                    models.Q(
                        ("fundamento", "ATO_EXTERNO"),
                        ("publicacao__isnull", True),
                        models.Q(("ato_externo_identificacao", ""), _negated=True),
                        models.Q(("ato_externo_referencia", ""), _negated=True),
                    ),
                    _connector="OR",
                ),
                name="ck_inicio_da_validade_fundamento",
            ),
        ),
        migrations.AddConstraint(
            model_name="iniciodavalidade",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    ("anterior__isnull", True),
                    models.Q(("motivo", ""), _negated=True),
                    _connector="OR",
                ),
                name="ck_inicio_da_validade_correcao_com_motivo",
            ),
        ),
        migrations.AddIndex(
            model_name="prorrogacaodavalidade",
            index=models.Index(
                fields=["edital", "publicado_em"], name="divulgacao__edital__6e1e5e_idx"
            ),
        ),
        migrations.AddConstraint(
            model_name="prorrogacaodavalidade",
            constraint=models.UniqueConstraint(
                fields=("edital", "numero"), name="uq_prorrogacao_da_validade_numero"
            ),
        ),
        migrations.AddConstraint(
            model_name="prorrogacaodavalidade",
            constraint=models.CheckConstraint(
                condition=models.Q(("numero__gte", 1)), name="ck_prorrogacao_da_validade_numero"
            ),
        ),
        migrations.AddConstraint(
            model_name="prorrogacaodavalidade",
            constraint=models.CheckConstraint(
                condition=models.Q(("termino_novo__gt", models.F("termino_anterior"))),
                name="ck_prorrogacao_da_validade_adia",
            ),
        ),
        migrations.AddConstraint(
            model_name="prorrogacaodavalidade",
            constraint=models.CheckConstraint(
                condition=models.Q(("motivo", ""), _negated=True),
                name="ck_prorrogacao_da_validade_motivo",
            ),
        ),
        migrations.RunPython(proteger, retirar_gatilhos),
    ]
