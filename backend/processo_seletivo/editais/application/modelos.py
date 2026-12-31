"""A biblioteca institucional de Modelos de Edital: curadoria, leitura e aplicação (188).

**Aplicar um modelo é o reaproveitamento com a versão fixada** (D-004). A cópia é a de
`copiar_versao`, o núcleo do `023`; o que é deste comando é o que o distingue: a elegibilidade pelo
modelo (de qualquer Unidade), a versão que ele fixou em vez da vigente e o evento de trilha próprio,
que leva o modelo, a versão e os itens a revisar (D-005). Trava, reserva da chave antes das
precondições mutáveis e confirmação de substituição seguem a ordem do `023`, pelas mesmas razões.

**A curadoria é da permissão `modelo:curar`** (D-003), e só dela: nada aqui concede leitura de
rascunho, Processo, inscrição ou trilha de Unidade nenhuma (FR-9013). O que o curador lê do Edital
publicado — número, ano, título, Unidade e a versão — é o que a consulta pública já serve.

**Nada se exclui.** Descontinuar é a forma de deixar de oferecer; o registro e o histórico ficam.
"""

import time
from dataclasses import dataclass, field

from django.core.exceptions import ObjectDoesNotExist, ValidationError
from django.db import IntegrityError, transaction

from processo_seletivo.auditoria.application import record_event
from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.editais.application.reaproveitamento import (
    ORIGENS_ELEGIVEIS,
    _descartar_anexos,
    _procura_por,
    copiar_versao,
    rascunho_vazio,
)
from processo_seletivo.editais.domain import modelos as dominio
from processo_seletivo.editais.models.modelos import (
    FINALIDADE_MAXIMA,
    NOME_MAXIMO,
    ModeloDeEdital,
)
from processo_seletivo.processos.domain.finalizacao import ensure_processo_accepts_changes
from processo_seletivo.processos.models import Edital
from processo_seletivo.publicacoes.application.selectors import effective_version
from processo_seletivo.publicacoes.domain.elevacao import elevar
from processo_seletivo.seguranca.application.authorization import require_permission
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.application.commands import command_context
from processo_seletivo.shared.idempotency import finish as _finish_idempotency
from processo_seletivo.shared.idempotency import reserve

CURAR = "modelo:curar"
ELABORAR = "edital:elaborar"

DISPONIBILIZAR = "DISPONIBILIZAR_MODELO_DE_EDITAL"
ALTERAR = "ALTERAR_MODELO_DE_EDITAL"
ATUALIZAR_VERSAO = "ATUALIZAR_VERSAO_DO_MODELO"
DESCONTINUAR = "DESCONTINUAR_MODELO_DE_EDITAL"
REATIVAR = "REATIVAR_MODELO_DE_EDITAL"
APLICAR = "APLICAR_MODELO_DE_EDITAL"
OPERACOES = (DISPONIBILIZAR, ALTERAR, ATUALIZAR_VERSAO, DESCONTINUAR, REATIVAR, APLICAR)

# A área da gravação do rascunho na trilha (FR-9047). Não é nome de etapa, pela razão da do `023`:
# a área diz qual etapa mudou, e nomear uma afirmaria que alguém a compôs.
AREA = "Modelo de Edital"
VERSAO_DO_DETALHE = 1

NAO_ENCONTRADO = ("not_found", "Recurso não encontrado.", 404)


# ---- leitura ------------------------------------------------------------------------------------


def pode_ler(actor):
    """Quem elabora, em qualquer Unidade, e o curador (FR-9038)."""
    return bool(actor) and (actor.em_algum(ELABORAR) or actor.can(CURAR))


def exigir_leitura(actor):
    if not pode_ler(actor):
        raise DomainError("forbidden", "A operação não é permitida.", 403)


def _base_elegivel(modelo):
    return modelo.versao.edital.status in ORIGENS_ELEGIVEIS


def oferecido(modelo):
    """Disponível e com a base ainda publicada ou encerrada — lido a cada uso (D-010)."""
    return modelo.situacao == ModeloDeEdital.Situacao.DISPONIVEL and _base_elegivel(modelo)


def motivo_de_nao_oferecer(modelo):
    if modelo.situacao == ModeloDeEdital.Situacao.DESCONTINUADO:
        return "Descontinuado"
    if not _base_elegivel(modelo):
        return "O Edital-base deixou de estar publicado ou encerrado"
    return ""


def _consulta():
    return ModeloDeEdital.objects.select_related("versao__edital")


def _por_id(consulta, pk):
    """O objeto, ou o 404 indistinguível.

    `ValidationError` entra na lista pela razão do `023`: o identificador chega de formulário, e
    `UUIDField` levanta `ValidationError` — que não é `ValueError` — para texto que não é UUID.
    """
    try:
        return consulta.get(pk=pk)
    except (ObjectDoesNotExist, ValidationError, ValueError, TypeError) as exc:
        raise DomainError(*NAO_ENCONTRADO) from exc


def _unidades():
    from processo_seletivo.unidades.models import Unidade

    return {unidade.codigo: unidade for unidade in Unidade.objects.all()}


@dataclass
class Ficha:
    """O modelo como a biblioteca o mostra: os metadados e o que o conteúdo da base diz."""

    modelo: ModeloDeEdital
    edital_base: Edital
    unidade_base: str
    conteudo: dict
    caracteristicas: list = field(default_factory=list)
    resumo: dict = field(default_factory=dict)
    itens_a_revisar: list = field(default_factory=list)
    grupos_a_revisar: list = field(default_factory=list)
    sintese: dict = field(default_factory=dict)
    sorteia: bool = False
    oferecido: bool = True
    motivo: str = ""
    titulo_da_base: str = ""


def ficha(modelo, *, unidades=None):
    unidades = _unidades() if unidades is None else unidades
    conteudo = elevar(modelo.versao.content)
    edital = modelo.versao.edital
    unidade = unidades.get(edital.institution_scope)
    itens = dominio.itens_a_revisar(conteudo)
    return Ficha(
        modelo=modelo,
        edital_base=edital,
        unidade_base=unidade.sigla if unidade is not None else edital.institution_scope,
        conteudo=conteudo,
        caracteristicas=dominio.caracteristicas(conteudo),
        resumo=dominio.resumo_do_conteudo(conteudo),
        itens_a_revisar=itens,
        grupos_a_revisar=dominio.itens_por_categoria(itens),
        sintese=dominio.sintese_das_etapas(conteudo),
        sorteia=dominio.declara_sorteio(conteudo),
        oferecido=oferecido(modelo),
        motivo=motivo_de_nao_oferecer(modelo),
        titulo_da_base=dominio.titulo_sem_o_numero(edital.number, edital.year, edital.title),
    )


def biblioteca(actor, *, busca="", categoria=""):
    """Os modelos oferecidos, por nome, com busca e filtro (FR-9014 a FR-9017)."""
    exigir_leitura(actor)
    unidades = _unidades()
    fichas = [ficha(modelo, unidades=unidades) for modelo in _consulta().order_by("nome")]
    fichas = [item for item in fichas if item.oferecido]
    if categoria:
        fichas = [item for item in fichas if item.modelo.categoria == categoria]
    return [
        item
        for item in fichas
        if dominio.corresponde_a_busca(
            busca,
            item.modelo.nome,
            item.modelo.finalidade,
            *(caracteristica.rotulo for caracteristica in item.caracteristicas),
        )
    ]


def fora_da_biblioteca(actor):
    """Os descontinuados e os de base inelegível, só para o curador (FR-9018)."""
    require_permission(actor, CURAR)
    unidades = _unidades()
    fichas = [ficha(modelo, unidades=unidades) for modelo in _consulta().order_by("nome")]
    return [item for item in fichas if not item.oferecido]


def obter(actor, modelo_id):
    """O modelo para o detalhe: 404 indistinguível para inexistente e não oferecido (FR-9039).

    O curador vê também os que não são oferecidos — é ele quem os reativa.
    """
    exigir_leitura(actor)
    modelo = _por_id(_consulta(), modelo_id)
    if not oferecido(modelo) and not actor.can(CURAR):
        raise DomainError(*NAO_ENCONTRADO)
    return modelo


def aplicacoes_do_modelo(modelo):
    """Os Editais em que o modelo foi aplicado, lidos da trilha (FR-9049)."""
    return RegistroAuditoria.objects.filter(operation=APLICAR, detalhe__modelo=str(modelo.pk))


# ---- curadoria ----------------------------------------------------------------------------------


def bases_elegiveis(actor, *, busca=""):
    """Os Editais publicados ou encerrados de todas as Unidades, para o curador (FR-9012)."""
    require_permission(actor, CURAR)
    consulta = (
        Edital.objects.filter(status__in=ORIGENS_ELEGIVEIS)
        .select_related("processo")
        .order_by("-year", "-number")
    )
    termo = (busca or "").strip()
    if termo:
        consulta = consulta.filter(_procura_por(termo))
    return consulta


def _limpar(nome, finalidade, categoria):
    nome = (nome or "").strip()
    finalidade = (finalidade or "").strip()
    if not nome:
        raise DomainError("nome_obrigatorio", "Dê um nome ao modelo.", 422, campo="nome")
    if len(nome) > NOME_MAXIMO:
        raise DomainError(
            "nome_longo", f"O nome tem no máximo {NOME_MAXIMO} caracteres.", 422, campo="nome"
        )
    if not finalidade:
        raise DomainError(
            "finalidade_obrigatoria",
            "Diga quando usar este modelo.",
            422,
            campo="finalidade",
        )
    if len(finalidade) > FINALIDADE_MAXIMA:
        raise DomainError(
            "finalidade_longa",
            f"A finalidade tem no máximo {FINALIDADE_MAXIMA} caracteres.",
            422,
            campo="finalidade",
        )
    if categoria not in ModeloDeEdital.Categoria.values:
        raise DomainError("categoria_invalida", "Escolha uma categoria.", 422, campo="categoria")
    return nome, finalidade, categoria


def _nome_repetido():
    return DomainError(
        "nome_repetido", "Já existe um modelo com este nome. Escolha outro.", 409, campo="nome"
    )


def _nome_em_uso(nome, *, excluindo=None):
    consulta = ModeloDeEdital.objects.filter(nome__iexact=nome)
    if excluindo is not None:
        consulta = consulta.exclude(pk=excluindo)
    return consulta.exists()


def _valores(modelo):
    return {
        "nome": modelo.nome,
        "finalidade": modelo.finalidade,
        "categoria": modelo.categoria,
        "situacao": modelo.situacao,
        "versao": str(modelo.versao_id),
    }


def _registrar(actor, operacao, modelo, *, now, correlation_id, previous_revision, detalhe):
    record_event(
        actor=actor,
        permission=CURAR,
        operation=operacao,
        aggregate=modelo,
        now=now,
        correlation_id=correlation_id,
        reason=modelo.nome,
        previous_revision=previous_revision,
        detalhe=detalhe,
    )


def disponibilizar(
    *,
    actor,
    edital_id,
    nome,
    finalidade,
    categoria,
    idempotency_key="",
    correlation_id="",
):
    """Disponibiliza um modelo com a versão vigente do Edital-base no instante do ato (FR-9006)."""
    require_permission(actor, CURAR)
    nome, finalidade, categoria = _limpar(nome, finalidade, categoria)
    with command_context() as now:
        idem = reserve(
            actor=actor,
            operation="modelo-de-edital:disponibilizar",
            key=idempotency_key,
            payload={"edital": str(edital_id), "nome": nome},
        )
        if idem.result_id:
            return ModeloDeEdital.objects.get(pk=idem.result_id)
        edital = _por_id(Edital.objects.filter(status__in=ORIGENS_ELEGIVEIS), edital_id)
        if _nome_em_uso(nome):
            raise _nome_repetido()
        versao = effective_version(edital_id=edital.pk, at=now)
        try:
            with transaction.atomic():
                modelo = ModeloDeEdital.objects.create(
                    nome=nome,
                    finalidade=finalidade,
                    categoria=categoria,
                    versao=versao,
                    criado_por=actor.subject,
                    criado_em=now,
                )
        except IntegrityError as exc:
            raise _nome_repetido() from exc
        _registrar(
            actor,
            DISPONIBILIZAR,
            modelo,
            now=now,
            correlation_id=correlation_id,
            previous_revision=None,
            detalhe={
                "versao": VERSAO_DO_DETALHE,
                "edital": str(edital.pk),
                "depois": _valores(modelo),
            },
        )
        _finish_idempotency(idem, modelo, 201)
        return modelo


def _travar(modelo_id, expected_revision):
    # **`of=("self",)`**: o `select_related` levaria a trava às linhas da versão e do Edital, e a
    # versão é append-only — sem `UPDATE` para a role de runtime, `FOR UPDATE` nela falha em
    # produção e passa na suíte (o achado de 01/11, `FOR UPDATE` em append-only).
    modelo = _por_id(
        ModeloDeEdital.objects.select_for_update(of=("self",)).select_related("versao__edital"),
        modelo_id,
    )
    if modelo.revision != expected_revision:
        raise DomainError("stale_revision", "A revisão informada está obsoleta.", 412)
    return modelo


def _alterar(actor, modelo, operacao, *, now, correlation_id, mudancas):
    antes = _valores(modelo)
    revisao_anterior = modelo.revision
    for campo, valor in mudancas.items():
        setattr(modelo, campo, valor)
    modelo.revision = revisao_anterior + 1
    modelo.alterado_por = actor.subject
    modelo.alterado_em = now
    try:
        with transaction.atomic():
            modelo.save()
    except IntegrityError as exc:
        raise _nome_repetido() from exc
    depois = _valores(modelo)
    mudados = [campo for campo in depois if depois[campo] != antes[campo]]
    _registrar(
        actor,
        operacao,
        modelo,
        now=now,
        correlation_id=correlation_id,
        previous_revision=revisao_anterior,
        detalhe={
            "versao": VERSAO_DO_DETALHE,
            "antes": {campo: antes[campo] for campo in mudados},
            "depois": {campo: depois[campo] for campo in mudados},
        },
    )
    return modelo


def editar(*, actor, modelo_id, expected_revision, nome, finalidade, categoria, correlation_id=""):
    """Nome, finalidade e categoria (FR-9007). Não toca a versão nem os derivados."""
    require_permission(actor, CURAR)
    nome, finalidade, categoria = _limpar(nome, finalidade, categoria)
    with command_context() as now:
        modelo = _travar(modelo_id, expected_revision)
        if _nome_em_uso(nome, excluindo=modelo.pk):
            raise _nome_repetido()
        mudancas = {"nome": nome, "finalidade": finalidade, "categoria": categoria}
        if all(getattr(modelo, campo) == valor for campo, valor in mudancas.items()):
            raise DomainError("sem_mudanca", "Nada mudou no modelo.", 409)
        return _alterar(
            actor, modelo, ALTERAR, now=now, correlation_id=correlation_id, mudancas=mudancas
        )


def versao_vigente_da_base(modelo, *, at=None):
    return effective_version(edital_id=modelo.versao.edital_id, at=at)


def atualizar_versao(*, actor, modelo_id, expected_revision, correlation_id=""):
    """A versão vigente do **mesmo** Edital-base passa a ser a fixada (FR-9008, D-009)."""
    require_permission(actor, CURAR)
    with command_context() as now:
        modelo = _travar(modelo_id, expected_revision)
        if not _base_elegivel(modelo):
            raise DomainError(
                "base_inelegivel",
                "O Edital-base deixou de estar publicado ou encerrado.",
                409,
            )
        vigente = versao_vigente_da_base(modelo, at=now)
        if vigente.pk == modelo.versao_id:
            raise DomainError(
                "versao_ja_atual", "O modelo já usa a versão vigente do Edital-base.", 409
            )
        return _alterar(
            actor,
            modelo,
            ATUALIZAR_VERSAO,
            now=now,
            correlation_id=correlation_id,
            mudancas={"versao": vigente},
        )


def _mudar_situacao(actor, modelo_id, expected_revision, correlation_id, *, para, operacao):
    require_permission(actor, CURAR)
    with command_context() as now:
        modelo = _travar(modelo_id, expected_revision)
        if modelo.situacao == para:
            raise DomainError("sem_mudanca", "O modelo já está nesta situação.", 409)
        return _alterar(
            actor,
            modelo,
            operacao,
            now=now,
            correlation_id=correlation_id,
            mudancas={"situacao": para},
        )


def descontinuar(*, actor, modelo_id, expected_revision, correlation_id=""):
    return _mudar_situacao(
        actor,
        modelo_id,
        expected_revision,
        correlation_id,
        para=ModeloDeEdital.Situacao.DESCONTINUADO,
        operacao=DESCONTINUAR,
    )


def reativar(*, actor, modelo_id, expected_revision, correlation_id=""):
    return _mudar_situacao(
        actor,
        modelo_id,
        expected_revision,
        correlation_id,
        para=ModeloDeEdital.Situacao.DISPONIVEL,
        operacao=REATIVAR,
    )


# ---- aplicação ----------------------------------------------------------------------------------


def _modelo_oferecido(modelo_id):
    """404 indistinguível para inexistente, descontinuado e base inelegível (FR-9027)."""
    modelo = _por_id(_consulta(), modelo_id)
    if not oferecido(modelo):
        raise DomainError(*NAO_ENCONTRADO)
    return modelo


def aplicar_modelo(
    *,
    actor,
    edital_id,
    modelo_id,
    expected_revision,
    idempotency_key="",
    correlation_id="",
    substituindo=False,
):
    """Grava no rascunho vazio a configuração da versão-base do modelo (FR-9023).

    `edital:elaborar` no escopo **do destino** (FR-9026): o Edital-base pode ser de outra Unidade,
    e nada do escopo dele é exigido nem concedido.
    """
    require_permission(actor, ELABORAR, edital_id=edital_id)
    with command_context() as now:
        edital = _por_id(
            Edital.objects.select_for_update()
            .select_related("processo")
            .filter(institution_scope=actor.institution_scope),
            edital_id,
        )
        # Antes das precondições mutáveis, pela razão do `023` (FR-017a de lá): a operação muda
        # a precondição que seria conferida. **E antes de ler o modelo**, que também muda: a
        # repetição de uma aplicação concluída devolve o Edital, ainda que o curador tenha, no
        # intervalo, descontinuado o modelo ou atualizado a versão dele. Pelo mesmo motivo a
        # versão não entra no payload — ela é do modelo, e a chave identifica o pedido.
        idem = reserve(
            actor=actor,
            operation=f"edital:aplicar-modelo:{edital.pk}",
            key=idempotency_key,
            payload={"modelo": str(modelo_id)},
        )
        if idem.result_id:
            return Edital.objects.get(pk=idem.result_id)
        modelo = _modelo_oferecido(modelo_id)
        ensure_processo_accepts_changes(edital.processo)
        if edital.status != Edital.Status.EM_ELABORACAO:
            raise DomainError(
                "invalid_state", "Somente Edital em elaboração pode ser editado.", 409
            )
        if edital.revision != expected_revision:
            raise DomainError("stale_revision", "A revisão informada está obsoleta.", 412)
        if not rascunho_vazio(edital):
            if not substituindo:
                raise DomainError(
                    "draft_not_empty",
                    "Este Edital já tem conteúdo composto. Para partir de um modelo é preciso "
                    "confirmar a substituição do que já está aqui.",
                    409,
                )
            _descartar_anexos(edital)
        versao = modelo.versao
        conteudo = copiar_versao(
            actor=actor,
            edital=edital,
            versao=versao,
            expected_revision=expected_revision,
            correlation_id=correlation_id,
            area=AREA,
            now=now,
        )
        edital.refresh_from_db()
        base = versao.edital
        unidade = _unidades().get(base.institution_scope)
        record_event(
            actor=actor,
            permission=ELABORAR,
            operation=APLICAR,
            aggregate=edital,
            now=now,
            correlation_id=correlation_id,
            previous_state=edital.status,
            previous_revision=expected_revision,
            # A versão, como o `023` grava: um identificador responde independência e versão.
            reason=str(versao.pk),
            idempotency_key=idempotency_key,
            detalhe={
                "versao": VERSAO_DO_DETALHE,
                "modelo": str(modelo.pk),
                "nome": modelo.nome,
                "versao_base": str(versao.pk),
                "versao_base_desde": versao.valid_from.isoformat(),
                "edital_base": {
                    "numero": base.number,
                    "ano": base.year,
                    "unidade": unidade.sigla if unidade is not None else base.institution_scope,
                },
                "revisar": dominio.itens_a_revisar(conteudo),
            },
        )
        _finish_idempotency(idem, edital, 200)
        return edital


class _Desfazer(Exception):
    pass


@dataclass
class Aplicabilidade:
    aplicavel: bool
    motivo: str = ""
    segundos: float = 0.0


def conferir_modelo(*, actor, edital_id, modelo_id, expected_revision):
    """A aplicação inteira, desfeita: se o modelo se aplica a este Edital (FR-9029, D-008).

    A técnica da `183` (`conferir_importacao`). A recusa do domínio volta como inaplicável, com a
    mensagem; permissão, escopo, estado, revisão e modelo indisponível sobem como `DomainError`,
    porque não são do conteúdo do modelo. O rascunho não vazio é conferido como se a substituição
    estivesse confirmada: a pergunta é se o modelo se aplica, e não se a pessoa já confirmou.
    """
    inicio = time.perf_counter()
    resposta = Aplicabilidade(aplicavel=False)
    try:
        with transaction.atomic():
            aplicar_modelo(
                actor=actor,
                edital_id=edital_id,
                modelo_id=modelo_id,
                expected_revision=expected_revision,
                idempotency_key=f"conferencia-de-modelo-{time.time_ns()}",
                substituindo=True,
            )
            resposta.aplicavel = True
            raise _Desfazer
    except _Desfazer:
        pass
    except DomainError as recusa:
        if recusa.status in (403, 404, 412) or recusa.code in ("invalid_state",):
            raise
        resposta.motivo = recusa.detail
    resposta.segundos = round(time.perf_counter() - inicio, 3)
    return resposta


def origem_por_modelo(edital):
    """O evento de aplicação mais recente deste Edital, ou `None`."""
    return (
        RegistroAuditoria.objects.filter(
            aggregate_type="Edital", aggregate_id=edital.id, operation=APLICAR
        )
        .order_by("-occurred_at")
        .first()
    )
