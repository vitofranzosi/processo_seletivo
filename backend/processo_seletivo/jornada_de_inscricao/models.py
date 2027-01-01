"""Uma linha por jornada: uma pessoa a caminho de uma vaga, desde o clique em "Inscrever-se" (266).

**Não é ato do certame, e nada decide por ela.** Ela existe para responder quantas jornadas chegam
ao envio e onde as outras param. A linha muda, some, e pode nem ter nascido: a gravação é tentada
uma vez, e a inscrição segue sem ela.

**Duas vidas.** Aberta, a linha sabe de quem é, para juntar o celular e o computador da mesma
pessoa. Fechada, trinta dias depois do último movimento (`fechamento.py`), só guarda a vaga, até
onde se chegou, o começo da pessoa e, de quem se inscreveu, quanto demorou, arredondado.
"""

import uuid

from django.db import models
from django.db.models import Q


class Etapa(models.IntegerChoices):
    """Até onde a jornada chegou. A ordem é a da jornada, e os números são gravados."""

    CLIQUE = 0
    EMAIL = 1
    CODIGO = 2
    CADASTRO = 3
    INSCRICAO = 4
    ENVIO = 5


class Comeco(models.TextChoices):
    """Com que cadastro a pessoa começou. Vazio é "não chegou a se identificar"."""

    PRIMEIRO_ACESSO = "PRIMEIRO_ACESSO", "Primeiro acesso ao GPS"
    INCOMPLETO = "INCOMPLETO", "Já tinha conta, com cadastro incompleto"
    COMPLETO = "COMPLETO", "Já tinha o cadastro completo"


class JornadaDeInscricao(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    # Sem restrição no banco, como nas tentativas (235): com ela, o clique esperaria a trava de quem
    # estivesse com o Edital.
    edital = models.ForeignKey(
        "processos.Edital",
        db_constraint=False,
        db_index=False,
        on_delete=models.DO_NOTHING,
        related_name="+",
    )
    perfil_id = models.UUIDField()
    #: Chegou a esta vaga já dentro da conta: o e-mail e o código foram dispensados, e não feitos.
    ja_identificada = models.BooleanField(default=False)
    comeco = models.CharField(max_length=16, choices=Comeco.choices, blank=True, default="")

    # Só na aberta.
    pessoa = models.CharField(max_length=255, blank=True, default="")
    #: O último pedido de código feito a caminho desta vaga: leva ao e-mail de quem não entrou.
    pedido_id = models.UUIDField(null=True, blank=True)
    clicou_em = models.DateTimeField(null=True, blank=True)
    email_em = models.DateTimeField(null=True, blank=True)
    codigo_em = models.DateTimeField(null=True, blank=True)
    cadastro_em = models.DateTimeField(null=True, blank=True)
    #: O último sinal da pessoa nesta vaga, ainda que não tenha andado: é dele que corre o prazo.
    movimento_em = models.DateTimeField(null=True, blank=True)

    # Só na fechada.
    fechada = models.BooleanField(default=False)
    etapa = models.PositiveSmallIntegerField(null=True, blank=True, choices=Etapa.choices)
    # Arredondados: exatos, a diferença entre os dois seria a da inscrição, e a linha teria dono.
    minutos_ate_abrir = models.PositiveIntegerField(null=True, blank=True)
    minutos_ate_enviar = models.PositiveIntegerField(null=True, blank=True)

    class Meta:
        indexes = [
            models.Index(fields=["edital", "fechada"], name="jornada_do_edital"),
            # Toda entrada procura as jornadas do e-mail provado (`coleta.entrou`).
            models.Index(
                fields=["pedido_id"],
                condition=Q(pedido_id__isnull=False),
                name="jornada_do_pedido",
            ),
        ]
        constraints = [
            # O que "fechada" promete, dito no banco: nem pessoa, nem pedido, nem instante.
            models.CheckConstraint(
                condition=Q(
                    fechada=False,
                    clicou_em__isnull=False,
                    movimento_em__isnull=False,
                    etapa__isnull=True,
                    minutos_ate_abrir__isnull=True,
                    minutos_ate_enviar__isnull=True,
                )
                | Q(
                    fechada=True,
                    etapa__isnull=False,
                    pessoa="",
                    pedido_id__isnull=True,
                    clicou_em__isnull=True,
                    email_em__isnull=True,
                    codigo_em__isnull=True,
                    cadastro_em__isnull=True,
                    movimento_em__isnull=True,
                ),
                name="ck_jornada_fechada_sem_pessoa",
            )
        ]

    def __str__(self):
        return f"Jornada {self.pk}"


class PassoPerdido(models.Model):
    """Um passo que não se conseguiu gravar: em que Edital, e quando (266, FR-17020).

    É o que deixa o relatório saber que falta gente que nunca abriu a inscrição: dela não sobra
    outro sinal. **Sem pessoa nem vaga**, que é dado que não serve aqui. Se nem esta linha entrar,
    resta o log.
    """

    edital = models.ForeignKey(
        "processos.Edital", db_constraint=False, on_delete=models.DO_NOTHING, related_name="+"
    )
    passo = models.CharField(max_length=32)
    ocorrido_em = models.DateTimeField()

    def __str__(self):
        return f"{self.passo} em {self.ocorrido_em:%d/%m/%Y %H:%M}"
