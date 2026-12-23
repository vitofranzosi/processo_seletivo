"""`manage.py situacao_dos_eventos_ao_ifes_ads`: o que foi, o que espera e o que falhou (210,
FR-11424).

Sem dado pessoal: identificadores, tipos, estados, códigos e instantes.
"""

from django.core.management.base import BaseCommand
from django.utils import timezone

from processo_seletivo.integracao_ifes_ads.application import configuracao
from processo_seletivo.integracao_ifes_ads.application.situacao import situacao


def _quando(instante):
    return timezone.localtime(instante).strftime("%d/%m/%Y %H:%M") if instante else "-"


class Command(BaseCommand):
    help = "Mostra a situação do envio dos eventos de conversão ao ifes-ads (210)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--ultimas", type=int, default=10, help="Quantas falhas definitivas listar."
        )

    def handle(self, *args, ultimas=10, **options):
        retrato = situacao(ultimas=ultimas)
        escrever = self.stdout.write
        escrever(
            "Integração com o ifes-ads: "
            + ("ligada." if configuracao.ligada() else "desligada (nada é enviado).")
        )
        escrever("")
        escrever("Eventos por tipo e estado:")
        if not retrato.totais:
            escrever("  nenhum evento registrado.")
        for tipo in sorted(retrato.totais):
            contagem = ", ".join(
                f"{estado} {total}" for estado, total in sorted(retrato.totais[tipo].items())
            )
            escrever(f"  {tipo}: {contagem}")
        escrever("")
        pendente = retrato.pendente_mais_antigo
        if pendente is None:
            escrever("Pendente mais antigo: nenhum.")
        else:
            escrever(
                f"Pendente mais antigo: {pendente['id_evento']} ({pendente['tipo']}), "
                f"pendente desde {_quando(pendente['pendente_desde'])}, "
                f"ato em {_quando(pendente['ocorrido_em'])}, "
                f"{pendente['tentativas']} tentativa(s), "
                f"último resultado {pendente['ultimo_resultado'] or '-'}."
            )
        escrever("")
        escrever("Últimas falhas definitivas:")
        if not retrato.falhas_definitivas:
            escrever("  nenhuma.")
        for falha in retrato.falhas_definitivas:
            escrever(
                f"  {_quando(falha['registrado_em'])} {falha['id_evento']} ({falha['tipo']}): "
                f"{falha['resultado']} {falha['codigo_http'] or '-'} {falha['codigo_erro'] or '-'}"
                + ("" if falha["ainda_em_falha"] else " (já liberado ou entregue)")
            )
