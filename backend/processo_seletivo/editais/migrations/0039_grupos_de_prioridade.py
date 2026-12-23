"""Os grupos de prioridade (204, FR-10800, FR-10811, FR-10830): tabela nova, só de rascunho.

As duas colunas têm padrão falso, que é a verdade sobre todo marco e toda Etapa existentes: nenhum
prioriza grupo e nenhuma o comprova. Nenhuma linha é percorrida.
"""

import uuid

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("editais", "0038_contexto_dos_modelos_de_etapa"),
        ("processos", "0007_solicita_municipio"),
    ]

    operations = [
        migrations.AddField(
            model_name="etapaavaliacao",
            name="comprova_o_grupo",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="marcoclassificatorio",
            name="prioridade_por_grupo",
            field=models.BooleanField(default=False),
        ),
        migrations.CreateModel(
            name="GrupoDePrioridade",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                ("posicao", models.PositiveSmallIntegerField()),
                ("nome", models.CharField(max_length=120)),
                ("nome_normalizado", models.CharField(max_length=255)),
                ("definicao", models.TextField()),
                (
                    "edital",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="grupos_de_prioridade",
                        to="processos.edital",
                    ),
                ),
            ],
            options={
                "ordering": ["posicao", "id"],
                "constraints": [
                    models.UniqueConstraint(
                        fields=("edital", "posicao"), name="uq_grupo_edital_posicao"
                    ),
                    models.UniqueConstraint(
                        fields=("edital", "nome_normalizado"), name="uq_grupo_edital_nome"
                    ),
                    models.CheckConstraint(
                        condition=models.Q(("posicao__gte", 1)), name="ck_grupo_posicao_positiva"
                    ),
                    models.CheckConstraint(
                        condition=models.Q(
                            models.Q(("nome", ""), _negated=True),
                            models.Q(("definicao", ""), _negated=True),
                        ),
                        name="ck_grupo_nome_e_definicao",
                    ),
                ],
            },
        ),
    ]
