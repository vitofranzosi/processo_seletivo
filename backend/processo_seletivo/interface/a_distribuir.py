"""O que a tela da distribuição sabe antes do ato: de quem saiu, o que recomeça, e a ordem (293).

**Nenhuma regra de distribuição aqui.** Quem recebe o quê é do rodízio (`012`, FR-107), pela menor
carga projetada, e cada comando confere tudo de novo sob a trava. Este módulo lê o que já está
gravado e diz à presidência o que ela precisa saber para escolher.
"""

from dataclasses import dataclass

from processo_seletivo.avaliacoes.application import cegas
from processo_seletivo.avaliacoes.domain.previsao import avaliacoes_previstas
from processo_seletivo.avaliacoes.models import Atribuicao, Avaliacao, Impedimento
from processo_seletivo.resultados.models import ResultadoEtapa

#: Até aqui uma relação se lê inteira; acima, as primeiras ficam à vista e o resto, a um clique.
A_VISTA = 8


@dataclass(frozen=True)
class Faltantes:
    """As inscrições que esperam avaliador: quantas vagas, de quem saíram e quem pode recebê-las."""

    #: `{inscrição: quantas avaliações faltam distribuir}`
    vagas: dict
    #: `{inscrição: [identidade]}`: quem tinha a avaliação que falta, e pode recebê-la de volta.
    origem: dict
    #: `{(identidade, inscrição)}` que a proposta não faria: já avalia, está impedida ou exposta.
    vedados: frozenset

    def cabem_em(self, pessoas):
        """Estas pessoas, sozinhas, preenchem todas as vagas?"""
        return all(
            sum((quem, inscricao) not in self.vedados for quem in pessoas) >= quantas
            for inscricao, quantas in self.vagas.items()
        )


def faltantes(edital, etapa, etapa_id, *, panorama, pessoas):
    """O que falta distribuir, lido das atribuições, e nada novo se grava (FR-20021).

    Só as retiradas mais recentes, tantas quantas vagas há: quem avaliou aquela inscrição duas
    distribuições atrás não é quem acabou de perdê-la. E não conta quem a proposta não escolheria:
    quem já a tem de volta, quem está impedido, quem já a concluiu (`012`) e quem conheceu o parecer
    alheio (`165`) — a esses, ela não volta.
    """
    previstas = avaliacoes_previstas(etapa)
    abertas = set(panorama["participantes"]) - set(panorama["resultados"] or ())
    ativas, inativas, vedados, com_ela = {}, [], set(), set()
    for inscricao, quem, ativa, estado in (
        Atribuicao.objects.filter(edital=edital, etapa_id=etapa_id)
        .order_by("-inativado_em", "id")
        .values_list("inscricao_id", "membro__identity_subject", "ativo", "avaliacao__estado")
    ):
        if inscricao not in abertas:
            continue
        if ativa:
            ativas[inscricao] = ativas.get(inscricao, 0) + 1
            com_ela.add((quem, inscricao))
        else:
            inativas.append((inscricao, quem))
        if ativa or estado == Avaliacao.Estado.CONCLUIDA:
            vedados.add((quem, inscricao))
    vagas = {i: previstas - ativas.get(i, 0) for i in abertas if ativas.get(i, 0) < previstas}
    # Quem a perdeu e já a tem de volta não deixou vaga nenhuma: a que falta é de outra pessoa.
    inativas = [(i, quem) for i, quem in inativas if i in vagas and (quem, i) not in com_ela]
    if not inativas:
        # A primeira distribuição: não há de quem ter saído, e nada mais se pergunta.
        return Faltantes(vagas, {}, frozenset(vedados))
    vedados |= set(
        Impedimento.objects.filter(
            identity_subject__in=pessoas, inscricao_id__in=vagas
        ).values_list("identity_subject", "inscricao_id")
    )
    if cegas.colegiada(etapa):
        vedados |= cegas.pares_expostos(edital.id, etapa_id, pessoas, vagas)
    origem = {}
    for inscricao, quem in inativas:
        de = origem.setdefault(inscricao, [])
        if quem not in de and len(de) < vagas[inscricao]:
            de.append(quem)
    origem = {
        inscricao: [quem for quem in de if (quem, inscricao) not in vedados]
        for inscricao, de in origem.items()
    }
    return Faltantes(vagas, origem, frozenset(vedados))


def marcar(linhas, falta):
    """As linhas de quem avalia com `marcado`, e o aviso sobre quem perdeu inscrições (FR-20021).

    **Sem marca só quando tudo o que falta saiu da pessoa, e os outros dão conta.** Com inscrições
    novas no meio, desmarcar a excluiria delas sem ninguém notar; sem quem preencha as vagas, a
    proposta sairia vazia. Nos dois casos ela vem marcada, e a tela avisa.
    """
    faltam, perdeu = len(falta.vagas), {}
    for de in falta.origem.values():
        for quem in de:
            perdeu[quem] = perdeu.get(quem, 0) + 1
    linhas = [{**x, "perdeu": perdeu.get(x["membro"].identity_subject, 0)} for x in linhas]
    de_fora = {x["membro"].identity_subject for x in linhas if faltam and x["perdeu"] == faltam}
    outros = [x["membro"].identity_subject for x in linhas]
    if de_fora and not falta.cabem_em([quem for quem in outros if quem not in de_fora]):
        de_fora = set()
    linhas = [{**x, "marcado": x["membro"].identity_subject not in de_fora} for x in linhas]
    avisos = [_sem_marca(x["nome"], faltam) for x in linhas if not x["marcado"]]
    podem_voltar = [x for x in linhas if x["perdeu"] and x["marcado"]]
    if podem_voltar:
        avisos.append(_podem_voltar(podem_voltar, faltam))
    return linhas, avisos


def _sem_marca(nome, faltam):
    if faltam == 1:
        quais, de_novo = "a inscrição que falta estava", "recebê-la"
    else:
        quais, de_novo = f"as {faltam} inscrições que faltam estavam", "recebê-las"
    return f"{nome} vem sem marca: {quais} com essa pessoa. Marque, se ela deve {de_novo} de novo."


def _podem_voltar(linhas, faltam):
    if faltam == 1:
        de_quem = _em_frase([x["nome"] for x in linhas])
        return f"A inscrição que falta estava com {de_quem}, e pode voltar a quem a tinha."
    partes = _em_frase([f"{x['nome']} tinha {x['perdeu']}" for x in linhas])
    return (
        f"Das {faltam} inscrições que faltam, {partes}: o que era de alguém pode voltar a essa "
        f"pessoa. Quem você desmarcar não recebe nenhuma das {faltam}, nem as que nunca teve."
    )


def voltariam(pares, origem):
    """Quantas inscrições da proposta voltam a quem as perdeu (FR-20022). `pares` são os dela."""
    return len({i for i, quem in pares if quem in origem.get(i, ())})


def agrupar_os_de_fora(fora):
    """`[{motivo, quantas, todas}]` das inscrições que a proposta não completa (FR-20022)."""
    grupos = {}
    for item in fora:
        grupos.setdefault(item["motivo"], []).append(item)
    return [
        {"motivo": motivo, "quantas": len(itens), "todas": itens}
        for motivo, itens in sorted(grupos.items(), key=lambda par: -len(par[1]))
    ]


def atribuicoes_das(edital, etapa_id, inscricoes, quem=""):
    """Os identificadores das atribuições ativas nestas inscrições: as de `quem`, ou as de todos."""
    consulta = Atribuicao.objects.filter(
        edital=edital, etapa_id=etapa_id, ativo=True, inscricao_id__in=inscricoes
    )
    if quem:
        consulta = consulta.filter(membro__identity_subject=quem)
    return list(consulta.values_list("id", "inscricao_id"))


def por_pessoa(atribuicoes, comecadas=frozenset()):
    """`[{membro, atribuicoes, a_vista, outras, comecadas}]`, quem perde mais primeiro."""
    grupos = {}
    for item in atribuicoes:
        grupo = grupos.setdefault(
            item.membro_id, {"membro": item.membro, "atribuicoes": [], "comecadas": 0}
        )
        grupo["atribuicoes"].append(item)
        grupo["comecadas"] += item.id in comecadas
    for grupo in grupos.values():
        grupo["a_vista"] = grupo["atribuicoes"][:A_VISTA]
        grupo["outras"] = grupo["atribuicoes"][A_VISTA:]
    return sorted(grupos.values(), key=lambda g: -len(g["atribuicoes"]))


def alcance_da_retirada(edital, etapa_id, atribuicao_ids):
    """O que a remoção alcança e o que ela não alcança, lido sem trava e sem inativar nada.

    **A palavra final continua sendo do comando**, que relê sob `select_for_update`: entre esta
    tela e a confirmação alguém pode concluir uma avaliação, e é a trava que impede a via comum de
    alcançar trabalho concluído (`012`, FR-092). `comecadas` são as que têm rascunho: retirada, a
    avaliação recomeça com quem a receber (FR-20028).
    """
    atribuicoes = list(
        Atribuicao.objects.filter(
            pk__in=atribuicao_ids, edital=edital, etapa_id=etapa_id, ativo=True
        )
        .select_related("membro", "inscricao")
        .order_by("inscricao__protocolo", "membro__identity_subject")
    )
    estados = dict(
        Avaliacao.objects.filter(atribuicao__in=atribuicoes).values_list("atribuicao_id", "estado")
    )
    concluida = Avaliacao.Estado.CONCLUIDA
    removiveis = [item for item in atribuicoes if estados.get(item.id) != concluida]
    comecadas = {item.id for item in removiveis if item.id in estados}
    return {
        "removiveis": removiveis,
        "intocaveis": [item for item in atribuicoes if estados.get(item.id) == concluida],
        "de_quem": por_pessoa(removiveis, comecadas),
        "comecadas": len(comecadas),
        "a_vista": A_VISTA,
    }


@dataclass(frozen=True)
class Quadro:
    """Uma relação da conferência: as primeiras à vista, e as outras a um clique."""

    titulo: str
    a_vista: list
    outras: list


def quadros_da_consolidacao(consolidaveis, *, tudo_a_vista=False):
    """As inscrições em dois quadros: o que merece atenção, e as que só seguem (FR-20027).

    **Eliminar, retirar da reserva e cumprir decisão vêm primeiro**: é o que muda a vida de alguém,
    e ficava no meio de centenas de linhas iguais. `tudo_a_vista` é a Etapa que comprova o grupo de
    prioridade (`204`), em que há um campo a preencher em cada linha.
    """
    atencao = ResultadoEtapa.Consequencia.ELIMINADA, ResultadoEtapa.Consequencia.RETIRADA_DA_RESERVA
    primeiro = [c for c in consolidaveis if c.efeito in atencao or c.cumprindo is not None]
    demais = [c for c in consolidaveis if c not in primeiro]
    if tudo_a_vista or len(consolidaveis) <= A_VISTA:
        return [Quadro("", [*primeiro, *demais], [])]
    quadros = []
    if primeiro:
        titulo = "Confira primeiro: quem é eliminado, sai da reserva ou é reavaliado"
        quadros.append(Quadro(titulo, primeiro[:A_VISTA], primeiro[A_VISTA:]))
    if demais:
        quadros.append(Quadro("Quem segue no processo", [], demais))
    return quadros


def _em_frase(partes):
    return partes[0] if len(partes) == 1 else f"{', '.join(partes[:-1])} e {partes[-1]}"
