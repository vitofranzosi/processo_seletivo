"""Observar a ocorrência da fonte — que **não** é o ato, e não decide nada (021, R-006, FR-019).

**A fronteira que a D-010 de fato traça.** O que a proibição alcança é calcular e constituir; ir à
rede não produz ordem nenhuma. Este comando busca o material na fonte e o registra, e para aí: não
calcula chave, não ordena, não cria ato. Fundir a chamada de rede com a transação de banco não
acrescentaria garantia — trocaria uma falha de rede por uma transação longa.

**Toda observação fica registrada, inclusive a que não vira sorteio.** É o controle que torna
visível o descarte de ocorrência: sem ele, alguém poderia observar até a semente agradar e usar só
a última, e o registro contaria uma história limpa (R-006).

**A semente normalizada não nasce aqui** (D-016). Normalizar é regra do método; esta linha é única
por `(fonte, referência)`, e guardar a derivada aqui congelaria a regra do primeiro método que
passasse por ela.
"""

import json
import logging

from django.utils import timezone

from processo_seletivo.avaliacoes.application.trilha import auditar
from processo_seletivo.comissoes.application import (
    comando_de_comissao,
    exigir_base_de_comissao,
)
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.sorteios.infrastructure.fontes import fonte_declarada
from processo_seletivo.sorteios.models import OcorrenciaDaFonte

OBSERVAR = "SORTEIO_OBSERVAR_OCORRENCIA"
ATO = "sorteios:observar-ocorrencia"

logger = logging.getLogger(__name__)


def observar_ocorrencia(
    *,
    actor,
    processo_id,
    fonte,
    referencia,
    idempotency_key,
    correlation_id,
    fonte_externa=None,
    ocorre_em=None,
):
    """Busca na fonte e registra. Idempotente por `(fonte, referência)`, por constraint.

    **A ida à rede acontece antes da transação**, de propósito: manter a conexão aberta enquanto o
    banco espera trocaria um problema por outro, e não há nada a proteger — a leitura da fonte não
    escreve linha nenhuma.

    **Mas ela acontece depois da autorização**, e a ordem entre as duas custou uma revisão para
    aparecer. Antes, a leitura da ocorrência já registrada era devolvida sem autorização nenhuma, e
    a chamada à fonte externa era disparada antes dela: um ator sem base sobre o Processo recebia o
    material bruto de volta e, de quebra, fazia a instituição bater na fonte. É o oposto de negar
    por padrão (Princípio III, FR-062).

    **A autorização acontece duas vezes**, e não é redundância: aqui, sem trava, para não trabalhar
    por quem não pode; e dentro de `comando_de_comissao`, sob a trava, que é onde a decisão vale.
    Entre uma e outra o vínculo pode mudar, e é a segunda que grava.
    """
    exigir_base_de_comissao(actor=actor, processo_id=processo_id)

    ja_registrada = OcorrenciaDaFonte.objects.filter(fonte=fonte, referencia=referencia).first()
    if ja_registrada is not None:
        # Observar duas vezes devolve a mesma linha, e é o que torna a observação idempotente. Não
        # é atalho de desempenho: reobservar e regravar permitiria trocar o material bruto de uma
        # ocorrência já conhecida.
        return _declarado(ja_registrada)

    observacao = (fonte_externa or fonte_declarada(fonte)).observar(
        fonte=fonte, referencia=referencia
    )
    if observacao.falha_de_acesso:
        # **Não conseguir falar com a fonte não é a fonte dizer que não há extração**, e a
        # diferença custava o certame. A indisponibilidade é append-only e consome a cadeia de
        # substituição publicada: gravá-la por causa de uma falha de rede descartaria para sempre a
        # extração que o Edital declarou, ao vivo, e empurraria o sorteio para a seguinte — sem que
        # ninguém tivesse decidido isso e sem caminho de volta.
        #
        # Aqui nada é gravado, e a recusa é repetível: tentar de novo é o ato certo, e é barato.
        #
        # **O detalhe técnico vai ao log, e é daqui que ele sai** (124, FR-3962): o adaptador não
        # conhece a correlação do pedido, e uma linha sem ela não se liga ao clique que a produziu.
        logger.warning(
            "observacao_sem_acesso_a_fonte %s",
            json.dumps(
                {"fonte": fonte, "referencia": referencia, "falhas": list(observacao.falhas)},
                ensure_ascii=False,
                sort_keys=True,
            ),
            extra={"correlationId": correlation_id, "operation": ATO},
        )
        if observacao.concurso_inexistente:
            # **A fonte respondeu, e a resposta não decide** (227): é a mesma para o concurso que
            # ainda vai acontecer e para o que ela não realizou. A frase diz a saída dos dois casos,
            # e a do segundo é a Retificação, porque nada aqui prova que ele não aconteceu.
            raise DomainError(
                "occurrence_not_at_source",
                f"{observacao.evidencia} É a mesma resposta que ela dá ao concurso que ainda não "
                "foi realizado, e por isso nada foi registrado. Se o dia da extração já passou, "
                f"confira no resultado oficial da {fonte}. Se ela já foi realizada, tente de novo "
                "mais tarde. Se não foi, retifique o método declarando outro concurso, ainda por "
                "acontecer, e publique a relação nova.",
                409,
            )
        # **A mensagem é texto, e não Markdown** (124, FR-3963). A tela a imprime por
        # `{{ erro.detalhe }}`, que não interpreta nada: o destaque escrito com asteriscos chegava
        # ao operador como `**nada foi registrado**`, ao vivo.
        #
        # **E a primeira frase vale para toda falha de acesso.** Ela dizia "não foi possível falar
        # com a fonte", e a evidência, logo depois, pode dizer que a Caixa respondeu com um erro: o
        # operador lia as duas coisas na mesma faixa. Que a extração não chegou é verdade nos dois
        # casos; o porquê é da evidência.
        raise DomainError(
            "source_unreachable",
            f"{fonte} não entregou a extração agora, e por isso nada foi registrado: a "
            f"extração {referencia!r} continua sendo a que vale, e observá-la de novo é o "
            "próximo passo. Falha de acesso não é ausência de extração — registrá-la como "
            "indisponibilidade descartaria a extração que o Edital declarou. "
            f"{observacao.evidencia}",
            502,
        )
    if observacao.indisponivel and ocorre_em is not None and timezone.now() < ocorre_em:
        # **"Ainda não" não é "não haverá"** (FR-077). Registrar a ausência como definitiva antes da
        # hora publicada seria consumir a cadeia de substituição de propósito: bastava observar de
        # manhã, a fonte não teria o que publicar, e a regra avançaria sozinha para a extração
        # seguinte — devolvendo à mesa a escolha da ocorrência, com aparência de automatismo.
        raise DomainError(
            "occurrence_not_due_yet",
            f"A extração {referencia!r} está publicada para "
            f"{timezone.localtime(ocorre_em).strftime('%d/%m/%Y às %H:%M')}, e ainda não chegou. "
            "Antes desse instante, a fonte não ter publicado significa que ela ainda não "
            "publicou — e não que não publicará. Observe depois da hora declarada.",
            409,
        )
    if observacao.indisponivel and not observacao.evidencia:
        raise DomainError(
            "source_unavailable_without_evidence",
            "A fonte foi declarada indisponível sem evidência do que se observou. Aplicar a regra "
            "de substituição sem registrar o que a motivou seria afirmar indisponibilidade sem "
            "lastro.",
            502,
        )

    with comando_de_comissao(
        actor=actor,
        processo_id=processo_id,
        operation=ATO,
        payload={"fonte": str(fonte), "referencia": str(referencia)},
        idempotency_key=idempotency_key,
    ) as ctx:
        if ctx.repetido:
            return ctx.desfecho_anterior
        ocorrencia, _criada = OcorrenciaDaFonte.objects.get_or_create(
            fonte=fonte,
            referencia=referencia,
            defaults={
                "material_bruto": observacao.material_bruto,
                "ocorrida_nao_antes_de": observacao.ocorrida_nao_antes_de,
                "observada_em": ctx.now,
                "observada_por": actor.subject,
                "indisponivel": observacao.indisponivel,
                "evidencia": observacao.evidencia,
            },
        )
        auditar(
            actor=actor,
            permissao=ctx.base.permissao,
            operation=OBSERVAR,
            aggregate=ocorrencia,
            now=ctx.now,
            correlation_id=correlation_id,
            reason=(
                observacao.evidencia
                if observacao.indisponivel
                # Vai para a trilha, e continua como os registros anteriores: a 207 mudou o que as
                # telas dizem, e não o que se grava.
                else f"Ocorrência {referencia} de {fonte} observada."
            ),
            idempotency_key=idempotency_key,
        )
        declarado = _declarado(ocorrencia)
        ctx.concluir_sem_resultado(201, declarado)
        return declarado


def _declarado(ocorrencia):
    return {
        "ocorrencia": str(ocorrencia.id),
        "fonte": ocorrencia.fonte,
        "referencia": ocorrencia.referencia,
        "materialBruto": ocorrencia.material_bruto,
        "ocorridaNaoAntesDe": (
            ocorrencia.ocorrida_nao_antes_de.isoformat()
            if ocorrencia.ocorrida_nao_antes_de
            else None
        ),
        "indisponivel": ocorrencia.indisponivel,
        "evidencia": ocorrencia.evidencia,
    }


__all__ = ["ATO", "OBSERVAR", "observar_ocorrencia"]
