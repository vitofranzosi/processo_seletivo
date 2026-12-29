"""Incluídas por `interface/urls.py`, no espaço de nomes da gestão, como as de `captacao` (236)."""

from django.urls import path

from processo_seletivo.apoio import recuperacao, views

urlpatterns = [
    path("", views.procurar, name="apoio"),
    path("pessoas/<uuid:conta_id>", views.pessoa, name="apoio-pessoa"),
    path("pessoas/<uuid:conta_id>/recuperar", recuperacao.recuperar, name="apoio-recuperar"),
    path(
        "pessoas/<uuid:conta_id>/recuperar/<uuid:recuperacao_id>/requerimento",
        recuperacao.requerimento,
        name="apoio-requerimento",
    ),
    path(
        "pessoas/<uuid:conta_id>/inscricoes/<uuid:inscricao_id>/reenviar-confirmacao",
        views.reenviar_confirmacao,
        name="apoio-reenviar-confirmacao",
    ),
    path("enderecos/<uuid:pedido_id>", views.endereco, name="apoio-endereco"),
    path("equipe/<path:subject>", views.da_equipe, name="apoio-equipe"),
    path("codigos/<str:codigo>", views.codigo, name="apoio-codigo"),
]
