from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from processo_seletivo.seguranca.models import ReservaDeTentativaInstitucional


class Command(BaseCommand):
    help = "Remove reservas de entrada institucional que já perderam a finalidade."

    def add_arguments(self, parser):
        parser.add_argument("--banco", required=True)

    def handle(self, *args, **options):
        conectado = str(settings.DATABASES["default"]["NAME"])
        if options["banco"] != conectado:
            raise CommandError("--banco deve ser exatamente o banco conectado.")
        corte = timezone.now() - timedelta(seconds=int(settings.LDAP_IFES_JANELA_SEGUNDOS))
        removidas, _ = ReservaDeTentativaInstitucional.objects.filter(
            reservada_em__lte=corte
        ).delete()
        self.stdout.write(f"Reservas de entrada removidas: {removidas}.")
