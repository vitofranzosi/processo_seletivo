"""As seis tabelas da integração, todas append-only (210, data-model).

**Três camadas, como nos avisos da `066`**: o `save()` e o `delete()` daqui, o gatilho da migration
`0001` e o privilégio ausente (`seguranca/papeis.py::TABELAS_APPEND_ONLY`).

**Nenhuma guarda o conteúdo enviado nem dado pessoal** (FR-11413, FR-11419, FR-11420). O evento cita
o ato pelo UUID e pelo tipo da origem; o CPF e os e-mails só existem na memória da execução que
monta o corpo.

**Nenhuma FK para as tabelas dos atos.** Uma FK com `PROTECT` daria a esta integração voz sobre a
tabela da inscrição, da convocação e do Edital, e poria a migration deste app no grafo das deles. O
UUID basta para ler, e a leitura é a única coisa que se faz com eles.
"""

import uuid

from django.db import models
from django.db.models import Q

from processo_seletivo.integracao_ifes_ads.domain import nomes


def _escolhas(valores):
    return [(valor, valor) for valor in valores]


class _AppendOnly(models.Model):
    """A primeira camada: o ORM recusa alterar e excluir. O gatilho e o privilégio são as outras."""

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise TypeError(f"{type(self).__name__} é append-only")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise TypeError(f"{type(self).__name__} é append-only")


class EventoDeConversao(_AppendOnly):
    """Um ato do GPS que deve chegar ao ifes-ads, registrado na descoberta (D-002).

    **A chave primária é o próprio `id_evento`**, determinístico (D-005): duas descobertas do mesmo
    ato colidem aqui. A restrição de origem é a segunda porta, pela mesma razão.
    """

    id_evento = models.UUIDField(primary_key=True, editable=False)
    tipo = models.CharField(max_length=32, choices=_escolhas(nomes.TIPOS))
    tipo_origem = models.CharField(max_length=24, choices=_escolhas(nomes.ORIGENS))
    origem_id = models.UUIDField()
    # Para a situação e a liberação, e nada mais: o id do Edital não é dado pessoal.
    edital_id = models.UUIDField()
    ocorrido_em = models.DateTimeField()
    descoberto_em = models.DateTimeField()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["tipo", "tipo_origem", "origem_id"], name="uq_evento_de_conversao_origem"
            ),
            models.CheckConstraint(
                condition=Q(tipo__in=nomes.TIPOS), name="ck_evento_de_conversao_tipo"
            ),
            models.CheckConstraint(
                condition=Q(tipo_origem__in=nomes.ORIGENS), name="ck_evento_de_conversao_origem"
            ),
        ]
        indexes = [models.Index(fields=["ocorrido_em"], name="ix_evento_conversao_ocorrido")]

    def __str__(self):
        return f"{self.tipo} {self.id_evento}"


class TentativaDeEntrega(_AppendOnly):
    """O início de uma tentativa, gravado e confirmado **antes** da chamada ao ifes-ads (D-001).

    Tentativa sem resultado, achada por quem tem a trava global, é de uma execução que morreu. Aqui
    ela volta à fila como `interrompida` (FR-11417), ao contrário do aviso da `066`: o ifes-ads
    ignora o `id_evento` repetido, e repetir é seguro.
    """

    evento = models.ForeignKey(
        EventoDeConversao, on_delete=models.PROTECT, related_name="tentativas"
    )
    numero = models.PositiveSmallIntegerField()
    iniciada_em = models.DateTimeField()

    class Meta:
        constraints = [
            # A última porta contra a tentativa duplicada: duas execuções que escapassem da trava
            # colidiriam aqui.
            models.UniqueConstraint(fields=["evento", "numero"], name="uq_tentativa_de_entrega")
        ]

    def __str__(self):
        return f"tentativa {self.numero} do evento {self.evento_id}"


class ResultadoDaEntrega(_AppendOnly):
    """O que a tentativa produziu (D-007). Nunca o corpo da resposta, nem a mensagem da exceção."""

    tentativa = models.OneToOneField(
        TentativaDeEntrega, on_delete=models.PROTECT, related_name="resultado"
    )
    resultado = models.CharField(max_length=16, choices=_escolhas(nomes.RESULTADOS))
    codigo_http = models.PositiveSmallIntegerField(null=True, blank=True)
    # O `erro` do contrato ou a classe da exceção local. **Nunca** mensagem, corpo ou URL.
    codigo_erro = models.CharField(max_length=64, blank=True, default="")
    proxima_em = models.DateTimeField(null=True, blank=True)
    registrado_em = models.DateTimeField()

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(resultado__in=nomes.RESULTADOS), name="ck_resultado_da_entrega"
            ),
            # A próxima tentativa existe se, e só se, a falha é temporária: a definitiva espera a
            # liberação, e a entrega é final.
            models.CheckConstraint(
                condition=(
                    Q(resultado__in=nomes.TEMPORARIAS, proxima_em__isnull=False)
                    | (~Q(resultado__in=nomes.TEMPORARIAS) & Q(proxima_em__isnull=True))
                ),
                name="ck_resultado_da_entrega_proxima",
            ),
        ]
        # O retorno do destino e a sonda (D-014) perguntam, a cada minuto, o que foi registrado
        # depois de um instante: sem o índice, a pergunta percorreria a tabela inteira.
        indexes = [models.Index(fields=["registrado_em"], name="ix_resultado_entrega_registro")]

    def __str__(self):
        return f"{self.resultado} — tentativa {self.tentativa_id}"


class LiberacaoDeEventos(_AppendOnly):
    """O ato da operação que devolve eventos em falha definitiva à fila (FR-11425)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    motivo = models.TextField()
    liberado_por = models.CharField(max_length=255)
    liberado_em = models.DateTimeField()
    # O filtro usado, por extenso, para quem lê a situação depois.
    criterio = models.CharField(max_length=255)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=~Q(motivo=""), name="ck_liberacao_com_motivo"),
            models.CheckConstraint(condition=~Q(liberado_por=""), name="ck_liberacao_com_autor"),
        ]

    def __str__(self):
        return f"liberação {self.id}"


class EventoLiberado(_AppendOnly):
    liberacao = models.ForeignKey(
        LiberacaoDeEventos, on_delete=models.PROTECT, related_name="eventos"
    )
    evento = models.ForeignKey(
        EventoDeConversao, on_delete=models.PROTECT, related_name="liberacoes"
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["liberacao", "evento"], name="uq_evento_liberado")
        ]

    def __str__(self):
        return f"evento {self.evento_id} na liberação {self.liberacao_id}"


class SinalDeAlerta(_AppendOnly):
    """O alerta de pendência antiga já dado, para não repeti-lo a cada minuto (D-010)."""

    motivo = models.CharField(max_length=24, choices=_escolhas(nomes.MOTIVOS_DE_ALERTA))
    emitido_em = models.DateTimeField()

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(motivo__in=nomes.MOTIVOS_DE_ALERTA), name="ck_sinal_de_alerta_motivo"
            )
        ]

    def __str__(self):
        return f"{self.motivo} em {self.emitido_em}"
