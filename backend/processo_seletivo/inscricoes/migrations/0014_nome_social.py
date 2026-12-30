"""`nome` da Inscrição passa a ser como a pessoa é tratada (243, FR-14502).

O que a pessoa declarou no envio continua onde estava, com outro nome de coluna: `nome_civil`.
`nome` volta calculado — o social, ou o civil de quem não tem.

**O gatilho da enviada admite mais uma escrita, e em forma exata**: só `nome_social` muda, e só
para o valor que a conta da pessoa tem. É o molde da transição de cancelamento (`0010`): a linha
inteira é comparada com a cópia esperada, e coluna acrescentada depois já nasce protegida. O que se
declarou, o protocolo e o instante continuam sem poder mudar.

**A coluna calculada fica fora da comparação**: num gatilho `BEFORE`, o PostgreSQL ainda não a
calculou em `NEW`, e a diferença recusaria também o cancelamento.
"""

import django.db.models.functions.comparison
from django.db import migrations, models

# Copiados de `Inscricao.Status`, e **não** importados.
SUBMETIDA = "SUBMETIDA"
CANCELADA = "CANCELADA"

COM_O_NOME_SOCIAL = f"""
CREATE OR REPLACE FUNCTION reject_submitted_enrollment_mutation() RETURNS trigger AS $$
DECLARE
    esperado inscricoes_inscricao;
BEGIN
    IF TG_OP = 'UPDATE' AND OLD.status = '{SUBMETIDA}' AND NEW.status = '{CANCELADA}' THEN
        esperado := OLD;
        esperado.status := '{CANCELADA}';
        esperado.revision := OLD.revision + 1;
        esperado.nome := NEW.nome;
        IF NEW IS NOT DISTINCT FROM esperado AND EXISTS (
            SELECT 1 FROM inscricoes_cancelamentodainscricao WHERE inscricao_id = NEW.id
        ) THEN
            RETURN NEW;
        END IF;
    ELSIF TG_OP = 'UPDATE' AND NEW.nome_social IS DISTINCT FROM OLD.nome_social THEN
        esperado := OLD;
        esperado.nome_social := NEW.nome_social;
        esperado.nome := NEW.nome;
        IF NEW IS NOT DISTINCT FROM esperado AND EXISTS (
            SELECT 1 FROM identidade_candidateidentity
             WHERE subject = OLD.identity_subject AND nome_social = NEW.nome_social
        ) THEN
            RETURN NEW;
        END IF;
    END IF;
    RAISE EXCEPTION 'submitted enrollments are immutable';
END;
$$ LANGUAGE plpgsql;
"""

# A função como a `0010` a deixou.
COMO_ERA = f"""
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
"""


def admitir(apps, schema_editor):
    if schema_editor.connection.vendor == "postgresql":
        schema_editor.execute(COM_O_NOME_SOCIAL)


def voltar(apps, schema_editor):
    if schema_editor.connection.vendor == "postgresql":
        schema_editor.execute(COMO_ERA)


class Migration(migrations.Migration):
    dependencies = [
        ("identidade", "0012_nome_social"),
        ("inscricoes", "0013_grupo_da_inscricao"),
    ]

    operations = [
        migrations.RenameField("inscricao", "nome", "nome_civil"),
        migrations.AddField(
            model_name="inscricao",
            name="nome_social",
            field=models.CharField(blank=True, default="", max_length=255),
        ),
        migrations.AddField(
            model_name="inscricao",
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
        migrations.RunPython(admitir, voltar),
    ]
