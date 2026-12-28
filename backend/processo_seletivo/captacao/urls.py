"""Incluídas por `interface/urls.py`, no espaço de nomes da gestão, como as de `coincidencias`."""

from django.urls import path

from processo_seletivo.captacao import views, views_dos_convites

urlpatterns = [
    path("", views.central, name="central-de-captacao"),
    path("dados", views.dados, name="central-de-captacao-dados"),
    # O convite (233): a tela de quem convida, e a de quem recebeu o link.
    path(
        "editais/<uuid:edital_id>/quem-acompanha",
        views_dos_convites.quem_acompanha,
        name="central-de-captacao-quem-acompanha",
    ),
    path(
        "editais/<uuid:edital_id>/quem-acompanha/<uuid:convite_id>/reenviar",
        views_dos_convites.reenviar,
        name="central-de-captacao-convite-reenviar",
    ),
    path(
        "editais/<uuid:edital_id>/quem-acompanha/<uuid:convite_id>/retirar",
        views_dos_convites.retirar,
        name="central-de-captacao-convite-retirar",
    ),
    path(
        "convite/<uuid:convite_id>", views_dos_convites.convite, name="central-de-captacao-convite"
    ),
    path(
        "convite/<uuid:convite_id>/codigo",
        views_dos_convites.convite_codigo,
        name="central-de-captacao-convite-codigo",
    ),
    path("sair", views_dos_convites.sair, name="central-de-captacao-sair"),
]
