"""A tela do sorteio, do começo: a situação, o que cabe a quem a abriu e o que vem depois (264).

**Apresentação, e não motor.** A situação de cada passo é a célula da derivação da `127`, a mesma do
Centro e de Minhas atividades (FR-4902 da `142`); a condição de cada formulário é a de sempre
(FR-4903), e está aqui num lugar só. Este módulo escolhe **onde** cada formulário aparece: o da vez
no alto, os outros no cartão da lista. Nenhum some, e nada aqui autoriza, recusa ou grava.

**O que impede uma lista é dito mesmo quando outra tem ação** (a revisão da `264`): os avisos da
`102` não dependem de a tela ter ou não o que fazer.
"""

from dataclasses import dataclass, field

from django.utils import timezone

from processo_seletivo.interface import andamento as a
from processo_seletivo.interface import jornada_do_sorteio as jornada

#: O que o lugar principal mostra.
CONGELAR, SUCEDER, OBTER, SORTEAR, ANULAR, DIVULGAR = (
    "congelar",
    "suceder",
    "obter",
    "sortear",
    "anular",
    "divulgar",
)


@dataclass(frozen=True)
class Situacao:
    frase: str
    complemento: str = ""


@dataclass
class Agora:
    situacao: Situacao
    #: O que o lugar principal mostra, ou `""` quando nada depende de quem lê.
    acao: str = ""
    #: As listas cujo formulário está no lugar principal, pelo `lista_id` da tela.
    listas: list = field(default_factory=list)
    #: Sem ação agora, o que vem depois, e quando.
    depois: str = ""
    #: O que está com outra pessoa, uma frase por papel.
    com_outros: list = field(default_factory=list)
    #: Sem ação agora, porque anular espera o Edital declarar outra extração.
    falta_outra_extracao: bool = False
    #: Se a extração da vez ainda se pode observar por esta tela (142, FR-4909).
    admite_observar: bool = False
    #: O aviso da `102`: a extração não serve a uma relação congelada a partir de agora. `None`
    #: quando não há relação a congelar.
    retificar_antes: dict | None = None
    #: Os diagnósticos das relações que nunca sortearão, um por causa, com o nome das listas.
    diagnosticos: list = field(default_factory=list)


def _dia(instante):
    return timezone.localtime(instante).strftime("%d/%m/%Y")


def _ate(instante):
    return timezone.localtime(instante).strftime("%d/%m/%Y às %H:%M")


def _frase(texto):
    """A razão da derivação, que vem em minúscula e sem ponto, como frase."""
    return f"{texto[:1].upper()}{texto[1:].rstrip('.')}." if texto else ""


def _das(listas, total):
    """ "da lista Fulana", "das 3 listas", ou nada quando o marco tem uma lista só."""
    if total == 1:
        return ""
    if len(listas) == 1:
        return f" da lista {listas[0]['nome']}"
    return f" de {len(listas)} listas" if len(listas) < total else f" das {total} listas"


def _as(listas, total):
    if len(listas) == 1:
        return f"a lista {listas[0]['nome']}"
    return f"{len(listas)} listas" if len(listas) < total else f"as {total} listas"


def _celula(recorte, campo, *situacoes):
    """A célula do campo, se estiver numa das situações."""
    celula = recorte.get(campo)
    return celula if celula is not None and celula.situacao in situacoes else None


def _com_gente(recortes):
    """As listas que contam nas frases. A que espera a Etapa de habilitação tem gente, ainda que a
    projeção seja zero."""
    return [
        r
        for r in recortes
        if r["congelada"] or r["projetados"] or _celula(r, "celula_da_relacao", a.DEPOIS)
    ]


# --- Os formulários, sob as condições de sempre (FR-4903) ---------------------------------------


def preparar(recortes, *, metodo, ocorrencia, inscricoes_em_curso, pode_emitir):
    """Acrescenta a cada lista o nome do alcance e os formulários que ela admite."""
    for recorte in recortes:
        recorte["alcance"] = (
            ""
            if recorte["lista_id"]
            else "todos os habilitados"
            if (metodo or {}).get("qualifyingStageId")
            else "todos os inscritos"
        )
        recorte["admite_relacao"] = bool(
            pode_emitir and metodo and recorte["projetados"] and not inscricoes_em_curso
        )
        recorte["admite_sorteio"] = bool(
            pode_emitir
            and recorte["sorteio"] is None
            and recorte["congelada"]
            and ocorrencia is not None
            and not ocorrencia.indisponivel
            and ocorrencia.ocorrida_nao_antes_de
        )
        recorte["admite_anulacao"] = bool(
            pode_emitir
            and recorte["sorteio"] is not None
            and recorte["relacoes_sucessoras"]
            and recorte["ocorrencias_disponiveis"]
        )
    return recortes


# --- A ação da vez ------------------------------------------------------------------------------


def _da_vez(passos, recortes, *, admite_observar, pode_publicar, inviavel):
    """`(ação, listas)` do lugar principal, ou `("", [])`.

    O passo é o que a derivação marca como a vez (FR-4910). Sem derivação (FR-4918), o primeiro com
    formulário — menos o que um aviso desaconselha: os controles continuam os mesmos, e um deles
    precisa vir primeiro.
    """
    vez = next((p.chave for p in passos if p.agora), None)
    sem_derivacao = all(p.situacao is None for p in passos)

    def das(admite, campo):
        return [
            r
            for r in recortes
            if r[admite]
            and (
                sem_derivacao
                or ((c := _celula(r, campo, *a.A_PRATICAR)) is not None and not c.quem_resolve)
            )
        ]

    if vez == a.RELACAO or sem_derivacao:
        da_relacao = das("admite_relacao", "celula_da_relacao")
        por_congelar = [r for r in da_relacao if not r["congelada"]]
        if por_congelar and not (sem_derivacao and inviavel):
            return CONGELAR, por_congelar
        presas = [
            r
            for r in da_relacao
            if (d := r["diagnostico_da_relacao"])
            and not d["falta_retificar"]
            and not d["na_anulacao"]
        ]
        if presas:
            return SUCEDER, presas
    if admite_observar and (vez == a.SEMENTE or sem_derivacao):
        return OBTER, []
    if vez == a.SORTEIO or sem_derivacao:
        por_sortear = [
            r for r in das("admite_sorteio", "celula_do_sorteio") if not r["diagnostico_da_relacao"]
        ]
        if por_sortear:
            return SORTEAR, por_sortear
        a_anular = [] if sem_derivacao else das("admite_anulacao", "celula_do_sorteio")
        if a_anular:
            return ANULAR, a_anular
    if vez is None and pode_publicar:
        a_divulgar = [
            r
            for r in recortes
            if r["sorteio"] and _celula(r, "celula_do_resultado", *a.A_PRATICAR) is not None
        ]
        if a_divulgar:
            return DIVULGAR, a_divulgar
    return "", []


# --- A situação ---------------------------------------------------------------------------------


def _situacao(acao, da_vez, recortes, estado, semente):
    """Em que pé o sorteio está. **A frase acompanha a ação da vez**, e o complemento diz o que, ao
    lado dela, impede outra lista: falar de uma e mandar agir noutra confundia as duas."""
    if not estado["metodo"]:
        return Situacao("O Edital não declara o método deste sorteio.")
    ativos = _com_gente(recortes)
    total = len(ativos)
    if not ativos:
        return Situacao(
            "Ninguém se inscreveu até agora."
            if estado["inscricoes_em_curso"]
            else "Não há participantes para este sorteio."
        )
    presas = [r for r in ativos if r["diagnostico_da_relacao"]]
    abertas = [r for r in ativos if not r["congelada"]]
    anuladas = [
        r
        for r in ativos
        if r["sorteio"] and _celula(r, "celula_do_sorteio", a.OBSOLETO, a.IMPEDIDO)
    ]
    inviavel = estado["congelar_agora_inviavel"]
    condenadas = abertas if inviavel and inviavel["inclui_congelamento"] else []

    def recusado(listas):
        return f"O sorteio{_das(listas, total)} seria recusado."

    if acao == CONGELAR:
        frase = f"Falta congelar a relação{_das(da_vez, total)}."
        return Situacao(frase, recusado(presas) if presas else "")
    if acao == SORTEAR:
        frase = f"Falta sortear {_as(da_vez, total)}." if total > 1 else "Falta realizar o sorteio."
        impedidas = presas or condenadas
        return Situacao(frase, recusado(impedidas) if impedidas else "")
    if acao == DIVULGAR and len(da_vez) < total:
        return Situacao(f"Falta divulgar o resultado{_das(da_vez, total)}.")
    if acao == ANULAR or anuladas and not (presas or abertas):
        listas = da_vez or anuladas
        return Situacao(
            f"O sorteio{_das(listas, total)} precisa ser anulado e refeito.",
            "A relação que lhe deu origem foi substituída."
            + (" Falta a semente da extração nova." if acao == OBTER else ""),
        )
    if acao == OBTER and (presas or abertas):
        impedidas = presas or condenadas
        return Situacao("Falta obter a semente pública.", recusado(impedidas) if impedidas else "")
    if presas:
        na_anulacao = all(r["diagnostico_da_relacao"]["na_anulacao"] for r in presas)
        return Situacao(
            f"A anulação do sorteio{_das(presas, total)} seria recusada."
            if na_anulacao
            else recusado(presas),
            "A relação congelada não serve para a extração que o Edital declara.",
        )
    if abertas:
        return _por_congelar(abertas, condenadas, total, estado)
    if all(r["sorteio"] for r in ativos):
        return _sorteado(ativos)
    return _congeladas([r for r in ativos if not r["sorteio"]], total, semente)


def _por_congelar(abertas, condenadas, total, estado):
    em_curso = estado["inscricoes_em_curso"]
    if em_curso:
        fim = next((c.ate for r in abertas if (c := r.get("celula_da_relacao"))), None)
        if em_curso.code == "inscricoes_em_curso" and fim:
            return Situacao(
                f"As inscrições terminam em {_ate(fim)}.",
                "A relação só se congela depois, para ninguém ficar de fora.",
            )
        # Suspensas, ou sem término declarado: a frase da recusa diz desde quando, e a saída.
        return Situacao("A relação ainda não pode ser congelada.", _frase(em_curso.detail))
    if condenadas:
        return Situacao(
            f"Não congele a relação hoje: o sorteio{_das(condenadas, total)} seria recusado."
        )
    frase = f"Falta congelar a relação{_das(abertas, total)}."
    espera = next((c for r in abertas if (c := _celula(r, "celula_da_relacao", a.DEPOIS))), None)
    return Situacao(frase, _frase(espera.razao) if espera else "")


def _congeladas(faltam, total, semente):
    """Tudo congelado, e ainda sem a semente que serve."""
    frase = "A relação está congelada." if total == 1 else "As relações estão congeladas."
    if semente is not None and semente.situacao == a.DEPOIS and semente.ato:
        return Situacao(
            frase, "Antes da semente, falta a relação de outra vaga que usa a mesma extração."
        )
    if semente is not None and semente.situacao == a.AGUARDA and semente.ate:
        return Situacao(f"{frase} A extração está prevista para {_dia(semente.ate)}.")
    if semente is not None and semente.situacao == a.IMPEDIDO:
        return Situacao(f"{frase} A extração declarada não pôde ser usada.")
    if semente is not None and semente.situacao == a.FEITO:
        return Situacao(
            f"Falta sortear {_as(faltam, total)}." if total > 1 else "Falta realizar o sorteio."
        )
    return Situacao(f"{frase} Falta obter a semente pública.")


def _sorteado(ativos):
    frase = (
        "O sorteio foi realizado."
        if len(ativos) == 1
        else f"As {len(ativos)} listas foram sorteadas."
    )
    tipos = [(r.get("divulgacao") or {}).get("tipo") for r in ativos]
    preliminares = tipos.count(jornada.AFIRMADA_PRELIMINAR)
    definitivos = tipos.count(jornada.AFIRMADA_DEFINITIVA)
    total = len(ativos)
    if definitivos == total:
        return Situacao(frase, "O resultado definitivo está divulgado.")
    if preliminares == total:
        return Situacao(frase, "O resultado preliminar está divulgado.")
    if preliminares + definitivos == total:
        return Situacao(
            frase,
            f"O resultado está divulgado: preliminar em {_n_listas(preliminares)} e definitivo em "
            f"{_n_listas(definitivos)}.",
        )
    if preliminares + definitivos:
        return Situacao(
            frase, f"O resultado foi divulgado em {preliminares + definitivos} das {total} listas."
        )
    # Sem a derivação, a tela não sabe o que o público lê, e não diz nada.
    return Situacao(
        frase, "O resultado ainda não foi divulgado." if jornada.NAO_DIVULGADA in tipos else ""
    )


def _n_listas(quantas):
    return f"{quantas} lista{'' if quantas == 1 else 's'}"


# --- O que vem depois, e com quem está ----------------------------------------------------------


def _depois(recortes, estado, semente, *, conduz):
    """O passo seguinte de uma espera. O prazo de recurso é um só para o marco: dito aqui, e não em
    cada lista."""
    inviavel = estado["congelar_agora_inviavel"]
    if estado["inscricoes_em_curso"] and any(not r["congelada"] for r in recortes):
        if conduz and not inviavel:
            return "Depois do fim das inscrições, congele aqui a relação de cada lista."
        return ""
    if semente is not None and semente.situacao == a.AGUARDA:
        return "Depois da extração, obtenha aqui a semente pública." if conduz else ""
    esperas = {
        c.razao for r in recortes if (c := _celula(r, "celula_do_resultado", a.AGUARDA)) and c.razao
    }
    return _frase(esperas.pop()) if len(esperas) == 1 else ""


#: O que se espera de quem conduz, por passo: o de praxe, e o de quando o ato anterior caducou.
_DE_QUEM_CONDUZ = {
    a.RELACAO: ("o congelamento da relação", "a publicação da relação nova"),
    a.SEMENTE: ("a obtenção da semente pública", "a obtenção da semente pública"),
    a.SORTEIO: ("a realização do sorteio", "a anulação do sorteio"),
}


def _com_outros(recortes, passos, *, conduz, pode_publicar):
    """O que está com outra pessoa: o ato de quem conduz, para quem lê; o de divulgar, para quem não
    publica resultado."""
    linhas = []
    proximo = next((p for p in passos[:3] if p.a_praticar), None)
    if not conduz and proximo is not None:
        espera = _DE_QUEM_CONDUZ[proximo.chave][proximo.situacao.situacao == a.OBSOLETO]
        linhas.append(f"Aguardando {espera} por quem conduz a seleção.")
    if not pode_publicar:
        total = sum(1 for r in recortes if r["sorteio"])
        por_ato = {}
        for recorte in recortes:
            if celula := _celula(recorte, "celula_do_resultado", *a.A_PRATICAR):
                por_ato.setdefault(celula.ato, []).append(recorte)
        for ato, listas in por_ato.items():
            resultado = ato.removeprefix("Publicar o ")
            linhas.append(
                f"Aguardando a publicação do {resultado}{_das(listas, total)} pelo Publicador."
                if len(listas) < total
                else f"Aguardando a publicação do {resultado} pelo Publicador."
            )
    return linhas


def _diagnosticos(recortes):
    """Os diagnósticos das relações presas (102), juntos quando a causa é a mesma: com três listas,
    o mesmo aviso aparecia três vezes. A data do congelamento de cada uma está no cartão dela."""
    grupos = {}
    for recorte in recortes:
        diagnostico = recorte["diagnostico_da_relacao"]
        if not diagnostico:
            continue
        chave = tuple(
            (campo, str(valor)) for campo, valor in diagnostico.items() if campo != "congelada_em"
        )
        grupo = grupos.setdefault(chave, {**diagnostico, "listas": []})
        grupo["listas"].append(recorte)
    com_gente = len(_com_gente(recortes))
    for grupo in grupos.values():
        # Os nomes só quando não são todas: a situação já disse quantas.
        nomes = [r["nome"] for r in grupo["listas"]]
        grupo["quais"] = "" if len(nomes) == com_gente else f" de {', '.join(nomes)}"
    return list(grupos.values())


def ler(recortes, passos, estado, *, semente, conduz, pode_publicar):
    """O alto da tela. `recortes` já passaram por `preparar`."""
    admite_observar = bool(
        conduz
        and estado["metodo"]
        and estado["ocorrencia"] is None
        and estado["proxima_referencia"]
    )
    inviavel = estado["congelar_agora_inviavel"]
    retificar_antes = (
        inviavel
        if inviavel and (inviavel["inclui_congelamento"] or inviavel["inscricoes_correndo"])
        else None
    )
    acao, listas = _da_vez(
        passos,
        recortes,
        admite_observar=admite_observar,
        pode_publicar=pode_publicar,
        inviavel=retificar_antes,
    )
    return Agora(
        situacao=_situacao(acao, listas, recortes, estado, semente),
        acao=acao,
        listas=[r["lista_id"] for r in listas],
        depois="" if acao else _depois(recortes, estado, semente, conduz=conduz),
        com_outros=(
            []
            if acao
            else _com_outros(recortes, passos, conduz=conduz, pode_publicar=pode_publicar)
        ),
        # Com a semente obtida, a extração do Edital é a que o sorteio já usou. Enquanto a nova não
        # chega, a Retificação já foi feita, e pedi-la de novo prenderia a relação nova.
        falta_outra_extracao=not acao
        and semente is not None
        and semente.situacao == a.FEITO
        and any(
            (c := _celula(r, "celula_do_sorteio", a.IMPEDIDO)) and c.quem_resolve == a.RETIFICA
            for r in recortes
            if r["sorteio"] and not r["diagnostico_da_relacao"]
        ),
        admite_observar=admite_observar,
        retificar_antes=retificar_antes,
        diagnosticos=_diagnosticos(recortes),
    )
