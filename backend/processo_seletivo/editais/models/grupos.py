import uuid

from django.db import models
from django.db.models import Q

from processo_seletivo.processos.models import Edital


class GrupoDePrioridade(models.Model):
    """Uma das categorias ordenadas de candidatos que o Edital declara (204, FR-10800).

    **É do Edital, e não do Perfil** (FR-10801): nos seis editais que têm grupos, as definições não
    mudam de um código para outro — "o campus ofertante" é o de cada código, e a frase é a mesma.

    **Não é Modalidade** (FR-10804): não reserva vaga, não tem Regra Normativa e não forma lista de
    concorrência. O candidato pode ser do Grupo 1 e concorrer na reserva de pessoas negras, e os
    dois dados não se substituem.

    **É rascunho, como `PerfilVaga`**: muda até publicar e depois só por Retificação. Não é
    append-only, e por isso não entra na contagem das tabelas protegidas.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    edital = models.ForeignKey(
        Edital, on_delete=models.PROTECT, related_name="grupos_de_prioridade"
    )
    # 1 é a maior prioridade. Reescrita contígua a cada gravação, por `atualizar_grupos`.
    posicao = models.PositiveSmallIntegerField()
    nome = models.CharField(max_length=120)
    # O nome sem caixa, sem acento e sem espaço repetido: é nele que a unicidade mora, porque é
    # assim que o candidato compara dois nomes. Quem o calcula é `grupos.normalizar_nome`.
    nome_normalizado = models.CharField(max_length=255)
    definicao = models.TextField()

    class Meta:
        ordering = ["posicao", "id"]
        constraints = [
            models.UniqueConstraint(fields=["edital", "posicao"], name="uq_grupo_edital_posicao"),
            models.UniqueConstraint(
                fields=["edital", "nome_normalizado"], name="uq_grupo_edital_nome"
            ),
            models.CheckConstraint(condition=Q(posicao__gte=1), name="ck_grupo_posicao_positiva"),
            models.CheckConstraint(
                condition=~Q(nome="") & ~Q(definicao=""), name="ck_grupo_nome_e_definicao"
            ),
        ]

    def __str__(self):
        return f"{self.posicao}. {self.nome}"
