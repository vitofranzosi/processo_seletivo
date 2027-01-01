"""O aviso de que o resultado ainda pode mudar, antes de definir as vagas e de convocar (291).

**Avisa, e não impede.** Nenhum comando lê este módulo: quem decide continua podendo definir e
convocar, e a tela só diz o que se sabe. O aviso existia ao definir quem avança, sumia nas duas
decisões seguintes e voltava depois de convocar, quando já não servia.

**A regra é a do corte** (`andamento.espera_da_lista`): uma leitura só para "o prazo de recurso
ainda corre", "há recurso sem decisão" e "falta divulgar". Uma segunda conta do prazo divergiria na
primeira mudança dele.
"""

from dataclasses import dataclass

from django.utils import timezone

TITULO = "Resultado preliminar"
NAO_DIVULGADO = "Resultado ainda não divulgado"


@dataclass(frozen=True)
class Aviso:
    titulo: str
    frase: str
    #: A tela recomenda aguardar: o botão principal passa a ser o de voltar.
    aguardar: bool


def compor(*, natureza, espera, admite_recurso):
    """O `Aviso`, ou `None` com o definitivo no ar. Pura.

    `natureza` é a da publicação vigente, ou `None` sem nenhuma; `espera` é a do corte.
    """
    if natureza is None:
        # Sem prazo de recurso a correr, divulgar antes ou depois não muda quem ocupa.
        if not admite_recurso:
            return None
        return Aviso(
            NAO_DIVULGADO,
            "O prazo para recursos só começa com a divulgação. A classificação ainda pode mudar.",
            True,
        )
    if natureza != "PRELIMINAR":
        return None
    if espera is None:
        depois = "O prazo para recursos terminou, e o " if admite_recurso else "O "
        return Aviso(TITULO, f"{depois}resultado definitivo ainda não foi publicado.", False)
    if espera["ate"]:
        fim = timezone.localtime(espera["ate"])
        quando = f"{fim:%d/%m/%Y}, às {fim:%H}h{fim:%M}"
        frase = f"O prazo para recursos termina em {quando}. A classificação ainda pode mudar."
    else:
        frase = "Há recurso sem conclusão. A classificação ainda pode mudar."
    return Aviso(TITULO, frase, True)


def da_lista(edital, marco, lista_id, *, at=None):
    """O aviso de uma lista, lido do banco."""
    from processo_seletivo.divulgacao.application.selectors import vigente_do_marco
    from processo_seletivo.interface import andamento

    if not marco:
        return None
    publicada = vigente_do_marco(edital=edital, marco_id=str(marco["id"]), lista_id=lista_id)
    espera = andamento.espera_da_lista(
        edital=edital,
        marco=marco,
        lista_id=lista_id,
        at=at or timezone.now(),
        publicada=publicada,
    )
    return compor(
        natureza=publicada.natureza if publicada is not None else None,
        espera=espera if publicada is not None else None,
        admite_recurso=bool((marco.get("appealWindow") or {}).get("admits")),
    )


def das_listas(edital, marco, listas, *, at=None):
    """`[(Aviso, [rótulos])]` de várias listas, sem repetir o mesmo aviso; os rótulos ficam vazios
    quando ele vale para todas. `listas` é `[(lista_id, rótulo)]`."""
    listas = list(listas)
    por_aviso = {}
    for lista_id, rotulo in listas:
        aviso = da_lista(edital, marco, lista_id, at=at)
        if aviso is not None:
            por_aviso.setdefault(aviso, []).append(rotulo)
    return [
        (aviso, [] if len(rotulos) == len(listas) else rotulos)
        for aviso, rotulos in por_aviso.items()
    ]
