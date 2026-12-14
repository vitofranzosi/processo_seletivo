import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("divulgacao", "0008_publicacao_da_etapa"),
        ("recursos", "0004_retirada_da_reserva"),
    ]

    operations = [
        migrations.AddField(
            model_name="recurso",
            name="desfecho_publicado_da_etapa",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                to="divulgacao.desfechopublicadodaetapa",
            ),
        ),
    ]
