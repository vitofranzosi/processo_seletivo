"""O vínculo com a publicação própria passa da Etapa para o Evento (185, D-001, D-005).

A `0035` deu à Etapa um JSON com os identificadores de quatro Eventos escolhidos à mão. A revisão de
11/12/2026 o troca por uma marca no Evento, com chave estrangeira e unicidade. Migração nova, e não
reescrita da `0035`, porque ela já pode estar aplicada em bancos de desenvolvimento. Nenhum Edital
publicado é tocado: o conteúdo publicado não lia o JSON da Etapa, lia a cópia congelada.
"""

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("editais", "0035_publicacao_propria_da_etapa"),
    ]

    operations = [
        migrations.RemoveField(
            model_name="etapaavaliacao",
            name="cronograma_do_resultado",
        ),
        migrations.AddField(
            model_name="eventocronograma",
            name="etapa_do_resultado",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.DO_NOTHING,
                related_name="eventos_do_resultado",
                to="editais.etapaavaliacao",
            ),
        ),
        migrations.AddField(
            model_name="eventocronograma",
            name="papel_no_resultado",
            field=models.CharField(
                blank=True,
                choices=[
                    ("CONVOCACAO", "Convocação para a verificação"),
                    ("PRELIMINAR", "Resultado preliminar"),
                    ("RECURSO", "Período de recurso"),
                    ("DEFINITIVA", "Resultado definitivo"),
                ],
                default="",
                max_length=12,
            ),
        ),
        migrations.AddConstraint(
            model_name="eventocronograma",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    models.Q(("etapa_do_resultado__isnull", True), ("papel_no_resultado", "")),
                    models.Q(
                        ("etapa_do_resultado__isnull", False),
                        (
                            "papel_no_resultado__in",
                            ["CONVOCACAO", "PRELIMINAR", "RECURSO", "DEFINITIVA"],
                        ),
                    ),
                    _connector="OR",
                ),
                name="ck_evento_marca_do_resultado_inteira",
            ),
        ),
        migrations.AddConstraint(
            model_name="eventocronograma",
            constraint=models.UniqueConstraint(
                condition=models.Q(("etapa_do_resultado__isnull", False)),
                fields=("etapa_do_resultado", "papel_no_resultado"),
                name="uq_evento_papel_no_resultado",
            ),
        ),
    ]
