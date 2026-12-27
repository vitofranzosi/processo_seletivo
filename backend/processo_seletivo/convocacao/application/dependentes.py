"""As chamadas que dependem de um ato sobre a vaga — a destinação ou a não preenchida (155, R-005).

**Mora aqui, e não na ocupação** (155, R-004): a ocupação não importa a condução, e a pergunta chega
aos atos dela como *callable*, como `pessoas_chamadas` no acréscimo. A tela e o desfecho fazem a
mesma pergunta por aqui.
"""

from processo_seletivo.convocacao.application import selectors as conducao
from processo_seletivo.ocupacao.domain import nomes
from processo_seletivo.ocupacao.domain.apuracao import chave_da_inscricao


def chamadas_dependentes(
    *, edital, perfil_id, marco_id, lista_id, movimento_id=None, nao_preenchida_id=None, at=None
):
    """`[{id, rotulo, ocupa}]`: as chamadas que o desfazimento do ato deixaria sem vaga.

    **Dependente é a chamada vigente do recorte cuja apuração leu o ato**: o movimento em
    `movimentosLidos`, ou a declaração em `naoPreenchidasLidas`. Ela foi feita sobre a conta que o
    ato mudou. Continua dependente enquanto não tem desfecho, ou quando o desfecho a pôs na vaga
    (efeito de inclusão); o desfecho que a tirou da vaga a libera.

    **Na destinação, só quando falta vaga** (revisão de 27/12/2026): a primeira chamada de qualquer
    titular prendia a destinação, com a vaga dela sem ninguém. Desfazer cabe enquanto quem ocuparia
    a lista depois, somado a quem tem chamada em aberto, couber nas vagas que ela teria. **Quem
    ocuparia, e não só quem foi chamado**: com alguém chamado à frente, o titular que ficou para
    trás ainda será chamado, e eram três para duas vagas.

    **A conta alcança também as outras cotas**: a vaga pode ter feito titular da ampla quem ocupava
    outra cota, e outra pessoa foi chamada no lugar dela. Desfazer devolve a primeira à cota dela.
    """
    from processo_seletivo.ocupacao.application import destinacao

    recortes = [(lista_id, "naoPreenchidasLidas", nao_preenchida_id)]
    if movimento_id:
        recortes = [(lista_id, "movimentosLidos", movimento_id)] + [
            (cota, "movimentosDaAmplaLidos", movimento_id)
            for cota in destinacao.cotas_que_a_vaga_abriu(edital=edital, movimento_id=movimento_id)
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
        if movimento_id and com_vaga:
            ocupantes, vagas = destinacao.ocupantes_sem_a_destinada(
                edital=edital, movimento_id=movimento_id, lista_id=lista
            )
            abertas = {chave_da_inscricao(c.inscricao_id) for c, ocupa in com_vaga if not ocupa}
            if len(ocupantes | abertas) <= vagas:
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


def rotulo_da_pessoa(identidade):
    return " — ".join(
        parte for parte in (identidade.get("protocolo"), identidade.get("nome")) if parte
    )


__all__ = ["chamadas_dependentes", "rotulo_da_pessoa"]
