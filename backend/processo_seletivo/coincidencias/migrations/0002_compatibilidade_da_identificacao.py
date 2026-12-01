from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("coincidencias", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="conclusaodaidentidade",
            name="compatibilidade_da_identificacao",
            field=models.CharField(
                choices=[
                    ("COMPATIVEL", "Compatível com o CPF"),
                    ("INCOMPATIVEL", "Incompatível com o CPF"),
                ],
                default="COMPATIVEL",
                max_length=13,
            ),
            preserve_default=False,
        ),
        migrations.AlterField(
            model_name="efeitodainscricao",
            name="efeito",
            field=models.CharField(
                choices=[
                    ("EFETIVA", "Efetiva"),
                    ("SUBSTITUIDA_POR_ENVIO_POSTERIOR", "Substituída por envio posterior"),
                    (
                        "SEM_EFEITO_IDENTIFICACAO_INCOMPATIVEL",
                        "Sem efeito por incompatibilidade de identificação",
                    ),
                ],
                max_length=40,
            ),
        ),
        migrations.AlterField(
            model_name="efeitodainscricao",
            name="razao",
            field=models.CharField(
                choices=[
                    ("UNICA_NO_PERFIL", "Única no Perfil"),
                    ("MAIS_RECENTE_NO_PERFIL", "Mais recente no Perfil"),
                    ("LIMITE_DO_EDITAL", "Limite do Edital"),
                    ("IDENTIFICACAO_INCOMPATIVEL", "Identificação incompatível"),
                ],
                max_length=28,
            ),
        ),
        migrations.RemoveConstraint(
            model_name="efeitodainscricao",
            name="ck_efeito_cpf_substituicao",
        ),
        migrations.AddConstraint(
            model_name="efeitodainscricao",
            constraint=models.CheckConstraint(
                condition=(
                    models.Q(efeito="EFETIVA", substituida_por__isnull=True)
                    | models.Q(
                        efeito="SUBSTITUIDA_POR_ENVIO_POSTERIOR",
                        substituida_por__isnull=False,
                    )
                    | models.Q(
                        efeito="SEM_EFEITO_IDENTIFICACAO_INCOMPATIVEL",
                        substituida_por__isnull=True,
                    )
                ),
                name="ck_efeito_cpf_substituicao",
            ),
        ),
    ]
