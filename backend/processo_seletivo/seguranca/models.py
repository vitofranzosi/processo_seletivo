"""A identidade institucional e os vínculos de acesso (106, data-model).

**A pessoa é o `auth.User` do Django, e não um modelo daqui** (`D-001`). O `username` é o
identificador interno estável, `pessoa-<uuid4>`, e é ele que vai ao `subject` dos atos (`D-002`).
O `User` não autoriza nada: `is_superuser`, `is_staff`, os grupos e as permissões do framework são
ignorados, e quem decide o que a pessoa pode é o vínculo (`D-008`).

As três tabelas são append-only nas duas camadas — gatilho e privilégio ausente — e o `save()` é a
terceira, a única que um `QuerySet.update()` não atravessa. "Quem tinha o papel X na unidade Y na
data D" é a pergunta da fiscalização, e tem resposta aqui, e não só na trilha.
"""

import uuid

from django.conf import settings
from django.db import models


class _SoInclui(models.Model):
    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise TypeError(f"{self.__class__.__name__} é append-only")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise TypeError(f"{self.__class__.__name__} é append-only")


class IdentidadeExterna(_SoInclui):
    """Um identificador do provedor, associado a uma pessoa (`D-003`).

    Só localiza a pessoa: o que vai aos atos é o `username`. Trocar de provedor é acrescentar uma
    linha, e o `subject` gravado não muda. **Nunca se associa pelo e-mail**, que muda e se recicla.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    pessoa = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="identidades_externas"
    )
    provedor = models.CharField(max_length=64)
    identificador = models.CharField(max_length=255)
    associada_em = models.DateTimeField()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["provedor", "identificador"], name="uq_identidade_externa_por_provedor"
            ),
            models.UniqueConstraint(
                fields=["pessoa", "provedor"], name="uq_uma_identidade_por_pessoa_e_provedor"
            ),
        ]

    def __str__(self):
        return f"{self.provedor}:{self.identificador}"


class Vinculo(_SoInclui):
    """Pessoa × escopo × papel, com quem concedeu, quando e por quê (`FR-3008`).

    **O papel é o mesmo nos dois alcances** (259): sem Processo, vale em todos os da unidade; com
    ele, só nos Editais daquele. O Processo é da unidade do `escopo`, e o gatilho
    `vinculo_processo_da_unidade` recusa o de outra.

    Não tem `ativo`: encerra-se por uma `RevogacaoDeVinculo`. O modelo da comissão sobrescreve a
    função com `UPDATE`, e o histórico dela fica só na trilha; para acesso, isso não basta.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    pessoa = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="vinculos"
    )
    escopo = models.CharField(max_length=100)
    papel = models.CharField(max_length=64)
    processo = models.ForeignKey(
        "processos.ProcessoSeletivo",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="vinculos",
    )
    concedido_em = models.DateTimeField()
    concedido_por = models.CharField(max_length=255)
    motivo = models.TextField()

    class Meta:
        indexes = [models.Index(fields=["pessoa", "escopo"], name="vinculo_pessoa_escopo")]

    def __str__(self):
        return f"{self.papel}@{self.escopo}"


class RevogacaoDeVinculo(_SoInclui):
    """O encerramento de um vínculo. Um por vínculo: o segundo o banco recusa (`FR-3014`)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    vinculo = models.OneToOneField(Vinculo, on_delete=models.PROTECT, related_name="revogacao")
    revogado_em = models.DateTimeField()
    revogado_por = models.CharField(max_length=255)
    motivo = models.TextField()

    def __str__(self):
        return f"revogação de {self.vinculo_id}"


class SuspensaoDePessoa(_SoInclui):
    """A suspensão global de uma pessoa, com quem, quando e por quê (107, `D-016`, `FR-3149`).

    **Não revoga vínculo nenhum** (`FR-3139`): a pessoa suspensa não tem ator em escopo nenhum, e os
    vínculos dela ficam vigentes e inertes até a reativação. Aberta enquanto não houver
    `ReativacaoDePessoa`. O `is_active` da pessoa é o efeito, escrito na mesma transação; a história
    de quem estava suspenso quando é esta tabela.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    pessoa = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="suspensoes"
    )
    suspensa_em = models.DateTimeField()
    suspensa_por = models.CharField(max_length=255)
    motivo = models.TextField()

    class Meta:
        indexes = [models.Index(fields=["pessoa", "suspensa_em"], name="suspensao_pessoa_quando")]

    def __str__(self):
        return f"suspensão de {self.pessoa_id}"


class ReativacaoDePessoa(_SoInclui):
    """O fim de uma suspensão. Uma por suspensão: a segunda o banco recusa (`FR-3146`)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    suspensao = models.OneToOneField(
        SuspensaoDePessoa, on_delete=models.PROTECT, related_name="reativacao"
    )
    reativada_em = models.DateTimeField()
    reativada_por = models.CharField(max_length=255)
    motivo = models.TextField()

    def __str__(self):
        return f"reativação de {self.suspensao_id}"


class ReservaDeTentativaInstitucional(models.Model):
    """Cota efêmera para chegar ao LDAP; não é história de presença (186, FR-8828)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    login_resumo = models.CharField(max_length=64)
    origem_resumo = models.CharField(max_length=64)
    reservada_em = models.DateTimeField()

    class Meta:
        indexes = [
            models.Index(fields=["login_resumo", "reservada_em"], name="reserva_login_quando"),
            models.Index(fields=["origem_resumo", "reservada_em"], name="reserva_origem_quando"),
            models.Index(fields=["reservada_em"], name="reserva_quando"),
        ]

    def __str__(self):
        return f"reserva institucional em {self.reservada_em.isoformat()}"


class SuspensaoNaUnidade(_SoInclui):
    """A suspensão de uma pessoa **numa** unidade, com quem, quando e por quê (249, FR-15209).

    Tabela própria, e não uma coluna na `SuspensaoDePessoa`: aquela tem efeito global — `is_active`
    e o fim das sessões —, e a unidade não corta o que a pessoa faz noutra (D-006). Não revoga
    papel nem comissão: ficam vigentes e inertes ali. Aberta enquanto não houver a reversão.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    pessoa = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="suspensoes_na_unidade"
    )
    escopo = models.CharField(max_length=100)
    suspensa_em = models.DateTimeField()
    suspensa_por = models.CharField(max_length=255)
    motivo = models.TextField()

    class Meta:
        indexes = [models.Index(fields=["pessoa", "escopo"], name="suspensao_na_unidade")]

    def __str__(self):
        return f"suspensão de {self.pessoa_id} em {self.escopo}"


class ReversaoDeSuspensaoNaUnidade(_SoInclui):
    """O fim de uma suspensão na unidade. Uma por suspensão: a segunda o banco recusa."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    suspensao = models.OneToOneField(
        SuspensaoNaUnidade, on_delete=models.PROTECT, related_name="reversao"
    )
    revertida_em = models.DateTimeField()
    revertida_por = models.CharField(max_length=255)
    motivo = models.TextField()

    def __str__(self):
        return f"reversão de {self.suspensao_id}"
