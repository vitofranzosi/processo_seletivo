from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from processo_seletivo.seguranca.models import IdentidadeExterna
from processo_seletivo.seguranca.provedores.ldap_ifes import (
    ATRIBUTO_DE_PRODUCAO,
    NOME_DO_PROVEDOR,
    verificar_endpoint,
)


class Command(BaseCommand):
    help = "Confere TLS, bind técnico e acesso à base sem usar senha de pessoa."

    def handle(self, *args, **options):
        atributo = settings.LDAP_IFES_ATRIBUTO_IDENTIFICADOR
        if (
            IdentidadeExterna.objects.filter(provedor=NOME_DO_PROVEDOR).exists()
            and atributo != ATRIBUTO_DE_PRODUCAO
        ):
            raise CommandError(
                "LDAP institucional: atributo incompatível com identidades existentes."
            )
        uris = tuple(settings.LDAP_IFES_URIS)
        if not uris:
            raise CommandError("LDAP institucional: configuração recusada.")
        falhou = False
        for indice, uri in enumerate(uris, start=1):
            resultado = verificar_endpoint(indice, uri)
            if resultado.aprovado:
                self.stdout.write(
                    f"Endpoint {indice}: TLS válido; bind técnico válido; base acessível."
                )
            else:
                falhou = True
                self.stderr.write(
                    f"Endpoint {indice}: falha em {resultado.etapa}; "
                    f"categoria {resultado.categoria.value}."
                )
        if falhou:
            raise CommandError("LDAP institucional: verificação reprovada.")
        self.stdout.write("LDAP institucional: configuração válida.")
