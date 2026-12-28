"""Incluídas por `interface/urls.py`, no espaço de nomes da gestão, como as de `coincidencias`."""

from django.urls import path

from processo_seletivo.captacao import views

urlpatterns = [
    path("", views.central, name="central-de-captacao"),
    path("dados", views.dados, name="central-de-captacao-dados"),
]
