"""Os documentos da convocação: a lista da chamada, a apresentação, a conferência e a leitura (115).

Quatro portas, cada uma com um dono:

- `gravar_lista_da_chamada` é parte do ato de convocar — não tem trilha própria (FR-3572);
- `apresentar` é ato do candidato, pelo portal (FR-3577 a FR-3583);
- `conferir` é ato de quem pode conferir, pelo predicado único (FR-3585 a FR-3589, FR-3595);
- `leitura_da_chamada` e `leituras_por_chamada` respondem o que o portal e a condução mostram.

**A lista pertence à chamada** (D-009): a raiz que ninguém corrigiu. A convocação que a sucede para
corrigir vencimento ou fundamento herda a lista por construção — as linhas apontam a raiz —, e não
por cópia.

**Nada aqui produz desfecho** (D-007, FR-3593). O que a conferência decide é se os desfechos que
incluem podem ser registrados, e essa guarda mora em `desfechar.py`, sob a trava do desfecho.
"""

from dataclasses import dataclass, field

from django.db.models import Max

from processo_seletivo.convocacao.domain import assinatura, nomes, prazo
from processo_seletivo.convocacao.domain import documentos as dominio
from processo_seletivo.convocacao.domain.forma_de_atender import forma_declarada
from processo_seletivo.convocacao.models import (
    ApresentacaoDeDocumento,
    ConferenciaDeDocumento,
    Convocacao,
    ItemDaListaDaConvocacao,
)
from processo_seletivo.editais.domain.documentos import (
    NA_CONVOCACAO,
    aplicabilidade,
    condicao_de,
    e_a_assinatura_do_responsavel,
    modelo_do_requisito,
)
from processo_seletivo.publicacoes.domain.vocabulario_da_regra import (
    ATENDEM_FORA_DO_PORTAL,
)
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.leitura_unica import uma_vez

#: As operações na trilha (FR-3603). A consulta à apresentação é a que a FR-3611 lê.
APRESENTAR = "CONVOCACAO_APRESENTAR"
CONFERIR = "CONVOCACAO_CONFERIR"
CONSULTAR_APRESENTACAO = "CONSULTAR_DOCUMENTO_DA_CONVOCACAO"
CONSULTAR_DOCUMENTOS = "CONSULTAR_DOCUMENTOS_DA_CONVOCACAO"


def nao_encontrado():
    return DomainError("not_found", "Recurso não encontrado.", 404)


# ---------------------------------------------------------------------------
# A chamada
# ---------------------------------------------------------------------------


def raiz_da_chamada(convocacao):
    """A convocação que não corrige outra — a dona da lista (D-009)."""
    atual = convocacao
    while atual.convocacao_anterior_id is not None:
        atual = atual.convocacao_anterior
    return atual


def raizes_das(convocacoes):
    """`{id da convocação: raiz}` para várias, sem subir a cadeia elo a elo pelo banco.

    A condução lê dezenas de linhas, e `raiz_da_chamada` por linha custaria uma consulta por elo
    corrigido. Aqui: nenhuma quando todas são raiz, e uma só quando há sucessora.
    """
    convocacoes = list(convocacoes)
    if all(c.convocacao_anterior_id is None for c in convocacoes):
        return {c.id: c for c in convocacoes}
    todas = {
        c.id: c
        for c in Convocacao.objects.filter(inscricao_id__in={c.inscricao_id for c in convocacoes})
    }
    todas.update({c.id: c for c in convocacoes})

    def subir(atual):
        while atual.convocacao_anterior_id is not None:
            atual = todas[atual.convocacao_anterior_id]
        return atual

    return {c.id: subir(c) for c in convocacoes}


def vigente_da_chamada(raiz):
    """A convocação que ninguém sucedeu, nesta chamada: é dela o vencimento e o desfecho."""
    atual = raiz
    while True:
        seguinte = Convocacao.objects.filter(convocacao_anterior=atual).first()
        if seguinte is None:
            return atual
        atual = seguinte


def em_aberto(vigente):
    """Vigente e sem desfecho — a mesma pergunta que a `029` faz (`FR-373`)."""
    from processo_seletivo.convocacao.application.selectors import desfecho_de

    return desfecho_de(vigente) is None


def prazo_decorrido(vigente, *, agora):
    """**A mesma leitura que admite o não atendimento** (019), e nenhuma outra (FR-3578, FR-3622).

    Sem envio da comunicação o prazo não corre; sem vencimento não há o que decorrer.
    """
    from processo_seletivo.convocacao.application.selectors import envio_de

    return prazo.decorrido(vencimento=vigente.vencimento, enviado_em=envio_de(vigente), agora=agora)


# ---------------------------------------------------------------------------
# A lista, gravada no ato de convocar
# ---------------------------------------------------------------------------


def gravar_lista_da_chamada(convocacao, *, versao):
    """Os itens da lista na raiz de uma chamada, e as referências que ela já nasce tendo (FR-3572).

    **Na mesma transação do ato de convocar**, e sem evento próprio: a lista é parte do ato, como a
    da inscrição é parte do envio (molde da FR-729 da `044`). A sucessora que corrige não grava
    nada.
    """
    if convocacao.convocacao_anterior_id is not None:
        return []
    inscricao = convocacao.inscricao
    vereditos = aplicabilidade(
        versao.content,
        profile_id=str(inscricao.profile_id),
        modality_id=None if inscricao.modality_id is None else str(inscricao.modality_id),
        momento=NA_CONVOCACAO,
    )
    if not vereditos:
        return []
    itens = ItemDaListaDaConvocacao.objects.bulk_create(
        [
            ItemDaListaDaConvocacao(
                chamada=convocacao,
                inscricao=inscricao,
                versao=versao,
                requisito_id=veredito.requisito["id"],
                chave=veredito.requisito.get("key", ""),
                situacao=veredito.situacao,
                forma_do_recorte=veredito.recorte.forma,
                perfil_id=veredito.recorte.perfil_id,
                modalidade_id=veredito.recorte.modalidade_id,
                modalidade_codigo=veredito.recorte.modalidade_codigo or "",
                aproveita_requisito_id=veredito.requisito.get("reusesRequirementId") or None,
                gravada_em=convocacao.criado_em,
            )
            for veredito in vereditos
        ]
    )
    _aproveitar(itens, convocacao)
    return itens


def faltas_na_lista(convocacao):
    """Os documentos que a versão da chamada pede à pessoa e que a lista gravada não tem (FR-4401).

    **Recalcula pela versão da raiz, e não pela vigente**: a lista é a da chamada (D-009), e uma
    Retificação posterior não muda o que ela pede (FR-3573). Pela mesma regra de aplicabilidade
    que a gravação usa, e só os itens que a pessoa precisaria apresentar — obrigatórios e
    facultativos; o "não se aplica" não pede nada, e a semântica dele não é desta guarda.

    **Lista vazia não é falta** (FR-3574): o Edital sem documento na convocação não pede nada, e a
    convocação anterior à `115` tem versão sem documento nesse momento (FR-3575). Falta é o que a
    versão pede e não está gravado — a convocação que o gesto de titulares registrava sem lista.
    """
    raiz = raiz_da_chamada(convocacao)
    inscricao = raiz.inscricao
    pedidos = [
        veredito
        for veredito in aplicabilidade(
            raiz.versao.content,
            profile_id=str(inscricao.profile_id),
            modality_id=None if inscricao.modality_id is None else str(inscricao.modality_id),
            momento=NA_CONVOCACAO,
        )
        if veredito.situacao != dominio.NAO_SE_APLICA
    ]
    if not pedidos:
        return []
    gravados = {
        str(requisito)
        for requisito in ItemDaListaDaConvocacao.objects.filter(chamada=raiz).values_list(
            "requisito_id", flat=True
        )
    }
    return [
        veredito.requisito.get("name") or veredito.requisito.get("key") or ""
        for veredito in pedidos
        if str(veredito.requisito["id"]) not in gravados
    ]


def _aproveitar(itens, raiz):
    """As referências com que os itens já nascem, nesta precedência (FR-3619, FR-3576).

    Primeiro o que a chamada anterior da mesma inscrição recebeu e não estava pendente; depois o
    documento da inscrição que o Edital declarou aproveitado. **Sem cópia de arquivo**, e com a
    conferência ficando onde estava: o item nasce *recebido*, e quem confere julga de novo
    (FR-3620).
    """
    from processo_seletivo.inscricoes.models import DocumentoSubmetido

    anterior = (
        Convocacao.objects.filter(
            inscricao_id=raiz.inscricao_id,
            convocacao_anterior__isnull=True,
            criado_em__lt=raiz.criado_em,
        )
        .exclude(pk=raiz.pk)
        .order_by("-criado_em")
        .first()
    )
    do_anterior = {}
    if anterior is not None:
        do_anterior = {
            str(item.requisito_id): item
            for item in ItemDaListaDaConvocacao.objects.filter(chamada=anterior).prefetch_related(
                "apresentacoes", "conferencias"
            )
        }
    for item in itens:
        if item.situacao == ItemDaListaDaConvocacao.Situacao.NAO_SE_APLICA:
            continue
        item_anterior = do_anterior.get(str(item.requisito_id))
        if item_anterior is not None and not _assinatura_ainda_vale(item_anterior):
            continue
        origem = _origem_aproveitavel(item_anterior)
        documento = None
        if origem is None and item.aproveita_requisito_id is not None:
            documento = DocumentoSubmetido.objects.filter(
                inscricao_id=item.inscricao_id, requirement_id=item.aproveita_requisito_id
            ).first()
            # **O arquivo da inscrição que a chamada anterior julgou pendente não volta pela porta
            # da FR-3576**: a anterior não se aproveita por estar pendente (D-013), e cair no
            # documento da inscrição traria de volta exatamente o mesmo arquivo.
            if documento is not None and documento.content_hash in _hashes_pendentes(item_anterior):
                documento = None
        if isinstance(origem, DocumentoSubmetido):
            documento, origem = origem, None
        if origem is None and documento is None:
            continue
        fonte = origem or documento
        ApresentacaoDeDocumento.objects.create(
            item=item,
            numero=1,
            documento_da_inscricao=documento,
            apresentacao_de_origem=origem,
            nome_original=fonte.nome_original,
            tamanho=fonte.tamanho,
            content_hash=fonte.content_hash,
            apresentado_por=f"convocacao:{raiz.id}",
            unidade_de_atuacao=raiz.edital.institution_scope,
            apresentado_em=raiz.criado_em,
        )


def _assinatura_ainda_vale(item_anterior):
    """Se o requerimento assinado na chamada anterior assina o Requerimento de hoje (242, FR-14464).

    A cópia nasce com a data da chamada nova, e a assinatura de uma versão superada passaria a
    parecer posterior ao envio que ela não assinou. Nos demais documentos, nada muda.
    """
    papel, _, apresentacoes, _ = do_item_para_a_pessoa(item_anterior)
    return papel is None or bool(apresentacoes)


def _hashes_pendentes(item_anterior):
    """Os arquivos que a conferência vigente da chamada anterior declarou pendentes."""
    if item_anterior is None:
        return set()
    apresentacoes = sorted(item_anterior.apresentacoes.all(), key=lambda a: a.numero)
    if not apresentacoes:
        return set()
    apresentada = apresentacoes[-1]
    da_apresentada = [
        c for c in item_anterior.conferencias.all() if c.apresentacao_id == apresentada.id
    ]
    if da_apresentada and dominio.vigente(da_apresentada).resultado == nomes.PENDENTE:
        return {apresentada.content_hash}
    return set()


def _origem_aproveitavel(item_anterior):
    """O arquivo de origem do que a chamada anterior recebeu, ou `None` (FR-3619).

    Devolve o `DocumentoSubmetido` ou a apresentação **com arquivo** — nunca uma referência, para
    que a rastreabilidade não vire corrente. Não aproveita o que lá estava *pendente*: seria pedir à
    comissão que julgasse de novo o que ela já disse que não serve (D-013).
    """
    if item_anterior is None or _hashes_pendentes(item_anterior):
        return None
    apresentacoes = sorted(item_anterior.apresentacoes.all(), key=lambda a: a.numero)
    if not apresentacoes:
        return None
    apresentada = apresentacoes[-1]
    if apresentada.arquivo:
        return apresentada
    if apresentada.documento_da_inscricao_id is not None:
        return apresentada.documento_da_inscricao
    return apresentada.apresentacao_de_origem


# ---------------------------------------------------------------------------
# A leitura
# ---------------------------------------------------------------------------


@dataclass
class ItemLido:
    item: object
    requisito: dict
    estado: str
    apresentacoes: list
    conferencias: list
    modelo: dict | None = None
    #: O que o requerimento assinado é para esta pessoa (242), ou `None` nos demais documentos — e
    #: nele mesmo, enquanto não se sabe a idade.
    papel: str | None = None
    #: O Requerimento enviado que vale, de onde saem o PDF a assinar e o responsável a comparar.
    requerimento: object = None
    #: Havia assinatura, e o Requerimento mudou depois dela (242, FR-14464).
    assinatura_superada: bool = False

    @property
    def nome(self):
        if self.papel == assinatura.DA_EMANCIPACAO:
            return assinatura.NOME_DA_PROVA
        return self.requisito.get("name") or self.item.chave

    @property
    def instrucao(self):
        if self.papel == assinatura.DA_EMANCIPACAO:
            return f"Serve {assinatura.PROVAS}."
        return self.requisito.get("instructions") or ""

    @property
    def e_a_assinatura(self):
        """Devido por esta pessoa: o requerimento assinado, ou a prova da emancipação (242)."""
        return self.papel in assinatura.DEVIDOS

    @property
    def a_assinar(self):
        """Há o que o responsável assine: o Requerimento foi enviado."""
        return self.papel == assinatura.DO_RESPONSAVEL and self.requerimento is not None

    @property
    def pede_o_requerimento_antes(self):
        return self.e_a_assinatura and self.requerimento is None

    @property
    def e_a_prova(self):
        return self.papel == assinatura.DA_EMANCIPACAO

    @property
    def provas(self):
        return assinatura.PROVAS

    @property
    def vinculo_do_responsavel(self):
        from processo_seletivo.requerimentos.domain.rotulos import legivel

        return legivel("responsavel_vinculo", self.requerimento.responsavel_vinculo).lower()

    @property
    def cpf_do_responsavel(self):
        from processo_seletivo.requerimentos.domain.rotulos import legivel

        return legivel("responsavel_cpf", self.requerimento.responsavel_cpf)

    @property
    def codigo_do_envio(self):
        from processo_seletivo.requerimentos.application.documento_da_pessoa import (
            codigo_do_envio,
        )

        return codigo_do_envio(self.requerimento)

    @property
    def obrigatorio(self):
        return self.item.situacao == dominio.OBRIGATORIO

    @property
    def recebido_no_local(self):
        """Conforme por quem o recebeu em mãos, sem arquivo (217, FR-12062)."""
        return self.estado == nomes.ITEM_CONFORME and self.conferencia.recebido_pessoalmente

    @property
    def condicao(self):
        """A condição de exigência publicada na versão da lista, ou `None` (131, FR-4459).

        Lida do requisito que a leitura já trouxe da versão do item, sem consulta nova (SC-1377), e
        nunca copiada para a conferência (D-007).
        """
        # **Respondida pelo GPS, a condição deixa de ser pergunta** (242, FR-14460): para o menor, o
        # documento é obrigatório como os outros, e não admite "não se aplica".
        if self.e_a_assinatura:
            return None
        return condicao_de(self.requisito)

    @property
    def condicional(self):
        return self.condicao is not None

    @property
    def admite_nao_se_aplica(self):
        return dominio.admite_nao_se_aplica(self.item.situacao, condicional=self.condicional)

    @property
    def sem_condicao_publicada(self):
        """O *"não se aplica"* gravado antes da `131` em obrigatório incondicional (FR-4478)."""
        return self.obrigatorio and self.estado == nomes.ITEM_NAO_SE_APLICA and not self.condicional

    @property
    def vigente(self):
        return dominio.vigente(self.apresentacoes)

    @property
    def conferencia(self):
        return dominio.vigente(self.conferencias)

    @property
    def aproveitada(self):
        """A referência vigente, dita para gente: de onde veio o arquivo, e quando chegou."""
        vigente = self.vigente
        if vigente is None or vigente.arquivo:
            return None
        if vigente.documento_da_inscricao_id is not None:
            return {"de": "inscricao", "em": vigente.documento_da_inscricao.uploaded_at}
        origem = vigente.apresentacao_de_origem
        return {"de": "chamada", "em": origem.apresentado_em, "origem": origem}

    @property
    def apresentado_pela_pessoa(self):
        """A pessoa enviou algum arquivo deste item **nesta chamada** (152, R-003, D-011).

        Qualquer versão conta, e não só a vigente. O aproveitamento grava apresentação sem arquivo —
        da inscrição ou de uma chamada anterior —, feita pelo sistema ao convocar: não é resposta da
        pessoa à convocação, e contá-la faria o atalho aparecer para quem nunca respondeu.
        """
        return any(apresentacao.arquivo for apresentacao in self.apresentacoes)

    @property
    def exigencia_mudou(self):
        """A versão da exigência mudou desde a apresentação de origem (FR-3621)."""
        aproveitada = self.aproveitada
        if not aproveitada or aproveitada["de"] != "chamada":
            return False
        return aproveitada["origem"].item.versao_id != self.item.versao_id


@dataclass
class LeituraDocumental:
    itens: list = field(default_factory=list)
    #: O requerimento assinado de quem é maior (242, FR-14460): gravado na lista, e fora de toda
    #: leitura. Guardado aqui só para a conta da lista completa não acusar falta.
    dispensados: list = field(default_factory=list)
    estado: str = nomes.DOCUMENTOS_SEM_EXIGENCIA
    chamada_id: object = None
    #: O portal recebe os documentos desta chamada (217, FR-12051). **Exigir não é receber
    #: arquivo**: a lista é a mesma, e quem a lê pergunta aqui antes de dizer *"falta enviar"*.
    recebe_arquivo: bool = True

    @property
    def pedidos(self):
        return [lido for lido in self.itens if lido.item.situacao != dominio.NAO_SE_APLICA]

    @property
    def recebimento(self):
        """A última conferência do recebimento pessoal, ou `None` sem registro (217, FR-12062)."""
        registros = [
            lido.conferencia
            for lido in self.pedidos
            if lido.conferencia is not None and lido.conferencia.recebido_pessoalmente
        ]
        return max(registros, key=lambda c: (c.conferido_em, str(c.id))) if registros else None

    @property
    def falta_receber(self):
        """Os exigidos de todos que ninguém registrou."""
        return [
            lido
            for lido in self.pedidos
            if lido.obrigatorio and not lido.condicional and lido.estado == nomes.ITEM_A_APRESENTAR
        ]

    @property
    def entrega_registrada(self):
        """A comissão registrou tudo o que é de todos, e nada ficou por levar (217, FR-12065)."""
        return (
            self.recebimento is not None
            and not self.falta_receber
            and not any(lido.estado == nomes.ITEM_PENDENTE for lido in self.pedidos)
        )

    @property
    def ha_devolvido(self):
        """A comissão recusou um arquivo que chegou: nem tudo o que se enviou continua valendo."""
        return any(
            lido.estado == nomes.ITEM_PENDENTE and lido.vigente is not None for lido in self.pedidos
        )

    @property
    def a_receber(self):
        """O que se entrega no local: o que o formulário lista (217, FR-12060).

        O aproveitado da inscrição se confere pelo arquivo (FR-12058) e fica fora — **menos o que a
        comissão recusou**: a pessoa leva outro, e só por aqui dá para dizer que ele chegou.
        """
        return [
            lido
            for lido in self.pedidos
            if not lido.apresentacoes
            or lido.estado == nomes.ITEM_PENDENTE
            or lido.recebido_no_local
        ]

    @property
    def assinatura(self):
        """O documento da assinatura que esta pessoa deve, ou `None` (242)."""
        return next((lido for lido in self.pedidos if lido.e_a_assinatura), None)

    @property
    def falta_a_assinatura(self):
        return self.assinatura is not None and self.assinatura.estado != nomes.ITEM_CONFORME

    @property
    def pendencias_para_incluir(self):
        if not self.recebe_arquivo:
            # O que se entrega fora do portal não espera conferência (217, FR-12053): só impede o
            # que alguém registrou que faltou.
            return [
                lido
                for lido in self.pedidos
                if lido.obrigatorio
                and (
                    lido.estado == nomes.ITEM_PENDENTE
                    # A assinatura do responsável segura o aceite em qualquer forma de atender (242,
                    # FR-14463): sem registro, ninguém sabe se ela existe.
                    or (lido.e_a_assinatura and lido.estado != nomes.ITEM_CONFORME)
                )
            ]
        return [
            lido
            for lido in self.pedidos
            if dominio.impede_incluir(lido.item.situacao, lido.estado, condicional=lido.condicional)
        ]

    @property
    def inaplicabilidades(self):
        """Os obrigatórios condicionais considerados não aplicáveis: o que o aceite mostra (131)."""
        return [
            lido
            for lido in self.pedidos
            if lido.obrigatorio and lido.condicional and lido.estado == nomes.ITEM_NAO_SE_APLICA
        ]

    @property
    def assinatura_das_inaplicabilidades(self):
        """O que a confirmação do aceite leva, e o que o comando confere (131, FR-4468)."""
        from processo_seletivo.convocacao.domain.alcance import assinatura_das_inaplicabilidades

        return assinatura_das_inaplicabilidades(
            chamada_id=self.chamada_id,
            conferencias=[lido.conferencia.id for lido in self.inaplicabilidades],
        )

    @property
    def facultativos_sem_conferencia(self):
        return [
            lido
            for lido in self.pedidos
            if dominio.adverte_sem_impedir(lido.item.situacao, lido.estado)
        ]

    def contar(self, estado):
        return sum(1 for lido in self.pedidos if lido.estado == estado)

    @property
    def contagens(self):
        return {
            "recebidos": self.contar(nomes.ITEM_RECEBIDO),
            "complementados": self.contar(nomes.ITEM_COMPLEMENTADO),
            "pendentes": self.contar(nomes.ITEM_PENDENTE),
            # **Separados** (131, FR-4466): somados, *"3 de 4 conferidos"* dizia o mesmo de três
            # conformes e de três afastados, e o aceite se apoiava nessa leitura.
            "conformes": self.contar(nomes.ITEM_CONFORME),
            "nao_se_aplica": self.contar(nomes.ITEM_NAO_SE_APLICA),
            "a_apresentar": self.contar(nomes.ITEM_A_APRESENTAR),
            "obrigatorios": sum(1 for lido in self.pedidos if lido.obrigatorio),
            "total": len(self.pedidos),
        }

    @property
    def houve_apresentacao(self):
        """A pessoa apresentou ao menos um documento nesta chamada (152, FR-5800, FR-5809)."""
        return any(lido.apresentado_pela_pessoa for lido in self.pedidos)

    @property
    def aguardando_conferencia(self):
        """O que chegou e a comissão ainda não viu (152, FR-5802): o indeferimento o deixa sem
        conferir, e o formulário o diz."""
        return [
            lido
            for lido in self.pedidos
            if lido.estado in (nomes.ITEM_RECEBIDO, nomes.ITEM_COMPLEMENTADO)
        ]

    def motivos_do_atalho(self, *, prazo_decorrido, respondeu=None):
        """Os documentos que fazem o atalho do indeferimento aparecer (152, FR-5800, D-001, D-011).

        **O que a pessoa deixou de cumprir, e não o que impede o aceite.** A lista do aceite inclui
        o que ainda está no prazo e o que espera a comissão; o fundamento do indeferimento é
        mostrado à pessoa, e não pode dizer que ela não atendeu o que ainda podia atender, ou o que
        ninguém leu. Ficam:

        - o obrigatório conferido como pendente, com o motivo da comissão;
        - o obrigatório nunca apresentado, com o vencimento decorrido, **se a pessoa apresentou
          algum documento**. Sem nenhum, ela não respondeu à convocação, e o desfecho que descreve
          isso é o não atendimento (FR-5809).

        **Só obrigatório**, pela leitura da R-002: o facultativo não decide desfecho nenhum
        (FR-3592 da `115`), e indeferir por ele seria fundamento sem regra.

        `respondeu` é o da situação da resposta (211, FR-11524): quem enviou só o Requerimento de
        Matrícula também respondeu, e deixou os documentos por apresentar.
        """
        if respondeu is None:
            respondeu = self.houve_apresentacao
        # Fora do portal, "não apresentado" seria falso: ninguém viu a entrega (217, FR-12057).
        apresentou = prazo_decorrido and respondeu and self.recebe_arquivo
        return [
            lido
            for lido in self.pedidos
            if lido.obrigatorio
            and (
                lido.estado == nomes.ITEM_PENDENTE
                or (apresentou and lido.estado == nomes.ITEM_A_APRESENTAR)
            )
        ]

    def fundamento_do_atalho(self, *, prazo_decorrido, respondeu=None, falta_requerimento=False):
        """O fundamento pré-redigido do atalho: só o que o fez aparecer (152, FR-5801)."""
        motivos = self.motivos_do_atalho(prazo_decorrido=prazo_decorrido, respondeu=respondeu)
        return dominio.fundamento_do_atalho(
            [
                (lido.nome, getattr(lido.conferencia, "motivo", "") or "")
                for lido in motivos
                if lido.estado == nomes.ITEM_PENDENTE
            ],
            [lido.nome for lido in motivos if lido.estado == nomes.ITEM_A_APRESENTAR],
            falta_requerimento=falta_requerimento,
        )

    def fundamento_do_indeferimento(self):
        # O motivo do *"não se aplica"* sem condição publicada não é pendência da pessoa: é a
        # conferência que precisa ser refeita (131, FR-4478), e o fundamento não o cita.
        pendentes = [
            (
                lido.nome,
                ""
                if lido.sem_condicao_publicada
                else getattr(lido.conferencia, "motivo", "") or "",
            )
            for lido in self.pendencias_para_incluir
        ]
        return dominio.fundamento_das_pendencias(pendentes)


def _que_valem(apresentacoes, conferencias, requerimento):
    """O que se fez depois do último envio: a assinatura do anterior não assina este (242, EC-4)."""
    return (
        assinatura.que_valem(apresentacoes, requerimento, instante="apresentado_em"),
        assinatura.que_valem(conferencias, requerimento, instante="conferido_em"),
    )


def _quem_responde(inscricoes):
    """`f(inscricao_id) -> (papel, requerimento enviado)`, em duas consultas (242, FR-14460).

    O enviado mais recente, e não o vigente: um rascunho de atualização do legado não esconde o que
    a pessoa declarou. A data é a da inscrição, que veio do cadastro.
    """
    from django.utils import timezone

    from processo_seletivo.inscricoes.models import Inscricao
    from processo_seletivo.requerimentos.domain.nomes import ENVIADO
    from processo_seletivo.requerimentos.models import RequerimentoDeMatricula

    enviados = {}
    for requerimento in RequerimentoDeMatricula.objects.filter(
        inscricao_id__in=inscricoes, status=ENVIADO
    ).order_by("-enviado_em", "-created_at"):
        enviados.setdefault(requerimento.inscricao_id, requerimento)
    nascimentos = dict(
        Inscricao.objects.filter(id__in=inscricoes).values_list("id", "data_nascimento")
    )
    hoje = timezone.localdate()

    def responde(inscricao_id):
        enviado = enviados.get(inscricao_id)
        return (
            assinatura.papel(enviado, nascimento=nascimentos.get(inscricao_id), hoje=hoje),
            enviado,
        )

    return responde


def do_item_para_a_pessoa(item):
    """`(papel, requerimento, apresentações, conferências)` do item, como a leitura os vê (242).

    Para os comandos, que leem um item só e sob trava: a regra é a mesma da tela, ou o formulário
    velho faria o que ela já não oferece.
    """
    apresentacoes = list(item.apresentacoes.order_by("numero"))
    conferencias = list(item.conferencias.order_by("conferido_em", "id"))
    if not e_a_assinatura_do_responsavel(requisito_do_item(item)):
        return None, None, apresentacoes, conferencias
    papel, requerimento = _quem_responde({item.inscricao_id})(item.inscricao_id)
    if papel is not None:
        apresentacoes, conferencias = _que_valem(apresentacoes, conferencias, requerimento)
    return papel, requerimento, apresentacoes, conferencias


def recebe_arquivo(versao, perfil_id):
    """Se o portal recebe os documentos da convocação deste Perfil, nesta versão (217, FR-12051)."""
    return forma_declarada(versao.content, perfil_id) not in ATENDEM_FORA_DO_PORTAL


def leituras_por_chamada(raizes, *, decididas=frozenset()):
    """A leitura de várias chamadas em consultas de número fixo — a condução não consulta por linha.

    `decididas` são os ids das raízes cuja convocação vigente tem desfecho.

    **A versão por `prefetch`, e não por junção**: as dezenas de chamadas de um recorte citam a
    mesma versão, e a junção trazia o conteúdo inteiro do Edital — o maior campo do sistema — uma
    vez por item (revisão do #369). O `prefetch` o traz uma vez por versão.
    """
    raizes = list(raizes)
    if not raizes:
        return {}
    itens = list(
        ItemDaListaDaConvocacao.objects.filter(chamada__in=raizes)
        .prefetch_related(
            "versao",
            "apresentacoes__documento_da_inscricao",
            "apresentacoes__apresentacao_de_origem__item",
            "conferencias",
        )
        .order_by("gravada_em", "id")
    )
    por_chamada = {raiz.id: [] for raiz in raizes}
    dispensados = {raiz.id: [] for raiz in raizes}
    requisitos_da_versao = {}
    responde = None
    for item in itens:
        if item.versao_id not in requisitos_da_versao:
            requisitos_da_versao[item.versao_id] = {
                str(r.get("id")): r for r in (item.versao.content.get("documentRequirements") or [])
            }
        requisitos = requisitos_da_versao[item.versao_id]
        requisito = requisitos.get(str(item.requisito_id)) or {"id": str(item.requisito_id)}
        apresentacoes = sorted(item.apresentacoes.all(), key=lambda a: a.numero)
        conferencias = sorted(item.conferencias.all(), key=lambda c: (c.conferido_em, str(c.id)))
        papel, requerimento, superada = None, None, False
        if e_a_assinatura_do_responsavel(requisito):
            # Uma leitura só, e só quando alguma versão exige a assinatura (242, FR-14460).
            if responde is None:
                responde = _quem_responde({raiz.inscricao_id for raiz in raizes})
            papel, requerimento = responde(item.inscricao_id)
            if papel is not None or requerimento is not None:
                antes = len(apresentacoes) + len(conferencias)
                apresentacoes, conferencias = _que_valem(apresentacoes, conferencias, requerimento)
                superada = len(apresentacoes) + len(conferencias) < antes
        # A versão julgada de cada conferência já está nas apresentações lidas: a página dos
        # documentos diz "versão N" em cada uma, e sem isto pagava uma consulta por conferência.
        por_id = {apresentacao.id: apresentacao for apresentacao in apresentacoes}
        for conferencia in conferencias:
            if conferencia.apresentacao_id in por_id:
                conferencia.apresentacao = por_id[conferencia.apresentacao_id]
        (dispensados if papel == assinatura.DISPENSADO else por_chamada)[item.chamada_id].append(
            ItemLido(
                papel=papel,
                requerimento=requerimento,
                assinatura_superada=superada,
                item=item,
                requisito=requisito,
                estado=dominio.estado_do_item(apresentacoes, conferencias),
                apresentacoes=apresentacoes,
                conferencias=conferencias,
                modelo=modelo_do_requisito(item.versao.content, requisito),
            )
        )
    # A forma de atender sai da versão que os itens já trouxeram: sem item, não há o que receber.
    recebe = {raiz.id: True for raiz in raizes}
    perfis = {raiz.id: raiz.perfil_id for raiz in raizes}
    for item in itens:
        recebe[item.chamada_id] = recebe_arquivo(item.versao, perfis[item.chamada_id])
    leituras = {}
    for raiz in raizes:
        lidos = sorted(por_chamada[raiz.id], key=lambda lido: lido.requisito.get("order", 0))
        # O *"não se aplica"* sem condição publicada não deixa a convocação pronta para decidir: o
        # aceite o recusa (131, FR-4470), e a condução precisa dizer que há o que refazer.
        estado = dominio.estado_da_convocacao(
            [
                (lido.item, nomes.ITEM_PENDENTE if lido.sem_condicao_publicada else lido.estado)
                for lido in lidos
            ],
            decidida=raiz.id in decididas,
            recebe_arquivo=recebe[raiz.id],
        )
        leituras[raiz.id] = LeituraDocumental(
            itens=lidos,
            estado=estado,
            chamada_id=raiz.id,
            recebe_arquivo=recebe[raiz.id],
            dispensados=dispensados[raiz.id],
        )
        if (
            estado == nomes.DOCUMENTOS_FORA_DO_PORTAL
            and leituras[raiz.id].recebimento is not None
            and not leituras[raiz.id].falta_receber
        ):
            # Recebido o que é de todos: o condicional que ninguém marcou não é espera de ninguém.
            leituras[raiz.id].estado = nomes.DOCUMENTOS_PRONTA
    return leituras


@uma_vez
def leitura_da_chamada(convocacao, *, decidida=False):
    raiz = raiz_da_chamada(convocacao)
    decididas = {raiz.id} if decidida else frozenset()
    return leituras_por_chamada([raiz], decididas=decididas)[raiz.id]


def fonte_do_arquivo(apresentacao):
    """Quem guarda o arquivo desta apresentação: ela mesma, o documento da inscrição ou a origem.

    Um passo só, porque a referência nunca aponta outra referência (FR-3619). Os três têm `arquivo`,
    `nome_original` e `content_hash`, que é o que a entrega e a reconferência leem.
    """
    if apresentacao.arquivo:
        return apresentacao
    if apresentacao.documento_da_inscricao_id is not None:
        return apresentacao.documento_da_inscricao
    return apresentacao.apresentacao_de_origem


def item_da_chamada(item_id, *, inscricao_id=None):
    filtros = {"pk": item_id}
    if inscricao_id is not None:
        filtros["inscricao_id"] = inscricao_id
    return (
        ItemDaListaDaConvocacao.objects.select_related("chamada", "inscricao", "versao")
        .filter(**filtros)
        .first()
    )


# ---------------------------------------------------------------------------
# A apresentação, pelo portal
# ---------------------------------------------------------------------------


@dataclass
class Apresentada:
    apresentacao: object
    ja_recebido: bool = False


def apresentar(*, identidade, inscricao_id, item_id, arquivo, nome_original, correlation_id):
    """O titular apresenta um arquivo para um item da lista (FR-3577 a FR-3583).

    **Trava a inscrição, e não o que é append-only** (`tests/guardiao_de_travas.py`): é a linha que
    serializa dois envios do mesmo item, e a conferência e o desfecho travam a mesma linha.
    """
    from processo_seletivo.auditoria.application import record_event
    from processo_seletivo.convocacao.application.selectors import visivel_ao_candidato
    from processo_seletivo.inscricoes.application.rascunho import ator_do_candidato
    from processo_seletivo.inscricoes.domain.titularidade import exigir_titularidade
    from processo_seletivo.inscricoes.models import Inscricao
    from processo_seletivo.inscricoes.storage import ArmazenamentoPrivado
    from processo_seletivo.processos.domain.finalizacao import ensure_processo_accepts_changes
    from processo_seletivo.shared.application.commands import command_context
    from processo_seletivo.shared.arquivos import aceitar, resumo

    with command_context() as agora:
        inscricao = (
            Inscricao.objects.select_for_update()
            .select_related("edital")
            .filter(pk=inscricao_id)
            .first()
        )
        if inscricao is None:
            raise nao_encontrado()
        exigir_titularidade(inscricao, identidade)
        item = item_da_chamada(item_id, inscricao_id=inscricao.id)
        if item is None or item.situacao == ItemDaListaDaConvocacao.Situacao.NAO_SE_APLICA:
            raise nao_encontrado()
        vigente = vigente_da_chamada(item.chamada)
        # **A convocação que ninguém publicou não existe para o candidato** (125, FR-3985), e a
        # recusa é a do item inexistente, antes de qualquer outra: uma recusa própria, ou a do
        # Processo encerrado, diria que a convocação existe. A tela já não oferece o envio; esta é a
        # regra no comando, para o formulário velho e para o endereço digitado.
        if not visivel_ao_candidato(vigente):
            raise nao_encontrado()
        # **O mesmo estado do Processo que a conferência e o desfecho exigem**: receber o que
        # ninguém mais pode conferir diria "a comissão vai conferir" de algo que não será.
        ensure_processo_accepts_changes(inscricao.edital.processo)
        # Sob a trava da Inscrição, a mesma da renúncia: as duas não se cruzam (208, FR-11233).
        from processo_seletivo.convocacao.application.renuncia import recusar_envio

        recusar_envio(inscricao.id)
        # **O que se entrega fora daqui não se recebe aqui** (217, FR-12051): a tela não oferece o
        # envio, e isto é para a requisição antiga e para o endereço digitado.
        if not recebe_arquivo(item.versao, item.chamada.perfil_id):
            raise DomainError(
                nomes.DOCUMENTO_NAO_E_ENVIADO_PELO_PORTAL,
                "Este documento não é enviado pelo portal. Veja na sua convocação onde e até "
                "quando apresentá-lo.",
                409,
            )
        papel, requerimento, apresentacoes, conferencias = do_item_para_a_pessoa(item)
        if papel == assinatura.DISPENSADO:
            raise nao_encontrado()
        if papel is not None and requerimento is None:
            raise DomainError(
                assinatura.SEM_REQUERIMENTO,
                "Envie antes o Requerimento de Matrícula: é ele que o responsável assina.",
                409,
            )
        julgado = dominio.estado_do_item(apresentacoes, conferencias)
        if julgado in dominio.ATENDIDOS:
            # A regra é do comando, e não só da tela (Princípio IV): um formulário velho reenviado
            # desfaria em silêncio a conferência que deixou a convocação pronta para decidir.
            raise DomainError(
                nomes.DOCUMENTO_JA_CONFERIDO,
                "Este documento já foi conferido pela comissão, e não recebe outro arquivo.",
                409,
            )
        if not em_aberto(vigente):
            raise DomainError(
                nomes.CHAMADA_FECHADA,
                "Esta convocação já tem resultado registrado, e não recebe mais documentos.",
                409,
            )
        if prazo_decorrido(vigente, agora=agora):
            raise DomainError(
                nomes.PRAZO_DA_CONVOCACAO_DECORRIDO,
                frase_do_prazo_decorrido(vigente),
                409,
            )
        limite = _limite()
        aceitar(arquivo, nome_original=nome_original, limite_em_bytes=limite)
        calculado = resumo(arquivo)
        anterior = apresentacoes[-1] if apresentacoes else None
        if anterior is not None and anterior.content_hash == calculado:
            # O mesmo arquivo de novo — o duplo clique, ou a requisição repetida (FR-3581). Não é
            # versão nova: é o que já foi recebido.
            return Apresentada(anterior, ja_recebido=True)
        numero = (item.apresentacoes.aggregate(maior=Max("numero"))["maior"] or 0) + 1
        apresentacao = ApresentacaoDeDocumento(
            item=item,
            numero=numero,
            nome_original=(nome_original or "documento.pdf")[:255],
            tamanho=getattr(arquivo, "size", 0) or 0,
            content_hash=calculado,
            apresentado_por=identidade.subject,
            unidade_de_atuacao=inscricao.edital.institution_scope,
            apresentado_em=agora,
        )
        apresentacao.arquivo.save("documento.pdf", arquivo, save=False)
        caminho_novo = apresentacao.arquivo.name
        try:
            apresentacao.save()
            record_event(
                actor=ator_do_candidato(identidade, inscricao.edital),
                permission="",
                operation=APRESENTAR,
                aggregate=apresentacao,
                now=agora,
                correlation_id=correlation_id,
                # O requisito e a chamada, e **não** o nome do arquivo, que carrega dado pessoal com
                # frequência (FR-3603, como o `ANEXAR` da inscrição).
                reason=f"Apresentação {numero} do requisito {item.requisito_id} na chamada "
                f"{item.chamada_id}.",
                new_state="",
                new_revision=None,
            )
        except Exception:
            ArmazenamentoPrivado().delete(caminho_novo)
            raise
        # O comprovante de que a entrega se completou, se foi este que a completou (213, FR-11720).
        from processo_seletivo.avisos.application.recebimentos import ao_receber_documento

        ao_receber_documento(vigente, apresentacao, estado_anterior=julgado, agora=agora)
        return Apresentada(apresentacao)


def _limite():
    from django.conf import settings

    return settings.ARQUIVOS_CANDIDATOS_LIMITE_BYTES


#: **Nega a consequência automática, e não a prevê** (FR-3748 da `118`; FR-1177 da `063`).
#: *"A comissão vai decidir"* prometia uma decisão que o fim do prazo não produz, e dizia ao
#: convocado que ele não tinha mais nada a fazer; o núcleo diz quem registra o resultado e que o
#: fim do prazo, sozinho, não decide nada.
NUCLEO_DO_PRAZO_DECORRIDO = (
    "O fim do prazo não decide nada sozinho: quem registra o resultado é a comissão."
)


def frase_do_prazo_decorrido(vigente):
    """O núcleo único do prazo vencido, para documentos e requerimento (FR-3622; FR-3748 da `118`).

    **As recusas dizem só o núcleo**, e as telas o completam com o que não se envia mais e com o
    canal de atendimento. A hora é `HHhMM`, o formato único do prazo em toda tela do candidato.
    Sem vencimento o prazo não decorre (`019`), e a recaída existe só para a frase ter sujeito.
    """
    quando = vigente.vencimento
    if quando is None:
        return f"O prazo desta convocação terminou. {NUCLEO_DO_PRAZO_DECORRIDO}"
    from zoneinfo import ZoneInfo

    from django.conf import settings

    from processo_seletivo.convocacao.domain.prazo_apresentado import apresentar

    # Pela função única do prazo (121, FR-3873): a recusa e as telas dizem a data como o cartão do
    # prazo e o e-mail a dizem, no fuso das settings.
    prazo = apresentar(quando, quando, ZoneInfo(settings.TIME_ZONE))
    return f"O prazo terminou em {prazo.data_e_hora}. {NUCLEO_DO_PRAZO_DECORRIDO}"


# ---------------------------------------------------------------------------
# A conferência, pela gestão
# ---------------------------------------------------------------------------


def requisito_do_item(item):
    """O Documento Exigido que fundamentou o item, na versão da lista (FR-3572, FR-3573).

    A versão é a que o item cita, e não a vigente: uma Retificação posterior não muda o que a
    chamada pede, nem a condição de exigência (131, FR-4456).
    """
    for requisito in item.versao.content.get("documentRequirements") or []:
        if str(requisito.get("id")) == str(item.requisito_id):
            return requisito
    return {}


def _aberta_por(actor, apresentacao):
    """Se o próprio conferente abriu esta apresentação (FR-3611 da `115`; FR-4460 da `131`)."""
    from processo_seletivo.auditoria.models import RegistroAuditoria

    return RegistroAuditoria.objects.filter(
        operation=CONSULTAR_APRESENTACAO,
        aggregate_id=apresentacao.id,
        actor_subject=actor.subject,
    ).exists()


def conferir(
    *,
    actor,
    item_id,
    apresentacao_id,
    resultado,
    motivo="",
    motivo_da_substituicao="",
    idempotency_key,
    correlation_id,
):
    """Registra o juízo de quem confere sobre um item (FR-3585 a FR-3589, FR-3611).

    **Trava o Processo e depois a inscrição**, na ordem dos comandos da comissão: o desfecho trava o
    Processo, e a apresentação trava a inscrição — a conferência fica serializada com os dois.
    """
    from processo_seletivo.auditoria.application import record_event
    from processo_seletivo.comissoes.domain.autorizacao import pode_conferir_documentos
    from processo_seletivo.inscricoes.models import Inscricao
    from processo_seletivo.processos.domain.finalizacao import ensure_processo_accepts_changes
    from processo_seletivo.processos.models import ProcessoSeletivo
    from processo_seletivo.shared.application.commands import command_context
    from processo_seletivo.shared.idempotency import finish, reserve

    resultado = (resultado or "").strip()
    if resultado not in nomes.RESULTADOS_DA_CONFERENCIA:
        raise DomainError(
            nomes.RESULTADO_DA_CONFERENCIA_INVALIDO,
            "A conferência é conforme, pendente ou não se aplica, e nada mais.",
            422,
            campo="resultado",
        )
    motivo = (motivo or "").strip()
    motivo_da_substituicao = (motivo_da_substituicao or "").strip()
    with command_context() as agora:
        item = item_da_chamada(item_id)
        if item is None or actor is None:
            raise nao_encontrado()
        # **O item que o recorte excluiu não existe para a conferência** (131, FR-4464): é a recusa
        # que `apresentar` já faz, e pela mesma razão. Antes, a conferência se gravava e sumia — a
        # leitura não conta o item que a lista não pede (9ª decisão).
        if item.situacao == ItemDaListaDaConvocacao.Situacao.NAO_SE_APLICA:
            raise nao_encontrado()
        edital = item.chamada.edital
        processo = (
            ProcessoSeletivo.objects.select_for_update()
            .filter(pk=edital.processo_id, institution_scope=actor.institution_scope)
            .first()
        )
        if processo is None:
            raise nao_encontrado()
        base = pode_conferir_documentos(actor, edital, item.chamada.perfil_id)
        if base is None:
            raise nao_encontrado()
        ensure_processo_accepts_changes(processo)
        Inscricao.objects.select_for_update().filter(pk=item.inscricao_id).first()
        reserva = reserve(
            actor=actor,
            operation=CONFERIR,
            key=idempotency_key,
            payload={
                "item": str(item.id),
                "apresentacao": str(apresentacao_id or ""),
                "resultado": resultado,
            },
        )
        if reserva.response_status is not None:
            return ConferenciaDeDocumento.objects.get(pk=reserva.result_id)
        vigente = vigente_da_chamada(item.chamada)
        if not em_aberto(vigente):
            raise DomainError(
                nomes.CHAMADA_FECHADA,
                "Esta convocação já tem desfecho: a conferência dela está encerrada.",
                409,
            )
        papel, _, apresentacoes, conferencias = do_item_para_a_pessoa(item)
        if papel == assinatura.DISPENSADO:
            raise nao_encontrado()
        atual = apresentacoes[-1] if apresentacoes else None
        if atual is None and not recebe_arquivo(item.versao, item.chamada.perfil_id):
            # **Só o aproveitado da inscrição se confere por aqui** (217, FR-12058): o que se
            # entrega no balcão não tem arquivo a julgar.
            raise DomainError(
                nomes.DOCUMENTO_NAO_E_ENVIADO_PELO_PORTAL,
                "Este documento é apresentado fora do portal, e não há arquivo a conferir.",
                409,
            )
        # **Sem versão indicada, a julgada é a vigente**: uma pendência sem apresentação, sobre um
        # item que tem arquivo, faria o estado derivado ler "complementado" sem que nada tivesse
        # chegado depois dela.
        julgada = atual
        if apresentacao_id:
            julgada = next((a for a in apresentacoes if str(a.id) == str(apresentacao_id)), None)
            if julgada is None and item.apresentacoes.filter(pk=apresentacao_id).exists():
                # O arquivo existe, e deixou de valer: assinava o envio anterior (242, FR-14464).
                raise DomainError(
                    nomes.VERSAO_SUPERADA,
                    "A pessoa atualizou o Requerimento de Matrícula depois de enviar este arquivo, "
                    "e ele não vale mais. Espere o documento assinado de novo.",
                    409,
                )
            if julgada is None:
                raise nao_encontrado()
            if atual is not None and julgada.id != atual.id:
                raise DomainError(
                    nomes.VERSAO_SUPERADA,
                    "Chegou uma versão mais nova deste documento enquanto você conferia. Abra a "
                    "versão atual antes de registrar a conferência.",
                    409,
                )
        nao_se_aplica = resultado == nomes.NAO_SE_APLICA_NA_CONFERENCIA
        # **Só onde o Edital publicou a condição** (131, FR-4457). A condição é a da versão em que
        # a lista nasceu, e não a vigente: a Retificação não alcança a chamada aberta (FR-3573).
        # A do requerimento assinado, quem responde é a idade, e não quem confere (242, FR-14460).
        condicional = papel is None and condicao_de(requisito_do_item(item)) is not None
        if nao_se_aplica and not dominio.admite_nao_se_aplica(
            item.situacao, condicional=condicional
        ):
            raise DomainError(
                nomes.NAO_SE_APLICA_SEM_CONDICAO,
                "Este documento é exigido de toda pessoa a quem o Edital o pede. 'Não se aplica' "
                "só existe para documento que o Edital publicou com condição.",
                422,
                campo="resultado",
            )
        if resultado == nomes.CONFORME:
            if julgada is None:
                raise DomainError(
                    nomes.CONFORME_SEM_APRESENTACAO,
                    "Só se confere como conforme o documento que foi apresentado.",
                    422,
                )
            if not _aberta_por(actor, julgada):
                raise DomainError(
                    nomes.CONFORME_SEM_ABERTURA,
                    "Abra o documento antes de conferi-lo como conforme.",
                    409,
                )
        else:
            # **Com arquivo, o "não se aplica" também pede a abertura** (131, FR-4460, D-008): o
            # arquivo pode provar que a condição se aplica, e afastar sem olhar é decidir contra a
            # evidência que está no processo. Sem arquivo, nada a abrir.
            if nao_se_aplica and julgada is not None and not _aberta_por(actor, julgada):
                raise DomainError(
                    nomes.NAO_SE_APLICA_SEM_ABERTURA,
                    "Abra o documento antes de registrar que ele não se aplica: ele pode mostrar "
                    "que a condição se aplica.",
                    409,
                )
            if not motivo:
                raise DomainError(
                    nomes.MOTIVO_DA_CONFERENCIA_OBRIGATORIO,
                    "Diga o motivo: ele aparece para a pessoa convocada.",
                    422,
                    campo="motivo",
                )
            if not dominio.motivo_tem_conteudo(motivo):
                raise DomainError(
                    nomes.MOTIVO_SEM_CONTEUDO,
                    "Escreva o motivo com palavras: ele aparece para a pessoa convocada.",
                    422,
                    campo="motivo",
                )
        anterior = conferencias[-1] if conferencias else None
        # A substituição sobre a mesma versão pede motivo (FR-3586); a que **envolve** o "não se
        # aplica" também, haja ou não arquivo (131, FR-4462): sem versão a comparar, trocar a
        # pendência por "não se aplica" abria o aceite sem dizer por quê.
        envolve_nao_se_aplica = anterior is not None and (
            nao_se_aplica or anterior.resultado == nomes.NAO_SE_APLICA_NA_CONFERENCIA
        )
        mesma_versao = (
            anterior is not None and julgada is not None and anterior.apresentacao_id == julgada.id
        )
        if (mesma_versao or envolve_nao_se_aplica) and not motivo_da_substituicao:
            raise DomainError(
                nomes.MOTIVO_DA_SUBSTITUICAO_OBRIGATORIO,
                "Este documento já foi conferido. Para mudar a conferência, diga por quê.",
                422,
                campo="motivo_da_substituicao",
            )
        conferencia = ConferenciaDeDocumento.objects.create(
            item=item,
            apresentacao=julgada,
            hash_conferido=julgada.content_hash if julgada is not None else "",
            resultado=resultado,
            motivo=motivo,
            conferencia_anterior=anterior,
            motivo_da_substituicao=motivo_da_substituicao if anterior is not None else "",
            conferido_por=actor.subject,
            unidade_de_atuacao=actor.institution_scope,
            conferido_em=agora,
        )
        record_event(
            actor=actor,
            permission=base.permissao,
            operation=CONFERIR,
            aggregate=conferencia,
            now=agora,
            correlation_id=correlation_id,
            idempotency_key=idempotency_key,
            reason=f"Conferência {resultado} do requisito {item.requisito_id} na chamada "
            f"{item.chamada_id}.",
            new_state=resultado,
            new_revision=None,
        )
        finish(reserva, conferencia, 201)
        return conferencia
