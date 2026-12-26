"""O alcance de cada gesto da `050`: quem ele toca, quem fica de fora e por quê, e a assinatura.

**O gesto é o começo da fila, e nunca a fila filtrada** (`D-001` da `050`). Convocar os titulares
num ato só vai da primeira pessoa da fila até a primeira que não é titular, e para ali. Pular quem
não cabe e seguir adiante faria o sistema decidir precedência — e a `FR-267` só a admite com
fundamento registrado por uma pessoa, na chamada individual.

**A assinatura é a identidade do que foi declarado** (`D-007`). A prévia a calcula, a confirmação a
carrega, e o comando a recalcula sob a trava. É o padrão da `014` (`assinatura_da_proposta`): o que
se confirma é o que se viu, e não o que o banco tiver no instante do clique.

Puro: recebe o que a leitura do recorte já produziu, e não consulta nada.
"""

from dataclasses import dataclass, field

from processo_seletivo.convocacao.domain import atendimento, nomes, resposta
from processo_seletivo.ocupacao.domain.apuracao import chave_da_inscricao
from processo_seletivo.shared.canonical import canonical_sha256

#: Por que o gesto dos titulares parou antes do fim da fila.
PARADA_SUPLENTE = "suplente"
PARADA_REABILITADO = "reabilitado"
#: Outra lista do curso já chamou ou aceitou a pessoa (223, FR-12506).
PARADA_OUTRA_LISTA = "outra_lista"


@dataclass(frozen=True)
class Titulares:
    """O alcance do gesto dos titulares: quem entra, em ordem, e quem o interrompeu."""

    pessoas: tuple
    parada: object = None
    motivo_da_parada: str = ""


@dataclass(frozen=True)
class Particao:
    """Quem o gesto alcança, e as exclusões contadas por razão (`FR-878`, `UX-102`)."""

    alcancadas: tuple
    fora: dict = field(default_factory=dict)
    #: As vencidas que o gesto não alcança e que alguém precisa decidir uma a uma (211, FR-11513).
    individuais: tuple = ()


def titulares_do_comeco_da_fila(fila, *, ocupando, reabilitados=(), noutra_lista=()):
    """O prefixo da fila de quem ocupa vaga pela contagem, e o primeiro que não ocupa.

    **Titular é quem a `016` conta como ocupante antes de qualquer chamada**, e é só ele que o gesto
    formaliza. O primeiro que não ocupa é suplente — chamá-lo é escolher quando chamar a vaga que
    vagou, e continua sendo a chamada individual, por decisão do usuário (clarificação de 28/09).

    **O reabilitado por deferimento é nomeado à parte** (`FR-292b`): ele está no topo da fila porque
    a decisão recursal devolveu a vez, e quando não ocupa vaga pela contagem, o gesto para nele — a
    frase certa não é "é suplente", é "a decisão recursal o pôs à frente".

    **Quem outra lista do curso já chamou também para o gesto** (223, FR-12506), seja titular ou
    não. Parar, e não recusar o gesto: o impedimento pode durar, e quem está à frente não tem por
    que esperar. Pulá-la seria decidir em silêncio a lista dela.
    """
    ocupantes = {chave_da_inscricao(i) for i in ocupando}
    reabilitados_de = {chave_da_inscricao(i) for i in reabilitados}
    impedidas = {chave_da_inscricao(i) for i in noutra_lista}
    pessoas = []
    for inscricao in fila:
        chave = chave_da_inscricao(inscricao)
        if chave in impedidas:
            return Titulares(
                pessoas=tuple(pessoas), parada=inscricao, motivo_da_parada=PARADA_OUTRA_LISTA
            )
        if chave in ocupantes:
            pessoas.append(inscricao)
            continue
        motivo = PARADA_REABILITADO if chave in reabilitados_de else PARADA_SUPLENTE
        return Titulares(pessoas=tuple(pessoas), parada=inscricao, motivo_da_parada=motivo)
    return Titulares(pessoas=tuple(pessoas))


#: Como a prévia conta cada vencida que fica de fora pela resposta (211, FR-11511).
RAZAO_DA_RESPOSTA = {
    resposta.ENVIOU: "enviou",
    resposta.NA_COMISSAO: "naComissao",
    resposta.ATENDIDA: "atendida",
    resposta.SEM_EXIGENCIA: "semExigencia",
    resposta.INDETERMINADA: "listaIncompleta",
    resposta.NADA_A_ATENDER: "nadaAFazer",
}


def vencidas(linhas):
    """As convocações vencidas em que a pessoa devia algo e nada enviou, e as outras, por razão.

    **O vencimento é condição, e não prova** (211, FR-11510). Vencida, a chamada só entra se
    `linha["resposta"]` diz que nada chegou do que era devido; as outras vencidas saem contadas, e
    vão em `individuais`: cada uma pede a decisão de quem a leu.

    **O estado é o que a `019` já deriva** (`R-009`): vencido só existe quando o prazo chegou a
    correr, e prazo não iniciado não vence, por mais antiga que seja a data (`FR-269a`). As
    exclusões são contadas porque a prévia diz quantas ficaram e por quê.
    """
    alcancadas, individuais = [], []
    fora = {"emCurso": 0, "naoIniciado": 0, "semVencimento": 0}
    renunciaram = 0
    for linha in linhas:
        if linha["desfecho"] is not None:
            continue
        if linha.get("renuncia") is not None:
            # Quem renunciou respondeu (208, FR-11234): o que falta é a comissão registrar.
            renunciaram += 1
            continue
        estado = linha["estado"]
        if estado == nomes.CONVOCADO_VENCIMENTO_DECORRIDO:
            # A mesma condição do grupo "sem nenhum envio" do quadro (216, FR-12102).
            if atendimento.o_lote_alcanca(linha):
                alcancadas.append(linha)
                continue
            individuais.append(linha)
            razao = (
                "reaberta"
                if linha.get("reaberta")
                else "outroMeio"
                if linha["resposta"].atende_por_outro_meio
                else RAZAO_DA_RESPOSTA[linha["resposta"].situacao]
            )
            fora[razao] = fora.get(razao, 0) + 1
        elif estado == nomes.CONVOCADO_PRAZO_NAO_INICIADO:
            fora["naoIniciado"] += 1
        elif linha["convocacao"].vencimento is None:
            fora["semVencimento"] += 1
        else:
            fora["emCurso"] += 1
    if renunciaram:
        fora["renunciaAguardando"] = renunciaram
    return Particao(alcancadas=tuple(alcancadas), fora=fora, individuais=tuple(individuais))


def pendentes(linhas):
    """As convocações sem desfecho e sem envio com sucesso — as que o prazo ainda não alcançou."""
    return Particao(
        alcancadas=tuple(
            linha
            for linha in linhas
            if linha["desfecho"] is None
            and linha["enviadaEm"] is None
            and linha.get("renuncia") is None
        )
    )


def assinatura(*, gesto, apuracao_id, versao_id, forma, identidades):
    """A identidade do alcance declarado: o gesto, os atos que o fundam e quem ele toca, em ordem.

    **A ordem entra na assinatura**: a mesma gente em outra ordem é outra chamada, porque a espécie
    e o fundamento de cada um dependem de onde ela está na fila.
    """
    return canonical_sha256(
        {
            "gesto": gesto,
            "apuracao": str(apuracao_id) if apuracao_id else None,
            "versao": str(versao_id) if versao_id else None,
            "forma": forma or None,
            "identidades": [str(i) for i in identidades],
        }
    )


def assinatura_da_correcao(
    *, convocacao_id, apuracao_id, versao_id, forma, especie, razao_do_grupo
):
    """A identidade do que a prévia da correção mostrou (120, `FR-3857`, `D-010`).

    **Por que estes seis bastam.** O fundamento da sucessora é a espécie, os rótulos do Edital e do
    recorte — que saem da versão —, a data da apuração, o complemento, que viaja no próprio
    formulário, e a frase do grupo de prioridade (204). Fixados os outros, o texto gravado é o
    mostrado. A forma entra porque a prévia diz o que a comunicação vai fazer; a convocação, para
    que a assinatura de um cartão não sirva para outro.

    **A frase do grupo entra inteira, e não se deduz dos demais**: ela diz se alguém de um grupo
    anterior ainda aguarda chamada, e a fila muda com a chamada de outra pessoa, sem apuração nem
    versão nova. Vazia — todo Edital sem grupos —, ela não entra no resumo, que continua o de antes.

    **Não reaproveita `assinatura`**: a dos vencidos não tem espécie, e acrescentar o campo
    mudaria o resumo de um gesto que nada tem com a correção.
    """
    mostrado = {
        "gesto": "correcao",
        "convocacao": str(convocacao_id),
        "apuracao": str(apuracao_id) if apuracao_id else None,
        "versao": str(versao_id) if versao_id else None,
        "forma": forma or None,
        "especie": especie,
    }
    if razao_do_grupo:
        mostrado["razaoDoGrupo"] = razao_do_grupo
    return canonical_sha256(mostrado)


def assinatura_das_inaplicabilidades(*, chamada_id, conferencias):
    """A identidade do conjunto de *"não se aplica"* que a confirmação do aceite mostrou (131).

    **O mecanismo da prévia da correção da `120`**, e não outro: a tela leva a assinatura do que
    mostrou, e o comando a recalcula sob a trava com o que o ato vai usar. Ela não prova leitura —
    prova que quem desfecha não confirma um conjunto que mudou depois que a tela foi montada (10ª
    decisão, FR-4468). A ordem dos identificadores não importa; a chamada entra para que a
    assinatura de um cartão não sirva para outro.
    """
    return canonical_sha256(
        {
            "gesto": "inaplicabilidades",
            "chamada": str(chamada_id),
            "conferencias": sorted(str(c) for c in conferencias),
        }
    )


__all__ = [
    "PARADA_OUTRA_LISTA",
    "PARADA_REABILITADO",
    "PARADA_SUPLENTE",
    "Particao",
    "Titulares",
    "assinatura",
    "assinatura_da_correcao",
    "pendentes",
    "titulares_do_comeco_da_fila",
    "vencidas",
]
