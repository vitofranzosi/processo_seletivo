from django.apps import AppConfig


class DiagnosticoConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "processo_seletivo.diagnostico"
    verbose_name = "Diagnóstico do ambiente: verificações só de leitura"
