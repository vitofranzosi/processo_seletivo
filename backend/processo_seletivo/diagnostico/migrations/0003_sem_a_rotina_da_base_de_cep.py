"""A atualização da base de CEP deixa de ser rotina (245, FR-14703).

A linha dela sai antes da restrição: é o registro de que um temporizador rodou, e o temporizador não
existe mais.
"""

from django.db import migrations, models


def tirar_a_linha(apps, schema_editor):
    apps.get_model("diagnostico", "ExecucaoDeRotina").objects.filter(rotina="base-de-cep").delete()


class Migration(migrations.Migration):
    dependencies = [("diagnostico", "0002_mensagem_de_teste")]

    operations = [
        migrations.RunPython(tirar_a_linha, migrations.RunPython.noop),
        migrations.RemoveConstraint(model_name="execucaoderotina", name="ck_rotina_conhecida"),
        migrations.AlterField(
            model_name="execucaoderotina",
            name="rotina",
            field=models.CharField(
                choices=[
                    ("despacho-dos-avisos", "despacho-dos-avisos"),
                    ("eventos-de-conversao", "eventos-de-conversao"),
                    ("limpeza", "limpeza"),
                ],
                max_length=32,
                primary_key=True,
                serialize=False,
            ),
        ),
        migrations.AddConstraint(
            model_name="execucaoderotina",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    ("rotina__in", ("despacho-dos-avisos", "eventos-de-conversao", "limpeza"))
                ),
                name="ck_rotina_conhecida",
            ),
        ),
    ]
