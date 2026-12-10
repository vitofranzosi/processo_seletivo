"""Elimina bytes vencidos sem apagar metadados, hash ou referências decisórias (182)."""

from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from processo_seletivo.coincidencias.models import (
    ConsultaCadastral,
    EliminacaoDeEvidencia,
    EvidenciaDeIdentificacao,
)
from processo_seletivo.inscricoes.storage import ArmazenamentoPrivado
from processo_seletivo.processos.models import ProcessoSeletivo
from processo_seletivo.publicacoes.application.selectors import effective_version
from processo_seletivo.publicacoes.domain.elevacao import elevar
from processo_seletivo.shared.api.problems import DomainError


class Command(BaseCommand):
    help = "Elimina bytes vencidos das evidências privadas de coincidência de CPF."

    def add_arguments(self, parser):
        parser.add_argument("--banco", required=True)
        parser.add_argument("--dry-run", action="store_true")

    def handle(self, *args, **options):
        conectado = settings.DATABASES["default"]["NAME"]
        if options["banco"] != conectado:
            raise CommandError(f"O banco confirmado ({options['banco']}) não é o conectado.")
        agora = timezone.now()
        candidatos = []
        for processo in ProcessoSeletivo.objects.filter(
            status__in=(ProcessoSeletivo.Status.ENCERRADO, ProcessoSeletivo.Status.CANCELADO)
        ):
            for edital in processo.editais.all():
                try:
                    conteudo = elevar(effective_version(edital_id=edital.pk, at=agora).content)
                except DomainError:
                    continue
                politica = conteudo.get("coincidentCpfRule") or {}
                prazo = politica.get("retentionDays")
                if not isinstance(prazo, int) or prazo <= 0:
                    continue
                if agora < processo.last_changed_at + timedelta(days=prazo):
                    continue
                candidatos.extend(
                    ("evidencia", item, processo, prazo)
                    for item in EvidenciaDeIdentificacao.objects.filter(
                        solicitacao__caso__edital=edital,
                        eliminacao__isnull=True,
                    ).exclude(arquivo="")
                )
                candidatos.extend(
                    ("consulta", item, processo, prazo)
                    for item in ConsultaCadastral.objects.filter(
                        caso__edital=edital,
                        eliminacao__isnull=True,
                    ).exclude(comprovante="")
                )
        if options["dry_run"]:
            self.stdout.write(f"Dry-run: {len(candidatos)} arquivo(s) elegível(is).")
            return
        eliminadas = 0
        armazenamento = ArmazenamentoPrivado()
        for tipo, item, processo, prazo in candidatos:
            with transaction.atomic():
                # A evidência é append-only e a role de runtime não pode travá-la. O Processo é o
                # agregado mutável acima dela e serializa eliminação, revisão e novos atos.
                ProcessoSeletivo.objects.select_for_update().get(pk=processo.pk)
                modelo = type(item).objects.get(pk=item.pk)
                if EliminacaoDeEvidencia.objects.filter(**{tipo: modelo}).exists():
                    continue
                nome = modelo.arquivo.name if tipo == "evidencia" else modelo.comprovante.name
                armazenamento.delete(nome)
                EliminacaoDeEvidencia.objects.create(
                    **{tipo: modelo},
                    encerramento_do_processo_em=processo.last_changed_at,
                    prazo_de_guarda_dias=prazo,
                    eliminada_em=agora,
                    executada_por="sistema:eliminacao-de-evidencias-cpf",
                )
                eliminadas += 1
        self.stdout.write(f"{eliminadas} arquivo(s) eliminado(s); metadados preservados.")
