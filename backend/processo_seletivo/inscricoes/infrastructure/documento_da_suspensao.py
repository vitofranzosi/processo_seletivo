"""A suspensão e a retomada das inscrições como documentos oficiais (194, FR-9640 a FR-9645, T-009).

Entram pela costura de sempre — `Composicao` medida pela fonte que o arquivo embute e
`render_documento` em PDF/A (178) —, com o timbre, a identificação, a autoridade e a integridade da
publicação de convocados, como a prorrogação da validade (187).

**O texto é montado pelo GPS a partir dos fatos** (FR-9642): o instante, o que acontece com os
rascunhos e com as inscrições enviadas, que nenhuma data muda. O motivo é o único trecho livre, e
entra num parágrafo próprio, rotulado — quem lê distingue o que o ato faz do porquê que a
instituição declarou.

**As palavras que o documento não diz** (FR-9643): "encerradas", "prorrogado", "cancelado". A
suspensão não encerra nem cancela nada, e a retomada não prorroga: devolve o período publicado.

**Nada aqui consulta banco, e o documento é determinístico**: o conteúdo canônico é composto uma
vez, gravado no ato, e o documento sai dele.
"""

from datetime import datetime

from processo_seletivo.convocacao.infrastructure.documento import (
    ENTRE_SECOES,
    _autoridade,
    _identificacao,
    _integridade,
    _timbre,
)
from processo_seletivo.publicacoes.infrastructure.pdf import (
    ANTES_DE_LINHA,
    CORPO_NOTA,
    CORPO_SECAO,
    CORPO_TEXTO,
    METRICA_DO_EDITAL,
    NEGRITO,
    Composicao,
    render_documento,
)
from processo_seletivo.shared.tempo import ZONA

PREVIA = "PRÉVIA"
SUSPENSAO = "suspensao"
RETOMADA = "retomada"


def titulo(ato, numero):
    """`QE-5` da 194: a retomada leva o número da suspensão que encerra (FR-9641)."""
    nome = "Suspensão das inscrições" if ato == SUSPENSAO else "Retomada das inscrições"
    return f"{nome} nº {numero}"


def _cabecalho(*, edital, versao, ato, numero, agora, assinante, unidade):
    from processo_seletivo.classificacao.domain.nomes import edital_por_extenso

    conteudo = versao.content or {}
    return {
        "unidade": {
            "cabecalho": list(unidade.cabecalho),
            "local": unidade.local,
            "sigla": unidade.sigla,
            "nome": unidade.nome,
        },
        "edital": edital_por_extenso(conteudo, edital),
        "processo": conteudo.get("processoTitle", "") or "",
        "ato": ato,
        "numero": numero,
        "titulo": titulo(ato, numero),
        "publicadoEm": agora.isoformat(),
        "signatario": {
            "nome": assinante.nome,
            "cargo": assinante.cargo,
            "atoDeNomeacao": assinante.ato_de_nomeacao,
        },
    }


def _iso(instante):
    return instante.isoformat() if instante is not None else None


def conteudo_da_suspensao(*, edital, versao, numero, agora, periodo, motivo, assinante, unidade):
    """O conteúdo canônico da suspensão, congelado no ato: é dele que sai o documento."""
    return {
        "cabecalho": _cabecalho(
            edital=edital,
            versao=versao,
            ato=SUSPENSAO,
            numero=numero,
            agora=agora,
            assinante=assinante,
            unidade=unidade,
        ),
        "desde": agora.isoformat(),
        "inicioPublicado": _iso(periodo.inicio),
        "terminoPublicado": _iso(periodo.fim),
        "antesDaAbertura": bool(periodo.inicio is not None and agora < periodo.inicio),
        "motivo": motivo,
    }


def conteudo_da_retomada(
    *,
    edital,
    versao,
    numero,
    agora,
    termino,
    retificacao_em,
    motivo,
    assinante,
    unidade,
    inicio=None,
    antes_da_abertura=False,
):
    """O conteúdo canônico da retomada: o término que vale e a Retificação que o fixou, se houve.

    **Antes da abertura, o início também** (194, FR-9672): retomar um período que ainda não começou
    não devolve recebimento nenhum agora, e o documento que dissesse "fica retomado o recebimento a
    partir de agora" mandaria a candidata a uma recusa até o início publicado.
    """
    return {
        "cabecalho": _cabecalho(
            edital=edital,
            versao=versao,
            ato=RETOMADA,
            numero=numero,
            agora=agora,
            assinante=assinante,
            unidade=unidade,
        ),
        "desde": agora.isoformat(),
        "terminoQueVale": _iso(termino),
        "retificacaoPublicadaEm": _iso(retificacao_em),
        "inicioPublicado": _iso(inicio),
        "antesDaAbertura": bool(antes_da_abertura),
        "motivo": motivo,
    }


def _quando(texto):
    """`dd/mm/aaaa, às hh:mm`, no fuso da instituição — e não no que o instante carrega."""
    instante = datetime.fromisoformat(texto).astimezone(ZONA)
    return f"{instante:%d/%m/%Y}, às {instante:%H:%M}"


def _dia(texto):
    return f"{datetime.fromisoformat(texto).astimezone(ZONA):%d/%m/%Y}"


def frases_da_suspensao(conteudo):
    """Os parágrafos do ato, na ordem do documento. São também o que os testes conferem."""
    edital = conteudo["cabecalho"]["edital"]
    frases = [
        f"Fica suspenso o recebimento de inscrições do {edital} a partir de "
        f"{_quando(conteudo['desde'])}.",
    ]
    if conteudo["antesDaAbertura"] and conteudo["inicioPublicado"]:
        frases.append(
            "O período de inscrições, previsto para começar em "
            f"{_quando(conteudo['inicioPublicado'])}, não se abre enquanto durar a suspensão."
        )
    frases += [
        "Os rascunhos de inscrição ficam guardados, só para leitura, e voltam a poder ser "
        "preenchidos e enviados quando as inscrições forem retomadas. As inscrições já enviadas "
        "continuam enviadas, e quem as enviou pode desistir delas pela área do candidato.",
        "Nenhuma data do Cronograma muda por este ato. O recebimento volta por ato de retomada "
        "das inscrições, publicado na página da seleção.",
    ]
    return frases


def frases_da_retomada(conteudo):
    edital = conteudo["cabecalho"]["edital"]
    numero = conteudo["cabecalho"]["numero"]
    # O instante vem primeiro: no fim, depois de "suspenso pela Suspensão nº N", ele se lia como a
    # data da suspensão, e não como a da retomada (revisão de UI de 17/12).
    # `.get`: a retomada publicada antes destas chaves não as tem, e o texto dela é o de sempre.
    inicio = conteudo.get("inicioPublicado")
    if conteudo.get("antesDaAbertura") and inicio:
        frases = [
            f"A partir de {_quando(conteudo['desde'])}, fica retomado o período de inscrições do "
            f"{edital}, suspenso antes da abertura pela Suspensão das inscrições nº {numero}.",
            f"O recebimento de inscrições começa em {_quando(inicio)}, início publicado no Edital.",
        ]
    else:
        frases = [
            f"A partir de {_quando(conteudo['desde'])}, fica retomado o recebimento de inscrições "
            f"do {edital}, suspenso pela Suspensão das inscrições nº {numero}.",
        ]
    termino = conteudo["terminoQueVale"]
    retificacao = conteudo["retificacaoPublicadaEm"]
    if termino and retificacao:
        frases.append(
            f"As inscrições são recebidas até {_quando(termino)}, término fixado pela Retificação "
            f"publicada em {_dia(retificacao)}."
        )
    elif termino:
        frases.append(
            f"As inscrições são recebidas até {_quando(termino)}, término publicado no Edital."
        )
    else:
        frases.append("O Edital não declara término para o período de inscrições.")
    frases.append(
        "Nenhuma data muda por este ato: o período de inscrições é o que o Edital publicou."
    )
    return frases


def _composicao(conteudo, *, previa):
    cabecalho = conteudo["cabecalho"]
    composicao = Composicao(metrica=METRICA_DO_EDITAL)
    _timbre(composicao, cabecalho)
    _identificacao(composicao, cabecalho)
    if previa:
        composicao.escrever(
            "Prévia — sem valor de publicação.",
            tamanho=CORPO_NOTA,
            fonte=NEGRITO,
            antes=ANTES_DE_LINHA,
        )
    composicao.escrever(
        "Do ato", tamanho=CORPO_SECAO, fonte=NEGRITO, antes=ENTRE_SECOES, junto=True
    )
    frases = (
        frases_da_suspensao(conteudo)
        if cabecalho["ato"] == SUSPENSAO
        else frases_da_retomada(conteudo)
    )
    for frase in frases:
        composicao.escrever(frase, tamanho=CORPO_TEXTO, antes=ANTES_DE_LINHA, justificar=True)
    composicao.escrever(
        "Motivo", tamanho=CORPO_SECAO, fonte=NEGRITO, antes=ENTRE_SECOES, junto=True
    )
    composicao.escrever(
        conteudo["motivo"], tamanho=CORPO_TEXTO, antes=ANTES_DE_LINHA, justificar=True
    )
    _autoridade(composicao, cabecalho)
    _integridade(composicao, conteudo)
    return composicao


def render_pdf(conteudo: dict, *, previa: bool = False) -> bytes:
    """O documento do ato. `estrito=True`: o motivo com caractere sem grafia é recusado antes."""
    cabecalho = conteudo["cabecalho"]
    return render_documento(
        _composicao(conteudo, previa=previa),
        identificacao=f"{cabecalho['titulo']} — {cabecalho['edital']}",
        marca=PREVIA if previa else "",
        estrito=not previa,
    )


__all__ = [
    "RETOMADA",
    "SUSPENSAO",
    "conteudo_da_retomada",
    "conteudo_da_suspensao",
    "frases_da_retomada",
    "frases_da_suspensao",
    "render_pdf",
    "titulo",
]
