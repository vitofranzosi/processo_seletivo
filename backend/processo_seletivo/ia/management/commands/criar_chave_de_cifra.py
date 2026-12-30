"""Cria a chave de cifra da instalação, se não houver (252, FR-15612).

A subida do contêiner e o `make preparar` o chamam; na VM quem a cria é o `ps-ativar`. Idempotente,
e nunca mostra a chave.
"""

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from processo_seletivo.ia.infrastructure import cofre


class Command(BaseCommand):
    help = "Cria o arquivo da chave de cifra do serviço de IA, se ainda não existir."

    def handle(self, *args, **opcoes):
        if not settings.IA_CHAVE_DE_CIFRA_ARQUIVO:
            raise CommandError("IA_CHAVE_DE_CIFRA_ARQUIVO está vazia.")
        try:
            criada = cofre.criar_arquivo()
        except OSError as falha:
            raise CommandError(
                f"Não foi possível criar a chave de cifra: {type(falha).__name__}."
            ) from None
        situacao = "criada" if criada else "já existe"
        self.stdout.write(f"Chave de cifra do serviço de IA: {situacao}.")
