"""O papel que vale só num Processo (259).

Todo vínculo que já existe fica com o Processo vazio, e continua valendo na unidade inteira.
"""

import django.db.models.deletion
from django.db import migrations, models

# Unidade e Processo que não combinam seriam um papel que a unidade dona do Processo não concedeu. O
# escopo do Processo é imutável (`processos/0005`), e por isso basta conferir na inclusão.
PROTEGER = """
CREATE FUNCTION recusar_processo_de_outra_unidade() RETURNS trigger AS $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM processos_processoseletivo
        WHERE id = NEW.processo_id AND institution_scope = NEW.escopo
    ) THEN
        RAISE EXCEPTION 'o Processo do vínculo é de outra unidade';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER vinculo_processo_da_unidade
BEFORE INSERT ON seguranca_vinculo
FOR EACH ROW WHEN (NEW.processo_id IS NOT NULL)
EXECUTE FUNCTION recusar_processo_de_outra_unidade();
"""

DESPROTEGER = """
DROP TRIGGER IF EXISTS vinculo_processo_da_unidade ON seguranca_vinculo;
DROP FUNCTION IF EXISTS recusar_processo_de_outra_unidade();
"""


def proteger(apps, schema_editor):
    if schema_editor.connection.vendor == "postgresql":
        schema_editor.execute(PROTEGER)


def desproteger(apps, schema_editor):
    if schema_editor.connection.vendor == "postgresql":
        schema_editor.execute(DESPROTEGER)


class Migration(migrations.Migration):
    dependencies = [
        ("processos", "0010_horario_do_contato"),
        ("seguranca", "0004_suspensao_na_unidade"),
    ]

    operations = [
        migrations.AddField(
            model_name="vinculo",
            name="processo",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="vinculos",
                to="processos.processoseletivo",
            ),
        ),
        migrations.RunPython(proteger, desproteger),
    ]
