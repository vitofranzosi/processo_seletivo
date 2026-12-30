"""O fundamento da convocação, derivado da norma e dos atos que a sustentam (050, `D-009`).

**O que motiva uma chamada o sistema já sabe**: o Edital, o recorte, a espécie, a ordem e a faixa
vigentes, e a apuração que registrou a vaga. Digitá-lo de novo em cada convocação era copiar o mesmo
parágrafo N vezes — e a cópia número 37, com um erro de digitação, ficava num ato append-only.

**O complemento é de quem convoca**, e entra depois, separado. É onde cabe o *"no interesse da
Administração"* do 77/2026, ou o item do Edital que a pessoa quiser citar. O texto gravado é o que a
prévia mostrou: a função é pura, e a prévia e o ato a chamam com os mesmos argumentos.

**O vocabulário é o da `019`**, e a varredura que o guarda lê este arquivo: a frase diz que a
apuração *registra* vaga, e nunca que esta feature conta ocupação; e não promete a vaga a ninguém.
"""

from processo_seletivo.convocacao.domain import nomes

_POR_ESPECIE = {
    nomes.VAGA_INICIAL: (
        "Convocação para vaga inicial: {vaga}, lista {lista}, {edital}. A pessoa está dentro do "
        "número de vagas, na ordem de classificação, conforme a apuração de vagas de {data}."
    ),
    nomes.SUPLENCIA: (
        "Convocação para vaga disponível: {vaga}, lista {lista}, {edital}. A chamada segue a ordem "
        "de classificação e a apuração de vagas de {data}."
    ),
    nomes.PARA_REGULARIZAR: (
        "Convocação para regularizar o indeferimento: {vaga}, lista {lista}, {edital}. A pessoa "
        "foi alcançada pela ordem de classificação, e há vaga disponível na apuração de vagas de "
        "{data}."
    ),
}

NAO_ATENDIMENTO = (
    "Não atendimento à convocação no {edital}, {recorte}: a comunicação foi enviada, e o "
    "vencimento informado no ato da convocação decorreu sem que nada do que foi pedido fosse "
    "enviado pelo sistema."
)


def da_convocacao(*, especie, edital, vaga, lista, data_da_apuracao):
    """O texto derivado, sem complemento. `data_da_apuracao` já vem formatada em data local.

    `vaga` e `lista` são os nomes públicos, os mesmos da relação publicada (215, FR-11950): quem lê
    é a pessoa convocada, e "recorte" e "linha geral do quadro" eram palavras de quem conduz.
    """
    return _POR_ESPECIE[especie].format(
        edital=edital, vaga=vaga, lista=lista, data=data_da_apuracao
    )


def do_nao_atendimento(*, edital, recorte):
    """O fundamento do desfecho de não atendimento registrado pelo gesto dos vencidos (`FR-877`)."""
    return NAO_ATENDIMENTO.format(edital=edital, recorte=recorte)


def do_aceite(*, edital, vaga, lista, conferidos, entrega_pessoal, nao_se_aplicam, requerimento):
    """O fundamento do aceite registrado em lote (251, FR-15525): só o que consta desta pessoa.

    `conferidos` diz quais documentos a comissão conferiu, ou `""`. **O formulário do Requerimento
    foi enviado, e não conferido**: nada no GPS registra que alguém o leu, e o texto é mostrado ao
    candidato. Uma frase por fato: juntos, o Requerimento parecia um dos que não se aplicam.
    """
    fatos = [f"Aceite da convocação para {vaga}, lista {lista}, {edital}."]
    if conferidos:
        como = "recebeu pessoalmente e conferiu" if entrega_pessoal else "conferiu"
        fatos.append(f"A comissão {como} os documentos {conferidos}.")
    if nao_se_aplicam:
        fatos.append(f"A comissão considerou que não se aplica: {', '.join(nao_se_aplicam)}.")
    if requerimento:
        fatos.append("O Requerimento de Matrícula foi enviado.")
    return " ".join(fatos)


def com_complemento(texto, complemento):
    """O texto derivado, e o complemento depois dele — nunca no lugar dele."""
    extra = (complemento or "").strip()
    return f"{texto} Complemento: {extra}" if extra else texto


def do_grupo(*, grupo, ordem, esgotados, posicoes=()):
    """Por qual grupo de prioridade a pessoa é chamada, e que os anteriores se esgotaram (204).

    `posicoes` são as da sequência de convocação que destinaram vaga a esta lista: elas vêm antes
    na frase porque vieram antes na decisão.
    """
    destino = ""
    if posicoes:
        quais = " e ".join(
            filter(None, [", ".join(str(p) for p in posicoes[:-1]), str(posicoes[-1])])
        )
        plural = len(posicoes) > 1
        destino = (
            "A sequência de convocação do Edital destinou a esta lista "
            f"{'as posições' if plural else 'a posição'} {quais}. "
        )
    frase = f"{destino}Grupo de prioridade: {grupo}. A ordem dos grupos é {ordem}"
    if not esgotados:
        return f"{frase}."
    quais = " nem ".join(f"do “{nome}”" for nome in esgotados)
    return f"{frase}, e ninguém {quais} aguarda chamada nesta lista."


def com_o_grupo(texto, razao):
    """O fundamento inteiro, com a frase do grupo no fim e o ponto que a separa do que veio antes.

    Vem por último, e não antes do complemento, porque é da pessoa: o texto derivado e o
    complemento são os mesmos para todas as chamadas do gesto.
    """
    if not razao:
        return texto
    texto = texto.rstrip()
    return f"{texto}{'' if texto.endswith(('.', '!', '?')) else '.'} {razao}"


__all__ = [
    "NAO_ATENDIMENTO",
    "com_complemento",
    "com_o_grupo",
    "do_aceite",
    "da_convocacao",
    "do_grupo",
    "do_nao_atendimento",
]
