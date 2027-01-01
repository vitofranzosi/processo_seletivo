"""A jornada de inscrição no Relatório do Edital: os números em palavras (266).

**Nenhum número se conta aqui**: quem conta é `jornada_de_inscricao/leitura.py`. Este módulo escolhe
as frases, e decide o que não se diz.

**Com as inscrições abertas, ninguém parou** (FR-17030): quem ainda não enviou pode enviar. A mesma
tabela diz "ainda nesta etapa", e a interrupção só se aponta depois do fim. No Edital cancelado não
se aponta: quem interrompeu foi o Edital.

**Com menos de cinco inscrições ativas, a seção só usa o que o relatório já mostra** (271). Quem
parou no caminho não tem nome publicado, e é contado; de quem enviou, a página já diz quantas
inscrições estão ativas e quantas em rascunho. Tempos, começos, retomadas e cancelamentos falariam
dos poucos inscritos, e não aparecem. Quem cancelou e não refez sai da conta, e a página diz que o
tira **sempre**, e não só quando há alguém: dois Editais que só difiram nos cancelamentos dão a
mesma página. É o que impede a dedução por subtração, e quem decide é a contagem que já está à
vista.

O grupo de quem começou, no Edital que não é pequeno, segue a omissão da `100` sobre as jornadas
dele.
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
    Etapa.CADASTRO: "Completaram o cadastro",
    Etapa.INSCRICAO: "Abriram o formulário de inscrição",
    Etapa.ENVIO: "Enviaram a inscrição",
}
#: Uma observação só, e sem número: dizer quantos em cada linha confundia quem lia a tabela.
DISPENSA = (
    "As etapas incluem quem não precisou fazê-las, por já estar conectado ou já ter o cadastro "
    "completo."
)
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
        "confirmou o código e não completou o cadastro",
        "confirmaram o código e não completaram o cadastro",
    ),
    Etapa.CADASTRO: (
        "completou o cadastro e não abriu o formulário de inscrição",
        "completaram o cadastro e não abriram o formulário de inscrição",
    ),
    Etapa.INSCRICAO: (
        "abriu o formulário e não enviou a inscrição",
        "abriram o formulário e não enviaram a inscrição",
    ),
}
ATIVAS = "Têm inscrição ativa"
SEM_COBERTURA = (
    "A medição não alcançou inscrições suficientes. Não se sabe quantas jornadas começaram, e a "
    "taxa não se calcula."
)
SEM_CLIQUE = (
    "Parte das inscrições não teve o clique medido, e conta em todas as etapas por que passou."
)
NAO_SE_IDENTIFICOU = "Não chegaram a se identificar"
MINIMO_PARA_MEDIANA = 5
#: A chave dos perfis que a versão vigente não tem mais.
FORA = "fora"
GRUPO_PEQUENO = "detalhe omitido: menos de 5 jornadas neste grupo"
GRUPO_COMPLEMENTAR = "detalhe omitido para que o do grupo pequeno não se deduza do total"
VAGA_PEQUENA = "detalhe omitido: poucas jornadas neste perfil"
VAGA_COMPLEMENTAR = (
    "detalhe omitido para que o de perfil com poucas jornadas não se deduza do total"
)
EDITAL_PEQUENO = (
    "Este Edital tem menos de 5 inscrições ativas. Para não expor quem se inscreveu, a seção não "
    "diz tempos, cancelamentos nem quem já tinha conta. Quem cancelou e não se inscreveu de novo, "
    "se houve alguém, está fora das contas."
)


@dataclass(frozen=True)
class Cartao:
    valor: str
    rotulo: str
    base: str


@dataclass(frozen=True)
class LinhaDaEtapa:
    rotulo: str
    jornadas: int
    largura: str
    do_total: str
    #: Quantas ficaram aqui; vazio na última.
    ficaram: str


@dataclass(frozen=True)
class LinhaDaFaixa:
    rotulo: str
    jornadas: int
    largura: str
    das_concluidas: str
    #: Uma por começo, na ordem de `Tempo.colunas`.
    por_comeco: tuple


@dataclass(frozen=True)
class Tempo:
    frase: str
    metade: str
    colunas: tuple
    faixas: tuple
    notas: tuple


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
    #: Por que a seção diz menos do que diria.
    ressalva: str = ""
    cartoes: tuple = ()
    interrupcoes: tuple = ()
    etapas: tuple = ()
    coluna: str = ""
    notas: tuple = ()
    depois_do_envio: tuple = ()
    ate_o_envio: Tempo | None = None
    tempos: tuple = ()
    comecos: tuple = ()
    comecos_com_tempo: bool = False
    #: Há quem não se identificou, e a nota explica o que não se sabe dele.
    ha_sem_identificar: bool = False
    vagas: tuple = ()
    retomadas: str = field(default="")


def montar(relatorio):
    """A `Secao` do Edital, ou `None` quando não há o que dizer."""
    from processo_seletivo.interface.relatorio_do_edital import (
        FRASE_DO_EDITAL,
        MINIMO_PARA_DETALHAR,
    )

    edital = relatorio.edital
    if not ligada() and not leitura.houve_medicao(edital.pk):
        return None
    lido = leitura.numeros(edital.pk)
    pequeno = lido.ativas < MINIMO_PARA_DETALHAR
    if pequeno:
        lido = lido.so_as_vigentes()
    if not ligada() and not lido.houve_medicao:
        return None
    sem_clique = lido.abertas - lido.medidas
    if not lido.iniciadas:
        if lido.perdas.quantas:
            return Secao(aviso=f"{_das_perdas(lido.perdas)} A taxa não se calcula.")
        if relatorio.periodo_aberto and ligada():
            # E não "ninguém clicou": pode ter havido quem cancelou, e a seção não o diz.
            return Secao(aviso="Até agora, nenhuma jornada a mostrar.")
        return None
    if not lido.houve_medicao and not pequeno:
        return Secao(
            aviso="A jornada deste Edital não foi medida: nenhum clique em “Inscrever-se” foi "
            "gravado."
        )
    if pequeno and lido.iniciadas - lido.enviadas < MINIMO_PARA_DETALHAR:
        return Secao(aviso=_frase(FRASE_DO_EDITAL))
    if not lido.cobertura_basta:
        if pequeno:
            return Secao(aviso=SEM_COBERTURA)
        return Secao(
            aviso=f"A medição alcançou {lido.medidas} das {lido.abertas} inscrições abertas. Sem o "
            "clique das outras, não se sabe quantas jornadas começaram, e a taxa não se calcula."
        )
    cancelado = edital.status == Edital.Status.CANCELADO
    if lido.perdas_demais:
        return Secao(aviso=f"{_das_perdas(lido.perdas)} A taxa não se calcula.")
    aberto = relatorio.periodo_aberto and edital.status == Edital.Status.PUBLICADO
    comuns = {
        "interrupcoes": () if aberto or cancelado else _interrupcoes(lido),
        "etapas": _etapas(lido, pequeno),
        "coluna": "Ainda nesta etapa" if aberto else "Não avançaram",
        "vagas": _por_vaga(relatorio, lido),
    }
    if pequeno:
        return Secao(
            ressalva=EDITAL_PEQUENO,
            cartoes=_cartoes_do_pequeno(lido),
            notas=_notas(
                lido, relatorio, aberto, cancelado, DISPENSA, SEM_CLIQUE if sem_clique > 0 else ""
            ),
            **comuns,
        )
    return Secao(
        cartoes=_cartoes(lido, aberto),
        notas=_notas(
            lido,
            relatorio,
            aberto,
            cancelado,
            DISPENSA if any(lido.dispensadas) else "",
            _sem_o_clique(sem_clique),
        ),
        depois_do_envio=_depois_do_envio(lido, aberto or cancelado),
        ate_o_envio=_ate_o_envio(lido, aberto),
        tempos=_tempos(lido),
        comecos=_por_comeco(lido),
        comecos_com_tempo=_comecos_tem_tempo(lido),
        ha_sem_identificar=bool(lido.por_comeco[""].iniciadas),
        retomadas=_retomadas(edital.pk),
        **comuns,
    )


def _frase(texto):
    return f"{texto[0].upper()}{texto[1:]}."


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


def _cartoes_do_pequeno(lido):
    """Fala de inscrições ativas, e não de jornadas concluídas: as duas contas juntas dariam, pela
    diferença, quantas das poucas foram canceladas."""
    return (
        Cartao(
            str(lido.iniciadas), "Jornadas iniciadas", "desde o primeiro clique em “Inscrever-se”"
        ),
        Cartao(str(lido.enviadas), "Com inscrição ativa", "o mesmo número do alto do relatório"),
        Cartao(
            _percentual_justo(lido.enviadas, lido.iniciadas),
            "Proporção com inscrição ativa",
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


def _etapas(lido, pequeno):
    ficaram = (*lido.nao_avancaram, None)
    linhas = []
    for etapa, jornadas, ficou in zip(Etapa, lido.chegaram, ficaram, strict=True):
        linhas.append(
            LinhaDaEtapa(
                ATIVAS if pequeno and etapa == Etapa.ENVIO else ROTULOS[etapa],
                jornadas,
                f"{100 * jornadas / lido.iniciadas:.1f}",
                _percentual_justo(jornadas, lido.iniciadas),
                "" if ficou is None else str(ficou),
            )
        )
    return tuple(linhas)


def _sem_o_clique(faltam):
    if faltam <= 0:
        return ""
    return (
        f"{_n(faltam, 'inscrição não teve', 'inscrições não tiveram')} o clique medido, e "
        f"{'conta' if faltam == 1 else 'contam'} em todas as etapas por que "
        f"{'passou' if faltam == 1 else 'passaram'}."
    )


def _notas(lido, relatorio, aberto, cancelado, *extras):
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
    notas.extend(filter(None, extras))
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
        ("Identificação e cadastro", lido.minutos_ate_abrir),
        ("Preenchimento da inscrição", lido.minutos_de_preenchimento),
        ("Tempo total de inscrição", lido.minutos_ate_enviar),
    )
    return tuple(
        (rotulo, tempo) for rotulo, minutos in medidos if (tempo := _tempo_mediano(minutos))
    )


def _tempo_mediano(minutos):
    return "" if len(minutos) < MINIMO_PARA_MEDIANA else duracao(leitura.mediana(minutos))


def duracao(minutos):
    """O `leitura.minutos_ate` em palavras: é um limite, e por isso sempre "até"."""
    if minutos < 60:
        return f"até {_n(minutos, 'minuto', 'minutos')}"
    if minutos <= leitura.UM_DIA:
        return f"até {_n(minutos // 60, 'hora', 'horas')}"
    return f"até {minutos // leitura.UM_DIA} dias"


def _comecos_tem_tempo(lido):
    """Se dá para dizer o tempo por começo sem entregar o de um grupo pequeno (272, D-004).

    O tempo de todos está à vista. Com um começo de poucas concluídas, o dos outros, ainda que só a
    mediana, bastaria para tirar o dele por subtração. Nenhuma concluída também é poucas.
    """
    return all(
        len(grupo.minutos_ate_enviar) >= MINIMO_PARA_MEDIANA
        for comeco, grupo in lido.por_comeco.items()
        if comeco and grupo.iniciadas
    )


def _ate_o_envio(lido, aberto):
    """Em até quanto tempo as concluídas chegaram ao envio (272).

    Novos e recorrentes se separam porque o cadastro único poupa um deles.
    """
    minutos = lido.minutos_ate_enviar
    if len(minutos) < MINIMO_PARA_MEDIANA:
        return None
    colunas = ()
    if _comecos_tem_tempo(lido):
        colunas = tuple(
            (nome, lido.por_comeco[comeco].minutos_ate_enviar)
            for comeco, nome in (
                (Comeco.PRIMEIRO_ACESSO, "Primeiro acesso"),
                (Comeco.COMPLETO, "Cadastro completo"),
            )
            if lido.por_comeco[comeco].iniciadas
        )
    if len(colunas) < 2:
        colunas = ()
    couberam = leitura.em_ate(minutos)
    por_coluna = [leitura.em_ate(dele) for _, dele in colunas]
    parte = dict(zip(leitura.FAIXAS, couberam, strict=True))
    fora = lido.enviadas - len(minutos)
    alem = len(minutos) - couberam[-1]
    notas = [
        "Cada linha inclui as anteriores. "
        + (
            f"{_n(alem, 'jornada levou', 'jornadas levaram')} mais de 24 horas."
            if alem
            else "Nenhuma levou mais de 24 horas."
        ),
        "O tempo é o do relógio, do primeiro clique em “Inscrever-se” ao envio, com todas as "
        "pausas. Ler o Edital antes disso não entra.",
    ]
    if fora > 0:
        notas.append(
            f"{_n(fora, 'jornada concluída não teve', 'jornadas concluídas não tiveram')} o tempo "
            f"medido, e {'fica' if fora == 1 else 'ficam'} fora desta conta."
        )
    em_cinco = _percentual_justo(parte[5], len(minutos))
    return Tempo(
        frase=(
            f"{em_cinco[0].upper()}{em_cinco[1:]} das jornadas concluídas"
            f"{' até agora' if aberto else ''} chegaram ao envio em até 5 minutos, e "
            f"{_percentual_justo(parte[15], len(minutos))}, em até 15."
        ),
        metade=f"Metade levou {duracao(leitura.mediana(minutos))}.",
        colunas=tuple(f"{nome} ({len(dele)})" for nome, dele in colunas),
        faixas=tuple(
            LinhaDaFaixa(
                duracao(limite).capitalize(),
                quantas,
                f"{100 * quantas / len(minutos):.1f}",
                _percentual_justo(quantas, len(minutos)),
                tuple(
                    _percentual_justo(coube[n], len(dele))
                    for coube, (_, dele) in zip(por_coluna, colunas, strict=True)
                ),
            )
            for n, (limite, quantas) in enumerate(zip(leitura.FAIXAS, couberam, strict=True))
        ),
        notas=tuple(notas),
    )


def _por_comeco(lido):
    """Uma linha por grupo. Quem não se identificou não entra na conta da omissão: é o clique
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
        return ()
    com_tempo = _comecos_tem_tempo(lido)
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
                _tempo_mediano(grupo.minutos_ate_enviar) if com_tempo else "",
            )
        )
    return tuple(linhas)


def _por_vaga(relatorio, lido):
    """Uma linha por perfil de vaga, sem quem cancelou e não refez (271).

    As inscrições ativas de cada perfil são públicas, e o que se acrescenta é quem parou: por isso o
    perfil de poucas inscrições e muita desistência aparece. Some só o de poucas das duas, com o
    complemento da FR-2587 da `100`. O perfil que uma Retificação retirou tem jornada e não tem
    linha no relatório: somado à parte, e na mesma conta, ele não aparece por subtração.
    """
    from processo_seletivo.interface.relatorio_do_edital import (
        MINIMO_PARA_DETALHAR,
        omitidos_por_complemento,
    )

    nomes = {perfil.id: perfil.nome for perfil in relatorio.perfis if perfil.id in lido.por_perfil}
    grupos = {perfil_id: lido.por_perfil[perfil_id] for perfil_id in nomes}
    fora = [grupo for perfil_id, grupo in lido.por_perfil.items() if perfil_id not in nomes]
    if fora:
        nomes[FORA] = "Perfis retirados do Edital"
        grupos[FORA] = leitura.Grupo(
            sum(grupo.iniciadas for grupo in fora), sum(grupo.enviadas for grupo in fora)
        )
    if len(relatorio.perfis) == 1 and not fora:
        return ()
    pequenos, complemento, _ = omitidos_por_complemento(
        {
            perfil_id: max(grupo.enviadas, grupo.iniciadas - grupo.enviadas)
            for perfil_id, grupo in grupos.items()
        },
        MINIMO_PARA_DETALHAR,
    )
    if len(pequenos | complemento) == len(nomes):
        return ()
    linhas = []
    for perfil_id, nome in nomes.items():
        if perfil_id in pequenos | complemento:
            omissao = VAGA_PEQUENA if perfil_id in pequenos else VAGA_COMPLEMENTAR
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
    return tuple(linhas)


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
