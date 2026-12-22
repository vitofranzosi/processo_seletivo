"""O público do aviso ganha quem ficou de fora por renúncia à espera de registro (208).

Só acrescenta uma opção à elegibilidade: nenhuma linha gravada muda.
"""

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("avisos", "0006_origem_suspensao"),
        ("convocacao", "0009_renuncia_a_vaga"),
        ("inscricoes", "0012_residencia"),
    ]

    operations = [
        migrations.RemoveConstraint(
            model_name="destinatariodoaviso",
            name="ck_destinatario_elegibilidade",
        ),
        migrations.AlterField(
            model_name="destinatariodoaviso",
            name="elegibilidade",
            field=models.CharField(
                choices=[
                    ("ELEGIVEL", "ELEGIVEL"),
                    ("NAO_ELEGIVEL_DESFECHO", "NAO_ELEGIVEL_DESFECHO"),
                    ("NAO_ELEGIVEL_SUCEDIDA", "NAO_ELEGIVEL_SUCEDIDA"),
                    ("NAO_ELEGIVEL_VENCIDA", "NAO_ELEGIVEL_VENCIDA"),
                    ("NAO_ELEGIVEL_RENUNCIA", "NAO_ELEGIVEL_RENUNCIA"),
                ],
                max_length=32,
            ),
        ),
        migrations.AddConstraint(
            model_name="destinatariodoaviso",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    (
                        "elegibilidade__in",
                        (
                            "ELEGIVEL",
                            "NAO_ELEGIVEL_DESFECHO",
                            "NAO_ELEGIVEL_SUCEDIDA",
                            "NAO_ELEGIVEL_VENCIDA",
                            "NAO_ELEGIVEL_RENUNCIA",
                        ),
                    )
                ),
                name="ck_destinatario_elegibilidade",
            ),
        ),
    ]
