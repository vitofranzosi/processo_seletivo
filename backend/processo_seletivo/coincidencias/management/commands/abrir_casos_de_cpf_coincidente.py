"""Abre os casos das coincidências de CPF anteriores à `193` (FR-9511, T-010).

Até a `193`, só o Edital cuja versão publicada trazia a regra abria caso. Desde ela, todo Edital
abre — mas a detecção acontece no envio, e as inscrições já enviadas não passam por ela de novo.
Este comando passa: agrupa as inscrições enviadas por Edital e CPF normalizado e, onde há duas ou
mais identidades e nenhum caso, chama a mesma detecção do envio sobre a inscrição mais recente.

**Por comando, e não por migration.** A migration de dados que chamasse a aplicação quebraria na
primeira mudança futura de modelo, e reescrever a detecção com os modelos históricos duplicaria a
regra. Rodar duas vezes não cria nada na segunda.

**Sem aviso ao candidato quando as inscrições já terminaram**: o aviso pediria um documento que já
não se pode enviar. O aviso operacional à presidência, ou aos Gestores, sai como no envio.
"""

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import Count
from django.utils import timezone

from processo_seletivo.coincidencias.application.casos import atualizar_apos_submissao
from processo_seletivo.coincidencias.application.evidencias import periodo_do_envio
from processo_seletivo.coincidencias.models import CasoDeCpfCoincidente
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.processos.domain.finalizacao import PROCESSO_FINAL

#: Os Editais em que o caso ainda é trabalho: os mesmos que "Minhas atividades" lê. Abrir caso em
#: Edital cancelado, ou em Processo encerrado, mandaria à presidência um aviso sem trabalho atrás.
ESTADOS_DO_EDITAL = ("PUBLICADO", "ENCERRADO")


class Command(BaseCommand):
    help = "Abre os casos das coincidências de CPF enviadas antes da 193 (idempotente)."

    def add_arguments(self, parser):
        parser.add_argument("--banco", required=True)
        parser.add_argument("--dry-run", action="store_true")

    def handle(self, *args, **options):
        conectado = settings.DATABASES["default"]["NAME"]
        if options["banco"] != conectado:
            raise CommandError(f"O banco confirmado ({options['banco']}) não é o conectado.")
        agora = timezone.now()
        grupos = (
            Inscricao.objects.filter(
                status=Inscricao.Status.SUBMETIDA,
                edital__status__in=ESTADOS_DO_EDITAL,
            )
            .exclude(edital__processo__status__in=PROCESSO_FINAL)
            .values("edital_id", "cpf_normalizado")
            .annotate(identidades=Count("identity_subject", distinct=True))
            .filter(identidades__gte=2)
            .order_by("edital_id", "cpf_normalizado")
        )
        existentes = set(CasoDeCpfCoincidente.objects.values_list("edital_id", "cpf_normalizado"))
        a_abrir = [
            (grupo["edital_id"], grupo["cpf_normalizado"])
            for grupo in grupos
            if (grupo["edital_id"], grupo["cpf_normalizado"]) not in existentes
        ]
        ja_existiam = len(grupos) - len(a_abrir)
        if options["dry_run"]:
            self.stdout.write(
                f"Casos de CPF coincidente: {len(a_abrir)} a abrir, {ja_existiam} já existiam."
            )
            return
        periodos = {}
        abertos = 0
        for edital_id, cpf in a_abrir:
            if edital_id not in periodos:
                periodos[edital_id] = periodo_do_envio(edital_id, agora)
            with transaction.atomic():
                inscricao = (
                    Inscricao.objects.select_related("versao_aceita")
                    .filter(
                        edital_id=edital_id,
                        cpf_normalizado=cpf,
                        status=Inscricao.Status.SUBMETIDA,
                    )
                    .order_by("-submitted_at", "-protocolo", "-id")
                    .first()
                )
                caso = atualizar_apos_submissao(
                    inscricao=inscricao,
                    versao=inscricao.versao_aceita,
                    agora=agora,
                    avisar_candidatos=periodos[edital_id].aberto,
                )
            abertos += caso is not None
        self.stdout.write(
            f"Casos de CPF coincidente: {abertos} abertos, {ja_existiam} já existiam."
        )
