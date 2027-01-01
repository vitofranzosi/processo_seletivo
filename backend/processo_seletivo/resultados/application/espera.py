"""Quem ainda pode chegar à classificação de uma lista, e o que falta a cada um (265).

**Lista vazia não é lista sem ninguém.** A participação exige a habilitação na Etapa anterior, e
quem ainda não a tem some do universo da ordem do mesmo jeito que quem foi eliminado: a ordem saía
dizendo que ninguém concorreu, com gente à espera de avaliação (a P-1 da `128`). E a vaga reservada
passava à ampla pela mesma leitura.

**Uma pergunta só, para os dois atos** que não se desfazem: a ordem vazia e a cessão da vaga. A
participação continua tendo a fonte dela, `prontidao.participacao_detalhada`; aqui só se separa,
entre os que não participam, quem ainda não foi decidido.
"""

from collections import namedtuple
from uuid import UUID

from processo_seletivo.editais.domain import alcance as alcance_da_etapa
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.recursos.application.selectors import (
    etapas_em_disputa,
    reavaliacoes_pendentes,
)
from processo_seletivo.resultados.application import prontidao
from processo_seletivo.resultados.domain.progressao import etapas_anteriores
from processo_seletivo.resultados.domain.regra import impedimento_da_regra
from processo_seletivo.resultados.models import ResultadoEtapa

#: `etapas` são `(id, nome)` das Etapas cujo resultado falta, na ordem do Edital; `corte`, se alguém
#: espera a definição de quem avança num marco anterior; `recurso`, se falta julgar o recurso de
#: quem está fora da lista; `sorteio`, se quem espera foi habilitado e não está no sorteio do marco
#: anterior, que então se refaz antes do corte.
Espera = namedtuple(
    "Espera", ("inscricoes", "etapas", "corte", "recurso", "sorteio"), defaults=(False, False)
)
NINGUEM = Espera(frozenset(), (), False)


def antes_da_ordem(*, edital, conteudo, perfil_id, marco, lista_id, vistos=frozenset(), lidas=None):
    """As inscrições da lista que a ordem do marco não traz e que nenhum resultado decidiu ainda.

    Não conta quem foi eliminado, quem saiu da reserva, na lista reservada, nem quem o corte da
    própria lista deixou de fora, **com o marco daquele corte em dia**: esses já têm resposta. O
    corte da ampla não responde pela reservada: enquanto o dela não sai, ele ainda pode alcançar
    quem a ampla deixou. `vistos` são os marcos já perguntados, quando um alimenta o outro, e
    `lidas` guarda, só durante esta pergunta, o que um deles já leu.
    """
    lidas = {} if lidas is None else lidas
    vigentes = {UUID(str(etapa["id"])): etapa for etapa in conteudo.get("stages") or []}
    enumeradas = sorted(
        (
            vigentes[UUID(str(e))]
            for e in prontidao.etapas_que_formam_a_ordem(marco)
            if UUID(str(e)) in vigentes
        ),
        key=lambda etapa: etapa.get("order") or 0,
        reverse=True,
    )
    da_lista = Inscricao.objects.filter(
        edital=edital, profile_id=perfil_id, status=Inscricao.Status.SUBMETIDA
    )
    if lista_id is not None:
        da_lista = da_lista.filter(modality_id=lista_id)
    modalidades = dict(da_lista.values_list("id", "modality_id"))
    if not modalidades or not enumeradas:
        return NINGUEM

    # Cada inscrição responde à última Etapa enumerada que a alcança, como no universo da ordem.
    esperam, por_decidir, sorteio = {}, set(modalidades), set()
    for etapa in enumeradas:
        _, _, aguardando, fora, _, fora_do_alcance = _participacao(
            lidas, edital, conteudo, etapa["id"]
        )
        aqui = por_decidir - set(fora_do_alcance)
        # **A faixa responde antes da falta de resultado.** Quem um corte em dia deixou de fora não
        # terá o resultado que falta, nesta Etapa nem na seguinte: cobrá-lo não teria fim. Por isso,
        # de quem aguarda, pergunta-se também pela primeira Etapa em que lhe falta resultado.
        fora_de = {etapa["id"]: (etapa, fora & aqui)}
        aguardando = (aguardando & aqui) - fora
        faltas = _primeira_sem_resultado(edital, conteudo, vigentes, aguardando, etapa, modalidades)
        for falta in {UUID(str(e["id"])): e for e in faltas.values() if e is not None}.values():
            daqui = {i for i, e in faltas.items() if e is falta}
            fora_dela = daqui & set(_participacao(lidas, edital, conteudo, falta["id"])[3])
            aguardando -= fora_dela
            fora_de[falta["id"]] = (falta, fora_dela)
        esperam |= dict.fromkeys(aguardando, etapa)
        for de_qual, pessoas in fora_de.values():
            em_jogo, por_sortear = _em_jogo_no_marco_anterior(
                edital,
                conteudo,
                perfil_id,
                de_qual,
                _lista_propria(conteudo, perfil_id, modalidades, pessoas),
                vistos | {str(marco.get("id"))},
                lidas,
            )
            esperam |= dict.fromkeys(em_jogo, de_qual)
            sorteio |= por_sortear
        por_decidir -= aqui
        if not por_decidir:
            break
    esperam = _sem_quem_ja_saiu(esperam, lista_id) if esperam else {}
    lida = _o_que_falta(edital, conteudo, vigentes, esperam, modalidades) if esperam else NINGUEM
    lida = lida._replace(sorteio=not sorteio.isdisjoint(esperam))
    return _com_as_reavaliacoes(edital, lida, vigentes, enumeradas[0], modalidades)


def _participacao(lidas, edital, conteudo, etapa_id):
    chave = str(etapa_id)
    if chave not in lidas:
        lidas[chave] = prontidao.participacao_detalhada(
            edital=edital, etapa_id=etapa_id, conteudo=conteudo, exigir_periodo=False
        )
    return lidas[chave]


def do_recurso(*, edital, conteudo, perfil_id, marco, lista_id, inscricoes):
    """Quem está fora da lista e pode voltar a ela por um recurso ainda sem decisão.

    **Só o recurso que muda a composição.** Quem foi eliminado volta se o recurso alcança toda Etapa
    que o tirou: eliminado em duas e contestando uma, continua fora. Quem só ficou além do corte
    volta pela nota que a classificação daquele corte leu. A disputa de uma Etapa posterior à
    classificação, ou de quem não é desta lista, não segura nada. O julgamento não depende da
    classificação, e por isso a espera sempre termina.
    """
    ordem = {str(e["id"]): e.get("order") or 0 for e in conteudo.get("stages") or []}
    ate = max((ordem.get(str(e), 0) for e in marco.get("stages") or []), default=0)
    inscricoes = set(inscricoes)
    disputas = {
        inscricao: {etapa for etapa in etapas if ordem.get(etapa, ate + 1) <= ate}
        for inscricao, etapas in etapas_em_disputa(edital).items()
        if inscricao in inscricoes
    }
    disputas = {inscricao: etapas for inscricao, etapas in disputas.items() if etapas}
    if not disputas:
        return NINGUEM
    tiraram = {}
    for inscricao, etapa in ResultadoEtapa.vigentes.filter(
        inscricao_id__in=list(disputas), consequencia__in=_saida(lista_id)
    ).values_list("inscricao_id", "etapa_id"):
        if ordem.get(str(etapa), ate + 1) <= ate:
            tiraram.setdefault(inscricao, set()).add(str(etapa))
    do_corte = _lidas_pelos_cortes_anteriores(conteudo, perfil_id, marco)
    voltam = frozenset(
        i
        for i, etapas in disputas.items()
        if (tiraram[i] <= etapas if i in tiraram else etapas & do_corte)
    )
    return Espera(voltam, (), False, recurso=True) if voltam else NINGUEM


def _lidas_pelos_cortes_anteriores(conteudo, perfil_id, marco):
    """As Etapas cuja nota decide quem os outros marcos do Perfil mandam a uma Etapa seguinte."""
    from processo_seletivo.classificacao.domain.desempate import etapas_que_a_ordem_le
    from processo_seletivo.classificacao.domain.faixa import etapa_governada

    return {
        etapa
        for outro in _marcos_do_perfil(conteudo, perfil_id)
        if str(outro.get("id")) != str(marco.get("id")) and etapa_governada(outro.get("cutRule"))
        for etapa in etapas_que_a_ordem_le(outro)
    }


def _lista_propria(conteudo, perfil_id, modalidades, inscricoes):
    """`{inscrição: lista}`: a reservada em que a pessoa ainda concorre, ou `None`, a ampla.

    A Modalidade que o Perfil aponta como a ampla não tem lista nem corte próprios, e quem perdeu a
    reserva só concorre pela ampla: esperar pela lista deles seguraria a classificação para sempre.
    """
    from processo_seletivo.editais.domain.recortes import recortes_do_perfil

    if not inscricoes:
        return {}
    reservadas = {lista for lista, _ in recortes_do_perfil(conteudo, perfil_id=perfil_id) if lista}
    retiradas = set(
        ResultadoEtapa.vigentes.filter(
            inscricao_id__in=list(inscricoes),
            consequencia=ResultadoEtapa.Consequencia.RETIRADA_DA_RESERVA,
        ).values_list("inscricao_id", flat=True)
    )
    return {
        i: modalidades[i] if str(modalidades[i]) in reservadas and i not in retiradas else None
        for i in inscricoes
    }


def _em_jogo_no_marco_anterior(edital, conteudo, perfil_id, etapa, propria, vistos, lidas):
    """`(em jogo, por sortear)`: quem está fora da Etapa e o marco que a alimenta ainda pode trazer.

    **Uma regra só: ficar fora é resposta quando o marco anterior está em dia na lista da pessoa e
    na ampla**, por onde a cotista também avança. Está em dia quando há corte, e nem ele nem a
    classificação estão desatualizados; quando ninguém espera resultado que ela lê; quando todo
    habilitado está no sorteio; e quando o marco antes dele também está. Cada um desses, perguntado
    sozinho, deixou passar uma vaga reservada à ampla na revisão da `265`.
    """
    em_jogo, por_sortear = set(), set()
    if not propria:
        return em_jogo, por_sortear
    governam = set(prontidao.marcos_que_governam(edital, etapa["id"], conteudo=conteudo)) - vistos
    for marco in _marcos_do_perfil(conteudo, perfil_id):
        if str(marco.get("id")) not in governam:
            continue
        for lista in {None, *propria.values()}:
            if not _a_lista_corta(conteudo, perfil_id, marco, lista):
                continue
            pessoas = {i for i, sua in propria.items() if lista is None or sua == lista}
            recorte = {"edital": edital, "perfil_id": perfil_id, "lista_id": lista}
            chave = (str(marco["id"]), lista)
            if chave not in lidas:
                lidas[chave] = _marco_atrasado(marco, recorte)
            atrasado, falta_sortear = lidas[chave]
            if not atrasado:
                fora_do_sorteio = _habilitadas_fora_do_sorteio(edital, marco, lista, pessoas)
                antes = antes_da_ordem(
                    conteudo=conteudo, marco=marco, vistos=vistos, lidas=lidas, **recorte
                )
                em_jogo |= (
                    fora_do_sorteio
                    | (antes.inscricoes & pessoas)
                    | _sem_resultado_que_o_marco_le(lidas, edital, conteudo, marco, pessoas)
                )
                por_sortear |= fora_do_sorteio
                continue
            em_jogo |= pessoas
            if falta_sortear:
                por_sortear |= pessoas
    return em_jogo, por_sortear


def _marcos_do_perfil(conteudo, perfil_id):
    return [
        marco
        for perfil in conteudo.get("profiles") or []
        if str(perfil.get("id")) == str(perfil_id)
        for marco in perfil.get("classificationMilestones") or []
    ]


def _sorteia(marco):
    from processo_seletivo.editais.domain.marcos import ordena_por_sorteio

    return ordena_por_sorteio(
        marco.get("orderProduction") or "", metodo_declarado=bool(marco.get("drawMethod"))
    )


def _marco_atrasado(marco, recorte):
    """`(atrasado, falta sortear)`: sem corte nesta lista, ou com ele ou a ordem por refazer."""
    from processo_seletivo.classificacao.application.corte import estado_do_corte
    from processo_seletivo.classificacao.application.selectors import estado_do_marco
    from processo_seletivo.divulgacao.application.definitivas_da_etapa import (
        CODIGOS_DA_DEFINITIVA_DA_ETAPA,
    )
    from processo_seletivo.shared.api.problems import DomainError

    corte = estado_do_corte(marco_id=marco["id"], **recorte)
    if not corte["geracao"] or corte["obsoleto"]:
        return True, False
    try:
        ordem = estado_do_marco(
            edital=recorte["edital"], marco_id=marco["id"], lista_id=recorte["lista_id"]
        )
    except DomainError as recusa:
        # A definitiva da Etapa deixou de conferir (185): a ordem não se refaz agora, e o marco não
        # está em dia. Solta, a recusa apagava a orientação do Edital inteiro.
        if recusa.code not in CODIGOS_DA_DEFINITIVA_DA_ETAPA:
            raise
        return True, False
    return ordem["obsoleto"], ordem["obsoleto"] and _sorteia(marco)


def _habilitadas_fora_do_sorteio(edital, marco, lista, pessoas):
    """Quem foi habilitado ao sorteio do marco e não está nele: a ordem de sorteio não cita
    resultado, e por isso não fica desatualizada quando alguém volta."""
    from processo_seletivo.classificacao.models import PosicaoNaOrdem

    habilita = (marco.get("drawMethod") or {}).get("qualifyingStageId")
    if not habilita or not _sorteia(marco):
        return set()
    habilitadas = ResultadoEtapa.vigentes.filter(
        etapa_id=habilita,
        inscricao_id__in=list(pessoas),
        consequencia=ResultadoEtapa.Consequencia.HABILITADA,
    ).values_list("inscricao_id", flat=True)
    return set(habilitadas) - set(
        PosicaoNaOrdem.objects.filter(
            ato__edital=edital,
            ato__marco_id=marco["id"],
            ato__lista_id=lista,
            ato__sucessores__isnull=True,
            inscricao_id__in=list(pessoas),
        ).values_list("inscricao_id", flat=True)
    )


def _sem_resultado_que_o_marco_le(lidas, edital, conteudo, marco, pessoas):
    """Quem participa de uma Etapa que forma a ordem do marco e ainda não tem resultado nela.

    Só quem participa: quem um corte anterior deixou de fora nunca terá esse resultado, e cobrá-lo
    seguraria a lista para sempre.
    """
    faltam = set()
    for identidade in prontidao.etapas_que_formam_a_ordem(marco):
        daqui = pessoas & set(_participacao(lidas, edital, conteudo, identidade)[0])
        faltam |= daqui - set(
            ResultadoEtapa.vigentes.filter(
                etapa_id=identidade, inscricao_id__in=list(daqui)
            ).values_list("inscricao_id", flat=True)
        )
    return faltam


def _a_lista_corta(conteudo, perfil_id, marco, lista_id):
    """Se o marco admite corte nesta lista: sem quantidade, não há o que esperar dele."""
    from processo_seletivo.classificacao.application.corte import linha_do_quadro

    linha = linha_do_quadro(conteudo, perfil_id=perfil_id, lista_id=lista_id)
    return _alcanca_alguem(marco.get("cutRule") or {}, linha)


def _alcanca_alguem(regra, linha):
    """Se a regra chama alguém nesta lista: a linha ausente, ou de zero vaga sem suplente, não."""
    from processo_seletivo.classificacao.domain.faixa import ALVO_FIXO

    if regra.get("targetKind") == ALVO_FIXO:
        alvo = regra.get("targetCount") or 0
    elif linha is None:
        return False
    else:
        alvo = linha.get("immediateVacancies") or 0
    return alvo + (regra.get("surplusCount") or 0) > 0


def _saida(lista_id):
    """O que tira alguém desta lista: a eliminação e, na reservada, a perda da reserva."""
    saida = [ResultadoEtapa.Consequencia.ELIMINADA]
    if lista_id is not None:
        saida.append(ResultadoEtapa.Consequencia.RETIRADA_DA_RESERVA)
    return saida


def _sem_quem_ja_saiu(esperam, lista_id):
    sairam = set(
        ResultadoEtapa.vigentes.filter(
            inscricao_id__in=list(esperam), consequencia__in=_saida(lista_id)
        ).values_list("inscricao_id", flat=True)
    )
    return {i: etapa for i, etapa in esperam.items() if i not in sairam}


def _com_as_reavaliacoes(edital, lida, vigentes, ultima, modalidades):
    """Mais quem consta eliminado e tem reavaliação determinada: a avaliação dele está pendente."""
    ate = ultima.get("order") or 0
    refazer = {
        (inscricao, etapa)
        for inscricao, etapa in reavaliacoes_pendentes(edital)
        if inscricao in modalidades and (vigentes.get(etapa) or {}).get("order", ate + 1) <= ate
    }
    if not refazer:
        return lida
    etapas = {etapa: (vigentes[etapa].get("order") or 0) for _, etapa in refazer}
    novas = [
        (str(etapa), vigentes[etapa].get("name") or "") for etapa in sorted(etapas, key=etapas.get)
    ]
    return Espera(
        lida.inscricoes | {inscricao for inscricao, _ in refazer},
        tuple(dict.fromkeys([*lida.etapas, *novas])),
        lida.corte,
        sorteio=lida.sorteio,
    )


def _primeira_sem_resultado(edital, conteudo, vigentes, inscricoes, ultima, modalidades):
    """`{inscrição: etapa}`: a primeira Etapa antes de `ultima` que alcança a pessoa e não tem
    resultado dela, ou `None`."""
    if not inscricoes:
        return {}
    feitas = {}
    for inscricao, etapa_id in ResultadoEtapa.vigentes.filter(
        edital=edital, inscricao_id__in=list(inscricoes)
    ).values_list("inscricao_id", "etapa_id"):
        feitas.setdefault(inscricao, set()).add(etapa_id)
    alcance = {
        identidade: alcance_da_etapa.modalidades_alcancadas(conteudo, etapa)
        for identidade, etapa in vigentes.items()
    }
    anteriores = [
        (identidade, etapa)
        for identidade, etapa in reversed(etapas_anteriores(vigentes, ultima["id"]))
        if impedimento_da_regra(etapa) is None
    ]
    achadas = {}
    for inscricao in inscricoes:
        modalidade = modalidades[inscricao]
        chave = str(modalidade) if modalidade is not None else None
        achadas[inscricao] = next(
            (
                etapa
                for identidade, etapa in anteriores
                if identidade not in feitas.get(inscricao, ())
                and (alcance[identidade] is None or chave in alcance[identidade])
            ),
            None,
        )
    return achadas


def _o_que_falta(edital, conteudo, vigentes, esperam, modalidades):
    """A primeira Etapa sem resultado de cada um; sem nenhuma, o que falta é o corte."""
    faltam, corte = {}, False
    for ultima in {str(etapa["id"]): etapa for etapa in esperam.values()}.values():
        pessoas = {i for i, etapa in esperam.items() if etapa["id"] == ultima["id"]}
        for primeira in _primeira_sem_resultado(
            edital, conteudo, vigentes, pessoas, ultima, modalidades
        ).values():
            if primeira is None:
                corte = True
            else:
                faltam[primeira.get("order") or 0] = (
                    str(primeira["id"]),
                    primeira.get("name") or "",
                )
    return Espera(frozenset(esperam), tuple(faltam[ordem] for ordem in sorted(faltam)), corte)


def por_extenso(espera, *, onde="desta lista"):
    """`2 inscrições desta lista ainda esperam resultado na Etapa Prova objetiva`."""
    quantas = len(espera.inscricoes)
    quem = (
        f"1 inscrição {onde} ainda espera"
        if quantas == 1
        else f"{quantas} inscrições {onde} ainda esperam"
    )
    faltas = []
    if espera.etapas:
        nomes = [nome for _, nome in espera.etapas]
        juntos = nomes[0] if len(nomes) == 1 else ", ".join(nomes[:-1]) + " e " + nomes[-1]
        faltas.append(f"resultado {'na Etapa' if len(nomes) == 1 else 'nas Etapas'} {juntos}")
    if espera.corte:
        faltas.append("a definição de quem avança")
    if espera.recurso:
        faltas.append("a decisão do recurso")
    return f"{quem} {' ou '.join(faltas)}" if faltas else f"{quem} avaliação"


def o_que_fazer(espera):
    """O ato que desfaz a espera: o resultado, ou a definição de quem avança."""
    atos = []
    if espera.etapas:
        atos.append("Registre primeiro o resultado que falta, ou a ausência.")
    if espera.sorteio:
        atos.append(
            "Refaça primeiro o sorteio do marco anterior, com a relação e uma extração novas. "
            "Depois, defina até onde se chama nele."
        )
    elif espera.corte:
        atos.append("Defina primeiro até onde se chama no marco anterior.")
    if espera.recurso:
        atos.append(
            "O recurso precisa ser julgado primeiro."
            if len(espera.inscricoes) == 1
            else "Os recursos precisam ser julgados primeiro."
        )
    return " ".join(atos)


__all__ = ["NINGUEM", "Espera", "antes_da_ordem", "do_recurso", "o_que_fazer", "por_extenso"]
