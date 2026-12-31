"""A convocação de um recorte, lida pelas perguntas de quem conduz (143).

**Nada aqui decide; tudo aqui lê.** O estado do prazo é o da `019` (`selectors.estado_de`), o
estado documental é o da `115` (`documentos.leituras_por_chamada`), a ocupação é a da `016`, o aviso
de pendência e as tentativas de envio são da `066` e da `134`. Este módulo junta essas leituras na
forma das perguntas que a tela responde — quem convocar, quem foi, quem responde, quem tem documento
a conferir ou pendente, quem está pronto para o desfecho — e no passo de cada chamada.

**Ele não prioriza** (D-002 da `143`): a ordem do índice é fixa, e a prioridade continua sendo a do
andamento (`interface/andamento.py`), que aparece depois de um ato no bloco do próximo passo.

**O passo orienta, e não autoriza** (D-007): quem decide se o ato pode ser praticado é o comando.
O passo só escolhe qual ação rotineira aparece primeiro no cartão.

**"Pendência registrada" nunca é "candidato comunicado"** (FR-5018). A conferência pendente não
gera aviso — a `134` é por gesto, e nunca por evento —; o que o cartão diz do aviso vem do registro
do aviso e das tentativas de envio dele, e só disso.
"""

from dataclasses import dataclass, replace

from django.utils import timezone

from processo_seletivo.classificacao.domain import faixa
from processo_seletivo.convocacao.domain import atendimento, nomes, vocabulario_do_canal
from processo_seletivo.convocacao.domain import resposta as respostas
from processo_seletivo.convocacao.domain.vocabulario_dos_documentos import reenviado_em_frase
from processo_seletivo.interface.quadro_da_convocacao import QUALQUER, Consulta, filtrar

# --- O passo da chamada (data-model, FR-5011) ---------------------------------------------------

RENUNCIA = "RENUNCIA"
DESFECHADA = "DESFECHADA"
SEM_COMUNICACAO = "SEM_COMUNICACAO"
VENCIDA = "VENCIDA"
REENVIADO = "REENVIADO"
A_CONFERIR = "A_CONFERIR"
REFAZER_CONFERENCIA = "REFAZER_CONFERENCIA"
PENDENCIA = "PENDENCIA"
AGUARDANDO_DOCUMENTOS = "AGUARDANDO_DOCUMENTOS"
AGUARDANDO_REQUERIMENTO = "AGUARDANDO_REQUERIMENTO"
PRONTA = "PRONTA"
NADA_A_ATENDER = "NADA_A_ATENDER"
AGUARDANDO_RESPOSTA = "AGUARDANDO_RESPOSTA"

#: As ações rotineiras que um passo pode oferecer, e de quem cada uma é.
CONFERIR = "conferir"
DESFECHO = "desfecho"
EMITIR = "emitir"
REGISTRAR_RENUNCIA = "renuncia"


@dataclass(frozen=True)
class Passo:
    codigo: str
    frase: str
    #: `acao` (há o que fazer), `espera` (é o candidato quem age), `alerta` (o prazo passou),
    #: `feito` (desfecho registrado). Vira classe na folha; a palavra da frase diz o mesmo, porque a
    #: cor sozinha não é informação (UX-371).
    tom: str
    acao: str = ""


def _n(quantos, singular, plural):
    return f"{quantos} {singular if quantos == 1 else plural}"


def _quando(instante):
    return timezone.localtime(instante).strftime("%d/%m/%Y %H:%M") if instante else ""


def passo_da_chamada(
    *,
    estado,
    desfecho,
    documentos,
    vencimento=None,
    canal=None,
    renuncia=None,
    resposta=None,
    reaberta=False,
):
    """O passo de uma convocação vigente, pela precedência do data-model (D-007).

    `documentos` é a `LeituraDocumental` da chamada, ou `None` quando ela não pede documento;
    `resposta`, a situação da `211`, ou `None` na chamada que já se decidiu.

    **A conferência vem antes do vencimento** (211, FR-11555, D-009 dela). Até a `211`, a chamada
    vencida mandava registrar o desfecho mesmo com documento por conferir — e, sem conferir, nem o
    aceite nem o indeferimento têm base: o único desfecho à mão era o não atendimento de quem
    entregou. Conferido o que chegou, a vencida diz o que a pessoa fez, e só aponta o não
    atendimento a quem não enviou nada do que devia.

    **A renúncia à espera vem antes de tudo** (208, FR-11250), inclusive do aceite registrado: é a
    última palavra da pessoa, e nenhum outro ato se admite sobre a chamada enquanto ela espera.
    """
    if renuncia is not None:
        return Passo(
            RENUNCIA,
            f"A pessoa renunciou à vaga pelo portal em {_quando(renuncia.confirmada_em)}, "
            f"protocolo {renuncia.protocolo}. A vaga só fica livre depois do registro.",
            "acao",
            REGISTRAR_RENUNCIA,
        )
    if desfecho is not None and desfecho.renuncia_id:
        # A palavra é a do portal (208): o desfecho normativo continua nos dados do cartão.
        return Passo(
            DESFECHADA, f"Renúncia registrada em {_quando(desfecho.registrado_em)}.", "feito"
        )
    if desfecho is not None:
        return Passo(DESFECHADA, f"Desfecho registrado: {desfecho.get_especie_display()}.", "feito")
    if estado == nomes.CONVOCADO_PRAZO_NAO_INICIADO:
        # A palavra do canal (125, FR-4000): por publicação, quem age registra a publicação.
        emitir = canal.emitir if canal is not None else vocabulario_do_canal.MENSAGEM.emitir
        return Passo(
            SEM_COMUNICACAO,
            f"{emitir}: o prazo desta convocação ainda não começou a correr.",
            "acao",
            EMITIR,
        )
    vencida = estado == nomes.CONVOCADO_VENCIMENTO_DECORRIDO
    a_conferir = _passo_da_conferencia(documentos)
    if a_conferir is not None:
        if not vencida:
            return a_conferir
        return replace(
            a_conferir,
            frase=f"{a_conferir.frase} O prazo venceu em {_quando(vencimento)}, e o desfecho "
            "depende da conferência.",
            tom="alerta",
        )
    if resposta is not None and resposta.pronta:
        return Passo(PRONTA, _frase_da_pronta(resposta), "acao", DESFECHO)
    if resposta is not None and resposta.situacao == respostas.NADA_A_ATENDER:
        # Antes do prazo e depois dele: ninguém espera nada desta pessoa (214, FR-11882).
        return Passo(
            NADA_A_ATENDER,
            "Registrar o resultado: a convocação disse à pessoa que ela não precisa fazer nada.",
            "acao",
            DESFECHO,
        )
    if reaberta and (vencida or vencimento is None):
        prazo = f"o prazo venceu em {_quando(vencimento)}" if vencida else "ela não tem vencimento"
        return Passo(
            VENCIDA,
            f"Decidir: a comissão reabriu esta convocação, e {prazo}. Para receber algo novo da "
            "pessoa, corrija a convocação.",
            "alerta",
            DESFECHO,
        )
    if vencida:
        return _passo_da_vencida(resposta, vencimento)
    espera = _espera_do_candidato(documentos, resposta)
    if espera is not None:
        return espera
    if documentos is not None and not documentos.recebe_arquivo and documentos.falta_a_assinatura:
        # O que se entrega fora do portal ninguém cobra (217), menos isto (242, FR-14482): é o
        # registro que falta, e ele é da comissão.
        return Passo(
            AGUARDANDO_RESPOSTA,
            f"Registrar a entrega de «{documentos.assinatura.nome}», quando ela acontecer. O "
            "aceite espera por esse registro.",
            "espera",
        )
    if vencimento:
        frase = f"Aguardando a resposta do candidato, até {_quando(vencimento)}."
    else:
        frase = "Aguardando a resposta do candidato; o Edital não publica prazo."
    return Passo(AGUARDANDO_RESPOSTA, frase, "espera")


#: O que constava da pessoa quando o não atendimento foi registrado (212, US1).
_CONSTAVA = {
    respostas.ENVIOU: "a pessoa já tinha enviado algo do que foi pedido",
    respostas.ATENDIDA: "a pessoa já tinha atendido a tudo o que foi pedido",
    respostas.NA_COMISSAO: "o que havia da pessoa esperava a conferência da comissão",
    respostas.NADA_A_ATENDER: "a convocação dizia que a pessoa não precisava fazer nada",
    respostas.SEM_RESPOSTA: "o sistema não tinha recebido nada desta pessoa",
}


def o_que_constava(resposta):
    return _CONSTAVA.get(
        resposta.situacao, "o sistema não tinha como saber se a pessoa atendeu por outro meio"
    )


def retificadas_depois(linhas, versao):
    """`{"local": linhas, "forma": linhas}` das chamadas em aberto que o Edital vigente já não diz
    igual, ou `None` (217, FR-12038).

    **A forma vem antes**: mudada ela, o local novo não serve a quem segue a anterior, e mandar
    corrigir não resolveria (FR-12037). Sem consulta: o que cada chamada mostra já está na resposta.
    """
    from processo_seletivo.convocacao.domain import forma_de_atender as dominio

    local, forma = [], []
    for linha in linhas:
        lido = getattr(linha.get("resposta"), "atendimento", None)
        if lido is None or linha["desfecho"] is not None or linha.get("renuncia") is not None:
            continue
        convocacao = linha["convocacao"]
        if dominio.forma_declarada(versao.content, convocacao.perfil_id) != lido.declarada:
            forma.append(linha)
            continue
        if not lido.admite_complemento:
            continue
        agora = dominio.efetivo(
            da_raiz=versao.content,
            vigente=versao.content,
            perfil_id=convocacao.perfil_id,
            vencimento=convocacao.vencimento,
        )
        if (agora.local_do_edital or lido.local_do_edital) and (
            agora.orientacao.local != lido.orientacao.local
            or agora.periodo_do_edital
            and agora.orientacao.inicio != lido.orientacao.inicio
        ):
            local.append(linha)
    return {"local": local, "forma": forma} if local or forma else None


def _passo_da_conferencia(documentos):
    """O que a comissão tem a conferir nesta chamada, ou `None`."""
    if documentos is None:
        return None
    contagens = documentos.contagens
    if documentos.estado == nomes.DOCUMENTOS_PARA_CONFERIR:
        if contagens["complementados"]:
            return Passo(
                REENVIADO,
                # **O passo nomeia o estado com o nome da página de documentos** (154, FR-6212): "o
                # candidato reenviou" era um terceiro nome para o mesmo fato.
                "Conferir de novo: "
                + _n(
                    contagens["complementados"],
                    "documento " + reenviado_em_frase(),
                    "documentos " + reenviado_em_frase(plural=True),
                )
                + ".",
                "acao",
                CONFERIR,
            )
        return Passo(
            A_CONFERIR,
            "Conferir "
            + _n(contagens["recebidos"], "documento recebido", "documentos recebidos")
            + ".",
            "acao",
            CONFERIR,
        )
    if documentos.estado == nomes.DOCUMENTOS_COM_PENDENCIA and not contagens["pendentes"]:
        # O "não se aplica" registrado sem condição publicada conta como pendência (131, FR-4470),
        # mas quem age é a conferência, e não o candidato.
        return Passo(
            REFAZER_CONFERENCIA,
            "Registrar outra conferência: um “não se aplica” foi registrado num "
            "documento que o Edital exige de todos.",
            "acao",
            CONFERIR,
        )
    return None


def _frase_da_pronta(resposta):
    partes = []
    if resposta.documentos.pedidos:
        partes.append(
            "os documentos obrigatórios foram recebidos"
            if resposta.documentos.recebimento is not None
            else "os documentos obrigatórios estão conferidos"
        )
    if resposta.requerimento.exigido:
        partes.append("o Requerimento de Matrícula está enviado")
    return f"Pronta para o desfecho: {', e '.join(partes)}."


def _passo_da_vencida(resposta, vencimento):
    """O que a pessoa fez, com o nome do caso (211, FR-11525, FR-11555, UX-3103).

    **Três casos, três nomes**: não ter respondido é não atendimento; ter respondido em parte,
    entrega incompleta; ter enviado o que não atende, documentação desconforme.
    """
    quando = _quando(vencimento)
    acao = DESFECHO
    situacao = resposta.situacao if resposta is not None else ""
    if situacao == respostas.SEM_RESPOSTA:
        frase = (
            f"O prazo venceu em {quando} sem nenhum envio pelo sistema. O desfecho que descreve "
            "isso é o não atendimento à convocação."
        )
    elif resposta is not None and resposta.condicao_a_verificar:
        frase = (
            f"Dizer se o documento exigido sob condição se aplica a esta pessoa: o prazo venceu em "
            f"{quando}, e o desfecho depende disso."
        )
        acao = CONFERIR
    elif resposta is not None and (
        resposta.entrega_incompleta or resposta.documentacao_desconforme
    ):
        casos = [
            nome
            for nome, vale in (
                ("a entrega incompleta", resposta.entrega_incompleta),
                ("a documentação desconforme", resposta.documentacao_desconforme),
            )
            if vale
        ]
        frase = f"Decidir: o prazo venceu em {quando} com {' e '.join(casos)}."
    elif situacao == respostas.SEM_EXIGENCIA:
        frase = (
            f"Decidir: o prazo venceu em {quando}, e o Edital nada exigiu desta pessoa pelo "
            "sistema."
        )
    elif resposta is not None and resposta.atende_por_outro_meio:
        frase = (
            f"Decidir: o prazo venceu em {quando}, e esta convocação mandou atender por outro "
            "meio. Verifique se a pessoa atendeu."
        )
    elif situacao == respostas.INDETERMINADA:
        frase = (
            f"Decidir: o prazo venceu em {quando}, e esta convocação foi registrada sem a lista de "
            "documentos que o Edital pede."
        )
    else:
        frase = f"Decidir: o prazo venceu em {quando}, e nenhum desfecho nasce dele."
    return Passo(VENCIDA, frase, "alerta", acao)


def _espera_do_candidato(documentos, resposta):
    """O que se espera da pessoa enquanto ela ainda pode enviar, ou `None`."""
    falta_requerimento = resposta is not None and resposta.requerimento.falta_na_chamada
    if documentos is not None:
        contagens = documentos.contagens
        if documentos.estado == nomes.DOCUMENTOS_COM_PENDENCIA:
            return Passo(
                PENDENCIA,
                (
                    "Aguardando o candidato corrigir "
                    if documentos.recebe_arquivo
                    else "Aguardando o candidato levar "
                )
                + _n(contagens["pendentes"], "documento pendente", "documentos pendentes")
                + ".",
                "espera",
            )
        if documentos.estado == nomes.DOCUMENTOS_AGUARDANDO:
            return Passo(
                AGUARDANDO_DOCUMENTOS,
                "Aguardando o candidato enviar "
                + _n(contagens["a_apresentar"], "documento", "documentos")
                + (" e o Requerimento de Matrícula" if falta_requerimento else "")
                + ".",
                "espera",
            )
    if falta_requerimento:
        # **Documentos conferidos não bastam** (211, FR-11537): até a `211` a chamada dizia "pronta
        # para o desfecho", e o aceite registrado ali fechava o envio do requerimento.
        return Passo(
            AGUARDANDO_REQUERIMENTO,
            "Aguardando o candidato enviar o Requerimento de Matrícula"
            + (", já começado." if resposta.requerimento.comecado else "."),
            "espera",
        )
    return None


# --- O aviso da pendência (FR-5015 a FR-5018) ---------------------------------------------------


@dataclass(frozen=True)
class SituacaoDoAviso:
    """O que se sabe do aviso de pendência de uma chamada, lido dos registros.

    `alcancavel` é `None` quando a tela não sabe — quem não pode conferir não recebe a prévia do
    gesto, e a frase sobre o gesto não aparece para essa pessoa.
    """

    pendencia_em: object = None
    reenviado_em: object = None
    aviso_em: object = None
    estado: str = ""
    aceito_em: object = None
    alcancavel: bool | None = None
    motivo: str = ""
    habilitado: bool = True

    @property
    def frase_da_pendencia(self):
        if self.pendencia_em is not None:
            return f"Pendência registrada em {_quando(self.pendencia_em)}."
        if self.reenviado_em is not None:
            # Quem e quando, sem "a nova conferência está por fazer": o passo logo acima já
            # nomeia o estado, e a paráfrase seria outro nome dele (154, FR-6212, R-009).
            return f"O candidato reenviou o documento pendente em {_quando(self.reenviado_em)}."
        return ""

    @property
    def frase_do_aviso(self):
        """A situação do aviso desde a pendência — com as palavras da `066` (UX-172 dela).

        **Três grupos** (157, FR-6543, UX-649): *solicitado, aguardando envio* — pendente, em
        envio, ou em falha temporária, que o despacho tenta de novo sozinho —; *enviado*, que é
        aceito pelo servidor de correio, e nunca "entregue" nem "lido" (FR-5016 da `143`); e *não
        enviado*, com o estado que o explica. O cartão da convocação e a página dos documentos leem
        esta mesma frase.
        """
        from processo_seletivo.avisos.domain import nomes as avisos

        if self.pendencia_em is None:
            return ""
        if self.aviso_em is not None:
            if self.estado in (avisos.PENDENTE, avisos.EM_ENVIO, avisos.ESTADO_FALHA_TEMPORARIA):
                return f"Aviso solicitado em {_quando(self.aviso_em)}; aguardando envio."
            if self.estado == avisos.ESTADO_ACEITA:
                return (
                    f"Aviso enviado em {_quando(self.aceito_em or self.aviso_em)}: aceito pelo "
                    "servidor de correio."
                )
            return f"Aviso não enviado: {avisos.ROTULO_DO_ESTADO.get(self.estado, self.estado)}."
        frase = (
            "Nenhum aviso desde esta pendência: o candidato a vê no portal, e nenhum e-mail "
            "sobre ela foi pedido."
        )
        if not self.habilitado:
            return f"{frase} O envio de avisos está desabilitado nesta instalação."
        if self.alcancavel:
            return f"{frase} O aviso pode ser pedido agora."
        if self.motivo:
            return f"{frase} O aviso não a alcança agora: {self.motivo}."
        return frase

    @property
    def oferece_o_aviso(self):
        """O link para o gesto: só se ele a alcançaria **e** o envio está habilitado — com
        `AVISOS_AOS_CANDIDATOS` desligado no ambiente, a seção diz que está desabilitado
        e não tem botão, e o cartão não pode mandar a pessoa até lá (revisão do #453)."""
        return bool(
            self.pendencia_em and self.aviso_em is None and self.alcancavel and self.habilitado
        )


def _pendencia_e_reenvio(documentos):
    """O instante da pendência mais recente e o do reenvio mais recente, dos itens que os têm."""
    pendencia = reenvio = None
    for lido in documentos.pedidos:
        if lido.estado == nomes.ITEM_PENDENTE and lido.conferencia is not None:
            instante = lido.conferencia.conferido_em
            pendencia = instante if pendencia is None else max(pendencia, instante)
        elif lido.estado == nomes.ITEM_COMPLEMENTADO and lido.vigente is not None:
            instante = lido.vigente.apresentado_em
            reenvio = instante if reenvio is None else max(reenvio, instante)
    return pendencia, reenvio


def avisos_por_raiz(convocacoes, *, agora):
    """`{id da raiz: (destinatário mais recente, estado, aceito_em)}` dos avisos de pendência.

    **Em consultas de número fixo, com as tentativas em `prefetch` e na ordem do número**
    (FR-5027): a tela não paga uma por linha, e o estado da `066` lê a última tentativa — sem
    `order_by`, a "última" seria a que o banco devolvesse por último. O destinatário pode ser de uma
    convocação que outra corrigiu depois: a raiz é a da regra da condução (`raizes_das`), a mesma
    que a prévia do gesto usa, e cai na chamada que o cartão mostra.
    """
    from processo_seletivo.avisos.application.selectors import ultimos_por_convocacao
    from processo_seletivo.avisos.domain import nomes as avisos
    from processo_seletivo.convocacao.application import documentos as documentos_app

    por_id = {c.id: c for c in convocacoes}
    if not por_id:
        return {}
    lidos = ultimos_por_convocacao(por_id, origem=avisos.PENDENCIA, agora=agora)
    if not lidos:
        return {}
    raizes = documentos_app.raizes_das(por_id[convocacao_id] for convocacao_id in lidos)
    resultado = {}
    # Do mais antigo para o mais recente: na mesma chamada, vale o último pedido.
    for convocacao_id, lido in sorted(
        lidos.items(), key=lambda par: (par[1][0].aviso.solicitado_em, par[1][0].id)
    ):
        resultado[raizes[convocacao_id].id] = lido
    return resultado


def situacao_do_aviso(documentos, *, aviso=None, motivo=None, habilitado=True):
    """A situação de uma chamada, ou `None` quando ela não tem pendência nem reenvio.

    `aviso` é o item de `avisos_por_raiz` desta chamada; `motivo` é o da prévia do gesto (`""`,
    alcançada; `None`, a tela não sabe). Aviso anterior à pendência mais recente não a cobre.
    """
    if documentos is None:
        return None
    pendencia, reenvio = _pendencia_e_reenvio(documentos)
    if pendencia is None and reenvio is None:
        return None
    aviso_em = estado = ""
    aceito_em = None
    if aviso is not None and pendencia is not None:
        destinatario, estado_lido, aceito = aviso
        if destinatario.aviso.solicitado_em >= pendencia:
            aviso_em, estado, aceito_em = destinatario.aviso.solicitado_em, estado_lido, aceito
    return SituacaoDoAviso(
        pendencia_em=pendencia,
        reenviado_em=reenvio,
        aviso_em=aviso_em or None,
        estado=estado,
        aceito_em=aceito_em,
        alcancavel=None if motivo is None else motivo == "",
        motivo=motivo or "",
        habilitado=habilitado,
    )


def anotar(linhas, *, convocacoes, raizes, previa_do_aviso, agora):
    """Acrescenta `passo` e `aviso` a cada linha que a view já montou (com `documentos`).

    `convocacoes` são todas as do recorte, sucedidas inclusive — as que a leitura do recorte já
    trouxe —: o aviso pedido para a convocação que outra corrigiu é da mesma chamada.
    `previa_do_aviso` é o que a prévia do gesto da `134` devolveu, ou `None` para quem não confere
    ou quando ninguém tem pendência.
    """
    from processo_seletivo.avisos.application.comando import envio_habilitado

    avisos = avisos_por_raiz(convocacoes, agora=agora)
    por_chamada = (previa_do_aviso or {}).get("por_chamada")
    habilitado = (
        previa_do_aviso.get("habilitado", True)
        if previa_do_aviso is not None
        else envio_habilitado()
    )
    for linha in linhas:
        raiz = raizes[linha["convocacao"].id]
        linha["passo"] = passo_da_chamada(
            estado=linha["estado"],
            desfecho=linha["desfecho"],
            documentos=linha.get("documentos"),
            vencimento=linha["convocacao"].vencimento,
            canal=linha.get("canal"),
            renuncia=linha.get("renuncia"),
            resposta=linha.get("resposta"),
            reaberta=linha.get("reaberta", False),
        )
        linha["aviso"] = (
            situacao_do_aviso(
                linha.get("documentos"),
                aviso=avisos.get(raiz.id),
                motivo=None if por_chamada is None else por_chamada.get(str(raiz.id)),
                habilitado=habilitado,
            )
            if linha["desfecho"] is None and linha.get("renuncia") is None
            else None
        )
    return linhas


# --- O índice "Neste recorte, agora" (FR-5001 a FR-5004) ----------------------------------------


@dataclass(frozen=True)
class Pergunta:
    chave: str
    quantas: object
    texto: str
    ancora: str = ""
    #: Se há o que fazer — e se é de quem está vendo, só para o estilo (D-002).
    trabalho: bool = False
    detalhe: str = ""
    detalhe_ancora: str = ""
    #: Se há ato a praticar **por alguém** no recorte, seja ou não de quem está vendo: é o que
    #: decide a frase "Nenhum ato a praticar" (FR-5004, revisão do #453).
    ato: bool = False
    #: Para onde a linha sobre pessoas convocadas leva: a relação delas no quadro, ou a página da
    #: pessoa, quando é uma só (216, FR-12151).
    url: str = ""
    detalhe_url: str = ""
    #: A situação da vaga sem ninguém a chamar (155), quando ela diz algo: o ato que a vaga pede na
    #: ocupação, ou por que nenhum cabe (263). `None` se a próxima faixa ainda pode trazer alguém.
    vaga: dict | None = None


#: As relações das linhas do índice. **O número da linha é o da relação** (216, FR-12151): sai da
#: mesma consulta que o endereço abre, e não de uma condição escrita aqui.
RELACOES = {
    "sem_comunicacao": Consulta(grupo=atendimento.NAO_INICIADO),
    "renuncias": Consulta(passos=(atendimento.RENUNCIA,)),
    "aguardando": Consulta(grupo=atendimento.EM_CURSO),
    "vencidas": Consulta(grupo=atendimento.SEM_ENVIO),
    "vencidas_a_decidir": Consulta(
        grupo=atendimento.INDIVIDUAL,
        passos=(atendimento.CONFERIR, atendimento.PRONTA, atendimento.DECIDIR),
    ),
    "a_conferir": Consulta(passos=(atendimento.CONFERIR,)),
    "pendencia": Consulta(grupo=atendimento.EM_CURSO, pendente=QUALQUER),
    "aguardando_documentos": Consulta(passos=(atendimento.DOCUMENTOS,)),
    "prontas": Consulta(grupo=atendimento.PRONTAS),
    "com_desfecho": Consulta(grupo=atendimento.DECIDIDA),
    "a_rever": Consulta(passos=(atendimento.REVER,)),
}


def indice(
    *,
    leitura,
    titulares,
    pode_convocar,
    pode_emitir,
    confere,
    sem_inscrito,
    marco_intermediario,
    secao_dos_pendentes,
    destino=lambda consulta, pessoas: "",
):
    """As perguntas do índice, na ordem fixa da FR-5001, com o número e o lugar do ato.

    `secao_dos_pendentes` diz se a tela desenhou a seção; `destino(consulta, pessoas)` é o endereço
    da relação no quadro. As
    linhas já vêm anotadas (`anotar`): a pendência e o aviso saem do cartão de cada uma.
    `titulares` é a prévia do gesto, lida para todos os que leem; `None` onde o marco não convoca.
    """
    linhas = leitura["linhas"]
    perguntas = []

    def relacao(chave):
        """`(pessoas, endereço)` da linha do índice."""
        pessoas = filtrar(linhas, RELACOES[chave])
        return pessoas, destino(RELACOES[chave], pessoas) if pessoas else ""

    if sem_inscrito:
        return perguntas
    if not marco_intermediario and titulares is not None:
        # **Para todos os que leem**, e não só para quem convoca: a auditoria e quem só confere
        # precisam saber que há titulares esperando, por outro papel (revisão do #453). **Com o
        # gesto impedido, não é trabalho nem tem âncora**: a prévia lista as pessoas mesmo com a
        # apuração obsoleta ou sem forma de comunicação, e a seção diz que não há gesto — o índice
        # diz o mesmo, com o impedimento.
        pessoas = len(titulares.get("pessoas") or [])
        impedimento = titulares.get("impedimento")
        if impedimento:
            perguntas.append(
                Pergunta(
                    "a_convocar",
                    0,
                    "titulares a convocar agora",
                    detalhe=f"o gesto está impedido: {impedimento['detalhe']}",
                )
            )
        else:
            perguntas.append(
                Pergunta(
                    "a_convocar",
                    pessoas,
                    ("titular a convocar" if pessoas == 1 else "titulares a convocar")
                    + ("" if pode_convocar or not pessoas else ", por quem conduz a convocação"),
                    "titulares" if pessoas and pode_convocar else "",
                    trabalho=bool(pessoas and pode_convocar),
                    ato=bool(pessoas),
                )
            )
        sem_chamada = vagas_sem_chamada(leitura)
        if not pessoas and not impedimento and sem_chamada:
            perguntas.append(_vaga_sem_chamada(leitura, sem_chamada, pode_convocar=pode_convocar))
    sem_comunicacao, url = relacao("sem_comunicacao")
    if sem_comunicacao:
        perguntas.append(
            Pergunta(
                "sem_comunicacao",
                len(sem_comunicacao),
                leitura["canal"].pastilha_sem_comunicacao.lower() + " — o prazo não corre",
                # Para quem emite, a seção que emite; para quem lê, a relação.
                "pendentes" if secao_dos_pendentes else "",
                trabalho=pode_emitir,
                ato=True,
                url="" if secao_dos_pendentes else url,
            )
        )
    perguntas.append(
        Pergunta(
            "convocadas",
            leitura["convocadas"],
            "pessoa convocada neste recorte"
            if leitura["convocadas"] == 1
            else "pessoas convocadas neste recorte",
            "chamadas" if leitura["convocadas"] else "",
        )
    )
    # A renúncia já é a resposta (208): quem renunciou não está "aguardando", nem "vencida".
    renuncias, url = relacao("renuncias")
    if renuncias:
        perguntas.append(
            Pergunta(
                "renuncias",
                len(renuncias),
                "com renúncia à vaga à espera de registro",
                trabalho=pode_emitir,
                ato=True,
                url=url,
            )
        )
    em_curso, url = relacao("aguardando")
    vencimentos = [x["convocacao"].vencimento for x in em_curso if x["convocacao"].vencimento]
    perguntas.append(
        Pergunta(
            "aguardando",
            len(em_curso),
            "aguardando resposta, com o prazo em curso",
            detalhe=f"o primeiro vence em {_quando(min(vencimentos))}" if vencimentos else "",
            url=url,
        )
    )
    # **Duas linhas, porque são dois trabalhos** (211, FR-11556): quem não enviou nada se registra
    # em conjunto; quem respondeu, ou quem o sistema não sabe se respondeu, se decide um a um.
    sem_envio, url = relacao("vencidas")
    if sem_envio:
        perguntas.append(
            Pergunta(
                "vencidas",
                len(sem_envio),
                "vencida sem nenhum envio" if len(sem_envio) == 1 else "vencidas sem nenhum envio",
                trabalho=pode_emitir,
                ato=True,
                url=url,
            )
        )
    a_decidir, url = relacao("vencidas_a_decidir")
    if a_decidir:
        venceram = all(x["estado"] == nomes.CONVOCADO_VENCIMENTO_DECORRIDO for x in a_decidir)
        por_conferir = sum(1 for x in a_decidir if atendimento.CONFERIR in x["atendimento"].filtros)
        perguntas.append(
            Pergunta(
                "vencidas_a_decidir",
                len(a_decidir),
                ("vencida " if len(a_decidir) == 1 else "vencidas ") * venceram
                + ("a decidir individualmente" if len(a_decidir) == 1 else "a decidir uma a uma"),
                trabalho=pode_emitir,
                detalhe=(
                    _n(por_conferir, "tem documento a conferir", "têm documento a conferir")
                    if por_conferir
                    else ""
                ),
                ato=True,
                url=url,
            )
        )

    # **A pendência é filtro, e não passo** (216, R-002): a chamada com um documento pendente, mesmo
    # que outro esteja a conferir, é "com pendência". É o conjunto que o gesto da `134` seleciona,
    # e "pode ser avisada" é a parte dele que a página da pessoa oferece ao gesto.
    #
    # **Vencida não aguarda ninguém** (211, FR-11556), e quem não foi comunicado também não (216,
    # FR-12151): os dois têm linha própria acima.
    for chave, texto, de_quem in (
        ("a_conferir", "com documento a conferir", confere),
        ("pendencia", "com pendência, aguardando o candidato", False),
        ("aguardando_documentos", "aguardando o envio dos documentos", False),
        ("prontas", "prontas para confirmação", pode_emitir),
    ):
        pessoas, url = relacao(chave)
        if chave in ("a_conferir", "pendencia", "prontas") or pessoas:
            detalhe = detalhe_ancora = ""
            ato = bool(pessoas) and chave != "pendencia"
            if chave == "pendencia":
                avisaveis = sum(
                    1 for x in pessoas if getattr(x.get("aviso"), "oferece_o_aviso", False)
                )
                if avisaveis:
                    detalhe = _n(avisaveis, "pode ser avisada agora", "podem ser avisadas agora")
                    detalhe_ancora = "avisar-pendencias"
                    de_quem = confere
                    ato = True
            perguntas.append(
                Pergunta(
                    chave,
                    len(pessoas),
                    texto,
                    trabalho=bool(ato and de_quem),
                    detalhe=detalhe,
                    detalhe_ancora=detalhe_ancora,
                    ato=ato,
                    url=url,
                )
            )
    a_rever, url = relacao("a_rever")
    if a_rever:
        perguntas.append(
            Pergunta(
                "a_rever",
                len(a_rever),
                "não atendimento a rever: a pessoa tinha enviado algo"
                if len(a_rever) == 1
                else "não atendimentos a rever: as pessoas tinham enviado algo",
                trabalho=pode_emitir,
                ato=True,
                url=url,
            )
        )
    desfechadas, url = relacao("com_desfecho")
    aptas = sum(1 for x in desfechadas if x.get("apto"))
    perguntas.append(
        Pergunta(
            "com_desfecho",
            len(desfechadas),
            "com desfecho registrado",
            detalhe=_n(aptas, "apta para formalização", "aptas para formalização") if aptas else "",
            url=url,
        )
    )
    return perguntas


def chamadas_que_nao_ocupam(linhas):
    """Quantas chamadas sem desfecho ainda não ocupam vaga (133, FR-4547, CV-03).

    O titular conta como ocupado desde a apuração; a chamada para a vaga que vagou, ou para
    regularizar, ainda não ocupa — ela responde pela vaga, e chamar outra pessoa a dobraria. **É a
    mesma conta do Centro do Edital** (`andamento.py`), e mora aqui para que as duas telas não
    divirjam: divergiam, e a convocação dizia "Nenhum ato a praticar" com o Centro mandando chamar a
    próxima da fila (achado 03 do estudo de 11/11/2026).
    """
    return sum(
        1
        for linha in linhas
        if linha["desfecho"] is None
        and getattr(linha.get("convocacao"), "especie", None) != nomes.VAGA_INICIAL
    )


def vagas_sem_chamada(leitura):
    """As vagas que a apuração vigente dá como faltando e que nenhuma chamada em aberto cobre.

    **Nunca mais do que as que estão sem pessoa agora** (FR-4547): o titular que a faixa seguinte
    trouxe depois da apuração não está na conta dela, e a chamada dele cobre a vaga.
    """
    faltando = (leitura.get("ocupacao") or {}).get("faltando") or 0
    sem_chamada = max(faltando - chamadas_que_nao_ocupam(leitura["linhas"]), 0)
    return min(sem_chamada, leitura["vagasSemPessoa"])


def _vaga_sem_chamada(leitura, quantas, *, pode_convocar):
    """A vaga reaberta — por desistência, não atendimento, indeferimento — e quem a ocupa a seguir.

    **Com alguém na fila, é ato**: a chamada individual, na seção da fila. **Sem ninguém, não é**:
    a tela já diz, na seção da fila, se ampliar a faixa é possível; o índice só conta a vaga, para
    que a frase "Nenhum ato a praticar" não a esconda.
    """
    texto = (
        "vaga a ocupar sem chamada em aberto"
        if quantas == 1
        else "vagas a ocupar sem chamada em aberto"
    )
    # Esgotada, a fila só tem quem aceitou por outra lista: ninguém a chamar (225), como no Centro.
    fila = [] if leitura.get("esgotou") else leitura.get("fila") or []
    if not fila:
        frase, quadro, vaga = _situacao_da_vaga(leitura)
        return Pergunta(
            "vaga_sem_chamada",
            quantas,
            texto,
            detalhe="não há mais quem chamar na fila" + frase,
            detalhe_url=quadro,
            vaga=vaga,
        )
    proxima = fila[0]
    detalhe = f"a próxima da fila é {proxima['protocolo']} — {proxima['nome']}"
    noutra = proxima.get("noutra_lista")
    if noutra:
        # Mandar chamá-la seria mandar a uma recusa (223, UX-3803).
        detalhe = (
            f"à frente na fila, {proxima['protocolo']} — {proxima['nome']} está "
            f"{noutra['situacao']}, e não pode ser chamada por esta"
        )
    if not pode_convocar:
        detalhe += ", por quem conduz a convocação"
    return Pergunta(
        "vaga_sem_chamada",
        quantas,
        texto,
        "fila",
        trabalho=pode_convocar,
        detalhe=detalhe,
        ato=True,
    )


def _situacao_da_vaga(leitura):
    """`(frase, endereço do quadro, a situação)`: com a fila vazia, na frase do
    Centro e da ocupação (155, R-008).

    **A mesma conta das três telas** (155, D-004): o índice só a cita, e o ato mora na ocupação.
    Vazia onde a situação não diz nada novo. Na reversão por saldo, a frase diz por que a vaga ainda
    não saiu, sem ato: ali ela é da apuração.
    """
    from processo_seletivo.interface import destinacao_da_vaga

    apuracao = (leitura.get("ocupacao") or {}).get("apuracao")
    if apuracao is None:
        return "", "", None
    vaga = destinacao_da_vaga.situacao_do_recorte(
        edital=apuracao.edital,
        perfil_id=apuracao.perfil_id,
        marco_id=apuracao.marco_id,
        lista_id=apuracao.lista_id,
        rotulo=destinacao_da_vaga.rotulo_do_recorte(
            apuracao.versao.content, apuracao.perfil_id, apuracao.lista_id
        ),
    )
    if vaga is None:
        return "", "", None
    # O ato pelo nome que a ocupação lhe dá: a destinação, ou a declaração de vaga não preenchida.
    ato = (
        "a destinação à ampla concorrência"
        if vaga["ato"] == destinacao_da_vaga.DESTINAR
        else "a declaração de vaga não preenchida"
    )
    if vaga["disponivel"]:
        frase = f"; {vaga['frase']} {ato[0].upper()}{ato[1:]} é ato da ocupação"
        return frase, vaga["quadro"], vaga
    if vaga.get("reversao"):
        return f"; {vaga['frase']}", vaga["quadro"], vaga
    if vaga["impedimentos"]:
        motivos = "; ".join(i["frase"] for i in vaga["impedimentos"])
        frase = f"; {ato} ainda não cabe: {motivos}"
        return frase, vaga["quadro"], vaga
    return "", "", vaga


def vaga_sem_concorrente(edital, perfil_id, marco_id, lista_id):
    """A situação da vaga da lista por que ninguém concorre, quando ela tem destino (155, FR-6332).

    Nunca haverá apuração desta lista, e a vaga pode ir à ampla ou ser declarada não preenchida. O
    Centro já o cobrava, e esta tela dizia que não havia nada a fazer (263). `None` onde nada cabe
    nem espera — as mesmas três situações do andamento.
    """
    from processo_seletivo.interface import destinacao_da_vaga
    from processo_seletivo.ocupacao.domain import destinacao as conta
    from processo_seletivo.publicacoes.application.selectors import effective_version

    if not lista_id:
        return None
    vaga = destinacao_da_vaga.situacao_do_recorte(
        edital=edital,
        perfil_id=perfil_id,
        marco_id=marco_id,
        lista_id=lista_id,
        rotulo=destinacao_da_vaga.rotulo_do_recorte(
            effective_version(edital_id=edital.id).content, perfil_id, lista_id
        ),
    )
    if vaga is None:
        return None
    espera = vaga.get("estado") in (conta.IMPEDIDA, conta.REVERSAO_PELA_APURACAO)
    return vaga if vaga.get("disponivel") or espera else None


def espera_da_convocacao(edital, ator, perfil_id, marco_id, lista_id):
    """Por que a convocação desta lista ainda depende de outro passo, na razão do Centro, ou `""`.

    **A mesma derivação, e não uma segunda conta** (263, FR-16707). Com a Etapa que o corte governa
    em aberto, a fila não tem ninguém e "esgotou" mandaria solicitar outra faixa (o beco `J-06`). E
    "em aberto" tem casos que só o andamento sabe: quem saiu por outra Etapa não falta, a
    reavaliação determinada falta, e a Etapa que publica o próprio resultado só termina com o
    definitivo. Perguntada só quando a próxima faixa seria oferecida.
    """
    from processo_seletivo.interface import andamento as a

    lido = a.do_edital(edital, ator, perfis=[perfil_id])
    for perfil in lido.perfis if lido is not None else ():
        for ponto in perfil.pontos:
            if ponto.tipo != a.CONVOCACAO or str(ponto.marco.get("id")) != str(marco_id):
                continue
            celula = ponto.celula(lista_id)
            if celula is not None and celula.situacao == a.DEPOIS:
                return celula.razao
    return ""


def sem_providencia(perguntas):
    """Se nenhuma pergunta tem ato a praticar **por ninguém** no recorte (FR-5004): só então a
    frase "Nenhum ato a praticar" aparece. O ato de outro papel conta — a auditoria lia a frase
    com três titulares esperando —, e o aviso alcançável com o envio habilitado também."""
    return not any(p.ato for p in perguntas)


# --- O contexto do recorte (FR-5000, FR-5019) ---------------------------------------------------


def contexto_do_recorte(edital, marco_id, lista_id):
    """`{edital, perfil, marco, lista}` pela versão vigente — uma leitura dela."""
    from processo_seletivo.interface import conducao_do_marco

    conteudo, perfil, marco = conducao_do_marco.marco_publicado(edital, marco_id)
    lista = ""
    if perfil is not None:
        alvo = str(lista_id) if lista_id else None
        lista = next(
            (
                rotulo
                for identificador, rotulo in conducao_do_marco.recortes_do_marco(conteudo, perfil)
                if (str(identificador) if identificador else None) == alvo
            ),
            "",
        )
    return {
        "edital": f"Edital {edital.number}/{edital.year}",
        "perfil": (perfil or {}).get("name") or "",
        "marco": (marco or {}).get("name") or "",
        "lista": lista,
        # Se ampliar a faixa é possível (014, D-011): a tela só manda pedir a faixa seguinte onde o
        # Edital a publicou (achado 02 do estudo de 11/11/2026). Da mesma leitura, sem consulta.
        "continuacao_admitida": faixa.admite_continuacao((marco or {}).get("cutRule")),
    }


# --- As pessoas do recorte, na página dos documentos (FR-5024) ------------------------------------


def pessoas_do_recorte(*, edital, vigente):
    """A chamada entre as outras do recorte: a anterior, a seguinte e a próxima com documento a
    conferir, na ordem da tela da convocação (`na_ordem_das_chamadas`, a mesma dos cartões).

    **Em consultas de número fixo**, para o recorte inteiro: as convocações com desfechos e
    sucessoras em `prefetch`, as identidades, e a leitura documental de todas as chamadas. Devolve
    também o que a prévia do aviso e a situação dele precisam, para não lerem o recorte de novo.
    """
    from processo_seletivo.convocacao.application import documentos as documentos_app
    from processo_seletivo.convocacao.application.selectors import (
        convocacoes_do_recorte,
        desfecho_de,
        identidades_de,
        na_ordem_das_chamadas,
        vigentes,
    )

    todas = convocacoes_do_recorte(
        edital=edital,
        perfil_id=vigente.perfil_id,
        marco_id=vigente.marco_id,
        lista_id=vigente.lista_id,
    )
    em_vigor = vigentes(todas)
    identidades = identidades_de({c.inscricao_id for c in em_vigor})
    em_vigor = na_ordem_das_chamadas(em_vigor, identidades)
    raizes = documentos_app.raizes_das(em_vigor)
    decididas = {raizes[c.id].id for c in em_vigor if desfecho_de(c) is not None}
    leituras = documentos_app.leituras_por_chamada(set(raizes.values()), decididas=decididas)
    posicao = next((i for i, c in enumerate(em_vigor) if c.id == vigente.id), None)

    def pessoa(convocacao):
        if convocacao is None:
            return None
        return {"convocacao": convocacao, **identidades[convocacao.inscricao_id]}

    anterior = seguinte = proxima = None
    if posicao is not None:
        anterior = em_vigor[posicao - 1] if posicao > 0 else None
        seguinte = em_vigor[posicao + 1] if posicao + 1 < len(em_vigor) else None
        # A próxima a conferir **depois** desta, e depois as de antes: quem confere segue adiante.
        for convocacao in em_vigor[posicao + 1 :] + em_vigor[:posicao]:
            leitura = leituras.get(raizes[convocacao.id].id)
            if (
                leitura is not None
                and leitura.pedidos
                and leitura.estado == nomes.DOCUMENTOS_PARA_CONFERIR
            ):
                proxima = convocacao
                break
    from processo_seletivo.convocacao.application.selectors import (
        _forma_do_recorte,
        comunicacao_da_linha,
    )

    return {
        # As frases do canal desta chamada, como no cartão dela (125, FR-4000).
        "comunicacao": comunicacao_da_linha(vigente, _forma_do_recorte(em_vigor)),
        "anterior": pessoa(anterior),
        "seguinte": pessoa(seguinte),
        "proxima_a_conferir": pessoa(proxima),
        "posicao": None if posicao is None else posicao + 1,
        "total": len(em_vigor),
        "identidades": identidades,
        "convocacoes": todas,
        "raizes": raizes,
        "leituras": leituras,
    }
