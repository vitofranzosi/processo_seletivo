"""`manage.py liberar_eventos_ao_ifes_ads`: devolve à fila os eventos em falha definitiva (210,
FR-11425).

Por tipo ou por identificador, com motivo e autor obrigatórios. A liberação é append-only, e o prazo
de entrega recomeça a partir dela.
"""

from django.core.management.base import BaseCommand, CommandError

from processo_seletivo.integracao_ifes_ads.application.liberacao import LiberacaoRecusada, liberar
from processo_seletivo.integracao_ifes_ads.domain import nomes


class Command(BaseCommand):
    help = "Libera para nova tentativa os eventos ao ifes-ads em falha definitiva (210)."

    def add_arguments(self, parser):
        alvo = parser.add_mutually_exclusive_group(required=True)
        alvo.add_argument("--tipo", choices=nomes.TIPOS, help="Libera todos os deste tipo.")
        alvo.add_argument("--evento", nargs="+", metavar="ID_EVENTO", help="Libera estes eventos.")
        parser.add_argument("--motivo", required=True, help="Por que liberar: a causa corrigida.")
        parser.add_argument("--por", required=True, help="Quem libera (o seu login).")

    def handle(self, *args, tipo=None, evento=None, motivo="", por="", **options):
        try:
            liberacao, liberados, ignorados = liberar(
                motivo=motivo, por=por, tipo=tipo, eventos=evento or ()
            )
        except LiberacaoRecusada as erro:
            raise CommandError(f"Liberação recusada: {erro}.") from None
        self.stdout.write(
            f"Liberação {liberacao.id}: {liberados} evento(s) de volta à fila "
            f"({liberacao.criterio})"
            + (f"; {ignorados} pedido(s) não estavam em falha definitiva" if ignorados else "")
            + "."
        )
