"""A base de CEP deixa de ser tabela e passa a vir com o sistema (245, FR-14703).

**Isto não contraria "nada é excluído"**, pela razão que a `0004` já registrou: CEP é dado público
de referência, e não dado normativo nem ato praticado. O que cada pessoa declarou — inclusive o
código IBGE derivado do CEP — está no requerimento dela, e não muda.

Desfazer recria as tabelas vazias, que é um estado em que a versão anterior funciona.
"""

from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [("requerimentos", "0007_responsavel_do_menor")]

    operations = [
        migrations.DeleteModel(name="ReferenciaDeCep"),
        migrations.DeleteModel(name="CargaDeCep"),
    ]
