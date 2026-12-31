"""A nacionalidade com três respostas, a renda por pessoa e o RG facultativo (242, Entrega 1).

**Nada do que já foi enviado muda.** A faixa da soma da família fica no campo dela, e a medida nova
ganha outro: reaproveitar o antigo faria um requerimento enviado dizer o que a pessoa não disse
(D-002). `OUTRO_PAIS` continua entre os valores gravados, e a tela não o oferece mais.

A restrição do enviado deixa de exigir a data de expedição do RG (FR-14440).
"""

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("convocacao", "0014_revisao_do_nao_atendimento"),
        ("inscricoes", "0013_grupo_da_inscricao"),
        ("publicacoes", "0012_imutabilidade_da_homologacao"),
        ("requerimentos", "0005_campos_eleitorais_e_nacionalidade"),
    ]

    operations = [
        migrations.RemoveConstraint(
            model_name="requerimentodematricula",
            name="ck_requerimento_enviado_completo",
        ),
        migrations.AddField(
            model_name="requerimentodematricula",
            name="pais_da_nacionalidade",
            field=models.CharField(blank=True, default="", max_length=8),
        ),
        migrations.AddField(
            model_name="requerimentodematricula",
            name="renda_por_pessoa_faixa",
            field=models.CharField(
                blank=True,
                choices=[
                    ("ATE_0_5", "ATE_0_5"),
                    ("DE_0_5_A_1", "DE_0_5_A_1"),
                    ("DE_1_A_1_5", "DE_1_A_1_5"),
                    ("DE_1_5_A_2_5", "DE_1_5_A_2_5"),
                    ("DE_2_5_A_3_5", "DE_2_5_A_3_5"),
                    ("ACIMA_DE_3_5", "ACIMA_DE_3_5"),
                    ("NAO_DECLARADA", "NAO_DECLARADA"),
                ],
                default="",
                max_length=24,
            ),
        ),
        migrations.AlterField(
            model_name="requerimentodematricula",
            name="nacionalidade",
            field=models.CharField(
                blank=True,
                choices=[
                    ("BRASIL", "BRASIL"),
                    ("BRASILEIRA_DO_EXTERIOR", "BRASILEIRA_DO_EXTERIOR"),
                    ("ESTRANGEIRA", "ESTRANGEIRA"),
                    ("OUTRO_PAIS", "OUTRO_PAIS"),
                ],
                default="",
                max_length=60,
            ),
        ),
        migrations.AlterField(
            model_name="requerimentodematricula",
            name="renda_familiar_faixa",
            field=models.CharField(
                blank=True,
                choices=[
                    ("ATE_0_5", "ATE_0_5"),
                    ("DE_0_5_A_1", "DE_0_5_A_1"),
                    ("DE_1_A_1_5", "DE_1_A_1_5"),
                    ("DE_1_5_A_2_5", "DE_1_5_A_2_5"),
                    ("DE_2_5_A_3_5", "DE_2_5_A_3_5"),
                    ("ACIMA_DE_3_5", "ACIMA_DE_3_5"),
                    ("NAO_DECLARADA", "NAO_DECLARADA"),
                ],
                default="",
                max_length=24,
            ),
        ),
        migrations.AddConstraint(
            model_name="requerimentodematricula",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    ("status", "RASCUNHO"),
                    models.Q(
                        ("data_de_nascimento__isnull", False),
                        ("declaracao_aceita_em__isnull", False),
                        ("enviado_em__isnull", False),
                        ("status", "ENVIADO"),
                        ("versao_aceita__isnull", False),
                        models.Q(("declaracao_hash", ""), _negated=True),
                    ),
                    _connector="OR",
                ),
                name="ck_requerimento_enviado_completo",
            ),
        ),
    ]
