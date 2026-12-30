"""A página pública da seleção ganha origem própria (256, FR-16100).

Só a restrição muda: o que já foi gravado fica com a origem que tem (FR-16105).
"""

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("duvidas", "0004_experimento"),
    ]

    operations = [
        migrations.RemoveConstraint(
            model_name="trocadopiloto",
            name="ck_troca_origem",
        ),
        migrations.AddConstraint(
            model_name="trocadopiloto",
            constraint=models.CheckConstraint(
                condition=models.Q(("origem__in", ("TELA", "AVALIACAO", "EXPERIMENTO", "PAGINA"))),
                name="ck_troca_origem",
            ),
        ),
    ]
