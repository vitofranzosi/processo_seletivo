"""O que o Centro do Edital mostra em aberto, para as telas de ato que precisam repeti-lo.

**A derivação do Centro, e não uma terceira lista** (auditoria de experiência operacional de
17/12/2026). Duas telas de ato diziam o contrário do Centro no mesmo instante: a confirmação de
encerrar dizia "Nenhuma pendência registrada no GPS" ao Gestor a quem o Centro dizia "2 ações são
suas" (C14), e a decisão de recurso voltava sem dizer quem age em seguida, quando o Centro já sabia
(C08). Aqui não se deriva nada: o andamento é o da `127` (`andamento.do_edital`), e a composição, a
do Centro (`centro.compor`) — as mesmas linhas, os mesmos títulos e o mesmo "sua" da página do
Edital. O caminho só vai na que é da pessoa; a da outra diz o papel, como o Centro diz.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class ProvidenciaAberta:
    titulo: str
    onde: str
    #: "sua", o papel de quem pratica, "impedida", "pede atenção" ou "aguarda até dd/mm/aaaa".
    quem: str
    url: str = ""
    natureza: str = ""


def do_edital(edital, ator, *, agora=None, naturezas=None):
    """As providências que o Centro mostra a este ator, na ordem dele; `()` sem andamento.

    `naturezas` recorta pelas da `127` (`andamento.RECURSO`, `andamento.RESULTADO`…), para a tela
    que só fala de uma frente do Edital.
    """
    from processo_seletivo.interface import andamento as a
    from processo_seletivo.interface import centro
    from processo_seletivo.interface import providencias as prov

    dados = a.do_edital(edital, ator, agora=agora)
    if dados is None:
        return ()
    itens = []
    for item in centro.compor(edital, dados, alcance=dados.alcance).itens:
        if naturezas is not None and item.p.natureza not in naturezas:
            continue
        if item.p.situacao == a.IMPEDIDO:
            quem = "pede atenção" if item.p.advertencia else "impedida"
        elif item.p.situacao == a.AGUARDA:
            quem = f"aguarda até {item.p.ate:%d/%m/%Y}" if item.p.ate else "aguarda"
        elif item.p.grupo == prov.SUA:
            quem = "sua"
        else:
            papel = item.p.texto_do_papel
            quem = papel[:1].lower() + papel[1:]
        url = item.p.url if item.p.grupo == prov.SUA else ""
        itens.append(
            ProvidenciaAberta(item.titulo, item.p.onde_por_extenso, quem, url, item.p.natureza)
        )
    return tuple(itens)
