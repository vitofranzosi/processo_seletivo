"""O aviso de que o resultado ainda pode mudar, antes de definir as vagas e de convocar (291).

**Avisa, e não impede.** Nenhum comando lê este módulo: quem decide continua podendo definir e
convocar, e a tela só diz o que se sabe. O aviso existia ao definir quem avança, sumia nas duas
decisões seguintes e voltava depois de convocar, quando já não servia.

**O prazo e os recursos vêm de quem impede a publicação definitiva**
(`publicabilidade.o_que_falta_ao_recurso`), e não de uma segunda conta. Só se diz que o prazo
terminou quando é isso que a leitura responde.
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


def compor(*, natureza, pendente=False, prazo=None, admite_recurso=True, refeita=False):
    """O `Aviso`, ou `None` com o definitivo no ar. Pura.

    `natureza` é a da publicação vigente, ou `None` sem nenhuma; `pendente`, se há recurso sem
    conclusão; `prazo`, o fim do que corre; `refeita`, se a classificação de hoje é posterior à
    que foi publicada.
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
    if prazo or pendente:
        partes = []
        if prazo:
            fim = timezone.localtime(prazo)
            quando = f"{fim:%d/%m/%Y}, às {fim:%H}h{fim:%M}"
            partes.append(f"o prazo para recursos termina em {quando}")
        if pendente:
            partes.append("há recurso sem conclusão")
        frase = ", e ".join(partes)
        return Aviso(
            TITULO, f"{frase[:1].upper()}{frase[1:]}. A classificação ainda pode mudar.", True
        )
    if refeita:
        # Publicá-la pode abrir prazo novo: dizer que o prazo terminou seria falar do outro.
        return Aviso(
            TITULO,
            "A classificação foi refeita depois dele, e a nova ainda não foi divulgada.",
            False,
        )
    depois = "O prazo para recursos terminou, e o " if admite_recurso else "O "
    return Aviso(TITULO, f"{depois}resultado definitivo ainda não foi publicado.", False)


def da_lista(edital, marco, lista_id, *, at=None):
    """O aviso de uma lista, lido do banco."""
    from processo_seletivo.classificacao.application.selectors import ato_vigente
    from processo_seletivo.divulgacao.application.selectors import vigente_do_marco
    from processo_seletivo.divulgacao.domain import publicabilidade

    if not marco:
        return None
    marco_id = str(marco["id"])
    admite = bool((marco.get("appealWindow") or {}).get("admits"))
    publicada = vigente_do_marco(edital=edital, marco_id=marco_id, lista_id=lista_id)
    if publicada is None or publicada.natureza != "PRELIMINAR":
        return compor(natureza=publicada and publicada.natureza, admite_recurso=admite)
    ato = ato_vigente(edital=edital, marco_id=marco_id, lista_id=lista_id)
    pendente, prazo = publicabilidade.o_que_falta_ao_recurso(
        edital=edital, marco=marco, ato=ato or publicada.ato, lista_id=lista_id, at=at
    )
    return compor(
        natureza=publicada.natureza,
        pendente=pendente,
        prazo=prazo,
        admite_recurso=admite,
        refeita=ato is not None and ato.id != publicada.ato_id,
    )


def das_listas(edital, marco, listas, *, at=None, sem_ato=()):
    """`[(Aviso, [rótulos])]` de várias listas, sem repetir o mesmo aviso. `listas` é
    `[(lista_id, rótulo)]`; `sem_ato`, os rótulos das que a página mostra e nada pedem: o aviso não
    fala delas, e por isso diz de quais fala."""
    pares = [(da_lista(edital, marco, lista_id, at=at), [rotulo]) for lista_id, rotulo in listas]
    return juntar([*pares, *((None, [rotulo]) for rotulo in sem_ato)])


def juntar(pares):
    """Os avisos iguais juntos, e os rótulos vazios quando um vale para todas as listas."""
    pares = list(pares)
    todas = {rotulo for _, rotulos in pares for rotulo in rotulos}
    por_aviso = {}
    for aviso, rotulos in pares:
        if aviso is not None:
            lugar = por_aviso.setdefault(aviso, [])
            lugar.extend(rotulo for rotulo in rotulos if rotulo not in lugar)
    return [
        (aviso, [] if set(rotulos) == todas else rotulos) for aviso, rotulos in por_aviso.items()
    ]
