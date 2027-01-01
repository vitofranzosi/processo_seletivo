"""O que ainda pode mudar quem ocupa a vaga reservada, antes de ela passar à ampla (265).

**A cessão pelo saldo não tem volta**, e a conta chama de não preenchida a vaga que ninguém teve
ainda a chance de ocupar: com a ordem emitida e ninguém chamado, as ocupadas são zero e a reserva
inteira ia para a ampla.

**Só o que já existe como pendência impede.** O que se faz com quem ficou fora da faixa, ou depois
de uma desistência, é a decisão D-015 da `155`, em aberto, e nada aqui a responde: sem pendência, a
cessão é a de antes. A lista sem inscrito, ou em que todos já foram decididos, também cede.
"""

from processo_seletivo.classificacao.application.corte import (
    estado_do_corte,
    o_que_o_corte_define,
    regra_do_marco,
)
from processo_seletivo.classificacao.application.selectors import ORIGEM_SORTEIO, estado_do_marco
from processo_seletivo.classificacao.domain.universo import por_identidade
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.ocupacao.domain import nomes
from processo_seletivo.ocupacao.domain.apuracao import chave_da_inscricao
from processo_seletivo.resultados.application import espera as quem_espera
from processo_seletivo.resultados.application.prontidao import (
    esperam_na_lista,
    etapas_que_formam_a_ordem,
    participacao_detalhada,
)
from processo_seletivo.resultados.models import ResultadoEtapa
from processo_seletivo.shared.api.problems import DomainError

CONSEQUENCIA = "Definir agora passaria vaga reservada para a ampla concorrência, sem volta."


def recusar_cessao(
    *, edital, conteudo, perfil_id, marco_id, lista_id, ato, corte, progrediram, ocupantes_da_ampla
):
    """Levanta a recusa da primeira pendência; sem nenhuma, não faz nada."""
    achado = da_cessao(
        edital=edital,
        conteudo=conteudo,
        perfil_id=perfil_id,
        marco_id=marco_id,
        lista_id=lista_id,
        ato=ato,
        corte=corte,
        progrediram=progrediram,
        ocupantes_da_ampla=ocupantes_da_ampla,
    )
    if achado is not None:
        codigo, frase = achado
        raise DomainError(codigo, frase, 409)


def da_cessao(
    *, edital, conteudo, perfil_id, marco_id, lista_id, ato, corte, progrediram, ocupantes_da_ampla
):
    """`(codigo, frase)` da primeira pendência da lista reservada, ou `None`.

    Na ordem em que se resolvem: a verificação (225), quem falta avaliar, a classificação que ficou
    para trás, quem avança, a Etapa que o corte alimenta e o recurso sem resposta.
    """
    perfil = por_identidade(conteudo.get("profiles"), perfil_id) or {}
    marco = por_identidade(perfil.get("classificationMilestones"), marco_id) or {}
    esperam = len(
        esperam_na_lista(
            edital=edital,
            conteudo=conteudo,
            perfil_id=perfil_id,
            marco_id=marco_id,
            lista_id=lista_id,
            faixa=progrediram,
        )
    )
    if esperam:
        quem = _quantas(esperam, "desta lista ainda espera", "desta lista ainda esperam")
        return (
            nomes.CESSAO_ANTES_DA_VERIFICACAO,
            f"{quem} a verificação. {CONSEQUENCIA} Registre primeiro o resultado que falta, ou a "
            "ausência, na Etapa de verificação ou antes dela.",
        )
    achado = (
        _da_classificacao(edital, conteudo, perfil_id, marco, marco_id, lista_id, ato)
        or _de_quem_avanca(edital, conteudo, perfil_id, marco_id, lista_id, ato, corte)
        or _da_etapa_alimentada(edital, conteudo, lista_id, corte, progrediram, ocupantes_da_ampla)
        or _dos_recursos(edital, perfil_id, lista_id)
    )
    return (nomes.CESSAO_COM_PENDENCIA, achado) if achado else None


def _da_classificacao(edital, conteudo, perfil_id, marco, marco_id, lista_id, ato):
    """Quem a ordem ainda não traz, ou traz sem posição por falta de resultado."""
    sorteada = (ato.universo or {}).get("origem") == ORIGEM_SORTEIO
    define = o_que_o_corte_define(marco.get("cutRule"))
    # **O sorteio que ficou para trás vem antes de quem está fora dele**: com a relação nova já
    # congelada, falta sortear, e não registrar resultado.
    if sorteada and _ficou_para_tras(edital, marco_id, lista_id):
        return (
            f"O sorteio desta lista está desatualizado. {CONSEQUENCIA} Sorteie de novo, com a "
            "relação nova, e, depois, defina {define}."
        )
    if sorteada:
        fora = _fora_do_sorteio(edital, conteudo, perfil_id, marco, lista_id, ato)
        if fora:
            quem = _quantas(fora, "desta lista não está", "desta lista não estão")
            return (
                f"{quem} no sorteio, e ainda {'pode' if fora == 1 else 'podem'} concorrer. "
                f"{CONSEQUENCIA} Registre o resultado que falta, ou a ausência. Se alguém for "
                "habilitado, congele a relação nova e sorteie de novo."
            )
    else:
        espera = quem_espera.antes_da_ordem(
            edital=edital, conteudo=conteudo, perfil_id=perfil_id, marco=marco, lista_id=lista_id
        )
        if espera.inscricoes:
            return (
                f"{quem_espera.por_extenso(espera)}. {CONSEQUENCIA} "
                f"{quem_espera.o_que_fazer(espera)}"
            )
        sem_nota = _sem_resultado_numa_enumerada(edital, marco, ato)
        if sem_nota:
            quem = _quantas(sem_nota, "desta lista está", "desta lista estão")
            return (
                f"{quem} sem posição, à espera de resultado. {CONSEQUENCIA} Registre o resultado "
                "que falta, ou a ausência, e refaça a classificação."
            )
        if _ficou_para_tras(edital, marco_id, lista_id):
            return (
                f"A classificação desta lista está desatualizada. {CONSEQUENCIA} Refaça a "
                f"classificação e, depois, defina {define}."
            )
    return None


def _ficou_para_tras(edital, marco_id, lista_id):
    return estado_do_marco(edital=edital, marco_id=marco_id, lista_id=lista_id)["obsoleto"]


def _fora_do_sorteio(edital, conteudo, perfil_id, marco, lista_id, ato):
    """Quantas da lista ainda podem ser habilitadas ao sorteio, ou já foram, e não estão nele.

    Só no marco que tem Etapa de habilitação: nos outros, a relação congelada é toda inscrição da
    lista. Quem a relação já sorteou, foi eliminado ou saiu da reserva não conta.
    """
    etapas = etapas_que_formam_a_ordem(marco)
    if not etapas:
        return 0
    esperam = set(
        quem_espera.antes_da_ordem(
            edital=edital, conteudo=conteudo, perfil_id=perfil_id, marco=marco, lista_id=lista_id
        ).inscricoes
    )
    for etapa in etapas:
        esperam |= participacao_detalhada(
            edital=edital, etapa_id=etapa, conteudo=conteudo, exigir_periodo=False
        )[0]
    sairam = ResultadoEtapa.vigentes.filter(
        edital=edital,
        consequencia__in=(
            ResultadoEtapa.Consequencia.ELIMINADA,
            ResultadoEtapa.Consequencia.RETIRADA_DA_RESERVA,
        ),
    ).values("inscricao_id")
    return (
        Inscricao.objects.filter(pk__in=esperam, profile_id=perfil_id, modality_id=lista_id)
        .exclude(pk__in=ato.posicoes.values("inscricao_id"))
        .exclude(pk__in=sairam)
        .count()
    )


def _sem_resultado_numa_enumerada(edital, marco, ato):
    """Quantas linhas sem posição não têm Resultado numa Etapa que o marco enumera.

    **A linha sem posição de quem já tem todos os resultados não espera nada**: a Etapa de decisão
    não dá nota, e contá-la seguraria a vaga para sempre.
    """
    sem_posicao = set(
        ato.posicoes.filter(posicao__isnull=True)
        .filter(consequencia__in=("", ResultadoEtapa.Consequencia.HABILITADA))
        .values_list("inscricao_id", flat=True)
    )
    enumeradas = {str(etapa) for etapa in marco.get("stages") or []}
    if not sem_posicao or not enumeradas:
        return 0
    feitas = {}
    for inscricao, etapa in ResultadoEtapa.vigentes.filter(
        edital=edital, inscricao_id__in=sem_posicao, etapa_id__in=enumeradas
    ).values_list("inscricao_id", "etapa_id"):
        feitas.setdefault(inscricao, set()).add(str(etapa))
    return sum(1 for i in sem_posicao if enumeradas - feitas.get(i, set()))


def _de_quem_avanca(edital, conteudo, perfil_id, marco_id, lista_id, ato, corte):
    """A lista classificada em que ninguém definiu ainda o corte, ou definiu e mudou."""
    regra = regra_do_marco(conteudo, perfil_id=perfil_id, marco_id=marco_id)
    define = o_que_o_corte_define(regra)
    if corte is None:
        classificadas = ato.posicoes.filter(posicao__isnull=False).count()
        if not classificadas:
            return None
        quem = (
            "há 1 pessoa classificada"
            if classificadas == 1
            else f"há {classificadas} pessoas classificadas"
        )
        if regra:
            return (
                f"Nesta lista {quem}, e falta definir {define}. {CONSEQUENCIA} Defina primeiro "
                f"{define} nesta lista."
            )
        # Sem a regra publicada, a conta das ocupadas é sempre zero: o GPS não sabe quem ocupa, e
        # não saber não é a vaga ter sobrado.
        return (
            f"Nesta lista {quem}, e o Edital não declara até quem pode ser convocado: o GPS não "
            f"tem como dizer quem ocupa as vagas. {CONSEQUENCIA} Quem elabora Retificações pode "
            "declarar a regra."
        )
    estado = estado_do_corte(
        edital=edital, perfil_id=perfil_id, marco_id=marco_id, lista_id=lista_id
    )
    if estado["obsoleto"]:
        return (
            f"Nesta lista, {define} precisa ser definido de novo: a classificação ou a regra mudou "
            f"depois. {CONSEQUENCIA}"
        )
    return None


def _da_etapa_alimentada(edital, conteudo, lista_id, corte, progrediram, ocupantes_da_ampla):
    """Quem foi chamado à Etapa que o corte alimenta e ainda não tem resultado nela.

    Fora quem já ocupa pela ampla, que não disputa esta vaga, e quem outra Etapa já tirou.
    """
    governada = corte.etapa_governada_id if corte is not None else None
    if governada is None:
        return None
    # **Pela chave**: os ocupantes chegam como texto, e a faixa, como `UUID`.
    na_ampla = {chave_da_inscricao(i) for i in ocupantes_da_ampla}
    chamadas = {i for i in progrediram if chave_da_inscricao(i) not in na_ampla}
    if not chamadas:
        return None
    from processo_seletivo.ocupacao.application.selectors import fora_das_vagas

    decididas = set(
        ResultadoEtapa.vigentes.filter(
            edital=edital, etapa_id=governada, inscricao_id__in=chamadas
        ).values_list("inscricao_id", flat=True)
    )
    esperam = chamadas - decididas - set(fora_das_vagas(edital=edital, corte=corte))
    if not esperam:
        return None
    nome = (por_identidade(conteudo.get("stages"), governada) or {}).get("name") or ""
    quem = _quantas(len(esperam), "desta lista ainda espera", "desta lista ainda esperam")
    return (
        f"{quem} resultado na Etapa {nome}. {CONSEQUENCIA} Registre primeiro o resultado que "
        "falta, ou a ausência."
    )


def _dos_recursos(edital, perfil_id, lista_id):
    """O recurso já interposto por alguém desta lista, e a reavaliação ainda não cumprida.

    **O que ainda pode ser interposto não entra aqui.** Esperar o prazo e o resultado definitivo é a
    FR-6306 da `155`, que nos dois gatilhos vale para o ato de destinação; aplicá-la à apuração por
    saldo pararia a lista inteira, e é decisão do usuário.
    """
    from processo_seletivo.recursos.application.selectors import inscricoes_sem_resposta

    da_lista = Inscricao.objects.filter(
        pk__in=inscricoes_sem_resposta(edital), profile_id=perfil_id, modality_id=lista_id
    ).count()
    if not da_lista:
        return None
    quem = (
        "1 inscrição desta lista tem recurso ou reavaliação sem resposta"
        if da_lista == 1
        else f"{da_lista} inscrições desta lista têm recurso ou reavaliação sem resposta"
    )
    return f"{quem}. {CONSEQUENCIA} Decida primeiro o que está pendente."


def _quantas(quantas, singular, plural):
    return f"1 inscrição {singular}" if quantas == 1 else f"{quantas} inscrições {plural}"


__all__ = ["da_cessao", "recusar_cessao"]
