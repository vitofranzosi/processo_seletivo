from django.urls import include, path

from processo_seletivo.diagnostico.api import MonitoramentoView
from processo_seletivo.shared.api.operacional import (
    HealthView,
    IndexView,
    MetricsView,
    ReadinessView,
)

urlpatterns = [
    # Endpoints operacionais ficam fora de /api/v1: não são contrato institucional.
    path("", IndexView.as_view(), name="index"),
    path("gestao/", include("processo_seletivo.interface.urls")),
    # O canal do candidato (009). Fora de `gestao/` porque é outro ator, com outra sessão e
    # nenhuma capacidade de gestão — e fora de `api/` porque é página, não contrato.
    path("selecoes/", include("processo_seletivo.portal.urls")),
    # A central de captação, para televisão (232). Sem login: restrita no proxy, como o diagnóstico.
    path("central/", include("processo_seletivo.captacao.urls")),
    path("health", HealthView.as_view(), name="health"),
    path("readiness", ReadinessView.as_view(), name="readiness"),
    path("metrics", MetricsView.as_view(), name="metrics"),
    # O veredito do diagnóstico do ambiente, para o monitor externo (222, FR-12461). Restrito no
    # proxy, como o `/readiness`; responde uma palavra e uma idade, e não executa nada.
    path("diagnostico", MonitoramentoView.as_view(), name="diagnostico"),
    path("api/v1/admin/", include("processo_seletivo.processos.api.urls")),
    path("api/v1/admin/", include("processo_seletivo.editais.api.urls")),
    path("api/v1/admin/", include("processo_seletivo.publicacoes.api.urls")),
    path("api/v1/admin/", include("processo_seletivo.auditoria.urls")),
    path("api/v1/public/", include("processo_seletivo.publicacoes.api.public_urls")),
    path("api/v1/public/", include("processo_seletivo.sorteios.api.public_urls")),
]
