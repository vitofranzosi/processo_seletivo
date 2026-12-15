"""A validade do processo seletivo em execução: o que se sabe dela, o que ela impede, e os atos
que a fixam (187, FR-8910 a FR-8935).

**Três peças, e nenhuma é estado** (D-003). A regra vem do conteúdo vigente do Edital; o início e as
prorrogações são registros append-only; a condição — não estruturada, aguardando o resultado, início
pendente, vigente, expirada — é derivada a cada leitura (`divulgacao/domain/validade.py`). O estado
do Edital e o do Processo não mudam: um Edital encerrado pode ter a reserva vigente, e um expirado
pode ter atos pendentes.

**A trava é a do Processo** (FR-8926, T-008). Todo ato da comissão — convocar, acrescentar vaga,
registrar o início, prorrogar — passa por `comando_de_comissao`, que trava o Processo: a convocação
e a prorrogação do mesmo Edital nunca correm em paralelo, e a conferência lê a validade depois da
trava.
"""

from __future__ import annotations

from dataclasses import dataclass

from django.db import IntegrityError

from processo_seletivo.divulgacao.domain import validade as conta
from processo_seletivo.divulgacao.models import (
    InicioDaValidade,
    ProrrogacaoDaValidade,
    PublicacaoResultado,
)
from processo_seletivo.editais.domain import validade as regra_da_validade
from processo_seletivo.processos.models import Edital
from processo_seletivo.shared.api.problems import DomainError

VALIDADE_EXPIRADA = "validade_expirada"
INICIO_NAO_REGISTRADO = "inicio_da_validade_nao_registrado"
PUBLICACAO = "PUBLICACAO"
ATO_EXTERNO = "ATO_EXTERNO"

REGISTRAR_INICIO = "REGISTRAR_INICIO_DA_VALIDADE"
CORRIGIR_INICIO = "CORRIGIR_INICIO_DA_VALIDADE"
PRORROGAR = "PRORROGAR_VALIDADE"
ATO_DO_INICIO = "validade:inicio"
ATO_DA_PRORROGACAO = "validade:prorrogar"


@dataclass(frozen=True)
class Leitura:
    """A situação derivada, com os registros que a fundamentam, para as telas."""

    situacao: conta.Situacao
    registro_do_inicio: InicioDaValidade | None
    prorrogacoes: tuple
    cancelado: bool = False

    @property
    def condicao(self):
        return self.situacao.condicao


def _regra_vigente(edital, instante):
    """A regra do conteúdo vigente no instante, ou `None` — Edital sem versão não tem validade."""
    from processo_seletivo.publicacoes.application.selectors import effective_version

    try:
        versao = effective_version(edital_id=edital.id, at=instante)
    except DomainError:
        return None, None
    regra = (versao.content or {}).get("validity")
    return (regra if isinstance(regra, dict) else None), versao


def regra_vigente(edital, instante):
    """Só a regra do conteúdo vigente, numa consulta — para quem lê vários Editais (T-011).

    A confirmação de encerrar o Processo lê todos os Editais finais dele, e reler a versão inteira
    de cada um custava duas consultas a mais por Edital. Aqui é uma, e ela basta para saber se há o
    que dizer: sem regra, nada mais se lê.
    """
    from processo_seletivo.publicacoes.models_retificacao import VersaoConsolidada

    regra = (
        VersaoConsolidada.objects.filter(edital=edital, valid_from__lte=instante)
        .order_by("-valid_from", "-materialized_at")
        .values_list("content__validity", flat=True)
        .first()
    )
    return regra if isinstance(regra, dict) else None


def inicio_vigente(edital, ate=None):
    """O registro do início sem sucessora, ou `None` — no instante `ate`, quando dado (FR-8957).

    No instante, vigente é o registro que já existia e cuja sucessora ainda não existia: o
    relatório emitido sobre um instante não pode citar o início que só foi corrigido depois dele.
    """
    consulta = InicioDaValidade.objects.filter(edital=edital)
    if ate is None:
        consulta = consulta.filter(sucessoras__isnull=True)
    else:
        consulta = consulta.filter(registrado_em__lte=ate).exclude(
            sucessoras__registrado_em__lte=ate
        )
    return consulta.select_related("publicacao").order_by("-registrado_em").first()


#: O que as leituras não usam da prorrogação: o PDF e os bytes publicados saem pela rota do
#: documento. Carregá-los em toda leitura levaria megabytes à Lista e à Agenda.
_PESADOS = ("documento", "conteudo_publico")


def _prorrogacoes(edital, ate=None):
    consulta = ProrrogacaoDaValidade.objects.filter(edital=edital)
    if ate is not None:
        consulta = consulta.filter(publicado_em__lte=ate)
    return tuple(consulta.defer(*_PESADOS).order_by("numero"))


def _ha_definitiva(
    edital, *, marco_id=None, lista_id=None, perfil_id=None, recorte=False, ate=None
):
    """Há publicação definitiva — no Edital, ou no recorte pedido (D-004).

    A definitiva não regride a preliminar (`publicabilidade.natureza_regride`), e por isso "existe
    definitiva na cadeia" é o mesmo que "a vigente é definitiva": uma consulta, sem subir cadeia.
    """
    consulta = PublicacaoResultado.objects.filter(edital=edital, natureza="DEFINITIVA")
    if ate is not None:
        consulta = consulta.filter(publicado_em__lte=ate)
    if recorte:
        if perfil_id is not None and marco_id is None:
            consulta = consulta.filter(perfil_id=perfil_id)
        else:
            consulta = consulta.filter(marco_id=marco_id, lista_id=lista_id)
    return consulta.exists()


def situacao_da_validade(edital, agora=None):
    """A `Leitura` da validade do Edital no instante (FR-8917)."""
    from django.utils import timezone

    agora = agora or timezone.now()
    cancelado = edital.status == Edital.Status.CANCELADO
    regra, _versao = _regra_vigente(edital, agora)
    if regra is None:
        return Leitura(
            situacao=conta.condicao(
                regra=None, inicio=None, usadas=0, ha_definitiva=False, agora=agora
            ),
            registro_do_inicio=None,
            prorrogacoes=(),
            cancelado=cancelado,
        )
    # Os registros do instante, e não os de hoje (FR-8957): `agora` é o instante de referência de
    # quem lê, e o relatório emitido sobre ele não pode citar o que veio depois.
    registro = inicio_vigente(edital, ate=agora)
    prorrogacoes = _prorrogacoes(edital, ate=agora) if registro is not None else ()
    situacao = conta.condicao(
        regra=regra,
        inicio=registro.data_do_inicio if registro is not None else None,
        usadas=len(prorrogacoes),
        ha_definitiva=registro is not None or _ha_definitiva(edital, ate=agora),
        agora=agora,
    )
    return Leitura(
        situacao=situacao,
        registro_do_inicio=registro,
        prorrogacoes=prorrogacoes,
        cancelado=cancelado,
    )


def frase_do_termino(situacao):
    return f"{situacao.termino:%d/%m/%Y}" if situacao.termino else ""


def exigir_validade_para_provimento(
    edital, *, instante, marco_id=None, lista_id=None, perfil_id=None
):
    """Recusa o ato novo de provimento fora da validade (FR-8922, FR-8923, D-004).

    **Chamada depois da trava do Processo**, com o instante do próprio ato — o da chamada externa é
    a data do ato externo, porque o que se registra é história (FR-8922). Sem regra estruturada,
    nada: o comportamento de antes desta feature, sem afirmar validade ilimitada (FR-8927).
    """
    if edital.status == Edital.Status.CANCELADO:
        return
    regra, _versao = _regra_vigente(edital, instante)
    if regra is None:
        return
    registro = inicio_vigente(edital)
    if registro is None:
        # **As definitivas que existiam no instante do ato** (code review de 15/12): a chamada
        # externa feita antes do resultado definitivo, e registrada depois dele, não é julgada por
        # um fato posterior a ela. Para os atos de agora, `instante` é agora, e nada muda.
        if _ha_definitiva(
            edital,
            marco_id=marco_id,
            lista_id=lista_id,
            perfil_id=perfil_id,
            recorte=True,
            ate=instante,
        ):
            raise DomainError(
                INICIO_NAO_REGISTRADO,
                "O resultado definitivo deste recorte já foi publicado, e o Edital declara prazo "
                "de validade. Registre o início da validade antes de convocar ou acrescentar "
                "vaga.",
                409,
            )
        return
    usadas = ProrrogacaoDaValidade.objects.filter(edital=edital).count()
    termino = conta.termino(registro.data_do_inicio, regra, usadas)
    if instante > conta.fim_do_dia(termino):
        raise DomainError(
            VALIDADE_EXPIRADA,
            f"A validade deste processo seletivo terminou em {termino:%d/%m/%Y} "
            f"(início em {registro.data_do_inicio:%d/%m/%Y}). Nenhuma convocação nova nem "
            "acréscimo de vaga pode ser feito. As convocações anteriores seguem o prazo de cada "
            "chamada.",
            409,
        )


# ---- o início -------------------------------------------------------------------------------


def publicacoes_definitivas(edital):
    """As definitivas vigentes do Edital, com a data de cada uma — as candidatas a fundamento."""
    return list(
        PublicacaoResultado.objects.filter(
            edital=edital, natureza="DEFINITIVA", sucessoras__isnull=True
        ).order_by("-publicado_em", "id")
    )


def opcoes_do_inicio(publicacoes, regra):
    """Cada definitiva como a conferência do início a mostra (FR-8912, FR-8914).

    O recorte — Perfil e lista — vem do cabeçalho congelado na própria publicação, que é o que ela
    disse ao público; o início e o término que resultariam dela vêm da mesma conta que o registro
    usa. A pessoa vê, antes de confirmar, o que a escolha produz.
    """
    import json

    from django.utils import timezone

    from processo_seletivo.divulgacao.domain.conteudo import nome_da_lista

    opcoes = []
    for publicacao in publicacoes:
        try:
            cabecalho = json.loads(bytes(publicacao.conteudo_publico)).get("cabecalho") or {}
        except (TypeError, ValueError):
            cabecalho = {}
        inicio = conta.data_institucional(publicacao.publicado_em)
        termino = conta.termino(inicio, regra, 0) if regra else None
        opcoes.append(
            {
                "publicacao": publicacao,
                "perfil": cabecalho.get("perfil") or "",
                "lista": nome_da_lista(cabecalho),
                "inicio": inicio,
                "termino": termino,
                # A consequência quando o término já passou (FR-8914): nasceria expirada.
                "expiraria": termino is not None
                and termino < conta.data_institucional(timezone.now()),
            }
        )
    return opcoes


def sugestao(publicacoes):
    """A sugestão, e por quê (FR-8912): a mais recente, que completa o resultado final."""
    return publicacoes[0] if publicacoes else None


def _fundamento(edital, *, fundamento, publicacao_id, ato_externo, agora):
    """`(publicação, identificação, referência, data)` conferidos (FR-8911 a FR-8913)."""
    definitivas = publicacoes_definitivas(edital)
    if not definitivas:
        raise DomainError(
            "sem_resultado_definitivo",
            "Nenhum resultado definitivo foi publicado: a validade ainda não começou a contar.",
            409,
        )
    if fundamento == PUBLICACAO:
        escolhida = next((p for p in definitivas if str(p.id) == str(publicacao_id)), None)
        if escolhida is None:
            raise DomainError(
                "fundamento_invalido",
                "Escolha um dos resultados definitivos publicados deste Edital.",
                422,
                campo="publicacao",
            )
        return escolhida, "", "", conta.data_institucional(escolhida.publicado_em)
    if fundamento == ATO_EXTERNO:
        ato_externo = ato_externo or {}
        identificacao = str(ato_externo.get("identificacao") or "").strip()
        referencia = str(ato_externo.get("referencia") or "").strip()
        data = ato_externo.get("data")
        if not identificacao or not referencia or data is None:
            raise DomainError(
                "fundamento_invalido",
                "Informe a identificação, a data e a referência do ato externo.",
                422,
                campo="ato_externo",
            )
        primeira = min(conta.data_institucional(p.publicado_em) for p in definitivas)
        if data > conta.data_institucional(agora) or data < primeira:
            raise DomainError(
                "data_do_fundamento_fora_do_intervalo",
                f"A data do ato externo precisa estar entre {primeira:%d/%m/%Y}, a do primeiro "
                "resultado definitivo, e hoje.",
                422,
                campo="ato_externo",
            )
        return None, identificacao, referencia, data
    raise DomainError(
        "fundamento_invalido", "Escolha o fundamento do início.", 422, campo="fundamento"
    )


def registrar_inicio(
    *,
    actor,
    processo_id,
    edital_id,
    fundamento,
    publicacao_id=None,
    ato_externo=None,
    motivo="",
    idempotency_key,
    correlation_id="",
    corrigir=False,
):
    """Registra — ou corrige — o início da validade (FR-8910 a FR-8916).

    **Registro, e não homologação** (UX-1104): reconhece um fato que já é público, e não compõe
    documento (D-011). A correção é sucessão, com motivo, enquanto não houver prorrogação nem a
    validade tiver expirado (D-010).
    """
    from processo_seletivo.avaliacoes.application.trilha import auditar
    from processo_seletivo.comissoes.application import comando_de_comissao
    from processo_seletivo.convocacao.application.convocar import _edital_do_processo

    payload = {
        "edital": str(edital_id),
        "fundamento": fundamento,
        "publicacao": str(publicacao_id or ""),
        "atoExterno": {
            chave: str(valor) for chave, valor in (ato_externo or {}).items() if valor is not None
        },
        "motivo": (motivo or "").strip(),
        "corrigir": bool(corrigir),
    }
    with comando_de_comissao(
        actor=actor,
        processo_id=processo_id,
        operation=ATO_DO_INICIO,
        payload=payload,
        idempotency_key=idempotency_key,
    ) as ctx:
        if ctx.repetido:
            return ctx.desfecho_anterior
        edital = _edital_do_processo(ctx.processo, edital_id)
        if edital.status == Edital.Status.CANCELADO:
            raise DomainError("invalid_state", "O Edital foi cancelado.", 409)
        regra, versao = _regra_vigente(edital, ctx.now)
        if regra is None:
            raise DomainError(
                "validade_nao_estruturada",
                "Este Edital não estrutura a validade: não há início a registrar.",
                409,
            )
        anterior = inicio_vigente(edital)
        texto_do_motivo = payload["motivo"]
        if corrigir:
            if anterior is None:
                raise DomainError(
                    "inicio_nao_registrado", "Não há início registrado a corrigir.", 409
                )
            if not texto_do_motivo:
                raise DomainError(
                    "motivo_obrigatorio",
                    "Diga por que o início está sendo corrigido.",
                    422,
                    campo="motivo",
                )
            usadas = ProrrogacaoDaValidade.objects.filter(edital=edital).count()
            if usadas:
                raise DomainError(
                    "validade_ja_prorrogada",
                    "A validade já foi prorrogada: o início que a prorrogação citou não muda.",
                    409,
                )
            termino = conta.termino(anterior.data_do_inicio, regra, 0)
            if ctx.now > conta.fim_do_dia(termino):
                raise DomainError(
                    VALIDADE_EXPIRADA,
                    f"A validade terminou em {termino:%d/%m/%Y}: corrigir o início não a reativa.",
                    409,
                )
        elif anterior is not None:
            raise DomainError(
                "inicio_ja_registrado",
                "O início da validade já foi registrado. Para mudá-lo, corrija-o, com motivo.",
                409,
            )
        publicacao, identificacao, referencia, data = _fundamento(
            edital,
            fundamento=fundamento,
            publicacao_id=publicacao_id,
            ato_externo=ato_externo,
            agora=ctx.now,
        )
        try:
            registro = InicioDaValidade.objects.create(
                edital=edital,
                versao=versao,
                fundamento=fundamento,
                publicacao=publicacao,
                ato_externo_identificacao=identificacao,
                ato_externo_referencia=referencia,
                data_do_inicio=data,
                anterior=anterior if corrigir else None,
                motivo=texto_do_motivo,
                registrado_por=actor.subject,
                registrado_em=ctx.now,
            )
        except IntegrityError as erro:
            raise DomainError(
                "inicio_ja_registrado", "Outro registro do início foi feito agora.", 409
            ) from erro
        termino = conta.termino(data, regra, 0)
        auditar(
            actor=actor,
            permissao=ctx.base.permissao,
            operation=CORRIGIR_INICIO if corrigir else REGISTRAR_INICIO,
            aggregate=registro,
            now=ctx.now,
            correlation_id=correlation_id,
            reason=(
                f"Início da validade do Edital {edital.number}/{edital.year} em {data:%d/%m/%Y}, "
                f"término em {termino:%d/%m/%Y}. Fundamento: "
                + (
                    f"resultado definitivo publicado em {publicacao.publicado_em:%d/%m/%Y}"
                    if publicacao is not None
                    else f"{identificacao} ({referencia})"
                )
                + (f". Motivo: {texto_do_motivo}" if texto_do_motivo else ".")
            ),
            idempotency_key=idempotency_key,
        )
        declarado = {
            "id": str(registro.id),
            "inicio": data.isoformat(),
            "termino": termino.isoformat(),
        }
        ctx.concluir_sem_resultado(201, declarado)
        return declarado


# ---- a prorrogação -----------------------------------------------------------------------------


def prorrogar(
    *, actor, processo_id, edital_id, autoridade_id, motivo, idempotency_key, correlation_id=""
):
    """Prorroga a validade pelo ato que o Edital autoriza (FR-8928 a FR-8933, D-008).

    **Ato de execução publicado, e não Retificação**: a versão consolidada continua dizendo a regra,
    e a prorrogação aparece como ato, com o término que produziu. Composto pelo GPS, assinado pela
    Autoridade Signatária vigente, com motivo, e listado entre os documentos do Edital.
    """
    import hashlib

    from processo_seletivo.avaliacoes.application.trilha import auditar
    from processo_seletivo.comissoes.application import comando_de_comissao
    from processo_seletivo.convocacao.application.convocar import _edital_do_processo
    from processo_seletivo.divulgacao.infrastructure.documento_da_validade import (
        conteudo_da_prorrogacao,
        render_prorrogacao_pdf,
    )
    from processo_seletivo.publicacoes.application.contexto_do_ato import (
        colunas_da_unidade,
        contexto_do_ato,
    )
    from processo_seletivo.shared.canonical import canonical_bytes, canonical_sha256

    texto_do_motivo = (motivo or "").strip()
    payload = {
        "edital": str(edital_id),
        "autoridade": str(autoridade_id),
        "motivo": texto_do_motivo,
    }
    with comando_de_comissao(
        actor=actor,
        processo_id=processo_id,
        operation=ATO_DA_PRORROGACAO,
        payload=payload,
        idempotency_key=idempotency_key,
    ) as ctx:
        if ctx.repetido:
            return ctx.desfecho_anterior
        edital = _edital_do_processo(ctx.processo, edital_id)
        if edital.status == Edital.Status.CANCELADO:
            raise DomainError("invalid_state", "O Edital foi cancelado.", 409)
        regra, versao = _regra_vigente(edital, ctx.now)
        if regra is None:
            raise DomainError(
                "validade_nao_estruturada",
                "Este Edital não estrutura a validade: não há prorrogação a registrar.",
                409,
            )
        registro = inicio_vigente(edital)
        if registro is None:
            raise DomainError(
                INICIO_NAO_REGISTRADO,
                "Registre o início da validade antes de prorrogá-la.",
                409,
            )
        usadas = ProrrogacaoDaValidade.objects.filter(edital=edital).count()
        termino_anterior = conta.termino(registro.data_do_inicio, regra, usadas)
        if ctx.now > conta.fim_do_dia(termino_anterior):
            raise DomainError(
                VALIDADE_EXPIRADA,
                f"A validade terminou em {termino_anterior:%d/%m/%Y}. A prorrogação só é possível "
                "durante a validade.",
                409,
            )
        recusa = conta.recusa_da_prorrogacao(regra, usadas)
        if recusa is not None:
            raise DomainError(recusa, FRASE_DA_RECUSA[recusa], 409)
        if not texto_do_motivo:
            raise DomainError(
                "motivo_obrigatorio", "Diga o motivo da prorrogação.", 422, campo="motivo"
            )
        contexto = contexto_do_ato(edital, autoridade_id, ctx.now)
        assinante = contexto.autoridade
        numero = usadas + 1
        termino_novo = conta.termino(registro.data_do_inicio, regra, numero)
        conteudo = conteudo_da_prorrogacao(
            edital=edital,
            versao=versao,
            regra=regra,
            numero=numero,
            inicio=registro.data_do_inicio,
            termino_anterior=termino_anterior,
            termino_novo=termino_novo,
            motivo=texto_do_motivo,
            agora=ctx.now,
            assinante=assinante,
            unidade=contexto.unidade,
        )
        documento = render_prorrogacao_pdf(conteudo)
        try:
            ato = ProrrogacaoDaValidade.objects.create(
                edital=edital,
                numero=numero,
                inicio=registro,
                versao=versao,
                termino_anterior=termino_anterior,
                termino_novo=termino_novo,
                motivo=texto_do_motivo,
                conteudo_publico=canonical_bytes(conteudo),
                conteudo_publico_hash=canonical_sha256(conteudo),
                documento=documento,
                documento_hash=hashlib.sha256(documento).hexdigest(),
                publicado_por=actor.subject,
                publicado_em=ctx.now,
                signatario_id=assinante.pk,
                signatario_nome=assinante.nome,
                signatario_cargo=assinante.cargo,
                signatario_ato_de_nomeacao=assinante.ato_de_nomeacao,
                **colunas_da_unidade(contexto.unidade),
            )
        except IntegrityError as erro:
            raise DomainError("conflict", "Outra prorrogação foi registrada agora.", 409) from erro
        auditar(
            actor=actor,
            permissao=ctx.base.permissao,
            operation=PRORROGAR,
            aggregate=ato,
            now=ctx.now,
            correlation_id=correlation_id,
            reason=(
                f"Prorrogação nº {numero} da validade do Edital {edital.number}/{edital.year}: "
                f"término de {termino_anterior:%d/%m/%Y} para {termino_novo:%d/%m/%Y}. "
                f"Motivo: {texto_do_motivo}"
            ),
            idempotency_key=idempotency_key,
        )
        declarado = {
            "id": str(ato.id),
            "numero": numero,
            "terminoAnterior": termino_anterior.isoformat(),
            "terminoNovo": termino_novo.isoformat(),
        }
        ctx.concluir_sem_resultado(201, declarado)
        return declarado


FRASE_DA_RECUSA = {
    "prorrogacao_nao_prevista": "O Edital não prevê prorrogação da validade.",
    "prorrogacao_esgotada": (
        "O Edital admite uma única prorrogação, por igual período, e ela já foi registrada."
    ),
    "prorrogacao_sem_definicao_institucional": (
        "O Edital diz que a validade é prorrogável por igual período, mas não diz quantas vezes. A "
        "primeira prorrogação já foi registrada; outra depende de definição institucional."
    ),
}


# ---- leituras para as telas ---------------------------------------------------------------------


def situacao_pelo_conteudo(edital, conteudo, agora):
    """A mesma `Leitura`, com o conteúdo vigente que quem chama já leu (T-011).

    O Andamento lê o conteúdo do Edital uma vez; ler a versão de novo aqui seria uma consulta a mais
    por Edital em toda tela que o desenha. Com a regra em mãos, são uma ou duas consultas: o início
    vigente e, sem ele, se há definitiva.
    """
    regra = (conteudo or {}).get("validity")
    if not isinstance(regra, dict):
        return Leitura(
            situacao=conta.condicao(
                regra=None, inicio=None, usadas=0, ha_definitiva=False, agora=agora
            ),
            registro_do_inicio=None,
            prorrogacoes=(),
            cancelado=edital.status == Edital.Status.CANCELADO,
        )
    # No instante de quem lê (FR-8957): o relatório do Edital lê por aqui, com o conteúdo vigente
    # que já leu, e não pode citar registro posterior à referência. Para quem lê agora, é o mesmo.
    registro = inicio_vigente(edital, ate=agora)
    prorrogacoes = _prorrogacoes(edital, ate=agora) if registro is not None else ()
    return Leitura(
        situacao=conta.condicao(
            regra=regra,
            inicio=registro.data_do_inicio if registro is not None else None,
            usadas=len(prorrogacoes),
            ha_definitiva=registro is not None or _ha_definitiva(edital, ate=agora),
            agora=agora,
        ),
        registro_do_inicio=registro,
        prorrogacoes=prorrogacoes,
        cancelado=edital.status == Edital.Status.CANCELADO,
    )


# ---- leitura em lote (FR-8952, FR-8960, FR-8962; D-015) ----------------------------------------

#: As condições do filtro da Lista (FR-8951), na ordem do seletor. `PROXIMA` é recorte da vigente:
#: a que termina em até `conta.DIAS_DE_ANTECEDENCIA` dias.
TODAS = ""
PROXIMA = "PROXIMA"
FILTROS = (
    (TODAS, "todas"),
    (conta.VIGENTE, "vigente"),
    (PROXIMA, f"termina em até {conta.DIAS_DE_ANTECEDENCIA} dias"),
    (conta.EXPIRADA, "expirada"),
    (conta.INICIO_PENDENTE, "início a registrar"),
    # "O início da contagem", e não "o resultado final": a contagem pode partir da homologação, e o
    # filtro reúne as duas formas (FR-8906, revisão de código).
    (conta.AGUARDANDO_RESULTADO, "aguardando o início da contagem"),
    (conta.NAO_ESTRUTURADA, "sem validade estruturada"),
)
ROTULO_DO_FILTRO = dict(FILTROS)


def atende(leitura, filtro):
    """A leitura está na condição que o filtro pede? O cancelado não está em nenhuma (D-013)."""
    if leitura.cancelado:
        return False
    if filtro == PROXIMA:
        return leitura.situacao.proxima_do_fim
    return leitura.condicao == filtro


def leituras_em_lote(editais, agora=None):
    """A `Leitura` de cada Edital, em quatro consultas fixas (T-017).

    É a mesma derivação de `situacao_da_validade` — a mesma regra vigente, os mesmos registros no
    instante, a mesma `conta.condicao` —, só que lida de uma vez para a Lista, a Agenda e a vitrine,
    que não podem custar uma consulta por Edital (FR-8952). Devolve `{edital.id: Leitura}`.
    """
    from django.utils import timezone

    from processo_seletivo.publicacoes.application.selectors import validades_vigentes

    agora = agora or timezone.now()
    editais = list(editais)
    regras = validades_vigentes(edital_ids=[edital.id for edital in editais], at=agora)
    com_regra = [edital.id for edital in editais if isinstance(regras.get(edital.id), dict)]

    inicios, prorrogacoes, com_definitiva = {}, {}, set()
    if com_regra:
        registros = list(
            InicioDaValidade.objects.filter(edital_id__in=com_regra, registrado_em__lte=agora)
        )
        substituidos = {r.anterior_id for r in registros if r.anterior_id}
        for registro in registros:
            if registro.id in substituidos:
                continue
            atual = inicios.get(registro.edital_id)
            if atual is None or registro.registrado_em > atual.registrado_em:
                inicios[registro.edital_id] = registro
        for prorrogacao in (
            ProrrogacaoDaValidade.objects.filter(edital_id__in=com_regra, publicado_em__lte=agora)
            .defer(*_PESADOS)
            .order_by("edital_id", "numero")
        ):
            prorrogacoes.setdefault(prorrogacao.edital_id, []).append(prorrogacao)
        sem_inicio = [i for i in com_regra if i not in inicios]
        if sem_inicio:
            com_definitiva = set(
                PublicacaoResultado.objects.filter(
                    edital_id__in=sem_inicio, natureza="DEFINITIVA", publicado_em__lte=agora
                )
                .values_list("edital_id", flat=True)
                .distinct()
            )

    leituras = {}
    for edital in editais:
        regra = regras.get(edital.id)
        regra = regra if isinstance(regra, dict) else None
        registro = inicios.get(edital.id) if regra else None
        usadas = tuple(prorrogacoes.get(edital.id, ())) if registro is not None else ()
        leituras[edital.id] = Leitura(
            situacao=conta.condicao(
                regra=regra,
                inicio=registro.data_do_inicio if registro is not None else None,
                usadas=len(usadas),
                ha_definitiva=registro is not None or edital.id in com_definitiva,
                agora=agora,
            ),
            registro_do_inicio=registro,
            prorrogacoes=usadas,
            cancelado=edital.status == Edital.Status.CANCELADO,
        )
    return leituras


def frase_da_condicao(leitura):
    """A condição de um Edital numa relação de Editais, sem o sujeito (FR-8958): "até 15/03/2029".

    Diferente da frase da Lista, diz também "sem validade estruturada" — numa relação a coluna
    vazia seria lida como esquecimento —, e nunca "sem prazo" (FR-8904).
    """
    situacao = leitura.situacao
    if leitura.cancelado:
        return "não se aplica"
    if situacao.condicao == conta.VIGENTE:
        verbo = "termina em" if situacao.proxima_do_fim else "até"
        return f"{verbo} {situacao.termino:%d/%m/%Y}"
    if situacao.condicao == conta.EXPIRADA:
        return f"expirada em {situacao.termino:%d/%m/%Y}"
    return ROTULO_DO_FILTRO[situacao.condicao]


def frase_da_lista(leitura, filtro=TODAS):
    """A frase curta da linha do Edital na Lista de Processos (FR-8950, UX-1107), ou `""`.

    Devolve `(frase, destaque)`. O não estruturado só tem frase sob o filtro que o pede (D-014): no
    acervo inteiro ela seria ruído, e a ausência dela nada afirma.
    """
    situacao = leitura.situacao
    if leitura.cancelado:
        return "", False
    if situacao.condicao == conta.NAO_ESTRUTURADA:
        return (
            ("Validade não estruturada", False) if filtro == conta.NAO_ESTRUTURADA else ("", False)
        )
    if situacao.condicao == conta.AGUARDANDO_RESULTADO:
        # O marco com fidelidade (FR-8906): "da homologação do resultado final" quando é ela.
        marco = (
            "da homologação do resultado final"
            if situacao.regra["anchor"] == regra_da_validade.HOMOLOGACAO_DO_RESULTADO_FINAL
            else "do resultado final"
        )
        return f"Validade conta {marco}", False
    if situacao.condicao == conta.INICIO_PENDENTE:
        return "Validade: registrar o início", False
    if situacao.condicao == conta.EXPIRADA:
        return f"Validade expirada em {situacao.termino:%d/%m/%Y}", False
    if situacao.proxima_do_fim:
        return f"Validade termina em {situacao.termino:%d/%m/%Y}", True
    return f"Validade até {situacao.termino:%d/%m/%Y}", False


def _prazo_da_regra(regra):
    duracao = regra["duration"]
    unidade = regra_da_validade.ROTULO_DA_UNIDADE[duracao["unit"]]
    if duracao["amount"] == 1:
        unidade = "mês" if duracao["unit"] == regra_da_validade.MESES else "ano"
    return f"{duracao['amount']} {unidade}"


def _de_onde(regra):
    if regra["anchor"] == regra_da_validade.HOMOLOGACAO_DO_RESULTADO_FINAL:
        return "da publicação da homologação do resultado final"
    return "da publicação do resultado final"


def frase_da_gestao(leitura):
    """A linha do Centro, ao lado da situação administrativa (FR-8941, FR-8946), ou `""`."""
    situacao = leitura.situacao
    if leitura.cancelado or situacao.condicao == conta.NAO_ESTRUTURADA:
        return ""
    regra = situacao.regra
    if situacao.condicao == conta.AGUARDANDO_RESULTADO:
        return f"Começa a contar {_de_onde(regra)} ({_prazo_da_regra(regra)})"
    if situacao.condicao == conta.INICIO_PENDENTE:
        return "Início pendente: registre o início da validade"
    if situacao.condicao == conta.EXPIRADA:
        return f"Expirada em {situacao.termino:%d/%m/%Y}"
    frase = f"Vigente até {situacao.termino:%d/%m/%Y}"
    if situacao.proxima_do_fim:
        dias = situacao.dias_restantes
        if dias == 0:
            frase += " · termina hoje"
        elif dias == 1:
            frase += " · falta 1 dia"
        else:
            frase += f" · faltam {dias} dias"
    return frase


def frase_do_relatorio(leitura):
    """A condição dita no relatório do Edital (FR-8954): o fato, e não a ordem da gestão.

    O relatório é de quem não opera o sistema; "registre o início" é frase do Centro. As demais
    condições se dizem como na gestão.
    """
    if leitura.condicao == conta.INICIO_PENDENTE:
        return "Início ainda não registrado: o resultado definitivo já foi publicado"
    return frase_da_gestao(leitura)


def frase_do_fundamento(registro):
    """O fundamento do início registrado, como a página da validade o diz (FR-8915, FR-8954)."""
    if registro.publicacao_id:
        publicada = conta.data_institucional(registro.publicacao.publicado_em)
        return f"resultado definitivo publicado em {publicada:%d/%m/%Y}"
    referencia = registro.ato_externo_referencia
    return registro.ato_externo_identificacao + (f" ({referencia})" if referencia else "")


def frase_das_restantes(situacao):
    """Quantas prorrogações ainda cabem, em palavras (FR-8954), sem dizer o que o Edital calou."""
    if situacao.restantes is None:
        return "outra prorrogação depende de definição institucional"
    if situacao.restantes == 0:
        return "nenhuma prorrogação restante"
    vezes = "vez" if situacao.restantes == 1 else "vezes"
    return f"pode ser prorrogada mais {situacao.restantes} {vezes}"


def frase_do_cartao(leitura):
    """A linha do cartão da vitrine (FR-8961), ou `""`: só com o término conhecido.

    A regra sem início ("2 anos a partir de…") é dita na página da seleção; no cartão ela não
    distingue nada, e o espaço é do que decide clicar.
    """
    if leitura.cancelado or leitura.condicao not in (conta.VIGENTE, conta.EXPIRADA):
        return ""
    return frase_publica(leitura)


def frase_publica(leitura):
    """A linha do portal (FR-8945), ou `""` — o portal não afirma o que o GPS não sabe.

    O início pendente é dito como a regra, e não como pendência: o candidato não tem o que fazer
    com uma providência interna da comissão.
    """
    situacao = leitura.situacao
    if leitura.cancelado or situacao.condicao == conta.NAO_ESTRUTURADA:
        return ""
    regra = situacao.regra
    if situacao.condicao in (conta.AGUARDANDO_RESULTADO, conta.INICIO_PENDENTE):
        return f"Validade: {_prazo_da_regra(regra)} a partir {_de_onde(regra)}"
    if situacao.condicao == conta.EXPIRADA:
        return f"Validade encerrada em {situacao.termino:%d/%m/%Y}"
    frase = f"Validade: até {situacao.termino:%d/%m/%Y}"
    if leitura.prorrogacoes:
        ultima = leitura.prorrogacoes[-1]
        frase += f" (prorrogada em {conta.data_institucional(ultima.publicado_em):%d/%m/%Y})"
    return frase
