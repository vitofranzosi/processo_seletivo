"""A regra de CPF coincidente por Edital sai (193, T-002).

Todo Edital segue o tratamento sem regra declarada (FR-9500). A linha era configuração do
rascunho, e não ato normativo: o que foi publicado está no snapshot da versão, que não muda. Mantida
sem leitor, a tabela deixaria vivo o `PROTECT` das duas chaves para `EventoCronograma`, e o Evento
que um rascunho apontou como prazo continuaria impossível de excluir do Cronograma. Não é
append-only e não entra na contagem `N de M` da preparação do banco.
"""

from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("coincidencias", "0002_compatibilidade_da_identificacao"),
    ]

    operations = [
        migrations.DeleteModel(
            name="RegraDeCpfCoincidente",
        ),
    ]
