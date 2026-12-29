"""Mais um valor na finalidade do Documento Exigido: o requerimento assinado (242, FR-14456).

Só a lista de valores muda. Nenhum documento existente ganha a finalidade (FR-14459).
"""

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("editais", "0040_atendimento_da_convocacao"),
    ]

    operations = [
        migrations.AlterField(
            model_name="documentoexigido",
            name="finalidade_de_identificacao",
            field=models.CharField(
                blank=True,
                choices=[
                    ("", "Sem finalidade de identificação"),
                    ("PHOTO_ID", "Documento oficial com foto"),
                    ("PHOTO_ID_WITH_CPF", "Documento com foto e CPF"),
                    ("CPF_PROOF", "Comprovante de CPF"),
                    (
                        "GUARDIAN_SIGNED_REQUEST",
                        "Requerimento de Matrícula assinado pelo responsável legal",
                    ),
                ],
                default="",
                max_length=24,
            ),
        ),
    ]
