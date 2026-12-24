""" "Verificar tudo agora": a verificação completa pedida por uma pessoa (224, FR-12625 a FR-12631).

**A execução é a da `222`, a mesma do comando** (FR-12625): este módulo só decide se ela pode
começar, quem a pediu, e a põe na trilha. Nenhuma regra de verificação mora aqui.

**Dentro do pedido da página, sem fila** (D-009). A execução tem teto de 30 segundos, e o sistema
não tem fila de tarefas: criar uma para um gesto de meio minuto seria a maior peça da feature.

**Uma transação só, com trava consultiva** (D-008). O intervalo é lido, a execução roda e o evento
da trilha é gravado sob a mesma trava: o segundo clique durante a espera não obtém a trava e
recebe "há uma verificação em curso", sem executar e sem esperar (FR-12628, UX-3909). E a execução
pedida por pessoa nunca fica sem o evento dela: ou ficam os dois, ou nenhum (FR-12629).

**O pedido recusado não grava nada** — nem execução, nem evento.
"""

import hashlib

from django.db import connection, transaction
from django.utils import timezone

from processo_seletivo.auditoria.application import record_event
from processo_seletivo.diagnostico.application import acesso, executar
from processo_seletivo.diagnostico.domain import limites, nomes
from processo_seletivo.shared.api.problems import DomainError

#: A trava do pedido pela página. É outra, e não a da execução: a da execução é de sessão, e esta
#: é de transação, para o intervalo e a execução serem lidos e gravados sob o mesmo cadeado.
TRAVA_DO_PEDIDO = int.from_bytes(hashlib.sha256(b"diagnostico:pedido").digest()[:8], "big") >> 1

OPERACAO = "ambiente.verificacao_pedida"

EM_INTERVALO = "verificacao_em_intervalo"
EM_CURSO = "verificacao_em_curso"
IMPOSSIVEL = "verificacao_impossivel"

FRASE_EM_CURSO = "Há uma verificação em curso. O resultado aparece aqui quando ela terminar."
FRASE_IMPOSSIVEL = (
    "A verificação não pôde ser executada: o banco de dados não respondeu ao registro dela. O "
    "resultado mostrado abaixo é o anterior, e não um resultado novo."
)


def _obter_a_trava() -> bool:
    # Fora do PostgreSQL é no-op, como as outras travas: o SQLite serializa a escrita inteira.
    if connection.vendor != "postgresql":
        return True
    with connection.cursor() as cursor:
        cursor.execute("SELECT pg_try_advisory_xact_lock(%s)", [TRAVA_DO_PEDIDO])
        return bool(cursor.fetchone()[0])


def ultima_pedida():
    """A execução mais recente pedida por uma pessoa — a referência do intervalo (FR-12627)."""
    from processo_seletivo.diagnostico.models import ExecucaoDoDiagnostico

    return (
        ExecucaoDoDiagnostico.objects.filter(origem=nomes.DE_PESSOA)
        .order_by("-iniciada_em")
        .first()
    )


def _recusa_do_intervalo(ultima):
    pedida = timezone.localtime(ultima.iniciada_em)
    proxima = timezone.localtime(ultima.iniciada_em + limites.INTERVALO_ENTRE_VERIFICACOES)
    return DomainError(
        EM_INTERVALO,
        f"A última verificação pedida foi às {pedida:%H:%M}. A próxima pode ser pedida a partir "
        f"das {proxima:%H:%M}.",
        429,
    )


def pedir(ator, *, correlation_id=""):
    """Roda a verificação completa em nome de quem pediu, e devolve o registro dela.

    Levanta `DomainError` com `verificacao_em_intervalo`, `verificacao_em_curso` ou
    `verificacao_impossivel`. Em nenhum dos três casos há execução nem evento gravado.
    """
    pessoa = acesso.exigir_pessoa(ator)
    with transaction.atomic():
        if not _obter_a_trava():
            raise DomainError(EM_CURSO, FRASE_EM_CURSO, 409)
        ultima = ultima_pedida()
        if (
            ultima is not None
            and timezone.now() - ultima.iniciada_em < limites.INTERVALO_ENTRE_VERIFICACOES
        ):
            raise _recusa_do_intervalo(ultima)
        try:
            resultado = executar.executar(
                conjunto=nomes.COMPLETA, origem=nomes.DE_PESSOA, autor=pessoa
            )
        except executar.EmCurso:
            # A rotina de cinco minutos, ou o comando, está rodando neste instante.
            raise DomainError(EM_CURSO, FRASE_EM_CURSO, 409) from None
        except executar.Impossivel:
            raise DomainError(IMPOSSIVEL, FRASE_IMPOSSIVEL, 503) from None
        registro = resultado.registro
        record_event(
            actor=ator,
            permission=acesso.PERMISSAO,
            operation=OPERACAO,
            aggregate=registro,
            now=registro.iniciada_em,
            correlation_id=correlation_id,
            new_state=registro.veredito,
            new_revision=None,
            # O registro da execução é apagado em 90 dias, e o evento fica: por isso leva o
            # veredito. Não leva evidência nem endereço de servidor (D-013).
            detalhe={"veredito": registro.veredito, "conjunto": registro.conjunto},
        )
    return registro
