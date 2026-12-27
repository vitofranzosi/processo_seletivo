"""As chamadas que dependem de um ato sobre a vaga — a destinação ou a não preenchida (155, R-005).

**Mora aqui, e não na ocupação** (155, R-004): a ocupação não importa a condução, e a pergunta chega
aos atos dela como *callable*, como `pessoas_chamadas` no acréscimo. A tela e o desfecho fazem a
mesma pergunta por aqui.
"""

from processo_seletivo.convocacao.application import selectors as conducao
from processo_seletivo.ocupacao.domain import nomes


def chamadas_dependentes(
    *, edital, perfil_id, marco_id, lista_id, movimento_id=None, nao_preenchida_id=None, at=None
):
    """`[{id, rotulo, ocupa}]`: as chamadas que o desfazimento do ato deixaria sem vaga.

    **Dependente é a chamada vigente do recorte cuja apuração leu o ato**: o movimento em
    `movimentosLidos`, ou a declaração em `naoPreenchidasLidas`. Ela foi feita sobre a conta que o
    ato mudou. Continua dependente enquanto não tem desfecho, ou quando o desfecho a pôs na vaga
    (efeito de inclusão); o desfecho que a tirou da vaga a libera.

    **Na ampla, só quando falta vaga** (revisão de 27/12/2026): quem foi chamado cabe nas vagas que
    ficam sem a destinada, e ela continua livre. A primeira chamada de qualquer titular prendia a
    destinação, com a vaga dela sem ninguém.

    **A destinação tem um segundo alcance** (achado da revisão de 26/12/2026): a vaga que ela mandou
    à ampla pode ter feito titular de lá quem ocupava outra cota, e outra pessoa foi chamada no
    lugar dela. Desfazer devolveria a primeira à cota dela, com a vaga já dada à segunda.
    """
    ato = ("movimentosLidos", movimento_id) if movimento_id else None
    recortes = [(lista_id, *(ato or ("naoPreenchidasLidas", nao_preenchida_id)))]
    if movimento_id:
        from processo_seletivo.ocupacao.application.destinacao import cotas_que_a_vaga_abriu

        recortes += [
            (cota, "movimentosDaAmplaLidos", movimento_id)
            for cota in cotas_que_a_vaga_abriu(edital=edital, movimento_id=movimento_id)
        ]
    dependentes = []
    for lista, chave, alvo in recortes:
        com_vaga = []
        for chamada in conducao.vigentes(
            conducao.convocacoes_do_recorte(
                edital=edital, perfil_id=perfil_id, marco_id=marco_id, lista_id=lista
            )
        ):
            desfecho = conducao.desfecho_de(chamada)
            ocupa = desfecho is not None and desfecho.efeito.especie == nomes.EFEITO_INCLUSAO
            if desfecho is None or ocupa:
                com_vaga.append((chamada, ocupa))
        leram = [
            (chamada, ocupa)
            for chamada, ocupa in com_vaga
            if str(alvo) in {str(i) for i in ((chamada.apuracao.universo or {}).get(chave) or [])}
        ]
        if movimento_id and lista == lista_id:
            if not com_vaga or _cabem_sem_a_destinada(
                edital, perfil_id, marco_id, lista, movimento_id, com_vaga
            ):
                continue
            leram = leram or com_vaga
        dependentes += leram
    if not dependentes:
        return []
    identidades = conducao.identidades_de({c.inscricao_id for c, _ in dependentes})
    return [
        {
            "id": str(chamada.id),
            "rotulo": rotulo_da_pessoa(identidades.get(chamada.inscricao_id) or {}),
            "ocupa": ocupa,
        }
        for chamada, ocupa in dependentes
    ]


def _cabem_sem_a_destinada(edital, perfil_id, marco_id, lista_id, movimento_id, com_vaga):
    from processo_seletivo.ocupacao.application import destinacao, selectors
    from processo_seletivo.ocupacao.domain import apuracao as calculo
    from processo_seletivo.ocupacao.models import MovimentoDeVaga

    recorte = {
        "edital": edital,
        "perfil_id": perfil_id,
        "marco_id": marco_id,
        "lista_id": lista_id,
    }
    _, efetivas = destinacao.efetivas_de_hoje(**recorte)
    destinada = MovimentoDeVaga.objects.values_list("quantidade", flat=True).get(pk=movimento_id)
    nao_preenchidas = calculo.saldo_das_nao_preenchidas(
        (n.especie, n.quantidade) for n in selectors.nao_preenchidas_do_recorte(**recorte)
    )
    pessoas = {chamada.inscricao_id for chamada, _ in com_vaga}
    return len(pessoas) <= efetivas - destinada - nao_preenchidas


def rotulo_da_pessoa(identidade):
    return " — ".join(
        parte for parte in (identidade.get("protocolo"), identidade.get("nome")) if parte
    )


__all__ = ["chamadas_dependentes", "rotulo_da_pessoa"]
