"""T091 — camada HTTP da observabilidade: health, readiness e métricas.

Separada de `shared/observability.py` porque aquele módulo é carregado pelas settings, antes do
DRF. Fica fora de `/api/v1` por não ser contrato institucional.
"""

import os

from django.conf import settings
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.shortcuts import redirect
from django.urls import reverse
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from processo_seletivo.publicacoes.models_retificacao import VersaoConsolidada
from processo_seletivo.seguranca.application.authorization import require_permission
from processo_seletivo.shared.observability import METRICS_PERMISSION, logger, metrics


def _prefere_html(request):
    """A pessoa pediu tela, ou o cliente aceita qualquer coisa?"""
    aceito = request.headers.get("Accept", "")
    return "text/html" in aceito


class IndexView(APIView):
    """Documento de serviço: quem abre a raiz precisa descobrir o que existe.

    "O que existe" depende de quem pergunta. Um cliente de API precisa dos endpoints; uma pessoa
    que digitou o endereço no navegador precisa das telas, e recebia um JSON que não lhe diz nada.

    A distinção é feita pelo `Accept`, que é o campo que existe para isso: navegador pede
    `text/html` explicitamente, cliente de API pede `application/json` ou `*/*`. `*/*` **não**
    redireciona — quem aceita qualquer coisa não está pedindo tela, e `curl` sem argumento algum
    continua recebendo o documento de serviço.

    **Para qual tela.** A primeira redação levava à gestão, e isso era verdade enquanto `/gestao/`
    era a única que existia. Depois da `009` existem duas, e quem digita o endereço no navegador
    quase nunca é quem elabora Edital: é quem procura vaga. O destino é a vitrine pública, que não
    pede identificação nenhuma; mandar essa pessoa para a gestão a receberia com um seletor de
    identidade institucional que não lhe diz respeito.

    O redirecionamento é temporário. A raiz não mudou de lugar: ela responde coisas diferentes a
    pedidos diferentes, e marcá-lo permanente faria o navegador guardar uma resposta que só valia
    para ele.
    """

    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        if _prefere_html(request):
            return redirect(reverse("portal:vitrine"))
        return Response(
            {
                "service": "Processo Seletivo e Editais — Cefor/IFES",
                "publicApi": "/api/v1/public",
                "adminApi": "/api/v1/admin",
                "operational": {
                    "health": "/health",
                    "readiness": "/readiness",
                    "metrics": "/metrics",
                },
                "publicEndpoints": {
                    "versaoVigente": "/api/v1/public/editais/{editalId}/versao-vigente?em={iso}",
                    "historico": "/api/v1/public/editais/{editalId}/historico",
                    "publicacao": "/api/v1/public/publicacoes/{publicacaoId}",
                    "documento": "/api/v1/public/publicacoes/{publicacaoId}/documento",
                    "retificacao": "/api/v1/public/retificacoes/{retificacaoId}",
                    "versaoConsolidada": "/api/v1/public/versoes/{versaoId}",
                },
                "editaisPublicados": [
                    {
                        "editalId": str(item["edital_id"]),
                        "versaoVigente": (
                            f"/api/v1/public/editais/{item['edital_id']}/versao-vigente"
                        ),
                        "historico": f"/api/v1/public/editais/{item['edital_id']}/historico",
                    }
                    for item in VersaoConsolidada.objects.values("edital_id").distinct()[:20]
                ],
            }
        )


class HealthView(APIView):
    """Liveness: responde sem tocar em dependência externa."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        return Response({"status": "ok"})


class ReadinessView(APIView):
    """Readiness: banco no ar, nenhuma migration pendente e a raiz dos arquivos gravável.

    A raiz entra porque o volume pode não montar: o ponto de montagem continua existindo, vazio, e o
    sistema seguiria no ar sem os documentos dos candidatos. O manual cria a raiz **dentro** do
    volume, e por isso basta conferir que ela existe — sem o volume, ela não está lá.
    """

    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        verificacoes = {
            "database": self._database(),
            "migrations": self._migrations(),
            "files": self._files(),
        }
        pronto = all(verificacoes.values())
        return Response(
            {"status": "ready" if pronto else "not_ready", "checks": verificacoes},
            status=200 if pronto else 503,
        )

    def _database(self):
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                return cursor.fetchone() == (1,)
        except Exception:  # noqa: BLE001 — readiness reporta indisponibilidade, não propaga
            logger.exception("readiness_database_indisponivel")
            return False

    def _migrations(self):
        try:
            executor = MigrationExecutor(connection)
            return not executor.migration_plan(executor.loader.graph.leaf_nodes())
        except Exception:  # noqa: BLE001 — idem
            logger.exception("readiness_migrations_indisponivel")
            return False

    def _files(self):
        raiz = settings.ARQUIVOS_CANDIDATOS_RAIZ
        disponivel = os.path.isdir(raiz) and os.access(raiz, os.W_OK | os.X_OK)
        if not disponivel:
            logger.error("readiness_arquivos_indisponivel")
        return disponivel


class MetricsView(APIView):
    """Métricas de conflito exigem permissão, como qualquer leitura administrativa."""

    def get(self, request):
        require_permission(request.user, METRICS_PERMISSION)
        return Response(metrics.snapshot())
