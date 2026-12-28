from django.urls import path

from processo_seletivo.captacao import views

app_name = "captacao"

urlpatterns = [
    path("", views.central, name="central"),
    path("dados", views.dados, name="dados"),
]
