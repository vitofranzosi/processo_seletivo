"""De quais Etapas algum ato do GPS depende (127, FR-4060, D-012 dela).

**Por que saiu da gestão** (225, FR-12750). A pergunta nasceu em `interface/andamento.py`, com um
leitor só. O portal passou a precisar dela, para não dizer ao candidato que falta um passo seu numa
Etapa que nada consome, e o portal não importa da gestão. É o movimento de `fase_do_evento.py`. A
Revisão também a lê, para avisar antes de publicar (FR-12715).

Funções puras sobre o conteúdo publicado: nenhuma consulta ao banco.
"""

from processo_seletivo.editais.domain.etapas import declara_publicacao_propria

ESPERADA, SEM_EFEITO = "esperada", "sem_efeito"

#: O que se diz da Etapa "sem efeito" (127, D-010), antes e depois de publicar.
SEM_EFEITO_NO_GPS = (
    "está declarada no Edital, e nenhuma classificação, corte ou sorteio lê o resultado dela"
)


def expectativa_das_etapas(conteudo, perfis=None):
    """`{etapa_id: ESPERADA | SEM_EFEITO}` para as Etapas do conteúdo, pelos marcos de `perfis`.

    **Pergunta a quem já sabe** (D-012): `quem_exige_o_resultado` é o que impede publicar Edital
    com Etapa que nunca consolidaria, pelas três ligações de um marco — enumerada (e não porta),
    governada pelo corte, de habilitação do sorteio. A ela se somam:

    - a Etapa que o **desempate** lê sem o marco a enumerar (114): a ordem a lê, e dizer "nada
      depende dela" seria falso — o complemento de generalidade deixava o ponto "a verificar";
    - a enumerada por marco **de pontuação** que consolida, porta inclusive: a eliminatória
      desfavorável tira a pessoa da ordem, e emitir antes dela é emitir o que envelhece;
    - a **progressão**: a Etapa que consolida e vem antes, pela ordem, de uma esperada filtra quem
      segue nela (`prontidao`, regras 1 e 2) — calculada por ponto fixo, porque a cadeia anda para
      trás.

    `perfis` restringe aos marcos de alguns Perfis (a célula do nível 2 é por Perfil); sem ele, vale
    o Edital inteiro, que é o que o nível 1 cobra.
    """
    from processo_seletivo.classificacao.domain.desempate import etapas_do_desempate
    from processo_seletivo.editais.domain.validation import quem_exige_o_resultado
    from processo_seletivo.resultados.domain.regra import impedimento_da_regra

    perfis = list((conteudo or {}).get("profiles") or []) if perfis is None else list(perfis)
    etapas = {str(e.get("id")): e for e in (conteudo or {}).get("stages") or [] if e.get("id")}
    consolidavel = {eid: impedimento_da_regra(e) is None for eid, e in etapas.items()}
    esperadas = set(quem_exige_o_resultado({**(conteudo or {}), "profiles": perfis}))
    # **Só as que um ato consome puxam a progressão** (D-019). A enumerada por marco de sorteio é
    # esperada — dá visibilidade e recurso —, mas nada a jusante a lê; as que vêm antes dela só a
    # filtrariam, e cobrá-las mandaria avaliar o que não muda nenhum ato.
    for perfil in perfis:
        for marco in perfil.get("classificationMilestones") or []:
            if marco.get("orderProduction") == "POR_SORTEIO" or marco.get("drawMethod"):
                continue
            esperadas.update(etapas_do_desempate(marco))
            esperadas.update(
                str(e) for e in marco.get("stages") or [] if consolidavel.get(str(e), False)
            )
    # **A publicação própria é um ato que lê o resultado** (185, FR-8715, D-006): a Etapa que a
    # declara é esperada pela própria declaração, ainda que nenhum marco a leia. Ela não entra em
    # `consumidas`: nada indica que as Etapas anteriores filtrem quem chega à verificação.
    esperadas.update(eid for eid, etapa in etapas.items() if declara_publicacao_propria(etapa))
    esperadas &= set(etapas)
    consumidas = _consumidas_por_ato(conteudo, perfis) & esperadas
    mudou = True
    while mudou:
        mudou = False
        limite = max((etapas[e].get("order") or 0 for e in consumidas), default=None)
        if limite is None:
            break
        for eid, etapa in etapas.items():
            if eid in esperadas or not consolidavel[eid]:
                continue
            if (etapa.get("order") or 0) < limite:
                esperadas.add(eid)
                consumidas.add(eid)
                mudou = True
    return {eid: (ESPERADA if eid in esperadas else SEM_EFEITO) for eid in etapas}


def _consumidas_por_ato(conteudo, perfis):
    """As Etapas cujo resultado um ato do GPS lê: a ordem por pontuação (enumerada ou desempate), o
    corte que a governa, e a relação do sorteio que a declara de habilitação."""
    from processo_seletivo.classificacao.domain import faixa
    from processo_seletivo.classificacao.domain.desempate import etapas_que_a_ordem_le

    saida = set()
    for perfil in perfis:
        for marco in perfil.get("classificationMilestones") or []:
            governada = faixa.etapa_governada(marco.get("cutRule"))
            if governada:
                saida.add(str(governada))
            habilitacao = (marco.get("drawMethod") or {}).get("qualifyingStageId")
            if habilitacao:
                saida.add(str(habilitacao))
            if not (marco.get("orderProduction") == "POR_SORTEIO" or marco.get("drawMethod")):
                saida.update(etapas_que_a_ordem_le(marco))
    return saida
