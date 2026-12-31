"""Se a resposta da página pública esclareceu a dúvida, dito por quem a leu (257, FR-16108)."""

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("duvidas", "0005_origem_da_pagina_publica"),
    ]

    operations = [
        migrations.AddField(
            model_name="trocadopiloto",
            name="esclareceu",
            field=models.BooleanField(blank=True, null=True),
        ),
    ]
