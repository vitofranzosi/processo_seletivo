"""Em que grupo e em que passo está cada convocação vigente (216, FR-12100 a FR-12102).

**Uma resposta só, para três perguntas que tinham três respostas.** Quem o lote do não atendimento
alcança (o comando), o que o índice da convocação conta (a tela) e o que "Minhas atividades" manda
fazer (a derivação) liam o mesmo estado por caminhos próprios. O grupo *sem nenhum envio* e o lote
precisam ser as mesmas pessoas, e a providência precisa mostrar quem ela contou.

**Derivado, e nunca coluna**: o envio seguinte, o vencimento ou um desfecho o envelheceriam.

Funções puras, sobre a linha da leitura do recorte com `resposta` já anotada
(`convocacao/application/resposta.py`).
"""

from dataclasses import dataclass

from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.convocacao.domain import resposta as respostas

# --- Os seis grupos, na ordem em que o quadro os abre (FR-12103 da 216, FR-15530 da 251) ----------

PRONTAS = "prontas"
INDIVIDUAL = "individual"
SEM_ENVIO = "sem_envio"
EM_CURSO = "em_curso"
NAO_INICIADO = "nao_iniciado"
DECIDIDA = "decidida"

GRUPOS = (PRONTAS, INDIVIDUAL, SEM_ENVIO, EM_CURSO, NAO_INICIADO, DECIDIDA)

# --- Os passos (R-002) ----------------------------------------------------------------------------

RENUNCIA = "renuncia"
CONFERIR = "conferir"
PRONTA = "pronta"
DECIDIR = "decidir"
#: A convocação disse à pessoa que ela não precisa fazer nada (214, FR-11882): só falta o resultado.
NADA_A_FAZER = "nada_a_fazer"
REGISTRAR = "registrar"
COMUNICAR = "comunicar"
REFAZER = "refazer"
PENDENCIA = "pendencia"
DOCUMENTOS = "documentos"
REQUERIMENTO = "requerimento"
RESPOSTA = "resposta"
#: O não atendimento de quem consta ter respondido, que ninguém releu (212, FR-11620).
REVER = "rever"
DECIDIDO = "decidida"

PASSOS = (
    CONFERIR,
    PRONTA,
    DECIDIR,
    NADA_A_FAZER,
    RENUNCIA,
    REFAZER,
    REGISTRAR,
    COMUNICAR,
    PENDENCIA,
    DOCUMENTOS,
    REQUERIMENTO,
    RESPOSTA,
    REVER,
    DECIDIDO,
)
#: O que espera a conferência com o prazo ainda correndo (FR-12104 da 216, FR-15531 da 251).
POR_CONFERIR = frozenset({CONFERIR, REFAZER})

# --- Por que a pronta não entra no registro em lote do aceite (251, FR-15502) ---------------------

REGULARIZAR = "regularizar"
LISTA_INCOMPLETA = "lista_incompleta"
NADA_ENTREGUE = "nada_entregue"
REABERTA = "reaberta"
OUTRA_LISTA = "outra_lista"
VAGA_DESTINADA = "vaga_destinada"
SEM_VAGA_PARA_TODAS = "sem_vaga_para_todas"


@dataclass(frozen=True)
class Atendimento:
    """`passo` é o que a tela mostra; `filtros`, os passos por que a pessoa é achada.

    Os dois só diferem em quem ainda não foi comunicado — falta comunicar, e já pode haver documento
    aproveitado da inscrição a conferir, que a providência de conferir conta — e na vencida que nada
    tinha a fazer, que a providência das que se decidem uma a uma conta (214).
    """

    grupo: str
    passo: str
    filtros: frozenset

    @property
    def por_conferir(self):
        return bool(self.filtros & POR_CONFERIR)


def nada_mais_se_espera(linha):
    """Se o que falta nesta convocação em aberto é a comissão decidir, e não a pessoa responder.

    Com o vencimento decorrido; e na reaberta sem vencimento, que esperaria para sempre uma data que
    não existe (212, FR-11625).
    """
    if linha["estado"] == nomes.CONVOCADO_VENCIMENTO_DECORRIDO:
        return True
    return bool(
        linha.get("reaberta")
        and linha["estado"] == nomes.CONVOCADO_PRAZO_EM_CURSO
        and linha["convocacao"].vencimento is None
    )


def o_lote_alcanca(linha):
    """A condição do registro em lote (211, FR-11510), e a do grupo *sem nenhum envio*.

    **O vencimento é condição, e não prova**: só entra a convocação em que nada chegou do que era
    devido.
    """
    return (
        linha["desfecho"] is None
        and linha.get("renuncia") is None
        and linha["estado"] == nomes.CONVOCADO_VENCIMENTO_DECORRIDO
        and linha.get("resposta") is not None
        and linha["resposta"].entra_no_lote
        # A comissão acabou de reabrir: repetir o registro em conjunto desfaria a decisão (212).
        and not linha.get("reaberta")
    )


def esta_pronta(linha):
    """Comunicada, sem desfecho nem renúncia, com tudo o que o Edital exige daqui recebido e
    conferido (251, FR-15501)."""
    return (
        linha["desfecho"] is None
        and linha.get("renuncia") is None
        and linha["estado"]
        in (nomes.CONVOCADO_PRAZO_EM_CURSO, nomes.CONVOCADO_VENCIMENTO_DECORRIDO)
        and linha.get("resposta") is not None
        and linha["resposta"].pronta
    )


def impedimento_do_lote(linha):
    """Por que o aceite da pronta se registra um a um, ou `""` (251, FR-15502).

    **"Pronta" fala do que a pessoa entregou, e não de tudo o que o aceite muda.** Regularizar mexe
    também no Resultado; quem foi reaberta já é tratamento individual; e o que depende das vagas e
    das outras listas a leitura do recorte anota em `impedimentoDoRecorte`.
    """
    if linha["convocacao"].especie == nomes.PARA_REGULARIZAR:
        return REGULARIZAR
    if linha.get("reaberta"):
        return REABERTA
    if not linha["resposta"].lista_completa:
        return LISTA_INCOMPLETA
    if linha["resposta"].situacao not in (respostas.ENVIOU, respostas.ATENDIDA):
        # Só facultativo, e nada chegou: nada falta, e nada prova que a pessoa atendeu.
        return NADA_ENTREGUE
    return linha.get("impedimentoDoRecorte") or ""


def o_aceite_em_lote_alcanca(linha):
    """**A regra única** do registro em lote do aceite (251, FR-15503): o grupo, o índice, "Minhas
    atividades", a página e o comando perguntam aqui."""
    return esta_pronta(linha) and not impedimento_do_lote(linha)


def classificar(linha):
    """O `Atendimento` da convocação, pela primeira condição que vale (data-model)."""
    if linha.get("renuncia") is not None:
        # Antes do desfecho: quem renunciou depois do aceite tem os dois, e falta registrar (208).
        return _de(INDIVIDUAL, RENUNCIA)
    if linha["desfecho"] is not None:
        if linha.get("a_rever"):
            return Atendimento(DECIDIDA, REVER, frozenset({REVER, DECIDIDO}))
        return _de(DECIDIDA, DECIDIDO)
    trabalho = _trabalho(linha)
    if linha["estado"] == nomes.CONVOCADO_PRAZO_NAO_INICIADO:
        filtros = {COMUNICAR} | ({trabalho} & {CONFERIR, PRONTA})
        return Atendimento(NAO_INICIADO, COMUNICAR, frozenset(filtros))
    if esta_pronta(linha):
        # Antes do prazo (251, FR-15530): nada mais se espera dela, corra ele ou não.
        return _de(PRONTAS if o_aceite_em_lote_alcanca(linha) else INDIVIDUAL, PRONTA)
    if nada_mais_se_espera(linha):
        if o_lote_alcanca(linha):
            return _de(SEM_ENVIO, REGISTRAR)
        if trabalho == NADA_A_FAZER:
            return Atendimento(INDIVIDUAL, NADA_A_FAZER, frozenset({NADA_A_FAZER, DECIDIR}))
        # Vencida, nada mais se espera da pessoa: ou há o que conferir, ou se decide.
        return _de(INDIVIDUAL, trabalho if trabalho == CONFERIR else DECIDIR)
    return _de(EM_CURSO, trabalho)


def _de(grupo, passo):
    return Atendimento(grupo, passo, frozenset({passo}))


def _trabalho(linha):
    """O que falta nesta convocação, sem olhar o prazo: da comissão primeiro, da pessoa depois."""
    resposta = linha.get("resposta")
    if resposta is None:
        return RESPOSTA
    documentos = resposta.documentos
    if documentos.estado == nomes.DOCUMENTOS_PARA_CONFERIR:
        return CONFERIR
    if resposta.pronta:
        return PRONTA
    if resposta.situacao == respostas.NADA_A_ATENDER:
        # Passo próprio, e não *pronta*: nada desta pessoa foi recebido nem conferido.
        return NADA_A_FAZER
    if documentos.estado == nomes.DOCUMENTOS_COM_PENDENCIA:
        # O "não se aplica" sem condição publicada conta como pendência, e quem o refaz é a
        # comissão (131, FR-4470).
        return PENDENCIA if documentos.contagens["pendentes"] else REFAZER
    if documentos.estado == nomes.DOCUMENTOS_AGUARDANDO:
        return DOCUMENTOS
    if resposta.requerimento.falta_na_chamada:
        return REQUERIMENTO
    return RESPOSTA


__all__ = [
    "COMUNICAR",
    "CONFERIR",
    "DECIDIDA",
    "DECIDIDO",
    "DECIDIR",
    "DOCUMENTOS",
    "EM_CURSO",
    "GRUPOS",
    "INDIVIDUAL",
    "LISTA_INCOMPLETA",
    "NADA_A_FAZER",
    "NADA_ENTREGUE",
    "NAO_INICIADO",
    "PASSOS",
    "OUTRA_LISTA",
    "PENDENCIA",
    "POR_CONFERIR",
    "PRONTA",
    "PRONTAS",
    "REABERTA",
    "REFAZER",
    "REGISTRAR",
    "REGULARIZAR",
    "RENUNCIA",
    "REQUERIMENTO",
    "RESPOSTA",
    "REVER",
    "SEM_ENVIO",
    "SEM_VAGA_PARA_TODAS",
    "VAGA_DESTINADA",
    "Atendimento",
    "classificar",
    "esta_pronta",
    "impedimento_do_lote",
    "nada_mais_se_espera",
    "o_aceite_em_lote_alcanca",
    "o_lote_alcanca",
]
