from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("divulgacao", "0005_publicacao_das_inscricoes")]

    operations = [
        migrations.AddField(
            model_name="publicacaodasinscricoes",
            name="assinatura_da_participacao",
            field=models.CharField(blank=True, default="", max_length=64),
        ),
        migrations.AddField(
            model_name="publicacaodasinscricoes",
            name="decisoes_de_cpf",
            field=models.JSONField(default=list),
        ),
        migrations.AlterField(
            model_name="inscricaonapublicacao",
            name="situacao",
            field=models.CharField(
                choices=[
                    ("RECEBIDA", "Recebida"),
                    ("DEFERIDA", "Deferida"),
                    ("INDEFERIDA", "Indeferida"),
                    (
                        "SUBSTITUIDA_POR_ENVIO_POSTERIOR",
                        "Substituída por envio posterior",
                    ),
                ],
                max_length=40,
            ),
        ),
    ]
