"""Os blocos do comunicado em HTML: o único lugar com marcação (192, FR-9419, FR-9421, T-007).

O texto de quem escreveu **nunca** é marcado como seguro: cada pedaço passa por `escape`, e só a
marcação que este filtro escreve — `<p>`, `<ul><li>` e `<a>` — vai como está. O link é só `http`,
`https` ou `mailto` (os padrões de `texto.segmentos` não reconhecem outro esquema), com
`rel="noopener noreferrer"`: a página de destino não alcança a do GPS. O texto do link é o próprio
endereço (UX-1209).
"""

from django import template
from django.utils.html import escape, format_html
from django.utils.safestring import mark_safe

from processo_seletivo.comunicados.domain.texto import segmentos

register = template.Library()


def _com_links(texto):
    partes = []
    for pedaco, href in segmentos(texto):
        if href:
            partes.append(
                format_html(
                    '<a href="{}" rel="noopener noreferrer" class="endereco">{}</a>', href, pedaco
                )
            )
        else:
            partes.append(escape(pedaco))
    return "".join(str(parte) for parte in partes)


@register.filter
def blocos_do_comunicado(blocos):
    """`[{"paragrafo": …} | {"item": …}]` em parágrafos e listas, na ordem escrita (FR-9423)."""
    html, lista = [], []

    def fechar_lista():
        if lista:
            html.append('<ul class="itens-do-comunicado">' + "".join(lista) + "</ul>")
            lista.clear()

    for bloco in blocos or ():
        if "item" in bloco:
            lista.append(f"<li>{_com_links(bloco['item'])}</li>")
        else:
            fechar_lista()
            html.append(f"<p>{_com_links(bloco.get('paragrafo', ''))}</p>")
    fechar_lista()
    return mark_safe("".join(html))  # noqa: S308 — cada pedaço do usuário passou por `escape`.
