"""A destinação da vaga à ampla concorrência por ato próprio: as colunas do movimento (155, R-001).

**Só acrescenta.** As colunas nascem nulas ou com padrão constante, e nenhuma linha é percorrida:
DDL não dispara o gatilho append-only, que olha para `UPDATE` e `DELETE` de linha. As constraints
valem para os movimentos antigos tal como estão — a do fundamento só alcança os que têm recorte
próprio, e nenhum antigo tem. **Nenhuma tabela nova**: o total de append-only continua o mesmo.

A apuração passa a poder faltar no movimento e na declaração de não preenchida por um caso só: a
lista de sorteio sem relação, que nunca chega a ter ordem a apurar (155, R-007, D-011).
"""

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("ocupacao", "0007_alcance_do_efeito"),
        ("processos", "0008_lugar_da_convocacao"),
        ("publicacoes", "0012_imutabilidade_da_homologacao"),
    ]

    operations = [
        migrations.AddField(
            model_name="movimentodevaga",
            name="desfaz",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="desfazimentos",
                to="ocupacao.movimentodevaga",
            ),
        ),
        migrations.AddField(
            model_name="movimentodevaga",
            name="edital",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="movimentos_de_vaga",
                to="processos.edital",
            ),
        ),
        migrations.AddField(
            model_name="movimentodevaga",
            name="fundamento",
            field=models.TextField(blank=True, default=""),
        ),
        migrations.AddField(
            model_name="movimentodevaga",
            name="gatilho",
            field=models.CharField(
                blank=True,
                choices=[
                    ("ON_EXHAUSTION", "Por esgotamento da lista reservada"),
                    ("ON_BALANCE", "Pelo saldo não preenchido"),
                ],
                default="",
                max_length=32,
            ),
        ),
        migrations.AddField(
            model_name="movimentodevaga",
            name="marco_id",
            field=models.UUIDField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="movimentodevaga",
            name="perfil_id",
            field=models.UUIDField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="movimentodevaga",
            name="versao",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="movimentos_de_vaga",
                to="publicacoes.versaoconsolidada",
            ),
        ),
        migrations.AlterField(
            model_name="movimentodevaga",
            name="apuracao",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="movimentos",
                to="ocupacao.apuracaodeocupacao",
            ),
        ),
        migrations.AlterField(
            model_name="movimentodevaga",
            name="especie",
            field=models.CharField(
                choices=[
                    ("REVERSAO_DE_COTA", "Reversão de cota"),
                    ("DESFAZIMENTO_DA_REVERSAO", "Desfazimento da reversão"),
                ],
                max_length=32,
            ),
        ),
        migrations.AlterField(
            model_name="vaganaopreenchida",
            name="apuracao",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="declaracoes_de_nao_preenchida",
                to="ocupacao.apuracaodeocupacao",
            ),
        ),
        migrations.AddIndex(
            model_name="movimentodevaga",
            index=models.Index(
                fields=["edital", "perfil_id", "marco_id"], name="ix_movimento_recorte"
            ),
        ),
        migrations.AddConstraint(
            model_name="movimentodevaga",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    ("especie__in", ["REVERSAO_DE_COTA", "DESFAZIMENTO_DA_REVERSAO"])
                ),
                name="ck_movimento_especie",
            ),
        ),
        migrations.AddConstraint(
            model_name="movimentodevaga",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    ("apuracao__isnull", False),
                    models.Q(
                        ("edital__isnull", False),
                        ("marco_id__isnull", False),
                        ("perfil_id__isnull", False),
                    ),
                    _connector="OR",
                ),
                name="ck_movimento_com_recorte",
            ),
        ),
        migrations.AddConstraint(
            model_name="movimentodevaga",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    models.Q(
                        models.Q(("especie", "DESFAZIMENTO_DA_REVERSAO"), _negated=True),
                        ("desfaz__isnull", True),
                    ),
                    models.Q(("desfaz__isnull", False), ("especie", "DESFAZIMENTO_DA_REVERSAO")),
                    _connector="OR",
                ),
                name="ck_desfazimento_cita_o_movimento",
            ),
        ),
        migrations.AddConstraint(
            model_name="movimentodevaga",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    ("edital__isnull", True),
                    models.Q(("fundamento", ""), _negated=True),
                    _connector="OR",
                ),
                name="ck_movimento_com_fundamento",
            ),
        ),
    ]
