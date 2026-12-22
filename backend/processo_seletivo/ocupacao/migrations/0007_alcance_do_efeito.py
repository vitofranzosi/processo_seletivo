"""O alcance do efeito de ocupação: só a lista, ou todas as listas do Perfil (208, D-002).

**As linhas que já existem ficam como estão**, `RECORTE`, que é o que elas sempre significaram
(D-005): estender hoje uma desistência antiga às outras listas seria reinterpretar o ato pela regra
nova. A tabela é append-only, e o valor padrão da coluna é o que dispensa qualquer `UPDATE`.
"""

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("ocupacao", "0006_sequencia_de_convocacao"),
        ("processos", "0007_solicita_municipio"),
    ]

    operations = [
        migrations.AddField(
            model_name="efeitodeocupacao",
            name="alcance",
            field=models.CharField(
                choices=[("RECORTE", "Só este recorte"), ("PERFIL", "Todas as listas do Perfil")],
                default="RECORTE",
                max_length=8,
            ),
        ),
        migrations.AddIndex(
            model_name="efeitodeocupacao",
            index=models.Index(
                condition=models.Q(("alcance", "PERFIL")),
                fields=["edital", "perfil_id"],
                name="ix_efeito_do_perfil",
            ),
        ),
        migrations.AddConstraint(
            model_name="efeitodeocupacao",
            constraint=models.CheckConstraint(
                condition=models.Q(("alcance__in", ["RECORTE", "PERFIL"])), name="ck_efeito_alcance"
            ),
        ),
        migrations.AddConstraint(
            model_name="efeitodeocupacao",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    models.Q(("alcance", "PERFIL"), _negated=True),
                    ("especie", "EXCLUSAO"),
                    _connector="OR",
                ),
                name="ck_efeito_perfil_so_exclui",
            ),
        ),
    ]
