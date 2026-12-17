"""A regra de CPF coincidente por Edital fica sem leitor (193, T-002; revisão do #625).

Todo Edital segue o tratamento sem regra declarada (FR-9500), e nada lê a tabela. Ela não sai: as
linhas são o que cada Edital declarou, e o AGENTS.md não admite migration que apague dado. O que
muda são as duas chaves para `EventoCronograma`, de `PROTECT` para `SET_NULL`: o Evento que um
rascunho apontou como prazo deixa de ser impossível de excluir do Cronograma. O que foi publicado
está no snapshot da versão, que não muda.
"""

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("coincidencias", "0002_compatibilidade_da_identificacao"),
    ]

    operations = [
        migrations.AlterField(
            model_name="regradecpfcoincidente",
            name="evento_de_evidencia",
            field=models.ForeignKey(
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="regras_de_cpf_para_evidencia",
                to="editais.eventocronograma",
            ),
        ),
        migrations.AlterField(
            model_name="regradecpfcoincidente",
            name="evento_de_revisao",
            field=models.ForeignKey(
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="regras_de_cpf_para_revisao",
                to="editais.eventocronograma",
            ),
        ),
    ]
