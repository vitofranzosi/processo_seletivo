"""O que se guarda para responder a quem pergunta: as tentativas e os envios (235).

**Nenhuma das duas é ato do certame**, e por isso nenhuma é append-only: têm prazo e são apagadas
pela limpeza diária (`application/retencao.py`). O que é ato mora na trilha, que não tem prazo
(decisão 002 da `235`).

**As chaves não têm restrição no banco** (decisão 003): com ela, gravar a tentativa esperaria a
trava de quem estivesse com a inscrição, e a resposta à pessoa atrasaria por causa do registro.
"""

import uuid

from django.db import models
from django.db.models import Q

from processo_seletivo.apoio.domain import nomes
from processo_seletivo.avisos.domain import nomes as dos_avisos


def _sem_trava(para):
    return models.ForeignKey(
        para,
        null=True,
        blank=True,
        db_constraint=False,
        db_index=False,
        on_delete=models.DO_NOTHING,
        related_name="+",
    )


class TentativaNaoConcluida(models.Model):
    """Um ato que a pessoa mandou fazer e o GPS recusou, ou não concluiu por falha própria.

    **Nunca o que ela digitou** (FR-13703): nem nome ou conteúdo de arquivo, nem CPF, telefone ou
    texto de recurso. O `detalhe` leva só o requisito, o tamanho e a página.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    #: Quando o pedido chegou ao GPS, e não quando a recusa ficou pronta.
    ocorrida_em = models.DateTimeField()
    ato = models.CharField(max_length=32, choices=nomes.ATOS.items())
    natureza = models.CharField(max_length=8, choices=nomes.NATUREZAS)
    motivo = models.CharField(max_length=100)
    pessoa = models.CharField(max_length=255, blank=True, default="")
    #: Só no pedido de código, que não tem pessoa a quem se ligar.
    endereco = models.CharField(max_length=254, blank=True, default="")
    edital = _sem_trava("processos.Edital")
    inscricao = _sem_trava("inscricoes.Inscricao")
    detalhe = models.JSONField(default=dict, blank=True)
    correlacao = models.CharField(max_length=100, blank=True, default="")
    referencia = models.CharField(max_length=9, blank=True, default="")

    class Meta:
        indexes = [
            models.Index(fields=["pessoa", "ocorrida_em"], name="tentativa_da_pessoa"),
            models.Index(fields=["endereco", "ocorrida_em"], name="tentativa_do_endereco"),
            models.Index(fields=["referencia"], name="tentativa_pela_referencia"),
            models.Index(fields=["ocorrida_em"], name="tentativa_no_tempo"),
        ]

    def __str__(self):
        return f"{self.ato} em {self.ocorrida_em:%d/%m/%Y %H:%M:%S}: {self.motivo}"


class EnvioDeMensagem(models.Model):
    """Uma mensagem ao candidato, fora da fila dos avisos, e o que o servidor de correio respondeu.

    **Nenhum campo diz entregue, recebida ou lida**, como na fila (066): o GPS só sabe se o servidor
    aceitou. Também não guarda assunto, corpo nem o texto da resposta (FR-13733).
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tipo = models.CharField(max_length=32, choices=nomes.MENSAGENS.items())
    endereco = models.CharField(max_length=254)
    pessoa = models.CharField(max_length=255, blank=True, default="")
    inscricao = _sem_trava("inscricoes.Inscricao")
    #: O pedido de código que esta mensagem leva, para dizer se ele foi usado.
    pedido_id = models.UUIDField(null=True, blank=True)
    iniciado_em = models.DateTimeField()
    #: Nasce indeterminado: se o processo cair no meio, é o que se sabe.
    resultado = models.CharField(max_length=24, default=dos_avisos.INDETERMINADA)
    detalhe_tecnico = models.CharField(max_length=200, blank=True, default="")
    #: O `Message-ID`: é por ele que o setor de correio acha a mensagem nos registros dele.
    identificador = models.CharField(max_length=255, blank=True, default="")
    correlacao = models.CharField(max_length=100, blank=True, default="")

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(resultado__in=dos_avisos.RESULTADOS), name="ck_resultado_do_envio"
            )
        ]
        indexes = [
            models.Index(fields=["endereco", "iniciado_em"], name="envio_do_endereco"),
            models.Index(fields=["pessoa", "iniciado_em"], name="envio_da_pessoa"),
            models.Index(fields=["inscricao", "iniciado_em"], name="envio_da_inscricao"),
            models.Index(fields=["iniciado_em"], name="envio_no_tempo"),
        ]

    def __str__(self):
        return f"{self.tipo} em {self.iniciado_em:%d/%m/%Y %H:%M:%S}: {self.resultado}"
