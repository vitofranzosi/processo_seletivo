"""Os dados exigidos pelo Edital passam a ter lugar no rascunho (280, FR-18500, FR-18505).

Coluna com padrão vazio, sem percorrer linha: o gatilho da enviada (`0007`) não dispara. As
existentes ficam com `{}`, que é a verdade sobre elas — o que a enviada declarou está em
`ValorDeFato`. A restrição mantém assim: fora do rascunho, a coluna é vazia, e o dado existe num
lugar só.
"""

from django.db import migrations, models
from django.db.models import Q


class Migration(migrations.Migration):
    dependencies = [
        ("inscricoes", "0014_nome_social"),
        ("processos", "0010_horario_do_contato"),
        ("publicacoes", "0012_imutabilidade_da_homologacao"),
    ]

    operations = [
        migrations.AddField(
            model_name="inscricao",
            name="fatos_do_rascunho",
            field=models.JSONField(blank=True, default=dict),
        ),
        migrations.AddConstraint(
            model_name="inscricao",
            constraint=models.CheckConstraint(
                condition=Q(status="RASCUNHO") | Q(fatos_do_rascunho={}),
                name="ck_inscricao_fatos_so_no_rascunho",
            ),
        ),
    ]
