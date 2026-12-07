from django.urls import path

from processo_seletivo.coincidencias.interface import views

urlpatterns = [
    path("", views.fila, name="coincidencias-fila"),
    path(
        "<uuid:caso_id>/arquivos/<str:origem>/<uuid:arquivo_id>/",
        views.arquivo,
        name="coincidencias-arquivo",
    ),
    path("<uuid:caso_id>/", views.detalhe, name="coincidencias-detalhe"),
]
