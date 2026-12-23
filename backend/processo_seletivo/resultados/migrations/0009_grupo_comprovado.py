"""O grupo de prioridade comprovado, no Resultado da Etapa (204, FR-10824).

`ADD COLUMN` nulo numa tabela append-only. Nulo é "comprovou o declarado", e é a verdade sobre todo
Resultado anterior: nenhum Edital tinha grupo a comprovar.
"""

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("resultados", "0008_deliberacao"),
    ]

    operations = [
        migrations.AddField(
            model_name="resultadoetapa",
            name="grupo_comprovado_id",
            field=models.UUIDField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="resultadoetapa",
            name="motivo_do_grupo",
            field=models.TextField(blank=True, db_default="", default=""),
        ),
        migrations.AddConstraint(
            model_name="resultadoetapa",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    models.Q(("grupo_comprovado_id__isnull", True), ("motivo_do_grupo", "")),
                    models.Q(
                        ("grupo_comprovado_id__isnull", False),
                        models.Q(("motivo_do_grupo", ""), _negated=True),
                    ),
                    _connector="OR",
                ),
                name="ck_resultado_grupo_com_motivo",
            ),
        ),
    ]
