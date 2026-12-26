"""`manage.py diagnosticar_ambiente [--completo] [--json]` (222, FR-12456 a FR-12460).

É o primeiro consumidor do diagnóstico, e o único que alcança produção antes de a gestão abrir:
quem implanta roda isto no terminal e lê a versão, o veredito, as capacidades e cada verificação.

**Quatro códigos de saída** (D-015), porque a verificação local do servidor precisa separar
"alguém tem de agir agora" de "falta evidência":

- `0` — pronto, ou pronto com ressalvas;
- `1` — não comprovado;
- `2` — comprometido;
- `3` — a execução foi impossível: o banco não respondeu, ou havia outra em curso.

**Os números `1` e `2` também são os de um processo que quebrou e de um argumento errado.** Por isso
qualquer exceção inesperada aqui dentro sai com `3`, e a verificação local do servidor só aceita um
`1` ou um `2` quando a saída traz a linha do veredito: um comando que morreu antes de concluir não
pode ser lido como "não comprovado".
"""

import sys

from django.core.management.base import BaseCommand

from processo_seletivo.diagnostico.application import executar, saida
from processo_seletivo.diagnostico.domain import nomes

CODIGO = {
    nomes.PRONTO: 0,
    nomes.PRONTO_COM_RESSALVAS: 0,
    nomes.NAO_COMPROVADO: 1,
    nomes.COMPROMETIDO: 2,
}
IMPOSSIVEL = 3


class Command(BaseCommand):
    help = "Verifica o ambiente, sem tocar dado de certame, e diz o que encontrou."

    def add_arguments(self, parser):
        parser.add_argument(
            "--completo",
            action="store_true",
            help="Roda todas as verificações, inclusive a amostra de integridade dos documentos.",
        )
        parser.add_argument(
            "--json", action="store_true", help="Saída estruturada, para outro programa."
        )
        parser.add_argument(
            "--origem",
            choices=(nomes.DO_COMANDO, nomes.DA_ROTINA),
            default=nomes.DO_COMANDO,
            help="Quem pediu: `rotina` é o que a verificação local do servidor passa.",
        )

    def handle(self, *args, **options):
        conjunto = nomes.COMPLETA if options["completo"] else nomes.CONTINUA
        try:
            resultado = executar.executar(conjunto=conjunto, origem=options["origem"])
        except executar.EmCurso:
            self.stderr.write("Há outra verificação em curso: nada foi executado.")
            sys.exit(IMPOSSIVEL)
        except executar.Impossivel as erro:
            # O banco não respondeu: nada pôde ser lido nem gravado, e por isso nada é mostrado
            # como operacional.
            self.stderr.write(
                f"O diagnóstico não pôde executar ({erro}): o banco de dados não respondeu, e "
                "nenhuma verificação foi concluída."
            )
            sys.exit(IMPOSSIVEL)
        except Exception as erro:  # noqa: BLE001 — nenhum erro daqui pode sair como 1 ou 2
            self.stderr.write(
                f"O diagnóstico não pôde executar ({type(erro).__name__}): nenhuma verificação "
                "foi concluída."
            )
            sys.exit(IMPOSSIVEL)
        dados = resultado.dados
        self.stdout.write(saida.estruturada(dados) if options["json"] else saida.legivel(dados))
        sys.exit(CODIGO[dados["veredito"]])
