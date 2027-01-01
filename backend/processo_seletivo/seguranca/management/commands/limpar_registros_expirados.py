"""`manage.py limpar_registros_expirados --banco <nome>` — a limpeza diária, num comando só (222).

Antes, a unidade do servidor encadeava três comandos: se o primeiro falhasse, os outros dois não
rodavam, e um deles era uma função chamada por `shell -c` (L-11 da auditoria de 24/12/2026). Aqui
são sete partes, **cada uma no seu `try`** (FR-12439, D-013): a falha de uma não impede as
outras, e o registro de execução diz qual falhou.

| Parte | O que apaga |
|---|---|
| sessões | as sessões expiradas (`clearsessions`) |
| pedidos de código | o resumo do código, dos encerrados há mais de uma hora; e os vencidos (235) |
| reservas de entrada | as tentativas de entrada pelo diretório que já perderam a finalidade |
| diagnósticos | as execuções do diagnóstico com mais de 90 dias |
| mensagens de teste | as mensagens de teste do diagnóstico com mais de 90 dias (224) |
| tentativas | as tentativas não concluídas vencidas (235) |
| envios | os registros de envio de mensagem vencidos (235) |
| jornadas de inscrição | a ligação com a pessoa, das paradas há mais de 30 dias (266) |

**Nada daqui é dado do certame.** O que se apaga é registro operacional com prazo declarado; os
atos, as publicações e a trilha não são tocados por este comando.

Sai com erro se alguma parte falhou, para o alerta da operação tocar.
"""

from datetime import timedelta

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from processo_seletivo.diagnostico import rotinas
from processo_seletivo.diagnostico.domain.nomes import ROTINA_LIMPEZA


def _sessoes():
    call_command("clearsessions")
    return "sessões expiradas"


def _pedidos_de_codigo():
    from processo_seletivo.identidade.application.desafio import (
        esvaziar_terminais,
        limpar_terminais,
    )

    esvaziar_terminais()
    return f"{limpar_terminais()} pedidos de código"


def _reservas_de_entrada():
    from processo_seletivo.seguranca.models import ReservaDeTentativaInstitucional

    corte = timezone.now() - timedelta(seconds=int(settings.LDAP_IFES_JANELA_SEGUNDOS))
    removidas, _ = ReservaDeTentativaInstitucional.objects.filter(reservada_em__lte=corte).delete()
    return f"{removidas} reservas de entrada"


def _diagnosticos():
    return f"{rotinas.apagar_diagnosticos_antigos()} diagnósticos antigos"


def _mensagens_de_teste():
    return f"{rotinas.apagar_mensagens_de_teste_antigas()} mensagens de teste antigas"


def _tentativas():
    from processo_seletivo.apoio.application.retencao import apagar_tentativas_vencidas

    return f"{apagar_tentativas_vencidas()} tentativas não concluídas"


def _envios():
    from processo_seletivo.apoio.application.retencao import apagar_envios_vencidos

    return f"{apagar_envios_vencidos()} registros de envio"


def _conferencias_de_ia():
    from processo_seletivo.ia.application.configuracao import limpar

    return f"{limpar()} conferências do serviço de IA"


def _experimentos():
    from processo_seletivo.duvidas.application.experimentar import apagar_vencidos

    return f"{apagar_vencidos()} experimentos do assistente"


def _perguntas_dos_visitantes():
    from processo_seletivo.duvidas.application.uso import apagar_vencidas

    return f"{apagar_vencidas()} perguntas de visitantes"


def _jornadas_de_inscricao():
    from processo_seletivo.jornada_de_inscricao.fechamento import fechar_as_paradas

    return f"{fechar_as_paradas()} ligações entre pessoa e jornada de inscrição"


PARTES = (
    ("sessões", _sessoes),
    ("pedidos de código", _pedidos_de_codigo),
    ("reservas de entrada", _reservas_de_entrada),
    ("diagnósticos", _diagnosticos),
    ("mensagens de teste", _mensagens_de_teste),
    ("tentativas", _tentativas),
    ("envios", _envios),
    ("conferências de IA", _conferencias_de_ia),
    ("experimentos", _experimentos),
    ("perguntas de visitantes", _perguntas_dos_visitantes),
    ("jornadas de inscrição", _jornadas_de_inscricao),
)


class Command(BaseCommand):
    help = "Apaga os registros operacionais vencidos: sessões, pedidos de código e outros."

    def add_arguments(self, parser):
        # O mesmo cuidado de `limpar_reservas_de_entrada`: um comando que apaga diz em que banco.
        parser.add_argument("--banco", required=True)

    def handle(self, *args, **options):
        conectado = str(settings.DATABASES["default"]["NAME"])
        if options["banco"] != conectado:
            raise CommandError("--banco deve ser exatamente o banco conectado.")
        iniciada_em = timezone.now()
        feitas, falhas = [], []
        for nome, parte in PARTES:
            try:
                feitas.append(parte())
            except Exception as erro:  # noqa: BLE001 — a falha de uma parte não impede as outras
                falhas.append(f"{nome} ({type(erro).__name__})")
                self.stderr.write(f"Limpeza: a parte “{nome}” falhou ({type(erro).__name__}).")
        resumo = "removidos: " + ", ".join(feitas) if feitas else "nada removido"
        if falhas:
            resumo = f"falhou: {', '.join(falhas)}; {resumo}"
        rotinas.registrar(
            ROTINA_LIMPEZA, iniciada_em=iniciada_em, sucesso=not falhas, resumo=resumo
        )
        self.stdout.write(f"Limpeza: {resumo}.")
        if falhas:
            raise CommandError(f"Limpeza incompleta: {', '.join(falhas)}.")
