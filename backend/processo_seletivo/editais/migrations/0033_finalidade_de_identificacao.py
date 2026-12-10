from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("editais", "0032_admite_video")]

    operations = [
        migrations.AddField(
            model_name="documentoexigido",
            name="finalidade_de_identificacao",
            field=models.CharField(
                blank=True,
                choices=[
                    ("", "Sem finalidade de identificação"),
                    ("PHOTO_ID", "Documento oficial com foto"),
                    ("PHOTO_ID_WITH_CPF", "Documento com foto e CPF"),
                    ("CPF_PROOF", "Comprovante de CPF"),
                ],
                default="",
                max_length=24,
            ),
        )
    ]
