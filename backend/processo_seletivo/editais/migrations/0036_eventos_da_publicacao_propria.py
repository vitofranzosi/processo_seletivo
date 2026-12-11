"""O vínculo com a publicação própria passa da Etapa para o Evento (185, D-001, D-005).

A `0035` deu à Etapa um JSON com os identificadores de quatro Eventos escolhidos à mão. A revisão de
11/12/2026 o troca por uma marca no Evento, com chave estrangeira e unicidade. Migração nova, e não
reescrita da `0035`, porque ela já pode estar aplicada em bancos de desenvolvimento. Nenhum Edital
publicado é tocado: o conteúdo publicado não lia o JSON da Etapa, lia a cópia congelada.

**O rascunho que já declarava Sim é convertido, e não esvaziado.** Retirar o JSON sem levar os
vínculos para os Eventos deixaria a Etapa com Sim e sem Evento nenhum, e a gravação seguinte de
qualquer passo do assistente seria recusada. A conversão marca os quatro Eventos que o JSON
apontava; quando falta algum, ou ele já pertence a outra Etapa, a Etapa volta a Não — a pessoa
liga de novo e informa os períodos, e o GPS cria os Eventos.
"""

import django.db.models.deletion
from django.db import migrations, models

PAPEL_DA_CHAVE = {
    "convocacao": "CONVOCACAO",
    "preliminar": "PRELIMINAR",
    "recurso": "RECURSO",
    "definitiva": "DEFINITIVA",
}


def converter_os_vinculos(apps, schema_editor):
    EtapaAvaliacao = apps.get_model("editais", "EtapaAvaliacao")
    EventoCronograma = apps.get_model("editais", "EventoCronograma")
    for etapa in EtapaAvaliacao.objects.filter(publica_resultado_proprio=True):
        referencias = etapa.cronograma_do_resultado or {}
        eventos = {
            str(evento.pk): evento
            for evento in EventoCronograma.objects.filter(
                cronograma__edital_id=etapa.edital_id,
                pk__in=[valor for valor in referencias.values() if valor],
                etapa_do_resultado__isnull=True,
            )
        }
        marcas = {
            papel: eventos.get(str(referencias.get(chave) or ""))
            for chave, papel in PAPEL_DA_CHAVE.items()
        }
        distintos = {evento.pk for evento in marcas.values() if evento is not None}
        if None in marcas.values() or len(distintos) != len(PAPEL_DA_CHAVE):
            etapa.publica_resultado_proprio = False
            etapa.save(update_fields=["publica_resultado_proprio"])
            continue
        for papel, evento in marcas.items():
            evento.etapa_do_resultado_id = etapa.pk
            evento.papel_no_resultado = papel
            evento.save(update_fields=["etapa_do_resultado", "papel_no_resultado"])


class Migration(migrations.Migration):
    dependencies = [
        ("editais", "0035_publicacao_propria_da_etapa"),
    ]

    operations = [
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
        migrations.RunPython(converter_os_vinculos, migrations.RunPython.noop),
        migrations.RemoveField(
            model_name="etapaavaliacao",
            name="cronograma_do_resultado",
        ),
    ]
