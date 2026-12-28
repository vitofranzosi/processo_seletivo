"""Quem vê a central sem ser da gestão: o e-mail convidado (233) e a TV da parede (234)."""

import uuid

from django.db import models
from django.db.models import Q


class ConviteParaAcompanhar(models.Model):
    """Uma pessoa, um Edital. O mesmo e-mail tem quantos convites receber (FR-13501).

    **Quem acompanha é o e-mail, e não o convite**: provado o controle dele por um deles, a central
    mostra todos os Editais em que ele tem acesso. A pessoa não tem conta no GPS, e pode nem ser do
    Ifes.

    Retirar não apaga: a linha diz quem teve acesso, de quando até quando.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    edital = models.ForeignKey(
        "processos.Edital", on_delete=models.PROTECT, related_name="convites_para_acompanhar"
    )
    nome = models.CharField(max_length=150)
    email_canonico = models.CharField(max_length=254)
    convidado_por = models.CharField(max_length=255)
    convidado_em = models.DateTimeField()
    # A última vez em que o servidor de correio aceitou o convite; vazio, ele não saiu.
    enviado_em = models.DateTimeField(null=True, blank=True)
    # A última vez em que a pessoa provou o e-mail com o código.
    entrou_em = models.DateTimeField(null=True, blank=True)
    retirado_por = models.CharField(max_length=255, blank=True)
    retirado_em = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["edital", "email_canonico"],
                condition=Q(retirado_em__isnull=True),
                name="um_convite_vigente_por_email",
            )
        ]
        indexes = [models.Index(fields=["email_canonico"], name="convite_por_email")]

    def __str__(self):
        return f"Convite {self.pk}"


class Televisao(models.Model):
    """O aparelho na parede da sala, e o link com que ele abre a central (234).

    **O link é da unidade, e não de quem o criou**: a pessoa pode sair, e a TV continua. Aqui mora
    só o resumo da chave (FR-13605). Retirar não apaga: a linha diz o que esteve ligado, de quando
    até quando.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    unidade = models.CharField(max_length=100)
    nome = models.CharField(max_length=80)
    # Vazio quer dizer todos os da unidade, inclusive os que abrirem depois (FR-13604).
    editais = models.ManyToManyField("processos.Edital", blank=True, related_name="+")
    rodizio = models.BooleanField(default=False)
    resumo = models.CharField(max_length=64, unique=True)
    # Quando nasceu o link em vigor: gerar outro muda este instante, e não o da criação.
    link_de = models.DateTimeField()
    criada_por = models.CharField(max_length=255)
    criada_em = models.DateTimeField()
    consultou_em = models.DateTimeField(null=True, blank=True)
    retirada_por = models.CharField(max_length=255, blank=True)
    retirada_em = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["unidade", "nome"],
                condition=Q(retirada_em__isnull=True),
                name="uma_tv_em_vigor_por_nome",
            )
        ]

    def __str__(self):
        return f"TV {self.pk}"
