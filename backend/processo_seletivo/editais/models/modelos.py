"""O Modelo de Edital: uma referência curada a uma versão publicada (188).

**Só metadados.** O conteúdo do modelo é o da versão consolidada que ele aponta, que é imutável e
tem resumo. Copiar o conteúdo para cá criaria uma segunda fonte do texto normativo (Princípio II) e
um conteúdo que envelhece a cada degrau do esquema; apontar a versão não cria nenhuma das duas
(D-001).

**No molde do `ModeloDeAviso`** (066): muda, e nunca se exclui. Mutável porque é instrumento de
curadoria, e não registro do que aconteceu — o que aconteceu, cada aplicação, mora na trilha do
Edital derivado, com a versão que foi usada. Fora de `TABELAS_APPEND_ONLY` pela razão de lá: a role
de runtime precisa de `UPDATE`. As duas camadas contra a exclusão são `delete()` e o gatilho da
migração `0037`.

**Sem `institution_scope`.** O registro é da instituição, visível a todas as Unidades (D-002): é o
único alcance que o reaproveitamento por Unidade não tem.
"""

import uuid

from django.db import models
from django.db.models.functions import Lower

from processo_seletivo.publicacoes.models_retificacao import VersaoConsolidada

NOME_MAXIMO = 120
FINALIDADE_MAXIMA = 600


class ModeloDeEdital(models.Model):
    class Categoria(models.TextChoices):
        # Lista fechada (D-011): os públicos que o usuário nomeou, e um resto. Lista aberta viraria
        # grafias duplicadas no filtro.
        ESTUDANTES = "ESTUDANTES", "Estudantes"
        BOLSISTAS = "BOLSISTAS", "Bolsistas"
        TUTORES = "TUTORES", "Tutores"
        PROFISSIONAIS = "PROFISSIONAIS", "Profissionais e servidores"
        OUTRAS = "OUTRAS", "Outras seleções"

    class Situacao(models.TextChoices):
        DISPONIVEL = "DISPONIVEL", "Disponível"
        DESCONTINUADO = "DESCONTINUADO", "Descontinuado"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    nome = models.CharField(max_length=NOME_MAXIMO)
    finalidade = models.CharField(max_length=FINALIDADE_MAXIMA)
    categoria = models.CharField(max_length=20, choices=Categoria.choices)
    situacao = models.CharField(
        max_length=20, choices=Situacao.choices, default=Situacao.DISPONIVEL
    )
    # **`PROTECT`, e a proteção é redundante de propósito**: a versão é append-only e não se exclui
    # de jeito nenhum. A chave existe para que o banco recuse apontar o que não existe.
    versao = models.ForeignKey(VersaoConsolidada, on_delete=models.PROTECT, related_name="+")
    # A edição concorrente de dois curadores é recusada por revisão, como a do rascunho (FR-9011).
    revision = models.PositiveIntegerField(default=1)
    criado_por = models.CharField(max_length=255)
    criado_em = models.DateTimeField()
    alterado_por = models.CharField(max_length=255, blank=True, default="")
    alterado_em = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            # Dois modelos com o mesmo nome seriam indistinguíveis na biblioteca e no banner dos
            # derivados, que nomeia o modelo pelo nome.
            models.UniqueConstraint(Lower("nome"), name="uq_modelo_de_edital_nome"),
            models.CheckConstraint(
                condition=~models.Q(nome=""), name="ck_modelo_de_edital_nome_nao_vazio"
            ),
        ]

    def __str__(self):
        return self.nome

    @property
    def status(self):
        # A trilha grava o estado do agregado (`record_event`); o do modelo é a situação.
        return self.situacao

    def delete(self, *args, **kwargs):
        raise TypeError("ModeloDeEdital não se exclui: descontinue-o")
