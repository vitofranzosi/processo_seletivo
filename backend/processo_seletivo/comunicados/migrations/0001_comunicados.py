"""Os comunicados do Edital (192, FR-9435, FR-9445, T-002).

Só cria: duas tabelas novas, nenhuma coluna em tabela existente, nenhuma linha percorrida.

- **O comunicado é append-only nas três camadas**: `save`/`delete` recusados no modelo, o gatilho
  daqui e o privilégio que o provisionamento retira (`seguranca/papeis.py`). O rascunho é mutável e
  não é dado normativo: fica fora das três.
- **O alvo do sem efeito é do mesmo Edital no banco**, e não só no serviço: `UNIQUE (edital_id, id)`
  e a FK composta `(edital_id, torna_sem_efeito_id)`, que o Django não declara. A FK simples do
  modelo continua — ela é o que o ORM lê; a composta é a invariante.
"""

import uuid

import django.db.models.deletion
from django.db import migrations, models

GATILHO = """
CREATE OR REPLACE FUNCTION recusar_alteracao_de_comunicado() RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION 'comunicados do Edital são append-only';
END;
$$ LANGUAGE plpgsql;
CREATE TRIGGER comunicado_append_only
BEFORE UPDATE OR DELETE ON comunicados_comunicado
FOR EACH ROW EXECUTE FUNCTION recusar_alteracao_de_comunicado();
"""

ALVO_DO_MESMO_EDITAL = """
ALTER TABLE comunicados_comunicado
    ADD CONSTRAINT uq_comunicado_edital_id UNIQUE (edital_id, id);
ALTER TABLE comunicados_comunicado
    ADD CONSTRAINT fk_comunicado_alvo_do_mesmo_edital
    FOREIGN KEY (edital_id, torna_sem_efeito_id)
    REFERENCES comunicados_comunicado (edital_id, id);
"""


def proteger(apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return
    schema_editor.execute(GATILHO)
    schema_editor.execute(ALVO_DO_MESMO_EDITAL)


def desproteger(apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return
    schema_editor.execute(
        "ALTER TABLE comunicados_comunicado "
        "DROP CONSTRAINT IF EXISTS fk_comunicado_alvo_do_mesmo_edital; "
        "ALTER TABLE comunicados_comunicado DROP CONSTRAINT IF EXISTS uq_comunicado_edital_id; "
        "DROP TRIGGER IF EXISTS comunicado_append_only ON comunicados_comunicado; "
        "DROP FUNCTION IF EXISTS recusar_alteracao_de_comunicado();"
    )


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        ("processos", "0006_validade"),
    ]

    operations = [
        migrations.CreateModel(
            name="Comunicado",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                ("numero", models.PositiveIntegerField()),
                ("titulo", models.CharField(max_length=150)),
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
                ("declaracao", models.TextField()),
                ("motivo_do_sem_efeito", models.TextField(blank=True, default="")),
                ("so_sem_efeito", models.BooleanField(default=False)),
                ("processo_encerrado", models.BooleanField(default=False)),
                (
                    "edital",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="comunicados",
                        to="processos.edital",
                    ),
                ),
                (
                    "torna_sem_efeito",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="atos_que_o_tornam_sem_efeito",
                        to="comunicados.comunicado",
                    ),
                ),
            ],
        ),
        migrations.CreateModel(
            name="RascunhoDeComunicado",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                ("titulo", models.TextField(blank=True, default="")),
                ("texto", models.TextField(blank=True, default="")),
                ("autoridade_id", models.UUIDField(blank=True, null=True)),
                ("motivo_do_sem_efeito", models.TextField(blank=True, default="")),
                ("revisao", models.PositiveIntegerField(default=1)),
                (
                    "situacao",
                    models.CharField(
                        choices=[("RASCUNHO", "Rascunho"), ("DESCARTADO", "Descartado")],
                        default="RASCUNHO",
                        max_length=12,
                    ),
                ),
                ("criado_por", models.CharField(max_length=255)),
                ("criado_em", models.DateTimeField()),
                ("alterado_por", models.CharField(max_length=255)),
                ("alterado_em", models.DateTimeField()),
                ("descartado_por", models.CharField(blank=True, default="", max_length=255)),
                ("descartado_em", models.DateTimeField(blank=True, null=True)),
                (
                    "alvo",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="rascunhos_de_substituto",
                        to="comunicados.comunicado",
                    ),
                ),
                (
                    "edital",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="rascunhos_de_comunicado",
                        to="processos.edital",
                    ),
                ),
                (
                    "publicado_como",
                    models.OneToOneField(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="rascunho",
                        to="comunicados.comunicado",
                    ),
                ),
            ],
        ),
        migrations.AddIndex(
            model_name="comunicado",
            index=models.Index(
                fields=["edital", "publicado_em"], name="comunicados_edital__edd94e_idx"
            ),
        ),
        migrations.AddConstraint(
            model_name="comunicado",
            constraint=models.UniqueConstraint(
                fields=("edital", "numero"), name="uq_comunicado_numero"
            ),
        ),
        migrations.AddConstraint(
            model_name="comunicado",
            constraint=models.CheckConstraint(
                condition=models.Q(("numero__gte", 1)), name="ck_comunicado_numero"
            ),
        ),
        migrations.AddConstraint(
            model_name="comunicado",
            constraint=models.UniqueConstraint(
                condition=models.Q(("torna_sem_efeito__isnull", False)),
                fields=("torna_sem_efeito",),
                name="uq_comunicado_torna_sem_efeito",
            ),
        ),
        migrations.AddConstraint(
            model_name="comunicado",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    models.Q(("motivo_do_sem_efeito", ""), ("torna_sem_efeito__isnull", True)),
                    models.Q(
                        ("torna_sem_efeito__isnull", False),
                        models.Q(("motivo_do_sem_efeito", ""), _negated=True),
                    ),
                    _connector="OR",
                ),
                name="ck_comunicado_motivo",
            ),
        ),
        migrations.AddConstraint(
            model_name="comunicado",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    ("so_sem_efeito", False), ("torna_sem_efeito__isnull", False), _connector="OR"
                ),
                name="ck_comunicado_so_sem_efeito",
            ),
        ),
        migrations.AddConstraint(
            model_name="comunicado",
            constraint=models.CheckConstraint(
                condition=models.Q(("declaracao", ""), _negated=True),
                name="ck_comunicado_declaracao",
            ),
        ),
        migrations.AddIndex(
            model_name="rascunhodecomunicado",
            index=models.Index(
                fields=["edital", "situacao"], name="comunicados_edital__a48c33_idx"
            ),
        ),
        migrations.AddConstraint(
            model_name="rascunhodecomunicado",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    models.Q(("alvo__isnull", True), ("motivo_do_sem_efeito", "")),
                    models.Q(
                        ("alvo__isnull", False),
                        models.Q(("motivo_do_sem_efeito", ""), _negated=True),
                    ),
                    _connector="OR",
                ),
                name="ck_rascunho_motivo",
            ),
        ),
        migrations.AddConstraint(
            model_name="rascunhodecomunicado",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    models.Q(("descartado_em__isnull", False), ("situacao", "DESCARTADO")),
                    models.Q(
                        models.Q(("situacao", "DESCARTADO"), _negated=True),
                        ("descartado_em__isnull", True),
                    ),
                    _connector="OR",
                ),
                name="ck_rascunho_descarte",
            ),
        ),
        migrations.AddConstraint(
            model_name="rascunhodecomunicado",
            constraint=models.CheckConstraint(
                condition=models.Q(("revisao__gte", 1)), name="ck_rascunho_revisao"
            ),
        ),
        migrations.RunPython(proteger, desproteger),
    ]
