from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("editais", "0034_sequencia_de_convocacao"),
    ]

    operations = [
        migrations.AddField(
            model_name="etapaavaliacao",
            name="publica_resultado_proprio",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="etapaavaliacao",
            name="cronograma_do_resultado",
            field=models.JSONField(blank=True, default=dict),
        ),
    ]
