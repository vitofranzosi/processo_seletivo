"""O responsável legal e a emancipação de quem tem menos de 18 anos no dia do envio (242).

`menor_no_envio` fica nulo no que já foi enviado: antes da `242` ninguém perguntava, e calcular
agora diria que a instituição sabia. A restrição só alcança quem tem a resposta.
"""

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("convocacao", "0014_revisao_do_nao_atendimento"),
        ("inscricoes", "0013_grupo_da_inscricao"),
        ("publicacoes", "0012_imutabilidade_da_homologacao"),
        ("requerimentos", "0006_nacionalidade_renda_e_rg"),
    ]

    operations = [
        migrations.AddField(
            model_name="requerimentodematricula",
            name="emancipado",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="requerimentodematricula",
            name="menor_no_envio",
            field=models.BooleanField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="requerimentodematricula",
            name="responsavel_cpf",
            field=models.CharField(blank=True, default="", max_length=11),
        ),
        migrations.AddField(
            model_name="requerimentodematricula",
            name="responsavel_nome",
            field=models.CharField(blank=True, default="", max_length=255),
        ),
        migrations.AddField(
            model_name="requerimentodematricula",
            name="responsavel_telefone",
            field=models.CharField(blank=True, default="", max_length=30),
        ),
        migrations.AddField(
            model_name="requerimentodematricula",
            name="responsavel_vinculo",
            field=models.CharField(
                blank=True,
                choices=[
                    ("MAE", "MAE"),
                    ("PAI", "PAI"),
                    ("TUTOR", "TUTOR"),
                    ("GUARDIAO", "GUARDIAO"),
                ],
                default="",
                max_length=10,
            ),
        ),
        migrations.AddConstraint(
            model_name="requerimentodematricula",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    ("status", "RASCUNHO"),
                    ("menor_no_envio__isnull", True),
                    models.Q(
                        ("emancipado", False),
                        ("menor_no_envio", False),
                        ("responsavel_nome", ""),
                        ("responsavel_cpf", ""),
                        ("responsavel_telefone", ""),
                        ("responsavel_vinculo", ""),
                    ),
                    models.Q(
                        ("emancipado", True), ("menor_no_envio", True), ("responsavel_nome", "")
                    ),
                    models.Q(
                        ("emancipado", False),
                        ("menor_no_envio", True),
                        models.Q(("responsavel_nome", ""), _negated=True),
                        models.Q(("responsavel_cpf", ""), _negated=True),
                        models.Q(("responsavel_vinculo", ""), _negated=True),
                    ),
                    _connector="OR",
                ),
                name="ck_requerimento_responsavel_do_menor",
            ),
        ),
    ]
