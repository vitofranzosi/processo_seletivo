"""O desfecho da convocação em linguagem simples, para o portal (156, R-001).

**O fundamento é o ato; a frase simples é a leitura dele** (D-002). O portal mostrava ao candidato
só o fundamento — *"…o vencimento informado no ato da convocação decorreu sem desfecho
registrado"* —, que está certo como motivação e que ninguém fora da comissão entende (achado 18 do
estudo da jornada final). A frase sai daqui, derivada da espécie e dos dados do ato no momento da
leitura, e **nunca se grava**: o ato continua palavra por palavra, recolhido logo abaixo dela
(FR-6400 a FR-6402).

**Puro, como `situacao.py` e `obrigacoes.py`**: sem banco e sem relógio. Quem chama passa o que já
leu, e é por isso que o acompanhamento continua sem consulta nova (`TestCusto` da `063`). A data é
a local do instante gravado, e não a de agora.

**As varreduras de vocabulário leem este arquivo** (da convocação, dos documentos e do
Requerimento): nenhuma frase daqui diz *homologa*, *dentro das vagas* nem promete o que nenhum ato
declarou (FR-6408). *"Esta convocação está encerrada para você"* diz o efeito do desfecho sobre a
chamada, e não sobre o certame (FR-1177 da `063`, acrescida pela `156`).
"""

from django.utils import formats, timezone

from processo_seletivo.avisos.domain.convocacao import primeiro_nome
from processo_seletivo.convocacao.domain import nomes

#: Os rótulos sob os quais o fundamento fica recolhido (FR-6400): o do desfecho e o da convocação.
FUNDAMENTO_DO_REGISTRO = "Fundamento do registro"
FUNDAMENTO_DA_CONVOCACAO = "Fundamento da convocação"
MOTIVO_DA_REVISAO = "Motivo da revisão"

ENCERRADA = "Esta convocação está encerrada para você."
#: No fim da página, com os dados do ato (241, FR-14303). Dita ao lado dos próximos passos, punha em
#: dúvida a vaga que a pessoa acabava de ganhar, e não dizia o que fazer.
RESSALVA_DA_CONFIRMACAO = (
    "A confirmação da vaga não substitui a matrícula, a concessão da bolsa nem a contratação."
)

#: O fato atestado, dito como a pessoa o diria (FR-6407): um por espécie de atestado da `019`.
FATO_ATESTADO = {
    nomes.ATESTADO_NAO_ACESSO_AO_AMBIENTE: "não houve acesso ao ambiente do curso",
    nomes.ATESTADO_AUSENCIA_NA_PRIMEIRA_SEMANA: "não houve presença na primeira semana do curso",
    nomes.ATESTADO_NAO_ENTREGA_PRESENCIAL: "a entrega presencial não foi feita",
}


def frase_do_desfecho(especie, *, registrado_em, fim_do_prazo=None, atestado=""):
    """A frase simples da espécie, pela tabela da FR-6406, ou vazio para espécie desconhecida.

    `fim_do_prazo` é o vencimento da convocação vigente, e só o não atendimento o diz; `atestado`
    é a espécie do atestado que fundamentou o cancelamento por inércia. No máximo duas frases
    (UX-620): o próximo passo, quando houver, vem depois, de quem chama.
    """
    data = _data(registrado_em)
    if especie == nomes.ACEITE:
        return f"A comissão confirmou a sua vaga em {data}."
    if especie == nomes.REGULARIZACAO:
        return f"A comissão registrou a sua regularização e confirmou a sua vaga em {data}."
    if especie == nomes.INDEFERIMENTO:
        return (
            f"A comissão registrou o indeferimento desta convocação em {data}: ela concluiu que o "
            "que o Edital pede nesta etapa não foi cumprido. O motivo está no fundamento, abaixo."
        )
    if especie == nomes.DESISTENCIA_EXPRESSA:
        return f"A comissão registrou a sua desistência desta convocação em {data}. {ENCERRADA}"
    if especie == nomes.NAO_ATENDIMENTO:
        # O não atendimento só se registra depois do vencimento (`019`); sem ele, a frase não
        # inventa data.
        quando = f" em {_data(fim_do_prazo)}" if fim_do_prazo is not None else ""
        return (
            f"O prazo desta convocação terminou{quando} sem que ela fosse atendida, e a comissão "
            f"registrou isso em {data}. {ENCERRADA}"
        )
    if especie == nomes.INERCIA:
        fato = FATO_ATESTADO.get(atestado or "")
        porque = f", porque {fato}" if fato else ""
        return f"A comissão registrou o cancelamento em {data}{porque}. {ENCERRADA}"
    if especie == nomes.RECLASSIFICACAO:
        return (
            f"A comissão registrou a sua reclassificação em {data}. Esta convocação está "
            "encerrada para você; o que acontece depois é o que o Edital diz."
        )
    return ""


def frase_da_revisao(*, registrado_em, revisto_em, reabriu=True, terminou=""):
    """O não atendimento que deixou de valer, e o que acontece agora (212, FR-11622, UX-3202).

    **Sem promessa**: a vaga pode já ter sido oferecida a outra pessoa, e o que o ato faz é devolver
    a decisão à comissão. `terminou` diz por que ela já não decide — o processo seletivo que se
    encerrou, o Edital cancelado —, e então a página não anuncia análise que não virá.
    """
    if not reabriu:
        agora = "Volta a valer o resultado que a comissão tinha registrado antes dele."
    elif terminou:
        agora = f"{terminou}, e nenhum outro resultado será registrado nesta convocação."
    else:
        agora = "A comissão vai analisar a sua convocação e registrar o resultado."
    return (
        f"O registro de que você não atendeu a esta convocação, de {_data(registrado_em)}, foi "
        f"tornado sem efeito em {_data(revisto_em)}. {agora}"
    )


def frase_da_convocacao(especie, *, lista=""):
    """Por que a pessoa foi chamada, pela espécie da convocação (FR-6442), ou vazio.

    **Nunca *"dentro das vagas"***, que a UX-158 da `063` proíbe porque se lê como aprovação: a
    frase diz o motivo da chamada, e não que a vaga é da pessoa. Sem o nome da lista — a Modalidade
    que uma Retificação tirou do Perfil —, a frase fala da lista da pessoa, sem inventar
    nome. **Sem masculino genérico** (214, FR-11813): era *"Você foi chamado"*, e o sistema não sabe
    o gênero de quem lê.
    """
    da_lista = f"da lista {lista}" if lista else "da sua lista"
    if especie == nomes.VAGA_INICIAL:
        return (
            f"A comissão chamou você para uma das vagas {da_lista}, pela sua posição na "
            "classificação."
        )
    if especie == nomes.SUPLENCIA:
        return (
            f"A comissão chamou você porque uma vaga {da_lista} ficou livre, e você é a próxima "
            "pessoa na classificação."
        )
    if especie == nomes.PARA_REGULARIZAR:
        na_lista = f"na lista {lista}" if lista else "na sua lista"
        return f"A comissão chamou você para regularizar a sua situação {na_lista}, porque há vaga."
    return ""


def titulo_do_painel(especie, *, nome):
    """O título do painel verde (231, FR-13310), ou vazio na chamada para regularizar.

    Continua dizendo o estado — *"Você tem uma convocação"* —, e não que a vaga é da pessoa
    (FR-3858 da `121`).
    """
    if especie not in nomes.ESPECIES_QUE_CELEBRAM:
        return ""
    saudacao = "Chegou a sua vez" if especie == nomes.SUPLENCIA else "Parabéns"
    quem = primeiro_nome(nome)
    return f"{saudacao}{', ' + quem if quem else ''}! Você tem uma convocação."


def titulo_da_vaga_confirmada(nome):
    """O do painel verde de quem teve a vaga confirmada (241, FR-14301)."""
    quem = primeiro_nome(nome)
    return f"Parabéns{', ' + quem if quem else ''}! Sua vaga está confirmada."


def do_desfecho(desfecho, convocacao):
    """A frase de um desfecho lido, com a convocação a que ele pertence.

    O atestado só é lido no cancelamento por inércia — o único que o tem —, e chega pelo `prefetch`
    de `vigentes_por_inscricao`, sem consulta.
    """
    atestado = desfecho.atestado if desfecho.especie == nomes.INERCIA else None
    return frase_do_desfecho(
        desfecho.especie,
        registrado_em=desfecho.registrado_em,
        fim_do_prazo=convocacao.vencimento,
        atestado=atestado.especie if atestado is not None else "",
    )


def fundamento_do_registro(desfecho):
    """O que fica recolhido: o fundamento gravado, sem edição, com a data do registro (FR-6401)."""
    return f"Registrado em {_data(desfecho.registrado_em)}: {desfecho.fundamento.strip()}"


def _data(instante):
    return formats.date_format(timezone.localtime(instante), "d/m/Y")


__all__ = [
    "ENCERRADA",
    "FATO_ATESTADO",
    "FUNDAMENTO_DA_CONVOCACAO",
    "FUNDAMENTO_DO_REGISTRO",
    "MOTIVO_DA_REVISAO",
    "RESSALVA_DA_CONFIRMACAO",
    "do_desfecho",
    "frase_da_convocacao",
    "frase_da_revisao",
    "frase_do_desfecho",
    "fundamento_do_registro",
    "titulo_da_vaga_confirmada",
]
