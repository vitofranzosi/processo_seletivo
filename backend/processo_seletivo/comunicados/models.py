"""O rascunho e o comunicado publicado (192, data-model.md, T-002).

**Duas tabelas, e o sem efeito mora no próprio ato que o produz.** O rascunho é mutável e não é dado
normativo: guarda o que alguém escreve, com revisão para a gravação concorrente. O comunicado
publicado é append-only nas três camadas — `save`/`delete` recusam aqui, o gatilho da migration
recusa no banco e o provisionamento retira o privilégio (`seguranca/papeis.py`).

**O sem efeito não altera o alvo** (FR-9444, D-003): o ato que torna outro sem efeito aponta para
ele em `torna_sem_efeito`, e a situação do alvo é derivada (`domain/situacao.py`). Uma tabela à
parte para o "ato de sem efeito" precisaria de número, documento e autoridade — exatamente as
colunas daqui —, e duplicaria o molde.

**Nenhum campo de Perfil, curso ou polo** (FR-9405): o comunicado é do Edital inteiro, e o título e
o texto dizem a quem se dirige.
"""

import uuid

from django.db import models
from django.db.models import Q

from processo_seletivo.processos.models import Edital

LIMITE_DO_TITULO = 150
LIMITE_DO_TEXTO = 6000
LIMITE_DO_MOTIVO = 1000


class RascunhoDeComunicado(models.Model):
    """O que alguém está escrevendo: invisível ao público, sem número (FR-9416, FR-9417).

    **É do Edital, e não de quem o criou** (FR-9412): qualquer pessoa com a capacidade de
    elaborar, no escopo, o continua ou descarta. Não há trava de edição; a gravação concorrente é
    recusada pela revisão (FR-9453, T-012), e o texto de quem perdeu volta à tela.
    """

    class Situacao(models.TextChoices):
        RASCUNHO = "RASCUNHO", "Rascunho"
        DESCARTADO = "DESCARTADO", "Descartado"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    edital = models.ForeignKey(
        Edital, on_delete=models.PROTECT, related_name="rascunhos_de_comunicado"
    )
    # Os limites são da publicação (FR-9418), e não do campo: o rascunho pode guardar além deles,
    # com o aviso, para que o texto colado não se perca antes de a pessoa o encurtar.
    titulo = models.TextField(blank=True, default="")
    texto = models.TextField(blank=True, default="")
    autoridade_id = models.UUIDField(null=True, blank=True)
    alvo = models.ForeignKey(
        "Comunicado",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="rascunhos_de_substituto",
    )
    motivo_do_sem_efeito = models.TextField(blank=True, default="")
    revisao = models.PositiveIntegerField(default=1)
    situacao = models.CharField(max_length=12, choices=Situacao.choices, default=Situacao.RASCUNHO)
    criado_por = models.CharField(max_length=255)
    criado_em = models.DateTimeField()
    alterado_por = models.CharField(max_length=255)
    alterado_em = models.DateTimeField()
    descartado_por = models.CharField(max_length=255, blank=True, default="")
    descartado_em = models.DateTimeField(null=True, blank=True)
    publicado_como = models.OneToOneField(
        "Comunicado",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="rascunho",
    )

    class Meta:
        constraints = [
            # O motivo só existe com alvo: sem alvo, não teria a quem se referir. O substituto
            # **pode** ficar sem motivo enquanto rascunho (FR-9418: o rascunho se guarda
            # incompleto), e quem apaga o motivo vê o aviso na prévia; a publicação o recusa
            # (`motivo_invalido`), e o ato publicado continua exigindo os dois juntos.
            models.CheckConstraint(
                condition=Q(alvo__isnull=False) | Q(motivo_do_sem_efeito=""),
                name="ck_rascunho_motivo",
            ),
            models.CheckConstraint(
                condition=(
                    Q(situacao="DESCARTADO", descartado_em__isnull=False)
                    | (~Q(situacao="DESCARTADO") & Q(descartado_em__isnull=True))
                ),
                name="ck_rascunho_descarte",
            ),
            models.CheckConstraint(condition=Q(revisao__gte=1), name="ck_rascunho_revisao"),
        ]
        indexes = [models.Index(fields=["edital", "situacao"])]

    def __str__(self):
        return self.titulo or "(sem título)"

    @property
    def aberto(self):
        """Se ainda se escreve nele: nem descartado, nem publicado."""
        return self.situacao == self.Situacao.RASCUNHO and self.publicado_como_id is None


class Comunicado(models.Model):
    """O comunicado publicado: append-only, numerado por Edital, com documento PDF/A (FR-9435).

    **O conteúdo público é a fonte da página e do documento** (D-007): a página não relê o
    rascunho nem reparte o texto, e o que se lê é o que o resumo identifica.

    `publicado_por` é a pessoa da operação, e não aparece no portal (FR-9465): lá vai a autoridade
    responsável, como nos demais atos.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    edital = models.ForeignKey(Edital, on_delete=models.PROTECT, related_name="comunicados")
    numero = models.PositiveIntegerField()
    titulo = models.CharField(max_length=LIMITE_DO_TITULO)
    conteudo_publico = models.BinaryField()
    conteudo_publico_hash = models.CharField(max_length=64)
    documento = models.BinaryField()
    documento_hash = models.CharField(max_length=64)
    publicado_por = models.CharField(max_length=255)
    publicado_em = models.DateTimeField()
    signatario_id = models.UUIDField()
    signatario_nome = models.CharField(max_length=255)
    signatario_cargo = models.CharField(max_length=255)
    signatario_ato_de_nomeacao = models.CharField(max_length=255, blank=True, default="")
    unidade_codigo = models.CharField(max_length=100, blank=True, default="")
    unidade_sigla = models.CharField(max_length=30, blank=True, default="")
    unidade_nome = models.CharField(max_length=255, blank=True, default="")
    unidade_cabecalho = models.JSONField(default=list)
    unidade_local = models.CharField(max_length=120, blank=True, default="")
    # O texto exato que quem publicou marcou (FR-9428). Quem declarou é `publicado_por`, e quando é
    # `publicado_em`: a declaração e a publicação são o mesmo gesto.
    declaracao = models.TextField()
    # O alvo, quando este ato torna outro sem efeito (FR-9441, FR-9442). A FK composta da migration
    # prende o alvo ao mesmo Edital no banco (FR-9445, T-002).
    torna_sem_efeito = models.ForeignKey(
        "self",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="atos_que_o_tornam_sem_efeito",
    )
    motivo_do_sem_efeito = models.TextField(blank=True, default="")
    # O ato de texto gerado, sem substituto (FR-9442). Ele não pode ser alvo (FR-9446): o
    # "restabelecimento" de um comunicado não tem significado no domínio.
    so_sem_efeito = models.BooleanField(default=False)
    # Publicado com o Processo encerrado regularmente (G-1, aprovada em 16/12/2026, FR-9432).
    processo_encerrado = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["edital", "numero"], name="uq_comunicado_numero"),
            models.CheckConstraint(condition=Q(numero__gte=1), name="ck_comunicado_numero"),
            # No máximo uma vez (FR-9445): a trava do Processo serializa os dois pedidos, e esta é
            # a segunda guarda, para que dois "sem efeito" concorrentes nunca gravem ambos.
            models.UniqueConstraint(
                fields=["torna_sem_efeito"],
                condition=Q(torna_sem_efeito__isnull=False),
                name="uq_comunicado_torna_sem_efeito",
            ),
            models.CheckConstraint(
                condition=(
                    Q(torna_sem_efeito__isnull=True, motivo_do_sem_efeito="")
                    | (Q(torna_sem_efeito__isnull=False) & ~Q(motivo_do_sem_efeito=""))
                ),
                name="ck_comunicado_motivo",
            ),
            models.CheckConstraint(
                condition=Q(so_sem_efeito=False) | Q(torna_sem_efeito__isnull=False),
                name="ck_comunicado_so_sem_efeito",
            ),
            models.CheckConstraint(condition=~Q(declaracao=""), name="ck_comunicado_declaracao"),
        ]
        indexes = [models.Index(fields=["edital", "publicado_em"])]

    def __str__(self):
        return f"Comunicado nº {self.numero}"

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise TypeError("Comunicado é append-only")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise TypeError("Comunicado é append-only")
