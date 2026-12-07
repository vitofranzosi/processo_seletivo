from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("divulgacao", "0006_cpf_coincidente"),
    ]

    operations = [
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
                    (
                        "SEM_EFEITO_IDENTIFICACAO_INCOMPATIVEL",
                        "Sem efeito por incompatibilidade de identificação",
                    ),
                ],
                max_length=40,
            ),
        ),
    ]
