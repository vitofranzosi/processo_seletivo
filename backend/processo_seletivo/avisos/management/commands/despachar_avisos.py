"""`manage.py despachar_avisos` — uma execução do despacho, pelo timer do systemd (066).

**A saída é diferente de 0 só quando a conexão com o servidor de correio não abre** (contracts/
despacho.md). É isso que aciona o `OnFailure=ps-alerta@%n.service` do runbook: chave desligada, nada
a fazer e outra execução em curso são estados normais, e alertar por eles ensinaria a ignorar o
alerta.

**Toda execução deixa registro, tenha ou não enviado alguma coisa** (222, FR-12434). Fila vazia e
temporizador parado deixavam o mesmo rastro, que era nenhum: o registro é o que permite ao
diagnóstico do ambiente dizer que o despacho rodou há um minuto. Desligado pela chave, não registra
— a rotina não se aplica.
"""

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from processo_seletivo.avisos.application.despacho import ConexaoNaoAbriu, despachar
from processo_seletivo.diagnostico import rotinas
from processo_seletivo.diagnostico.domain.nomes import ROTINA_DESPACHO


class Command(BaseCommand):
    help = "Despacha os avisos aos candidatos pendentes (066): uma execução, com limite por minuto."

    def add_arguments(self, parser):
        parser.add_argument(
            "--limite",
            type=int,
            default=None,
            help="Teto de destinatários nesta execução (padrão: AVISOS_LIMITE_POR_MINUTO).",
        )

    def handle(self, *args, limite=None, **options):
        iniciada_em = timezone.now()
        try:
            resumo = despachar(limite=limite)
        except ConexaoNaoAbriu as erro:
            rotinas.registrar(
                ROTINA_DESPACHO,
                iniciada_em=iniciada_em,
                sucesso=False,
                resumo="a conexão com o servidor de correio não abriu",
            )
            raise CommandError(
                f"Despacho de avisos: {erro}. Nada saiu; a próxima execução tenta."
            ) from erro
        except Exception as erro:
            rotinas.registrar(
                ROTINA_DESPACHO,
                iniciada_em=iniciada_em,
                sucesso=False,
                resumo=f"interrompido ({type(erro).__name__})",
            )
            raise
        if not resumo.desabilitado:
            # Outra execução em curso também registra: esta rodou, e o temporizador está vivo.
            rotinas.registrar(
                ROTINA_DESPACHO,
                iniciada_em=iniciada_em,
                # A geração inteira que falha é falha da rotina (213). O erro de um aviso só, não:
                # ela rodou, e um dado estranho a deixaria "sem sucesso" por dias, escondendo a
                # parada de verdade. Ele vai no resumo, e o aviso, na fila do diagnóstico.
                sucesso=not resumo.falha_nos_lembretes,
                resumo=str(resumo),
            )
        self.stdout.write(f"Despacho de avisos: {resumo}.")
