"""Os modelos de aviso da unidade: criar, editar, inativar, reativar — e nunca excluir (`FR-1260`).

**Mutáveis e auditados** (`FR-1277`). O modelo é instrumento de trabalho da seleção; o aviso guarda
o texto como saiu, e por isso editar o modelo não reescreve aviso nenhum (`FR-1261`). Cada mudança
vai à trilha com o antes e o depois.

**Por papel, e não pela presidência** (`D-004`). O acervo de modelos é da unidade, transversal aos
Processos; quem preside uma comissão usa os modelos no aviso, mas não os administra.
"""

from django.db import IntegrityError, transaction

from processo_seletivo.avisos.domain import nomes
from processo_seletivo.avisos.domain.mensagem import validar_texto
from processo_seletivo.avisos.domain.modelos_iniciais import MODELO_DO_PASSO, MODELOS_INICIAIS
from processo_seletivo.avisos.domain.variaveis import validar
from processo_seletivo.avisos.models import ModeloDeAviso
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.application.commands import command_context


def nao_encontrado():
    return DomainError(nomes.MODELO_NAO_ENCONTRADO, "Modelo de aviso não encontrado.", 404)


def exigir_quem_gere(actor):
    """`aviso:enviar` por papel: a presidência não chega aqui, e a resposta é a de inexistente.

    Papel **da unidade** (259): o modelo serve a todos os Processos, e quem publica só num deles não
    muda o texto dos outros.
    """
    if actor is None or not actor.na_unidade(nomes.PERMISSAO):
        raise nao_encontrado()


def modelos_da_unidade(actor):
    exigir_quem_gere(actor)
    return list(
        ModeloDeAviso.objects.filter(institution_scope=actor.institution_scope).order_by(
            "-ativo", "nome"
        )
    )


def modelo_da_unidade(actor, modelo_id):
    exigir_quem_gere(actor)
    modelo = ModeloDeAviso.objects.filter(
        pk=modelo_id, institution_scope=actor.institution_scope
    ).first()
    if modelo is None:
        raise nao_encontrado()
    return modelo


def _validar(nome, assunto, corpo):
    nome = (nome or "").strip()
    if not nome:
        raise DomainError(nomes.AVISO_TEXTO_INVALIDO, "Dê um nome ao modelo.", 422, campo="nome")
    if len(nome) > nomes.NOME_DO_MODELO_MAXIMO:
        raise DomainError(
            nomes.AVISO_TEXTO_INVALIDO,
            f"O nome tem mais de {nomes.NOME_DO_MODELO_MAXIMO} caracteres.",
            422,
            campo="nome",
        )
    assunto, corpo = validar_texto(assunto=assunto, corpo=corpo)
    # O modelo serve a qualquer aviso: só a variável desconhecida o recusa (`FR-1256`).
    validar(assunto, campo="assunto")
    validar(corpo, campo="corpo")
    return nome, assunto, corpo


def _estado(modelo):
    return "ATIVO" if modelo.ativo else "INATIVO"


def _auditar(actor, modelo, *, now, antes, razao, correlation_id):
    from processo_seletivo.auditoria.application import record_event

    record_event(
        actor=actor,
        permission=nomes.PERMISSAO,
        operation=nomes.OPERACAO_MODELO,
        aggregate=modelo,
        now=now,
        correlation_id=correlation_id,
        reason=razao,
        previous_state=_estado(antes) if antes is not None else "",
        new_state=_estado(modelo),
        new_revision=None,
        detalhe={
            "antes": _campos(antes) if antes is not None else None,
            "depois": _campos(modelo),
        },
    )


def _campos(modelo):
    return {
        "nome": modelo.nome,
        "assunto": modelo.assunto,
        "corpo": modelo.corpo,
        "ativo": modelo.ativo,
    }


def _nome_repetido():
    return DomainError(
        nomes.MODELO_COM_NOME_REPETIDO,
        "Já existe um modelo com este nome nesta unidade.",
        409,
        campo="nome",
    )


def criar(*, actor, nome, assunto, corpo, correlation_id="interface-modelos"):
    exigir_quem_gere(actor)
    nome, assunto, corpo = _validar(nome, assunto, corpo)
    try:
        with command_context() as now:
            modelo = ModeloDeAviso.objects.create(
                institution_scope=actor.institution_scope,
                nome=nome,
                assunto=assunto,
                corpo=corpo,
                criado_por=actor.subject,
                criado_em=now,
            )
            _auditar(
                actor,
                modelo,
                now=now,
                antes=None,
                razao="Modelo criado.",
                correlation_id=correlation_id,
            )
    except IntegrityError:
        raise _nome_repetido() from None
    return modelo


def salvar_como_novo_modelo(*, actor, nome, assunto, corpo):
    """ "Salvar este texto como novo modelo", na confirmação do aviso (`FR-1261`).

    Cria um modelo, e nunca toca no de origem. Quem só preside a comissão não gere modelos, e a
    recusa chega como mensagem na tela do aviso, que já foi confirmado.
    """
    return criar(
        actor=actor, nome=nome, assunto=assunto, corpo=corpo, correlation_id="interface-aviso"
    )


def editar(*, actor, modelo_id, nome, assunto, corpo, correlation_id="interface-modelos"):
    nome, assunto, corpo = _validar(nome, assunto, corpo)
    try:
        with command_context() as now:
            modelo = (
                ModeloDeAviso.objects.select_for_update()
                .filter(pk=modelo_id, institution_scope=getattr(actor, "institution_scope", ""))
                .first()
            )
            exigir_quem_gere(actor)
            if modelo is None:
                raise nao_encontrado()
            antes = ModeloDeAviso(**{**_campos(modelo)})
            modelo.nome, modelo.assunto, modelo.corpo = nome, assunto, corpo
            modelo.alterado_por, modelo.alterado_em = actor.subject, now
            modelo.save(update_fields=["nome", "assunto", "corpo", "alterado_por", "alterado_em"])
            _auditar(
                actor,
                modelo,
                now=now,
                antes=antes,
                razao="Modelo editado.",
                correlation_id=correlation_id,
            )
    except IntegrityError:
        raise _nome_repetido() from None
    return modelo


def mudar_situacao(*, actor, modelo_id, ativo, correlation_id="interface-modelos"):
    """Inativar tira do seletor e não apaga nada; reativar devolve (`FR-1260`)."""
    exigir_quem_gere(actor)
    with command_context() as now:
        modelo = (
            ModeloDeAviso.objects.select_for_update()
            .filter(pk=modelo_id, institution_scope=actor.institution_scope)
            .first()
        )
        if modelo is None:
            raise nao_encontrado()
        if modelo.ativo == ativo:
            return modelo
        antes = ModeloDeAviso(**{**_campos(modelo)})
        modelo.ativo = ativo
        modelo.alterado_por, modelo.alterado_em = actor.subject, now
        modelo.save(update_fields=["ativo", "alterado_por", "alterado_em"])
        _auditar(
            actor,
            modelo,
            now=now,
            antes=antes,
            razao="Modelo reativado." if ativo else "Modelo inativado.",
            correlation_id=correlation_id,
        )
    return modelo


def criar_modelos_iniciais(unidade_codigo, *, actor, permission, now, correlation_id, razao):
    """Os modelos iniciais que **uma** unidade nunca teve, com o autor recebido (110; 171, T-005).

    Chamada dentro da transação de quem chama, e com a unidade já travada por ele. A implantação a
    chama para cada unidade com o ator `implantacao`; o cadastro pela tela, com a pessoa que
    cadastrou — a trilha diz quem fez, e não que a implantação criou os modelos da unidade que uma
    pessoa cadastrou (`D-006`). Devolve quantos criou.
    """
    from processo_seletivo.auditoria.application import record_event

    do_escopo = ModeloDeAviso.objects.filter(institution_scope=unidade_codigo, modelo_inicial=True)
    a_criar = []
    # Os três de `D-008`: nenhum, se a unidade já teve algum deles.
    if not do_escopo.filter(chave_inicial="").exists():
        a_criar += [(*modelo, "") for modelo in MODELOS_INICIAIS]
    # O do passo (171, T-005): pela marca própria, e por isso também na unidade que já tem os três.
    if not do_escopo.filter(chave_inicial=nomes.CHAVE_DO_MODELO_DO_PASSO).exists():
        a_criar.append((*MODELO_DO_PASSO, nomes.CHAVE_DO_MODELO_DO_PASSO))
    criados = 0
    for nome, assunto, corpo, chave in a_criar:
        if ModeloDeAviso.objects.filter(
            institution_scope=unidade_codigo, nome__iexact=nome
        ).exists():
            # Um modelo que a unidade criou com o mesmo nome antes da 066 é dela: não se
            # sobrescreve, e o inicial correspondente simplesmente não nasce.
            continue
        modelo = ModeloDeAviso.objects.create(
            institution_scope=unidade_codigo,
            nome=nome,
            assunto=assunto,
            corpo=corpo,
            modelo_inicial=True,
            chave_inicial=chave,
            criado_por=actor.subject,
            criado_em=now,
        )
        record_event(
            actor=actor,
            permission=permission,
            operation=nomes.OPERACAO_MODELO,
            aggregate=modelo,
            now=now,
            correlation_id=correlation_id,
            reason=razao,
            new_state="ATIVO",
            new_revision=None,
            detalhe={"depois": _campos(modelo)},
        )
        criados += 1
    return criados


def garantir_modelos_iniciais(*, correlation_id="semear-unidades"):
    """Cria os modelos iniciais que cada unidade **nunca** teve (`R-012`; 171, T-005).

    Os três de `D-008` nascem na unidade que nunca teve nenhum deles; o do passo, pela marca
    própria, nasce também na unidade que já tem os três — uma vez, e nunca mais.

    **Só insere.** Não relê, não atualiza e não sobrescreve texto: a unidade que editou ou inativou
    os três continua com os dela, porque a conferência é pela marca `modelo_inicial`, e modelo nunca
    se exclui. **Idempotente sob concorrência**: as unidades são travadas com `select_for_update`, e
    a segunda execução espera a primeira; se a trava faltasse, o índice único de nome por escopo
    recusaria a cópia.

    Devolve quantos modelos criou.
    """
    from processo_seletivo.seguranca.domain import Actor
    from processo_seletivo.unidades.domain import nomes as nomes_das_unidades
    from processo_seletivo.unidades.models import Unidade

    criados = 0
    with transaction.atomic(), command_context() as now:
        for unidade in Unidade.objects.select_for_update().order_by("codigo"):
            criados += criar_modelos_iniciais(
                unidade.codigo,
                actor=Actor(nomes_das_unidades.IMPLANTACAO, unidade.codigo),
                permission=nomes_das_unidades.IMPLANTACAO,
                now=now,
                correlation_id=correlation_id,
                razao="Modelo inicial criado na implantação das unidades (066, D-008).",
            )
    return criados


__all__ = [
    "criar",
    "editar",
    "garantir_modelos_iniciais",
    "modelo_da_unidade",
    "modelos_da_unidade",
    "mudar_situacao",
    "salvar_como_novo_modelo",
]
