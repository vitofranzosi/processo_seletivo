"""Onde a pessoa mora, na Inscrição (205, FR-10912, FR-10917, FR-10918).

Só acrescenta colunas com padrão constante: nenhuma inscrição é percorrida nem reescrita, e o
gatilho da enviada (`0007`) não dispara. As existentes ficam com a espécie vazia, que é "não
perguntado" — nunca "preferiu não informar".
"""

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("inscricoes", "0011_suspensao"),
        ("processos", "0007_solicita_municipio"),
        ("publicacoes", "0012_imutabilidade_da_homologacao"),
    ]

    operations = [
        migrations.AddField(
            model_name="inscricao",
            name="residencia_codigo_ibge",
            field=models.CharField(blank=True, default="", max_length=7),
        ),
        migrations.AddField(
            model_name="inscricao",
            name="residencia_especie",
            field=models.CharField(blank=True, default="", max_length=15),
        ),
        migrations.AddField(
            model_name="inscricao",
            name="residencia_municipio",
            field=models.CharField(blank=True, default="", max_length=120),
        ),
        migrations.AddField(
            model_name="inscricao",
            name="residencia_uf",
            field=models.CharField(blank=True, default="", max_length=2),
        ),
        migrations.AddConstraint(
            model_name="inscricao",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    models.Q(
                        ("residencia_codigo_ibge__regex", "^[0-9]{7}$"),
                        ("residencia_especie", "MUNICIPIO"),
                        models.Q(("residencia_municipio", ""), _negated=True),
                        models.Q(("residencia_uf", ""), _negated=True),
                    ),
                    models.Q(
                        ("residencia_codigo_ibge", ""),
                        ("residencia_especie__in", ["", "EXTERIOR", "NAO_INFORMADA"]),
                        ("residencia_municipio", ""),
                        ("residencia_uf", ""),
                    ),
                    _connector="OR",
                ),
                name="ck_inscricao_residencia",
            ),
        ),
    ]
