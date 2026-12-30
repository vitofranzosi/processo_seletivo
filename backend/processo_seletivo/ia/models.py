"""O registro do serviço de IA (252).

**A configuração é append-only, e a chave não vai nela** (FR-15617). Quem configurou, quando, por
quê e com que modelo é decisão institucional, e se guarda como as outras. A chave é segredo: mora
cifrada na tabela dela, e **some** quando é substituída, abandonada ou retirada (FR-15616).

**O estado é da configuração** (D-004). A suspensão por mudança de modelo e a última falha ficam
numa linha por configuração; configuração nova nasce sem elas, e por isso conferir de novo retoma.
"""

import uuid

from django.db import models
from django.db.models import Q

from processo_seletivo.ia.domain import nomes


class ChaveDoServico(models.Model):
    """Uma chave de API, cifrada, presa à origem em que foi cadastrada (FR-15611, FR-15614)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    endereco = models.CharField(max_length=500)
    cifrada = models.TextField(blank=True)
    autor = models.CharField(max_length=255)
    criada_em = models.DateTimeField()
    apagada_em = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=(Q(apagada_em__isnull=True) & ~Q(cifrada=""))
                | (Q(apagada_em__isnull=False) & Q(cifrada="")),
                name="ck_chave_de_ia_apagada_sem_valor",
            )
        ]

    def __str__(self):
        # Nunca o valor, nem cifrado: um `repr` cai em log e em página de erro.
        return f"Chave de IA de {self.criada_em:%d/%m/%Y}"


class ConferenciaDoServico(models.Model):
    """Uma conferência: seis itens, um pedido de cada vez (FR-15622, FR-15623).

    Não é ato: é a evidência de um teste, e se apaga depois de 90 dias (FR-15642).
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    chave = models.ForeignKey(ChaveDoServico, on_delete=models.PROTECT, related_name="+")
    modelo = models.CharField(max_length=200)
    estado = models.CharField(max_length=16, default=nomes.EM_CURSO)
    # O que o serviço declarou do modelo ao começar, e o que a conferência já apurou.
    oferta = models.JSONField(default=dict)
    andamento = models.JSONField(default=dict)
    itens = models.JSONField(default=dict)
    falha = models.CharField(max_length=32, blank=True)
    autor = models.CharField(max_length=255)
    criada_em = models.DateTimeField()
    concluida_em = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"Conferência de {self.modelo} — {self.estado}"


class ConfiguracaoDoServico(models.Model):
    """O serviço vigente é a última linha. Append-only, com as duas travas de sempre."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    ordem = models.PositiveIntegerField(unique=True)
    operacao = models.CharField(max_length=32)
    chave = models.ForeignKey(ChaveDoServico, on_delete=models.PROTECT, related_name="+")
    endereco = models.CharField(max_length=500)
    modelo = models.CharField(max_length=200)
    # As instalações que a conferência viu ou que o serviço declarou sob esse nome. Vazia quando o
    # serviço não as informa: aí a troca não se detecta, e a página diz "não comprovado".
    instalacoes = models.JSONField(default=list)
    # Com que nome o modelo respondeu na conferência. O LiteLLM de hoje devolve o nome pedido; o
    # de versões anteriores, o do servidor do modelo, e aí uma troca aparece também aqui.
    respondeu_como = models.JSONField(default=list)
    contexto = models.PositiveIntegerField()
    raciocinio = models.CharField(max_length=16, blank=True)
    tokenizer = models.CharField(max_length=64, blank=True)
    proporcao = models.FloatField(default=0)
    por_chamada = models.PositiveIntegerField(default=0)
    espera = models.PositiveSmallIntegerField()
    simultaneas = models.PositiveSmallIntegerField()
    itens = models.JSONField(default=dict)
    conferida_em = models.DateTimeField()
    conferida_por = models.CharField(max_length=255)
    # O que alguém da infraestrutura confirmou sobre o que o GPS não vê (FR-15628).
    confirmacao = models.TextField(blank=True)
    motivo = models.TextField()
    autor = models.CharField(max_length=255)
    criado_em = models.DateTimeField()

    class Meta:
        ordering = ("ordem",)
        constraints = [
            models.CheckConstraint(
                condition=~Q(motivo__regex=r"^\s*$"), name="ck_config_de_ia_motivo_preenchido"
            ),
            models.CheckConstraint(condition=Q(ordem__gte=1), name="ck_config_de_ia_ordem"),
            models.CheckConstraint(
                condition=Q(espera__gte=nomes.ESPERA_MINIMA, espera__lte=nomes.ESPERA_MAXIMA),
                name="ck_config_de_ia_espera",
            ),
            models.CheckConstraint(
                condition=Q(
                    simultaneas__gte=nomes.SIMULTANEAS_MINIMAS,
                    simultaneas__lte=nomes.SIMULTANEAS_MAXIMAS,
                ),
                name="ck_config_de_ia_simultaneas",
            ),
        ]

    def __str__(self):
        return f"Serviço de IA #{self.ordem} — {self.modelo}"


class EstadoDoServico(models.Model):
    """O que aconteceu com uma configuração depois de gravada. Muda, e não é ato."""

    configuracao = models.OneToOneField(
        ConfiguracaoDoServico, on_delete=models.PROTECT, primary_key=True, related_name="estado"
    )
    suspenso_em = models.DateTimeField(null=True, blank=True)
    instalacao_estranha = models.CharField(max_length=128, blank=True)
    falha = models.CharField(max_length=32, blank=True)
    falha_em = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"Estado do serviço de IA — {'suspenso' if self.suspenso_em else 'em uso'}"
