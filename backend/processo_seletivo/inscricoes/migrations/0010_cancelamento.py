"""O cancelamento da inscrição pela titular (190, FR-9204 a FR-9208).

Três mudanças de esquema e três de gatilho, e cada uma fecha uma porta que a anterior abriria.

**O estado e a unicidade.** `CANCELADA` entra como terceiro valor, e a unicidade por identidade,
Edital e Perfil passa a valer entre as não canceladas: refazer a inscrição no mesmo Perfil é o
motivo da feature. O CHECK do estado enviado passa a exigir o mesmo da cancelada, que foi enviada
antes.

**O ato.** `CancelamentoDaInscricao` nasce append-only: gatilho aqui e privilégio ausente no
provisionamento (`TABELAS_APPEND_ONLY`).

**O gatilho da Inscrição é refeito, e não afrouxado.** Até aqui ele recusava toda escrita em
`SUBMETIDA`. Agora alcança também a `CANCELADA` (que não muda mais) e admite **uma** escrita na
enviada: a transição para `CANCELADA` em forma exata — status e `revision + 1`, e nada mais — com o
ato já gravado. É o molde da reabertura da Avaliação (`avaliacoes/0004`), com uma diferença
deliberada: lá as colunas são enumeradas, e a `avaliacoes/0005` precisou refazer a função quando uma
coluna nasceu. Aqui a comparação é **da linha inteira** contra a cópia esperada, de modo que coluna
acrescentada depois já nasce protegida, sem lembrar deste arquivo.

**O gatilho dos documentos** passa a recusar também na Inscrição-mãe cancelada: os documentos ficam
como foram enviados (FR-9206).

**Nada aqui importa `processo_seletivo`**: os estados vão copiados (ver `requerimentos/0002`).
"""

import uuid

import django.db.models.deletion
from django.db import migrations, models

# Copiados de `Inscricao.Status`, e **não** importados.
SUBMETIDA = "SUBMETIDA"
CANCELADA = "CANCELADA"

PROTEGER = f"""
CREATE OR REPLACE FUNCTION reject_submitted_enrollment_mutation() RETURNS trigger AS $$
DECLARE
    esperado inscricoes_inscricao;
BEGIN
    IF TG_OP = 'UPDATE' AND OLD.status = '{SUBMETIDA}' AND NEW.status = '{CANCELADA}' THEN
        esperado := OLD;
        esperado.status := '{CANCELADA}';
        esperado.revision := OLD.revision + 1;
        IF NEW IS NOT DISTINCT FROM esperado AND EXISTS (
            SELECT 1 FROM inscricoes_cancelamentodainscricao WHERE inscricao_id = NEW.id
        ) THEN
            RETURN NEW;
        END IF;
    END IF;
    RAISE EXCEPTION 'submitted enrollments are immutable';
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS inscricao_enviada_imutavel ON inscricoes_inscricao;
CREATE TRIGGER inscricao_enviada_imutavel
BEFORE UPDATE OR DELETE ON inscricoes_inscricao
FOR EACH ROW WHEN (OLD.status IN ('{SUBMETIDA}', '{CANCELADA}'))
EXECUTE FUNCTION reject_submitted_enrollment_mutation();

CREATE OR REPLACE FUNCTION reject_submitted_document_mutation() RETURNS trigger AS $$
DECLARE
    parent_status text;
BEGIN
    -- `OLD` e `NEW` separados: mover um documento de uma inscrição para outra toca as duas.
    IF TG_OP IN ('UPDATE', 'DELETE') THEN
        SELECT status INTO parent_status
        FROM inscricoes_inscricao WHERE id = OLD.inscricao_id FOR SHARE;
        IF parent_status IN ('{SUBMETIDA}', '{CANCELADA}') THEN
            RAISE EXCEPTION 'documents of a submitted enrollment are immutable';
        END IF;
    END IF;
    IF TG_OP IN ('INSERT', 'UPDATE') THEN
        SELECT status INTO parent_status
        FROM inscricoes_inscricao WHERE id = NEW.inscricao_id FOR SHARE;
        IF parent_status IN ('{SUBMETIDA}', '{CANCELADA}') THEN
            RAISE EXCEPTION 'documents of a submitted enrollment are immutable';
        END IF;
    END IF;
    -- Numa trigger BEFORE, devolver OLD num UPDATE descartaria a alteração em silêncio.
    IF TG_OP = 'DELETE' THEN
        RETURN OLD;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE FUNCTION reject_enrollment_cancellation_mutation() RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION 'enrollment cancellations are append-only';
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER cancelamento_da_inscricao_append_only
BEFORE UPDATE OR DELETE ON inscricoes_cancelamentodainscricao
FOR EACH ROW EXECUTE FUNCTION reject_enrollment_cancellation_mutation();
"""

# Volta ao que a `0007` instalou: a função dos documentos e o gatilho da Inscrição só com
# `SUBMETIDA`. A função da Inscrição é recriada na forma antiga, sem a transição.
DESPROTEGER = f"""
DROP TRIGGER IF EXISTS cancelamento_da_inscricao_append_only ON inscricoes_cancelamentodainscricao;
DROP FUNCTION IF EXISTS reject_enrollment_cancellation_mutation();

CREATE OR REPLACE FUNCTION reject_submitted_enrollment_mutation() RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION 'submitted enrollments are immutable';
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS inscricao_enviada_imutavel ON inscricoes_inscricao;
CREATE TRIGGER inscricao_enviada_imutavel
BEFORE UPDATE OR DELETE ON inscricoes_inscricao
FOR EACH ROW WHEN (OLD.status = '{SUBMETIDA}')
EXECUTE FUNCTION reject_submitted_enrollment_mutation();

CREATE OR REPLACE FUNCTION reject_submitted_document_mutation() RETURNS trigger AS $$
DECLARE
    parent_status text;
BEGIN
    IF TG_OP IN ('UPDATE', 'DELETE') THEN
        SELECT status INTO parent_status
        FROM inscricoes_inscricao WHERE id = OLD.inscricao_id FOR SHARE;
        IF parent_status = '{SUBMETIDA}' THEN
            RAISE EXCEPTION 'documents of a submitted enrollment are immutable';
        END IF;
    END IF;
    IF TG_OP IN ('INSERT', 'UPDATE') THEN
        SELECT status INTO parent_status
        FROM inscricoes_inscricao WHERE id = NEW.inscricao_id FOR SHARE;
        IF parent_status = '{SUBMETIDA}' THEN
            RAISE EXCEPTION 'documents of a submitted enrollment are immutable';
        END IF;
    END IF;
    IF TG_OP = 'DELETE' THEN
        RETURN OLD;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;
"""


def proteger(apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return
    schema_editor.execute(PROTEGER)


def desproteger(apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return
    schema_editor.execute(DESPROTEGER)


class Migration(migrations.Migration):
    dependencies = [
        ("inscricoes", "0009_data_nascimento"),
        ("processos", "0005_escopo_imutavel"),
        ("publicacoes", "0012_imutabilidade_da_homologacao"),
    ]

    operations = [
        migrations.CreateModel(
            name="CancelamentoDaInscricao",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                ("identity_subject", models.CharField(max_length=255)),
                ("cancelada_em", models.DateTimeField()),
                (
                    "motivo",
                    models.CharField(
                        choices=[
                            ("PERFIL_ERRADO", "Escolhi o perfil errado"),
                            ("CORRIGIR_DADOS", "Preciso corrigir dados"),
                            ("DESISTENCIA", "Desisti de participar"),
                            ("NAO_INFORMADO", "Prefiro não informar"),
                        ],
                        max_length=20,
                    ),
                ),
                ("desafio_id", models.UUIDField()),
            ],
        ),
        migrations.RemoveConstraint(
            model_name="inscricao",
            name="uq_inscricao_identidade_edital_perfil",
        ),
        migrations.RemoveConstraint(
            model_name="inscricao",
            name="ck_inscricao_submetida_completa",
        ),
        migrations.AlterField(
            model_name="inscricao",
            name="status",
            field=models.CharField(
                choices=[
                    ("RASCUNHO", "Rascunho"),
                    ("SUBMETIDA", "Submetida"),
                    ("CANCELADA", "Cancelada"),
                ],
                default="RASCUNHO",
                max_length=20,
            ),
        ),
        migrations.AddConstraint(
            model_name="inscricao",
            constraint=models.UniqueConstraint(
                condition=models.Q(("status", "CANCELADA"), _negated=True),
                fields=("identity_subject", "edital", "profile_id"),
                name="uq_inscricao_identidade_edital_perfil",
            ),
        ),
        migrations.AddConstraint(
            model_name="inscricao",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    ("status", "RASCUNHO"),
                    models.Q(
                        ("declaracoes_aceitas_em__isnull", False),
                        ("status__in", ["SUBMETIDA", "CANCELADA"]),
                        ("submitted_at__isnull", False),
                        ("versao_aceita__isnull", False),
                        models.Q(("protocolo", ""), _negated=True),
                    ),
                    _connector="OR",
                ),
                name="ck_inscricao_submetida_completa",
            ),
        ),
        migrations.AddField(
            model_name="cancelamentodainscricao",
            name="inscricao",
            field=models.OneToOneField(
                on_delete=django.db.models.deletion.PROTECT,
                related_name="cancelamento",
                to="inscricoes.inscricao",
            ),
        ),
        migrations.AddField(
            model_name="cancelamentodainscricao",
            name="versao_vigente",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name="+",
                to="publicacoes.versaoconsolidada",
            ),
        ),
        migrations.RunPython(proteger, desproteger),
    ]
