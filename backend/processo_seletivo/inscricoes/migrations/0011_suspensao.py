"""A suspensão e a retomada das inscrições (194, FR-9600, FR-9602, FR-9610, FR-9683, T-002).

Só cria: duas tabelas novas, nenhuma coluna em tabela existente, nenhuma linha percorrida.

- **Append-only nas três camadas**: `save`/`delete` recusados no modelo, os gatilhos daqui e o
  privilégio que o provisionamento retira (`seguranca/papeis.py`).
- **Uma suspensão aberta por Edital, no banco** (FR-9602): o gatilho `BEFORE INSERT` recusa a
  suspensão de um Edital que já tem suspensão sem retomada. A trava do Processo no comando é a
  primeira guarda; esta é a que vale para quem contornar a aplicação. Não cabe em constraint
  declarativa, porque depende da tabela da retomada.
- **Uma retomada por suspensão** é o `OneToOne`, que o Django já declara.
- **O motivo de 10 a 1.000 caracteres** (FR-9603), contados sem os espaços das pontas, como a tela
  os conta.
"""

import uuid

import django.db.models.deletion
from django.db import migrations, models

GATILHOS = """
CREATE OR REPLACE FUNCTION recusar_alteracao_da_suspensao() RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION 'a suspensão e a retomada das inscrições são append-only';
END;
$$ LANGUAGE plpgsql;
CREATE TRIGGER suspensao_append_only
BEFORE UPDATE OR DELETE ON inscricoes_suspensaodasinscricoes
FOR EACH ROW EXECUTE FUNCTION recusar_alteracao_da_suspensao();
CREATE TRIGGER retomada_append_only
BEFORE UPDATE OR DELETE ON inscricoes_retomadadasinscricoes
FOR EACH ROW EXECUTE FUNCTION recusar_alteracao_da_suspensao();

CREATE OR REPLACE FUNCTION recusar_segunda_suspensao_aberta() RETURNS trigger AS $$
BEGIN
    IF EXISTS (
        SELECT 1
          FROM inscricoes_suspensaodasinscricoes AS s
          LEFT JOIN inscricoes_retomadadasinscricoes AS r ON r.suspensao_id = s.id
         WHERE s.edital_id = NEW.edital_id AND r.id IS NULL
    ) THEN
        RAISE EXCEPTION 'o Edital já tem suspensão das inscrições sem retomada'
            USING ERRCODE = 'unique_violation';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;
CREATE TRIGGER suspensao_aberta_unica
BEFORE INSERT ON inscricoes_suspensaodasinscricoes
FOR EACH ROW EXECUTE FUNCTION recusar_segunda_suspensao_aberta();

ALTER TABLE inscricoes_suspensaodasinscricoes
    ADD CONSTRAINT ck_suspensao_motivo
    CHECK (char_length(btrim(motivo)) BETWEEN 10 AND 1000);
ALTER TABLE inscricoes_retomadadasinscricoes
    ADD CONSTRAINT ck_retomada_motivo
    CHECK (char_length(btrim(motivo)) BETWEEN 10 AND 1000);
"""


def proteger(apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return
    schema_editor.execute(GATILHOS)


def desproteger(apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return
    schema_editor.execute(
        "ALTER TABLE inscricoes_retomadadasinscricoes "
        "DROP CONSTRAINT IF EXISTS ck_retomada_motivo; "
        "ALTER TABLE inscricoes_suspensaodasinscricoes "
        "DROP CONSTRAINT IF EXISTS ck_suspensao_motivo; "
        "DROP TRIGGER IF EXISTS suspensao_aberta_unica ON inscricoes_suspensaodasinscricoes; "
        "DROP FUNCTION IF EXISTS recusar_segunda_suspensao_aberta(); "
        "DROP TRIGGER IF EXISTS retomada_append_only ON inscricoes_retomadadasinscricoes; "
        "DROP TRIGGER IF EXISTS suspensao_append_only ON inscricoes_suspensaodasinscricoes; "
        "DROP FUNCTION IF EXISTS recusar_alteracao_da_suspensao();"
    )


class Migration(migrations.Migration):
    dependencies = [
        ("inscricoes", "0010_cancelamento"),
        ("processos", "0006_validade"),
        ("publicacoes", "0012_imutabilidade_da_homologacao"),
    ]

    operations = [
        migrations.CreateModel(
            name="SuspensaoDasInscricoes",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                ("desde", models.DateTimeField()),
                ("motivo", models.TextField()),
                ("conteudo_publico", models.BinaryField()),
                ("conteudo_publico_hash", models.CharField(max_length=64)),
                ("documento", models.BinaryField()),
                ("documento_hash", models.CharField(max_length=64)),
                ("rascunhos_alcancados", models.PositiveIntegerField()),
                ("avisos_criados", models.PositiveIntegerField()),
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
                ("numero", models.PositiveIntegerField()),
                ("inicio_publicado", models.DateTimeField(blank=True, null=True)),
                ("termino_publicado", models.DateTimeField(blank=True, null=True)),
                ("inscricoes_alcancadas", models.PositiveIntegerField()),
                (
                    "edital",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="suspensoes_das_inscricoes",
                        to="processos.edital",
                    ),
                ),
                (
                    "versao_vigente",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="+",
                        to="publicacoes.versaoconsolidada",
                    ),
                ),
            ],
        ),
        migrations.CreateModel(
            name="RetomadaDasInscricoes",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                ("desde", models.DateTimeField()),
                ("motivo", models.TextField()),
                ("conteudo_publico", models.BinaryField()),
                ("conteudo_publico_hash", models.CharField(max_length=64)),
                ("documento", models.BinaryField()),
                ("documento_hash", models.CharField(max_length=64)),
                ("rascunhos_alcancados", models.PositiveIntegerField()),
                ("avisos_criados", models.PositiveIntegerField()),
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
                ("termino_que_vale", models.DateTimeField(blank=True, null=True)),
                (
                    "retificacao_citada",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="+",
                        to="publicacoes.retificacao",
                    ),
                ),
                (
                    "versao_vigente",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="+",
                        to="publicacoes.versaoconsolidada",
                    ),
                ),
                (
                    "suspensao",
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="retomada",
                        to="inscricoes.suspensaodasinscricoes",
                    ),
                ),
            ],
            options={
                "abstract": False,
            },
        ),
        migrations.AddIndex(
            model_name="suspensaodasinscricoes",
            index=models.Index(fields=["edital", "desde"], name="inscricoes__edital__926c9f_idx"),
        ),
        migrations.AddConstraint(
            model_name="suspensaodasinscricoes",
            constraint=models.UniqueConstraint(
                fields=("edital", "numero"), name="uq_suspensao_das_inscricoes_numero"
            ),
        ),
        migrations.AddConstraint(
            model_name="suspensaodasinscricoes",
            constraint=models.CheckConstraint(
                condition=models.Q(("numero__gte", 1)), name="ck_suspensao_das_inscricoes_numero"
            ),
        ),
        migrations.RunPython(proteger, desproteger),
    ]
