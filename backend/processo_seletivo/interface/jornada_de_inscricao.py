"""A jornada de inscrição no Relatório do Edital: os números em palavras (266).

**Nenhum número se conta aqui**: quem conta é `jornada_de_inscricao/leitura.py`. Este módulo escolhe
as frases, e decide o que não se diz.

**Com as inscrições abertas, ninguém parou** (FR-17030): quem ainda não enviou pode enviar. A mesma
tabela diz "ainda nesta etapa", e a interrupção só se aponta depois do fim. No Edital cancelado não
se aponta: quem interrompeu foi o Edital.

**O que se omite é o que o relatório já omite** (099 e 100): vaga com menos de cinco inscrições
enviadas, com o complemento, e o Edital inteiro abaixo disso. O grupo de quem começou segue a mesma
conta, sobre as jornadas dele, e a etapa dispensada não o repete por outro caminho.
"""

from dataclasses import dataclass, field

from processo_seletivo.interface.distribuicao_geografica import _percentual
from processo_seletivo.jornada_de_inscricao import leitura
from processo_seletivo.jornada_de_inscricao.coleta import ligada
from processo_seletivo.jornada_de_inscricao.models import Comeco, Etapa
from processo_seletivo.processos.models import Edital

ROTULOS = {
    Etapa.CLIQUE: "Clicaram em “Inscrever-se”",
    Etapa.EMAIL: "Informaram o e-mail",
    Etapa.CODIGO: "Confirmaram o código",
    Etapa.CADASTRO: "Completaram “Seus dados”",
    Etapa.INSCRICAO: "Abriram a inscrição",
    Etapa.ENVIO: "Enviaram a inscrição",
}
#: Por que a etapa foi dispensada. Sempre no plural: abaixo de cinco não se diz quantas.
DISPENSA = {
    Etapa.EMAIL: "já estavam na conta",
    Etapa.CODIGO: "já estavam na conta",
    Etapa.CADASTRO: "já tinham o cadastro completo",
}
#: Até onde se chegou, e o que não se fez, para a frase da interrupção.
INTERRUPCAO = {
    Etapa.CLIQUE: (
        "clicou em “Inscrever-se” e não informou o e-mail",
        "clicaram em “Inscrever-se” e não informaram o e-mail",
    ),
    Etapa.EMAIL: (
        "informou o e-mail e não confirmou o código",
        "informaram o e-mail e não confirmaram o código",
    ),
    Etapa.CODIGO: (
        "confirmou o código e não completou “Seus dados”",
        "confirmaram o código e não completaram “Seus dados”",
    ),
    Etapa.CADASTRO: (
        "completou “Seus dados” e não abriu a inscrição",
        "completaram “Seus dados” e não abriram a inscrição",
    ),
    Etapa.INSCRICAO: ("abriu a inscrição e não a enviou", "abriram a inscrição e não a enviaram"),
}
NAO_SE_IDENTIFICOU = "Não chegaram a se identificar"
MINIMO_PARA_MEDIANA = 5
#: A chave dos perfis que a versão vigente não tem mais.
FORA = "fora"
GRUPO_PEQUENO = "detalhe omitido: menos de 5 jornadas neste grupo"
GRUPO_COMPLEMENTAR = "detalhe omitido para que o do grupo pequeno não se deduza do total"


@dataclass(frozen=True)
class Cartao:
    valor: str
    rotulo: str
    base: str


@dataclass(frozen=True)
class LinhaDaEtapa:
    rotulo: str
    dispensa: str
    jornadas: int
    largura: str
    do_total: str
    #: Quantas ficaram aqui; vazio na última.
    ficaram: str


@dataclass(frozen=True)
class LinhaDoGrupo:
    rotulo: str
    iniciadas: int = 0
    enviadas: int = 0
    taxa: str = ""
    tempo: str = ""
    omissao: str = ""


@dataclass(frozen=True)
class Secao:
    #: Quando há aviso, não há números: ele diz por quê.
    aviso: str = ""
    cartoes: tuple = ()
    interrupcoes: tuple = ()
    etapas: tuple = ()
    coluna: str = ""
    notas: tuple = ()
    depois_do_envio: tuple = ()
    tempos: tuple = ()
    comecos: tuple = ()
    #: Há quem não se identificou, e a nota explica o que não se sabe dele.
    ha_sem_identificar: bool = False
    vagas: tuple = ()
    retomadas: str = field(default="")


def montar(relatorio):
    """A `Secao` do Edital, ou `None` quando não há o que dizer."""
    from processo_seletivo.interface.relatorio_do_edital import FRASE_DO_EDITAL

    edital = relatorio.edital
    houve = leitura.houve_medicao(edital.pk)
    if not houve and not ligada():
        return None
    lido = leitura.numeros(edital.pk)
    if not lido.iniciadas:
        if lido.perdas.quantas:
            # Nenhum clique gravado, e cliques perdidos: "ninguém clicou" seria o contrário do fato.
            return Secao(aviso=f"{_das_perdas(lido.perdas)} A taxa não se calcula.")
        if relatorio.periodo_aberto and ligada():
            return Secao(aviso="Ninguém clicou em “Inscrever-se” até agora.")
        return None
    if not houve:
        return Secao(
            aviso="A jornada deste Edital não foi medida: nenhum clique em “Inscrever-se” foi "
            "gravado."
        )
    vagas, total_omitido = _por_vaga(relatorio, lido)
    if relatorio.total_omitido or total_omitido:
        return Secao(aviso=f"{FRASE_DO_EDITAL[0].upper()}{FRASE_DO_EDITAL[1:]}.")
    if not lido.cobertura_basta:
        return Secao(
            aviso=f"A medição alcançou {lido.medidas} das {lido.abertas} inscrições abertas. Sem o "
            "clique das outras, não se sabe quantas jornadas começaram, e a taxa não se calcula."
        )
    cancelado = edital.status == Edital.Status.CANCELADO
    if lido.perdas_demais:
        return Secao(aviso=f"{_das_perdas(lido.perdas)} A taxa não se calcula.")
    aberto = relatorio.periodo_aberto and edital.status == Edital.Status.PUBLICADO
    comecos, omitidos = _por_comeco(lido)
    return Secao(
        cartoes=_cartoes(lido, aberto),
        interrupcoes=() if aberto or cancelado else _interrupcoes(lido),
        etapas=_etapas(lido, omitidos),
        coluna="Ainda nesta etapa" if aberto else "Não avançaram",
        notas=_notas(lido, relatorio, aberto, cancelado),
        depois_do_envio=_depois_do_envio(lido, aberto or cancelado),
        tempos=_tempos(lido),
        comecos=comecos,
        ha_sem_identificar=bool(lido.por_comeco[""].iniciadas),
        vagas=vagas,
        retomadas=_retomadas(edital.pk),
    )


def _cartoes(lido, aberto):
    depois = ""
    if lido.canceladas:
        depois = f", ainda que {_n(lido.canceladas, 'cancelada', 'canceladas')} depois"
    return (
        Cartao(
            str(lido.iniciadas), "Jornadas iniciadas", "desde o primeiro clique em “Inscrever-se”"
        ),
        Cartao(
            str(lido.enviadas), "Jornadas concluídas", f"chegaram ao envio da inscrição{depois}"
        ),
        Cartao(
            _percentual_justo(lido.enviadas, lido.iniciadas),
            "Taxa de conclusão até agora" if aberto else "Taxa de conclusão",
            f"{lido.enviadas} de {lido.iniciadas} jornadas",
        ),
    )


def _percentual_justo(parte, todo):
    """O do relatório, sem dizer "100%" do que não é tudo nem "menos de 1%" do que é nada."""
    if not parte:
        return "0%"
    texto = _percentual(parte, todo)
    return "mais de 99%" if texto == "100%" and parte < todo else texto


def _interrupcoes(lido):
    """Onde mais jornadas pararam. O empate diz as duas; de três em diante, não há a principal."""
    maior = max(lido.nao_avancaram)
    onde = [etapa for etapa, n in zip(Etapa, lido.nao_avancaram, strict=False) if n == maior]
    if not maior or len(onde) > 2:
        return ()
    return tuple(
        f"{_n(maior, 'jornada', 'jornadas')} {INTERRUPCAO[etapa][maior > 1]}." for etapa in onde
    )


def _dispensa(etapa, quantas, omitidos):
    """A etapa dispensada, sem contar o que a tabela dos começos omite."""
    from processo_seletivo.interface.relatorio_do_edital import MINIMO_PARA_DETALHAR

    if not quantas:
        return ""
    if quantas < MINIMO_PARA_DETALHAR:
        return f"menos de {MINIMO_PARA_DETALHAR} {DISPENSA[etapa]}"
    if etapa == Etapa.CADASTRO and Comeco.COMPLETO in omitidos:
        return f"parte {DISPENSA[etapa]}"
    return f"{quantas} {DISPENSA[etapa]}"


def _etapas(lido, omitidos):
    ficaram = (*lido.nao_avancaram, None)
    linhas = []
    for etapa, jornadas, dispensadas, ficou in zip(
        Etapa, lido.chegaram, lido.dispensadas, ficaram, strict=True
    ):
        linhas.append(
            LinhaDaEtapa(
                ROTULOS[etapa],
                _dispensa(etapa, dispensadas, omitidos),
                jornadas,
                f"{100 * jornadas / lido.iniciadas:.1f}",
                _percentual_justo(jornadas, lido.iniciadas),
                "" if ficou is None else str(ficou),
            )
        )
    return tuple(linhas)


def _notas(lido, relatorio, aberto, cancelado):
    notas = []
    if cancelado:
        notas.append("O Edital foi cancelado, e cada jornada ficou onde estava.")
    elif aberto and relatorio.periodo_suspenso:
        notas.append(
            "As inscrições estão suspensas. Com a retomada, quem ainda não enviou pode enviar."
        )
    elif aberto:
        notas.append("As inscrições continuam, e quem ainda não enviou pode voltar e enviar.")
    notas.append(
        "São jornadas, e não pessoas: quem escolhe duas vagas tem duas, e quem recomeça noutro "
        "aparelho antes de informar o e-mail também."
    )
    if lido.perdas.quantas:
        notas.append(_das_perdas(lido.perdas))
    faltam = lido.abertas - lido.medidas
    if faltam > 0:
        notas.append(
            f"{_n(faltam, 'inscrição não teve', 'inscrições não tiveram')} o clique medido, e "
            f"{'conta' if faltam == 1 else 'contam'} em todas as etapas por que "
            f"{'passou' if faltam == 1 else 'passaram'}."
        )
    return tuple(notas)


def _das_perdas(perdas):
    from processo_seletivo.interface.relatorio_do_edital import data_curta

    de, ate = data_curta(perdas.de), data_curta(perdas.ate)
    quando = f"em {de}" if de == ate else f"entre {de} e {ate}"
    quantos = _n(perdas.quantas, "passo não foi gravado", "passos não foram gravados")
    return f"Por falha do GPS, {quantos} {quando}, e os números podem estar incompletos."


def _depois_do_envio(lido, agora):
    if not lido.enviadas:
        return ()
    pares = [
        (
            "Canceladas",
            f"{lido.canceladas} de {lido.enviadas} "
            f"({_percentual_justo(lido.canceladas, lido.enviadas)})",
        )
    ]
    if lido.canceladas:
        pares.append(("Refeitas depois do cancelamento", f"{lido.refeitas} de {lido.canceladas}"))
    pares.append(
        (
            "Com inscrição ativa agora" if agora else "Com inscrição ativa ao fim das inscrições",
            f"{lido.ativas} de {lido.iniciadas} jornadas iniciadas "
            f"({_percentual_justo(lido.ativas, lido.iniciadas)})",
        )
    )
    return tuple(pares)


def _tempos(lido):
    medidos = (
        ("Do clique até abrir a inscrição", lido.minutos_ate_abrir),
        ("Da inscrição aberta ao envio", lido.minutos_de_preenchimento),
        ("Do clique ao envio", lido.minutos_ate_enviar),
    )
    return tuple(
        (rotulo, tempo) for rotulo, minutos in medidos if (tempo := _tempo_mediano(minutos))
    )


def _tempo_mediano(minutos):
    return "" if len(minutos) < MINIMO_PARA_MEDIANA else duracao(leitura.mediana(minutos))


def duracao(minutos):
    """O arredondado (`leitura.arredondar`) em palavras, e por isso sempre "cerca de"."""
    if not minutos:
        return "menos de 3 minutos"
    if minutos < 60:
        return f"cerca de {minutos} minutos"
    if minutos < 48 * 60:
        return f"cerca de {_n(round(minutos / 60), 'hora', 'horas')}"
    return f"cerca de {round(minutos / (24 * 60))} dias"


def _por_comeco(lido):
    """`(linhas, os omitidos)`. Quem não se identificou não entra na conta da omissão: é o clique
    menos o código, que a tabela das etapas já diz, e escondê-lo não protegeria o grupo pequeno.
    """
    from processo_seletivo.interface.relatorio_do_edital import (
        MINIMO_PARA_DETALHAR,
        omitidos_por_complemento,
    )

    grupos = {comeco: grupo for comeco, grupo in lido.por_comeco.items() if grupo.iniciadas}
    pequenos, complemento, nenhum = omitidos_por_complemento(
        {comeco: grupo.iniciadas for comeco, grupo in grupos.items() if comeco},
        MINIMO_PARA_DETALHAR,
    )
    if nenhum or not any(grupos):
        return (), pequenos | complemento
    linhas = []
    for comeco in (*Comeco.values, ""):
        grupo = grupos.get(comeco)
        if grupo is None:
            continue
        rotulo = Comeco(comeco).label if comeco else NAO_SE_IDENTIFICOU
        if comeco in pequenos | complemento:
            linhas.append(
                LinhaDoGrupo(
                    rotulo, omissao=GRUPO_PEQUENO if comeco in pequenos else GRUPO_COMPLEMENTAR
                )
            )
            continue
        linhas.append(
            LinhaDoGrupo(
                rotulo,
                grupo.iniciadas,
                grupo.enviadas,
                _percentual_justo(grupo.enviadas, grupo.iniciadas),
                _tempo_mediano(grupo.minutos_ate_enviar) or "—",
            )
        )
    return tuple(linhas), pequenos | complemento


def _por_vaga(relatorio, lido):
    """`(linhas, total omitido)`, na regra da FR-2587 da `100`.

    O perfil que uma Retificação retirou tem jornada e não tem linha no relatório. Somado à parte, e
    na mesma conta, ele não aparece por subtração.
    """
    from processo_seletivo.interface.relatorio_do_edital import (
        FRASE_COMPLEMENTAR,
        FRASE_DE_PRIVACIDADE,
        MINIMO_PARA_DETALHAR,
        omitidos_por_complemento,
    )

    nomes = {perfil.id: perfil.nome for perfil in relatorio.perfis if perfil.id in lido.por_perfil}
    enviadas = {p.id: p.inscricoes.valor or 0 for p in relatorio.perfis if p.id in nomes}
    grupos = {perfil_id: lido.por_perfil[perfil_id] for perfil_id in nomes}
    fora = [grupo for perfil_id, grupo in lido.por_perfil.items() if perfil_id not in nomes]
    if fora:
        nomes[FORA] = "Perfis retirados do Edital"
        grupos[FORA] = leitura.Grupo(
            sum(grupo.iniciadas for grupo in fora), sum(grupo.enviadas for grupo in fora)
        )
        enviadas[FORA] = grupos[FORA].enviadas
    pequenos, complemento, total = omitidos_por_complemento(enviadas, MINIMO_PARA_DETALHAR)
    if total:
        return (), True
    if len(relatorio.perfis) == 1 and not fora:
        return (), False
    ja_omitidos = {perfil.id for perfil in relatorio.perfis if perfil.omitido}
    linhas = []
    for perfil_id, nome in nomes.items():
        if perfil_id in pequenos | complemento | ja_omitidos:
            omissao = FRASE_DE_PRIVACIDADE if perfil_id in pequenos else FRASE_COMPLEMENTAR
            linhas.append(LinhaDoGrupo(nome, omissao=omissao))
            continue
        grupo = grupos[perfil_id]
        linhas.append(
            LinhaDoGrupo(
                nome,
                grupo.iniciadas,
                grupo.enviadas,
                _percentual_justo(grupo.enviadas, grupo.iniciadas),
            )
        )
    return tuple(linhas), False


def _retomadas(edital_id):
    voltaram, enviaram = leitura.retomadas(edital_id)
    if not voltaram:
        return ""
    if voltaram == 1:
        return (
            "1 inscrição ficou mais de 12 horas parada e foi retomada; "
            f"{'foi' if enviaram else 'não foi'} enviada."
        )
    return (
        f"{voltaram} inscrições ficaram mais de 12 horas paradas e foram retomadas; "
        f"{enviaram} {'foi enviada' if enviaram == 1 else 'foram enviadas'}."
    )


def _n(n, singular, plural):
    return f"{n} {singular if n == 1 else plural}"


__all__ = ["Secao", "duracao", "montar"]
