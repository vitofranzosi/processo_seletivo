"""Frases do diagnóstico: durações e instantes, ditos como uma pessoa diria."""

from datetime import timedelta

from django.utils import timezone


def duracao(intervalo: timedelta) -> str:
    """`há 42 minutos`, sem o "há": quem chama compõe a frase."""
    segundos = max(int(intervalo.total_seconds()), 0)
    if segundos < 90:
        return f"{segundos} segundo{'s' if segundos != 1 else ''}"
    minutos = segundos // 60
    if minutos < 90:
        return f"{minutos} minutos"
    horas = minutos // 60
    if horas < 48:
        return f"{horas} horas"
    return f"{horas // 24} dias"


def instante(quando) -> str:
    return timezone.localtime(quando).strftime("%d/%m/%Y às %H:%M")
