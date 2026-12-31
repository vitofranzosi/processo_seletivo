"""O que a pessoa fez nesta chamada, diante do que lhe foi exigido (211, FR-11500 a FR-11508).

**O vencimento não é prova de nada.** Até a `211`, o gesto dos vencidos lia o prazo decorrido como
não atendimento, e a auditoria de 23/12/2026 mediu o que isso fazia: de 97 pessoas alcançadas, 83
tinham enviado algo, e 41 tinham enviado tudo. O fato que o não atendimento descreve é **não ter
respondido**, e é ele que se lê aqui.

**Na dúvida, fora do lote** (D-002). Deixar alguém de fora por engano custa um clique à comissão;
pôr alguém dentro custa a vaga da pessoa. Por isso a lista incompleta, o documento aproveitado que
ninguém conferiu e o condicional que só a comissão sabe se é devido não bastam para o gesto.

**Derivada, e nunca coluna** (D-001): o envio seguinte a envelheceria. A trilha do desfecho guarda a
que valia no ato.

Funções puras: quem lê o banco é `convocacao/application/resposta.py`.
"""

from dataclasses import dataclass

from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.convocacao.domain import orientacao as da_orientacao

# --- As sete situações, na ordem em que se decidem (data-model) ----------------------------------

ENVIOU = "ENVIOU"
NA_COMISSAO = "NA_COMISSAO"
INDETERMINADA = "INDETERMINADA"
SEM_RESPOSTA = "SEM_RESPOSTA"
ATENDIDA = "ATENDIDA"
SEM_EXIGENCIA = "SEM_EXIGENCIA"
# A comissão disse, ao convocar, que não havia nada a fazer (214, FR-11882).
NADA_A_ATENDER = "NADA_A_ATENDER"

#: As que recusam o não atendimento registrado um a um: a pessoa respondeu, ou é a comissão que deve
#: algo (FR-11520). Nenhuma ciência dispensa — foi a decisão do usuário na aprovação da `211`.
RECUSAM_O_NAO_ATENDIMENTO = (ENVIOU, NA_COMISSAO, ATENDIDA, NADA_A_ATENDER)
#: As em que o GPS não tem o que olhar: o registro depende do que se verificou fora dele (FR-11522).
PEDEM_OS_OUTROS_CANAIS = (INDETERMINADA, SEM_EXIGENCIA)
#: As orientações que mandam a pessoa atender fora daqui (214, FR-11879).
POR_OUTRO_MEIO = (da_orientacao.PRESENCIAL, da_orientacao.OUTRO_CANAL)

# --- O requerimento, como a comissão o vê (FR-11536) ---------------------------------------------

NAO_COMECADO = "NAO_COMECADO"
COMECADO = "COMECADO"
ENVIADO = "ENVIADO"


@dataclass(frozen=True)
class Requerimento:
    """O Requerimento de Matrícula de uma pessoa, lido para uma chamada.

    `exigido` é o do Edital, em qualquer momento; `pedido_na_chamada`, só o do momento *na
    convocação* — é o que a pessoa podia dever nesta chamada. `nesta_chamada` diz se **houve envio**
    depois de ela ser praticada: enviado antes, ele atende, e não responde. É independente de
    `situacao`, que é a do vigente: o envio que um rascunho sucedeu continua sendo resposta.
    """

    exigido: bool = False
    pedido_na_chamada: bool = False
    situacao: str = NAO_COMECADO
    enviado_em: object = None
    nesta_chamada: bool = False
    id: object = None

    @property
    def enviado(self):
        return self.situacao == ENVIADO

    @property
    def comecado(self):
        return self.situacao == COMECADO

    @property
    def falta(self):
        """O Edital o exige, e ele não está enviado — em qualquer momento (FR-11530)."""
        return self.exigido and not self.enviado

    @property
    def falta_na_chamada(self):
        return self.pedido_na_chamada and not self.enviado


SEM_REQUERIMENTO = Requerimento()


@dataclass(frozen=True)
class Resposta:
    """A situação da resposta e o que a explica. `documentos` é a `LeituraDocumental` da chamada."""

    situacao: str
    documentos: object
    requerimento: Requerimento = SEM_REQUERIMENTO
    #: O tipo da orientação do ato (`domain/orientacao.py`), vazio sem ela (214).
    orientacao: str = ""
    #: Como se atende a esta chamada (217, `domain/forma_de_atender.py`).
    atendimento: object = None
    #: A lista gravada tem tudo o que o Edital pede a esta pessoa. **Quem enviou é `ENVIOU` até
    #: com a lista incompleta**, e o aceite a recusa: o registro em lote precisa saber (251).
    lista_completa: bool = True

    @property
    def atende_por_outro_meio(self):
        """Indeterminada porque a comissão mandou atender fora daqui, e não por falha na lista."""
        return self.situacao == INDETERMINADA and self.orientacao in POR_OUTRO_MEIO

    @property
    def entra_no_lote(self):
        return self.situacao == SEM_RESPOSTA

    @property
    def enviou(self):
        return self.situacao == ENVIOU

    @property
    def por_apresentar(self):
        """Os obrigatórios que não chegaram e de que se sabe que eram devidos."""
        if not getattr(self.documentos, "recebe_arquivo", True):
            # O que se entrega fora do portal não "falta": o sistema não o acompanha (217).
            return []
        return [
            lido
            for lido in self.documentos.pedidos
            if lido.obrigatorio and not lido.condicional and lido.estado == nomes.ITEM_A_APRESENTAR
        ]

    @property
    def desconformes(self):
        return [
            lido
            for lido in self.documentos.pedidos
            if lido.obrigatorio and lido.estado == nomes.ITEM_PENDENTE
        ]

    @property
    def entrega_incompleta(self):
        """Respondeu, e falta o que era devido (FR-11525). Não é não atendimento."""
        return self.enviou and bool(self.por_apresentar or self.requerimento.falta_na_chamada)

    @property
    def documentacao_desconforme(self):
        return self.enviou and bool(self.desconformes)

    @property
    def condicao_a_verificar(self):
        """Há obrigatório condicional que não chegou, e só a comissão diz se era devido.

        Só quando nada mais falta: havendo item sabidamente devido, o caso já tem nome.
        """
        return (
            getattr(self.documentos, "recebe_arquivo", True)
            and not self.por_apresentar
            and not self.desconformes
            and not self.requerimento.falta_na_chamada
            and any(
                lido.obrigatorio and lido.condicional and lido.estado == nomes.ITEM_A_APRESENTAR
                for lido in self.documentos.pedidos
            )
        )

    @property
    def espera_a_comissao(self):
        """Há documento recebido, próprio ou aproveitado, que ninguém conferiu."""
        return bool(self.documentos.aguardando_conferencia)

    @property
    def pronta(self):
        """Tudo o que o Edital exige pelo sistema está recebido e conferido (FR-11537).

        Sem exigência nenhuma não há prontidão a afirmar: a chamada espera a resposta da pessoa. **E
        o Requerimento enviado em outra chamada também não a afirma sozinho**: quem é chamado de
        novo nasceria "pronto", e o cartão abriria o aceite antes de a pessoa responder.
        """
        return (
            not self.requerimento.falta
            and not self.espera_a_comissao
            and not self.documentos.pendencias_para_incluir
            and self.documentos.estado in (nomes.DOCUMENTOS_PRONTA, nomes.DOCUMENTOS_SEM_EXIGENCIA)
            and self._ha_o_que_afirmar
        )

    @property
    def _ha_o_que_afirmar(self):
        if any(lido.obrigatorio for lido in self.documentos.pedidos):
            return True
        if self.requerimento.pedido_na_chamada:
            return self.requerimento.nesta_chamada
        return bool(self.documentos.pedidos)


def _devido(lido):
    """O obrigatório de que se sabe que a pessoa o devia, e não o cumpriu.

    O condicional só conta depois de a comissão o dar por pendente: é ela quem diz se a condição se
    aplica (131), e o silêncio sobre ele não é prova.
    """
    if not lido.obrigatorio:
        return False
    if lido.estado == nomes.ITEM_PENDENTE:
        return True
    return lido.estado == nomes.ITEM_A_APRESENTAR and not lido.condicional


def derivar(
    documentos,
    requerimento=SEM_REQUERIMENTO,
    *,
    lista_completa=True,
    orientacao="",
    atendimento=None,
):
    """A situação da resposta, pela primeira condição que vale (data-model)."""
    return Resposta(
        situacao=_situacao(
            documentos, requerimento, lista_completa=lista_completa, orientacao=orientacao
        ),
        documentos=documentos,
        requerimento=requerimento,
        orientacao=orientacao,
        atendimento=atendimento,
        lista_completa=lista_completa,
    )


def _situacao(documentos, requerimento, *, lista_completa, orientacao):
    recebimento = getattr(documentos, "recebimento", None)
    if recebimento is not None:
        # A comissão registrou a entrega (217, FR-12066): houve resposta, e nada cabe ao lote.
        com_pendencia = any(lido.estado == nomes.ITEM_PENDENTE for lido in documentos.pedidos)
        # **O que ninguém registrou não foi atendido** (242): no balcão, a assinatura;
        # por outro canal, onde só ela se registra, todos os demais.
        falta_receber = getattr(documentos, "falta_receber", ())
        if com_pendencia or requerimento.falta_na_chamada or falta_receber:
            return ENVIOU
        return NA_COMISSAO if documentos.aguardando_conferencia else ATENDIDA
    if documentos.houve_apresentacao or requerimento.nesta_chamada:
        return ENVIOU
    if documentos.aguardando_conferencia:
        # Nada próprio chegou, logo o que espera conferência veio do aproveitamento: há trabalho da
        # comissão sobre esta pessoa, e encerrá-la antes dele seria o defeito que a `211` fecha.
        return NA_COMISSAO
    if not lista_completa:
        return INDETERMINADA
    if not getattr(documentos, "recebe_arquivo", True):
        # **O sistema não vê a entrega** (217, FR-12054), nem com o Requerimento por enviar: quem
        # levou os documentos ao balcão atendeu, e o lote tiraria a vaga dessa pessoa.
        return INDETERMINADA
    if requerimento.falta_na_chamada or any(_devido(lido) for lido in documentos.pedidos):
        # **Quem foi mandado a outro lugar pode ter ido** (214, FR-11879): o que falta aqui não
        # prova que não atendeu. Só isto muda; o que protege a pessoa continua na frente.
        return INDETERMINADA if orientacao in POR_OUTRO_MEIO else SEM_RESPOSTA
    if documentos.pendencias_para_incluir:
        # O que sobra em aberto é da comissão: o condicional que ninguém disse se é devido, e o
        # "não se aplica" registrado sem condição publicada (131, FR-4470), que ela precisa refazer.
        return NA_COMISSAO
    if requerimento.pedido_na_chamada or any(lido.obrigatorio for lido in documentos.pedidos):
        return ATENDIDA
    return NADA_A_ATENDER if orientacao == da_orientacao.NADA_A_FAZER else SEM_EXIGENCIA


__all__ = [
    "ATENDIDA",
    "COMECADO",
    "ENVIADO",
    "ENVIOU",
    "INDETERMINADA",
    "NADA_A_ATENDER",
    "NAO_COMECADO",
    "NA_COMISSAO",
    "PEDEM_OS_OUTROS_CANAIS",
    "RECUSAM_O_NAO_ATENDIMENTO",
    "SEM_EXIGENCIA",
    "SEM_REQUERIMENTO",
    "SEM_RESPOSTA",
    "Requerimento",
    "Resposta",
    "derivar",
]
