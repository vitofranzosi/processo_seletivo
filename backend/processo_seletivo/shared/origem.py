"""Origem de rede confiável, interpretada uma vez para portal e gestão (186, D-009)."""

from django.conf import settings


def origem_confiavel(request) -> str:
    """Usa o cabeçalho somente atrás do proxy que a implantação declarou — e só a entrada dele.

    **A última entrada do `X-Forwarded-For`, e não a primeira** (revisão de código do #601). O
    proxy do guia de implantação sobrescreve o cabeçalho com `$remote_addr`, e ali as duas são a
    mesma. Mas um proxy que *acrescenta* (`$proxy_add_x_forwarded_for`, a maioria dos
    balanceadores) preserva o que o cliente mandou à esquerda e põe o endereço que ele viu no fim:
    lendo a primeira, um valor aleatório por requisição dava a cada tentativa uma origem nova, e o
    limite por origem do portal e da entrada LDAP nunca chegava (FR-8827). A última é a que o
    proxy declarado escreveu, nas duas configurações.
    """
    if getattr(settings, "PORTAL_ATRAS_DE_PROXY", False):
        encaminhado = request.META.get("HTTP_X_FORWARDED_FOR", "")
        entradas = [entrada.strip() for entrada in encaminhado.split(",") if entrada.strip()]
        if entradas:
            return entradas[-1]
    return request.META.get("REMOTE_ADDR", "")
