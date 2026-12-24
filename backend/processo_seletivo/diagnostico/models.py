"""Os dois registros operacionais do diagnóstico (222, data-model).

**Nenhum é append-only, e nenhum entra em `TABELAS_APPEND_ONLY`** (D-006). Não são ato do certame
nem dado normativo: a regra "nada é excluído" é sobre esse dado, e a Constituição faz a mesma
distinção para os registros do piloto do assistente. A contagem `N de M` do provisionamento não
muda com esta app.

- `ExecucaoDeRotina` é atualizada no lugar, com uma linha por rotina. Append-only, daria 105 mil
  linhas por ano por rotina de minuto, para guardar o que o journal já guarda.
- `ExecucaoDoDiagnostico` é apagada depois de 90 dias, pela limpeza (FR-12454).

**Nenhum guarda segredo nem dado pessoal** (FR-12403, FR-12404): os resultados trazem quantidades,
classes de erro e o servidor de um serviço, e nada além.
"""

import uuid

from django.conf import settings
from django.db import models
from django.db.models import Q

from processo_seletivo.diagnostico.domain import nomes


def _escolhas(valores):
    return [(valor, valor) for valor in valores]


class ExecucaoDoDiagnostico(models.Model):
    """Uma passada do diagnóstico, com o veredito e os resultados já consolidados (FR-12453).

    **Os resultados são um documento só, e não uma tabela** (D-007). A verificação contínua roda a
    cada cinco minutos: uma linha por resultado daria perto de 570 mil em 90 dias, e nenhuma
    consulta filtra por verificação através do tempo — lê-se a última execução de cada conjunto.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    conjunto = models.CharField(max_length=12, choices=_escolhas(nomes.CONJUNTOS))
    origem = models.CharField(max_length=12, choices=_escolhas(nomes.ORIGENS_DA_EXECUCAO))
    # Só quando alguém pediu pela página, que é da feature seguinte. Aqui nunca é preenchido.
    autor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="+",
    )
    iniciada_em = models.DateTimeField()
    duracao_ms = models.PositiveIntegerField()
    ambiente = models.CharField(max_length=16)
    versao = models.CharField(max_length=64, blank=True, default="")
    veredito = models.CharField(max_length=24, choices=_escolhas(nomes.VEREDITOS))
    capacidades = models.JSONField(default=list)
    resultados = models.JSONField(default=list)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(conjunto__in=nomes.CONJUNTOS), name="ck_diagnostico_conjunto"
            ),
            models.CheckConstraint(
                condition=Q(origem__in=nomes.ORIGENS_DA_EXECUCAO), name="ck_diagnostico_origem"
            ),
            models.CheckConstraint(
                condition=Q(veredito__in=nomes.VEREDITOS), name="ck_diagnostico_veredito"
            ),
            # O autor existe se, e só se, uma pessoa pediu: uma execução da rotina com autor seria
            # uma assinatura que ninguém deu.
            models.CheckConstraint(
                condition=(
                    Q(origem=nomes.DE_PESSOA, autor__isnull=False)
                    | (~Q(origem=nomes.DE_PESSOA) & Q(autor__isnull=True))
                ),
                name="ck_diagnostico_autor_so_de_pessoa",
            ),
        ]
        indexes = [
            # A única consulta: a última de cada conjunto.
            models.Index(fields=["conjunto", "-iniciada_em"], name="ix_diagnostico_ultima"),
        ]

    def __str__(self):
        return f"{self.conjunto} de {self.iniciada_em:%d/%m/%Y %H:%M %Z}: {self.veredito}"


class ExecucaoDeRotina(models.Model):
    """A prova de que uma rotina agendada rodou, tenha ou não feito trabalho (FR-12434).

    Era a lacuna L-01 da auditoria de 24/12/2026: fila vazia e temporizador parado deixavam o mesmo
    rastro, que era nenhum.
    """

    rotina = models.CharField(max_length=32, primary_key=True, choices=_escolhas(nomes.ROTINAS))
    iniciada_em = models.DateTimeField()
    concluida_em = models.DateTimeField()
    desfecho = models.CharField(max_length=8, choices=_escolhas(nomes.DESFECHOS_DE_ROTINA))
    resumo = models.CharField(max_length=200, blank=True, default="")
    # Não muda quando a execução falha: é dele que sai a situação da rotina (FR-12437).
    ultimo_sucesso_em = models.DateTimeField(null=True, blank=True)
    # O primeiro registro: a referência da rotina que roda e nunca teve sucesso.
    registrada_desde = models.DateTimeField()

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(rotina__in=nomes.ROTINAS), name="ck_rotina_conhecida"
            ),
            models.CheckConstraint(
                condition=Q(desfecho__in=nomes.DESFECHOS_DE_ROTINA), name="ck_rotina_desfecho"
            ),
        ]

    def __str__(self):
        return f"{self.rotina}: {self.desfecho} em {self.concluida_em:%d/%m/%Y %H:%M %Z}"
