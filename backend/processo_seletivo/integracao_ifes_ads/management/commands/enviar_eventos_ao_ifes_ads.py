"""`manage.py enviar_eventos_ao_ifes_ads`: uma execução do envio, pelo timer do systemd (210).

**A saída é diferente de 0 só nos casos da FR-11423**, e da configuração incompleta (FR-11422). É
isso que aciona o `OnFailure=ps-alerta@%n.service` do runbook. Desligada, nada a fazer, outra
execução em curso e falha temporária comum são estados normais: alertar por eles ensinaria a ignorar
o alerta.
"""

from django.core.management.base import BaseCommand, CommandError

from processo_seletivo.integracao_ifes_ads.application.configuracao import ConfiguracaoIncompleta
from processo_seletivo.integracao_ifes_ads.application.envio import enviar_eventos


class Command(BaseCommand):
    help = "Envia ao ifes-ads os eventos de conversão pendentes (210): uma execução, com teto."

    def add_arguments(self, parser):
        parser.add_argument(
            "--limite",
            type=int,
            default=None,
            help="Teto de eventos nesta execução (padrão: o LIMITE_POR_EXECUCAO).",
        )

    def handle(self, *args, limite=None, **options):
        try:
            resumo = enviar_eventos(limite=limite)
        except ConfiguracaoIncompleta as erro:
            raise CommandError(
                f"Envio ao ifes-ads recusado: falta configurar {erro}. Nada foi enviado."
            ) from None
        self.stdout.write(f"Envio ao ifes-ads: {resumo}.")
        if resumo.alertas:
            raise CommandError(
                "Envio ao ifes-ads pede atenção: "
                + "; ".join(resumo.alertas)
                + ". Veja situacao_dos_eventos_ao_ifes_ads."
            )
