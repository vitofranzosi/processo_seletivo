"""O certame de sorteio com cotas, com quadro de vagas — o cenário que a `016` precisava.

**Por que ele existe, e não bastava o da `014`.** Apurar a ocupação de uma cota exige **ordem
vigente daquele recorte**, e `emitir_ordem` fixa `lista_id` nulo por decisão declarada (PR #85): um
ato computado é sempre o da ampla concorrência, e **só o sorteio emite por lista**. Logo a reversão
de cota e a concorrência concomitante só são alcançáveis aqui.

E é coerente com a amostra: o 28/2026 e o 57/2026 — os dois Editais que declaram reversão e os dois
que têm concorrência concomitante — são certames de **sorteio**.

**O que este módulo acrescenta ao `certame_com_cotas` da `021`** é o quadro de vagas, a declaração
da reversão, e o percurso completo até haver `AtoDeOrdenacao` **por lista**: relação publicada por
recorte, ocorrência observada uma vez, e o sorteio constituído três vezes.

Funções ficam aqui, e a fixture fica no `conftest.py` de cada pasta — a regra que
`tests/fixtures/corte.py` registra para não redefinir fixture no importador.
"""

from tests.fixtures.sorteio import (
    LISTA_PCD,
    LISTA_PPI,
    MARCO,
    METODO,
    marco_com_metodo,
    presidente,
)

LINHA_GERAL = "00000000-0000-4000-8000-000000000841"
LINHA_PPI = "00000000-0000-4000-8000-000000000842"
LINHA_PCD = "00000000-0000-4000-8000-000000000843"

# Os recortes na ordem em que a tela os lista: a linha geral primeiro, as reservas depois.
RECORTES = (None, LISTA_PPI, LISTA_PCD)


def regra_de_corte_do_sorteio(*, etapa_governada, alvo=2, excedente=0):
    """A regra de corte do marco de sorteio, **com Etapa governada declarada**.

    **É ela que torna o caminho positivo da US4 possível.** Sem Etapa governada não há Resultado a
    ler, logo ninguém consta ocupando — e o único caso provável seria o negativo. A `014` deixou a
    Etapa governada obrigatória justamente para não ser inferida.

    O alvo é fixo e não derivado do quadro: derivá-lo exigiria linha para todo recorte que o marco
    ordena, e o que se exercita aqui é ocupação, não a conferência daquela regra.

    `excedente` existe porque a suplência da `019` precisa de faixa **maior que o alvo**: com
    excedente zero não há suplente nenhum, e a vaga que vaga não tem para onde ir. O padrão continua
    zero, e nenhum teste da `016` muda.
    """
    return {
        "targetKind": "FIXED",
        "targetCount": alvo,
        "surplusCount": excedente,
        "tieOutcome": "ADMITS_SURPLUS",
        "governedStage": etapa_governada,
        "continuation": "ALLOWED",
    }


def rascunho_sorteado_com_quadro(
    *,
    geral=2,
    ppi=1,
    pcd=1,
    reversao=None,
    ampla_declarada=None,
    com_corte=False,
    excedente=0,
    sem_corte=False,
    reserva=None,
    alvo=None,
    sequencia=None,
):
    """O rascunho do certame de cotas, com quadro publicado e reversão opcional.

    `reserva` declara o cadastro de reserva, e `alvo` separa o alvo do corte das vagas da ampla: o
    Edital de bolsista da `184` publica zero vaga em todo recorte e corta, ainda assim, quem a
    ordem alcança — sem os dois, o alvo derivado das vagas seria zero e ninguém progrediria.

    **O total do Perfil acompanha o quadro**, senão a conferência da soma da `025` recusa a
    submissão — descobri isso pela recusa `blocking_findings`, que é exatamente onde ela deve
    aparecer.
    """
    from tests.fixtures.comissao import rascunho_com_etapas
    from tests.fixtures.edital import PROFILE_ID

    rascunho = rascunho_com_etapas()
    marco_com_metodo(rascunho, perfil_id=PROFILE_ID, etapa_id=rascunho["stages"][1]["id"])
    if sem_corte:
        # O marco do acervo, sem regra nenhuma: depois da `046` ele só existe publicado antes dela
        # (`FR-752`), e quem o pede publica como acervo (`certame_sorteado_com_quadro`).
        for perfil in rascunho["profiles"]:
            if str(perfil["id"]) == PROFILE_ID:
                perfil["classificationMilestones"][0].pop("cutRule", None)
    if com_corte:
        # A Etapa governada é a **primeira** — a que o marco não enumera —, porque a enumerada é a
        # que produz a ordem. Governar a própria Etapa da ordem faria o corte alimentar o que o
        # alimentou.
        governada = rascunho["stages"][0]["id"]
        for perfil in rascunho["profiles"]:
            if str(perfil["id"]) == PROFILE_ID:
                # **O alvo são as vagas da ampla**, e é a leitura fiel do Edital: o item 8.9 fala
                # de quem foi "sorteado dentro do número de vagas oferecido para ampla
                # concorrência". Um alvo maior que o quadro faria a faixa alcançar suplentes, que é
                # legítimo e é outro cenário — o do teto da ocupação.
                perfil["classificationMilestones"][0]["cutRule"] = regra_de_corte_do_sorteio(
                    etapa_governada=governada,
                    alvo=geral if alvo is None else alvo,
                    excedente=excedente,
                )
    for perfil in rascunho["profiles"]:
        if str(perfil["id"]) != PROFILE_ID:
            continue
        perfil["competitionModalities"] = [
            {
                "id": LISTA_PPI,
                "code": "PPI",
                "name": "Pretos, pardos e indígenas",
                "reservedVacancies": ppi,
            },
            {
                "id": LISTA_PCD,
                "code": "PCD",
                "name": "Pessoas com deficiência",
                "reservedVacancies": pcd,
            },
        ]
        perfil["vacancyTable"] = [
            {"id": LINHA_GERAL, "modalityId": None, "immediateVacancies": geral},
            {"id": LINHA_PPI, "modalityId": LISTA_PPI, "immediateVacancies": ppi},
            {"id": LINHA_PCD, "modalityId": LISTA_PCD, "immediateVacancies": pcd},
        ]
        perfil["immediateVacancies"] = geral + ppi + pcd
        if reversao is not None:
            perfil["vacancyReversion"] = {"kind": reversao}
        if ampla_declarada is not None:
            perfil["generalCompetitionModalityId"] = ampla_declarada
        if reserva is not None:
            from tests.fixtures.snapshot import com_cadastro

            com_cadastro(perfil, reserva)
        if sequencia is not None:
            # A sequência publicada (184, incremento B), já na forma do conteúdo: identidades de
            # Modalidade, `None` para a linha geral.
            perfil["convocationSequence"] = sequencia
    return rascunho


def certame_sorteado_com_quadro(
    gestor,
    api_client,
    manager_headers,
    process_payload,
    *,
    quantos=6,
    prefixo="ocupacao-016-sort",
    cotistas_ppi=1,
    cotistas_pcd=1,
    **quadro,
):
    """Edital publicado, cotistas inscritos, e **uma ordem por recorte** — ampla, PPI e PcD.

    Devolve o dicionário do certame acrescido de `atos`, que mapeia cada `lista_id` ao
    `AtoDeOrdenacao` daquele recorte. É esse mapa que torna a US4 alcançável.
    """
    from processo_seletivo.classificacao.models import AtoDeOrdenacao
    from processo_seletivo.comissoes.domain.funcoes import Funcao
    from processo_seletivo.sorteios.application.ocorrencia import observar_ocorrencia
    from processo_seletivo.sorteios.application.relacao import publicar_relacao
    from processo_seletivo.sorteios.application.sorteio import constituir_sorteio
    from processo_seletivo.sorteios.infrastructure.fontes.loteria_federal import FonteDeTeste
    from tests.fixtures.comissao import constituir, inscrever
    from tests.fixtures.edital import PROFILE_ID
    from tests.fixtures.legado import publicar_como_acervo
    from tests.fixtures.publicacao import publish_original

    publicar = publicar_como_acervo if quadro.get("sem_corte") else publish_original
    edital = publicar(
        api_client,
        manager_headers,
        process_payload,
        draft=rascunho_sorteado_com_quadro(**quadro),
    )
    constituir(gestor, edital.processo, [("maria", Funcao.PRESIDENTE)], prefixo=prefixo)
    # **Os dois primeiros declaram cota, e é isso que a concorrência concomitante exercita**: eles
    # figuram na lista de ampla concorrência **e** na reserva deles, com numeração própria em cada
    # (021, FR-004; 28/2026, itens 4.3.1 e 8.7).
    #
    # `cotistas_ppi` existe porque a suplência da `019` precisa de **mais de um** na mesma lista
    # reservada: com um só, a vaga que vaga não tem para quem ir, e o cenário não alcança o que a
    # `SC-086` mede. O padrão continua sendo um, e nenhum teste da `016` muda.
    declaradas = dict.fromkeys(range(cotistas_ppi), LISTA_PPI)
    # `cotistas_pcd` tem o mesmo motivo (208): se a única PcD ocupa a vaga da ampla, a lista dela
    # fica sem ninguém. O padrão também continua um.
    declaradas |= dict.fromkeys(range(cotistas_ppi, cotistas_ppi + cotistas_pcd), LISTA_PCD)
    inscricoes = inscrever(edital, quantos, primeiro=701, modalidades=declaradas)

    relacoes = {
        lista: publicar_relacao(
            actor=presidente(),
            processo_id=edital.processo_id,
            edital_id=edital.id,
            perfil_id=PROFILE_ID,
            marco_id=MARCO,
            lista_id=lista,
            idempotency_key=f"{prefixo}-relacao-{indice}",
            correlation_id="teste-ocupacao-016",
        )["relacao"]
        for indice, lista in enumerate(RECORTES)
        # A cota que ninguém declarou não tem relação: o comando a recusaria (155).
        if lista is None or lista in declaradas.values()
    }
    # **A ocorrência é uma só para os três recortes**: o sorteio é o mesmo evento, e o que muda por
    # recorte é a relação que ele ordena.
    ocorrencia = observar_ocorrencia(
        actor=presidente(),
        processo_id=edital.processo_id,
        fonte=METODO["source"],
        referencia=METODO["occurrence"],
        idempotency_key=f"{prefixo}-ocorrencia",
        correlation_id="teste-ocupacao-016",
        fonte_externa=FonteDeTeste(),
    )["ocorrencia"]
    # O `lista` não entra no corpo: quem identifica o recorte é a relação, e o sorteio a lê.
    for indice, relacao in enumerate(relacoes.values()):
        constituir_sorteio(
            actor=presidente(),
            processo_id=edital.processo_id,
            edital_id=edital.id,
            relacao_id=relacao,
            ocorrencia_id=ocorrencia,
            idempotency_key=f"{prefixo}-sorteio-{indice}",
            correlation_id="teste-ocupacao-016",
        )
    atos = {
        ato.lista_id: ato for ato in AtoDeOrdenacao.objects.filter(edital=edital, marco_id=MARCO)
    }
    from processo_seletivo.classificacao.application.corte import regra_do_marco
    from processo_seletivo.publicacoes.application.selectors import effective_version

    versao = effective_version(edital_id=edital.id)
    regra = regra_do_marco(versao.content, perfil_id=PROFILE_ID, marco_id=MARCO)
    return {
        "edital": edital,
        "processo": edital.processo,
        "perfil": PROFILE_ID,
        "marco": MARCO,
        "inscricoes": inscricoes,
        "cotista_ppi": inscricoes[0],
        "cotistas_ppi": inscricoes[:cotistas_ppi],
        "cotista_pcd": inscricoes[cotistas_ppi] if cotistas_pcd else None,
        "atos": atos,
        # A Etapa que o corte governa, lida do publicado — é nela que o `HABILITADA` entra.
        "etapa_governada": (regra or {}).get("governedStage"),
    }
