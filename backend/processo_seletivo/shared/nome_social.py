"""Como a pessoa é tratada: o nome social, ou o civil de quem não tem um (243, FR-14502).

**`nome` é o que se mostra, e o banco o calcula.** São cerca de cem leituras do nome em dezessete
aplicações. Trocar uma a uma deixaria alguma para trás, e a esquecida exporia a pessoa. Com `nome`
calculado, a leitura antiga e a que ainda vai ser escrita mostram o nome certo sem saber que ele
existe, inclusive em `values`, `order_by` e SQL. O esquecimento só faz faltar o civil a quem
confere.

**`nome_civil` é a exceção**, e quem o lê está na lista fechada de
`tests/unit/identidade/test_quem_le_o_nome_civil.py` (FR-14511).

**Nada se grava em `nome`**, e quem tenta é recusado, no construtor e no `update`: o Django
aceitaria o argumento e o descartaria em silêncio, e a pessoa ficaria com o nome de antes, ou sem
nenhum.
"""

from django.db import models
from django.db.models.functions import Coalesce, NullIf

LIMITE = 255


def coluna_do_nome():
    return models.GeneratedField(
        expression=Coalesce(
            NullIf(models.F("nome_social"), models.Value("")), models.F("nome_civil")
        ),
        output_field=models.CharField(max_length=LIMITE),
        db_persist=True,
    )


def _recusar(campos):
    if "nome" in campos:
        raise TypeError("`nome` é calculado: grave `nome_civil`, ou `nome_social`.")


class _SemGravarONome(models.QuerySet):
    def update(self, **campos):
        _recusar(campos)
        return super().update(**campos)


class ComNomeSocial(models.Model):
    nome_civil = models.CharField(max_length=LIMITE, blank=True)
    nome_social = models.CharField(max_length=LIMITE, blank=True, default="")
    nome = coluna_do_nome()

    objects = _SemGravarONome.as_manager()

    class Meta:
        abstract = True

    def __init__(self, *args, **kwargs):
        _recusar(kwargs)
        super().__init__(*args, **kwargs)

    @property
    def os_dois_nomes(self):
        """Para as superfícies da FR-14503, com o social primeiro."""
        return linhas_do_nome(self)


def linhas_do_nome(registro, *, social=None, rotulo="Nome"):
    """`[(rótulo, valor)]` onde os dois nomes cabem (FR-14503): uma linha só para quem não tem.

    O social vem primeiro. `social` é o que valia noutra data, para o documento que já saiu.
    """
    social = registro.nome_social if social is None else social
    if not social:
        return [(rotulo, registro.nome_civil)]
    return [("Nome social", social), ("Nome civil", registro.nome_civil)]


__all__ = ["LIMITE", "ComNomeSocial", "coluna_do_nome", "linhas_do_nome"]
