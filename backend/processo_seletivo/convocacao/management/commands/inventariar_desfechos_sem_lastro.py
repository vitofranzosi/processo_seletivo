"""Os desfechos anteriores à `211` que a regra dela não deixaria registrar (FR-11540 a FR-11542).

**Dois grupos, porque são dois defeitos.** O aceite, ou a regularização, de quem não tinha enviado o
Requerimento de Matrícula que o Edital exige: a pessoa ficou sem como enviá-lo, e a planilha de
matrícula recusa a turma por causa dela. E o não atendimento de quem tinha respondido: enviou algo,
ou já tinha satisfeito tudo.

**Só lê, e a transação o garante** (`SET TRANSACTION READ ONLY`). Não corrige nem sugere correção:
rever um desfecho é decisão da comissão, com motivo, e a spec `212` diz como. **Não imprime nome,
CPF nem e-mail** — a saída de um comando vai para o registro do servidor, e o protocolo basta para
achar a pessoa na tela.

**O não atendimento se lê como no dia em que foi registrado**: o Requerimento é da inscrição, e quem
foi chamado de novo e o enviou depois não tinha respondido àquela chamada. O aceite se lê como está
hoje, porque o que interessa nele é se a planilha de matrícula ainda o recusa.
"""

from django.core.management.base import BaseCommand
from django.db import connection, transaction
from django.utils import timezone

from processo_seletivo.convocacao.application.resposta import respostas_das
from processo_seletivo.convocacao.application.selectors import desfecho_de
from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.convocacao.domain import resposta as dominio
from processo_seletivo.convocacao.models import DesfechoDaConvocacao
from processo_seletivo.processos.domain.finalizacao import PROCESSO_FINAL

_O_REQUERIMENTO = {
    dominio.NAO_COMECADO: "requerimento não começado",
    dominio.COMECADO: "requerimento começado e não enviado",
    dominio.ENVIADO: "requerimento enviado",
}


def desfechos_sem_lastro():
    """`(sem_requerimento, de_quem_respondeu)`, cada um uma lista de `(desfecho, resposta)`."""
    lidos = (
        DesfechoDaConvocacao.objects.filter(
            especie__in=(nomes.NAO_ATENDIMENTO, *nomes.DESFECHOS_QUE_INCLUEM),
            # O que a comissão já releu, para tirar o efeito ou para manter, também (212).
            revisoes__isnull=True,
        )
        # Processo encerrado não recebe mais ato nenhum: o caso não é trabalho.
        .exclude(convocacao__edital__processo__status__in=PROCESSO_FINAL)
        .select_related("convocacao__inscricao", "convocacao__edital")
        .prefetch_related("convocacao__desfechos")
        .order_by("convocacao__edital__year", "convocacao__edital__number", "registrado_em", "id")
    )
    # Só o vigente: o que alguém já sucedeu, com motivo, está resolvido.
    desfechos = [d for d in lidos if desfecho_de(d.convocacao) == d]
    respostas = respostas_das(
        [d.convocacao for d in desfechos],
        ate={
            d.convocacao_id: d.registrado_em
            for d in desfechos
            if d.especie == nomes.NAO_ATENDIMENTO
        },
    )
    sem_requerimento, de_quem_respondeu = [], []
    for desfecho in desfechos:
        lida = respostas[desfecho.convocacao_id]
        if desfecho.especie in nomes.DESFECHOS_QUE_INCLUEM:
            if lida.requerimento.falta:
                sem_requerimento.append((desfecho, lida))
        elif lida.situacao in dominio.RECUSAM_O_NAO_ATENDIMENTO:
            de_quem_respondeu.append((desfecho, lida))
    return sem_requerimento, de_quem_respondeu


class Command(BaseCommand):
    help = (
        "Lista, sem gravar nada, os aceites sem Requerimento enviado e os não atendimentos de quem "
        "tinha respondido, nos Processos em andamento."
    )

    def handle(self, *args, **options):
        with transaction.atomic():
            if connection.vendor == "postgresql":
                with connection.cursor() as cursor:
                    cursor.execute("SET TRANSACTION READ ONLY")
            sem_requerimento, de_quem_respondeu = desfechos_sem_lastro()
        self._grupo("Aceite ou regularização sem Requerimento de Matrícula", sem_requerimento)
        self._grupo("Não atendimento de quem tinha respondido", de_quem_respondeu)

    def _grupo(self, titulo, casos):
        self.stdout.write(titulo)
        for desfecho, lida in casos:
            edital = desfecho.convocacao.edital
            partes = [
                f"Edital {edital.number}/{edital.year}",
                f"inscrição {desfecho.convocacao.inscricao.protocolo}",
                desfecho.get_especie_display().lower(),
                f"{timezone.localtime(desfecho.registrado_em):%d/%m/%Y}",
            ]
            enviados = sum(1 for d in lida.documentos.pedidos if d.apresentado_pela_pessoa)
            if desfecho.especie == nomes.NAO_ATENDIMENTO:
                partes.append(f"{enviados} de {len(lida.documentos.pedidos)} documentos enviados")
            if lida.requerimento.exigido:
                partes.append(_O_REQUERIMENTO[lida.requerimento.situacao])
            self.stdout.write(" · ".join(partes))
        self.stdout.write(f"Total: {len(casos)}.")
