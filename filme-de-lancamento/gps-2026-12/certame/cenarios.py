"""Carrega cenários de treinamento no banco do filme, com sobrenomes verossímeis.

Os cenários nomeiam as pessoas "Alice Treinamento C18-01" de propósito (FR-4632), para que uma lista
de treinamento nunca passe por real. No filme essa marca vem do próprio filme ("dados fictícios"),
e um sobrenome desses em close desfaz a cena: aqui, e só aqui, o nome ganha um sobrenome comum.
Nada no produto muda; a troca vale para esta execução.

    DB_NAME=ps_gps_lancamento CENARIOS_DE_TREINAMENTO=true uv run python .../certame/cenarios.py C18 C20
"""

import os
import sys

sys.path.insert(0, os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.development")
import django  # noqa: E402

django.setup()

from django.core.management import call_command  # noqa: E402

from processo_seletivo.treinamento import identificadores  # noqa: E402

SOBRENOMES = ("Azevedo", "Barros", "Campos", "Dias", "Esteves", "Farias", "Gomes", "Honorato", "Ibrahim",
              "Jardim", "Lacerda", "Macedo", "Neves", "Oliveira", "Pacheco", "Queiroz", "Ramos", "Siqueira", "Teles", "Viana")
original = identificadores.pessoa


def pessoa(unidade, codigo, rodada, ordem):
    p = original(unidade, codigo, rodada, ordem)
    prenome = p["nome"].split(" ")[0]
    return {**p, "nome": f"{prenome} {SOBRENOMES[(ordem * 7 + int(codigo[1:])) % len(SOBRENOMES)]}"}


identificadores.pessoa = pessoa
argumentos = []
for codigo in sys.argv[1:]:
    argumentos += ["--cenario", codigo]
call_command("carregar_cenarios_de_treinamento", "--banco", os.environ["DB_NAME"], *argumentos)
