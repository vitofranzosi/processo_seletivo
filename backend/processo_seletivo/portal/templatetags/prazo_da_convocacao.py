"""O prazo da convocação nos templates do portal, pela função única (121, FR-3873, FR-3875).

Os dados do ato, a lista e o acompanhamento escreviam a data e a hora do prazo com o filtro `date`,
ao lado da data — a mesma conta feita de novo em cada template. A FR-3873 pede uma função só para o
portal e o e-mail: estes filtros a chamam, e uma mudança de formato ou de fuso nela alcança todas as
telas do candidato de uma vez.
"""

import re

from django import template
from django.utils.html import escape, format_html, linebreaks
from django.utils.safestring import mark_safe

from processo_seletivo.portal import obrigacoes

register = template.Library()

#: Só `http` e `https`, e sem a pontuação que fecha a frase (214, FR-11880). O `urlize` do Django
#: também faz link de `www.` e de e-mail, e a comissão pode ter escrito qualquer coisa ali.
_ENDERECO = re.compile(r"https?://[^\s<>\"']+[^\s<>\"'.,;:!?)\]]")


@register.filter
def data_e_hora_do_prazo(instante):
    """*"12/11/2026, às 17h00"*, ou vazio sem instante."""
    return obrigacoes.data_e_hora(instante) if instante else ""


@register.filter
def ate_o_prazo(vencimento):
    """*"até 12/11/2026, às 17h00"*, ou vazio sem vencimento (FR-3747 da `118`)."""
    return obrigacoes.ate(vencimento)


@register.filter
def texto_da_comissao(texto):
    """O texto livre do ato, escapado, com os endereços em link e as quebras de linha (214)."""
    partes, fim = [], 0
    for achado in _ENDERECO.finditer(texto or ""):
        partes.append(escape(texto[fim : achado.start()]))
        partes.append(
            format_html('<a href="{0}" rel="noopener noreferrer">{0}</a>', achado.group())
        )
        fim = achado.end()
    partes.append(escape((texto or "")[fim:]))
    # Uma linha só dispensa o parágrafo; com mais, o Django já sabe quebrar.
    montado = "".join(str(parte) for parte in partes)
    if "\n" in montado:
        montado = linebreaks(montado, autoescape=False)
    return mark_safe(montado)  # noqa: S308 — cada pedaço digitado passou por `escape`
