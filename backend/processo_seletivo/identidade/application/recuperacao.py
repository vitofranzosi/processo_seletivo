"""Recuperar o acesso de quem enviou inscrição e perdeu todos os e-mails da conta (237).

Quatro atos: a equipe **pede** e outra pessoa **aprova**; qualquer das duas pode **encerrar**; e só
a titular **efetiva**, provando o e-mail novo por código e confirmando o CPF. Até ela entrar, nada
muda na conta.

**Todo ato trava a conta primeiro**, e depois as credenciais e o pedido, na mesma ordem: é o que
faz de dois atos ao mesmo tempo um só desfecho, e quem chega depois lê o que aconteceu.

**Não há como reverter** (FR-13943). Desfazer uma recuperação é outra recuperação, com nova prova.

Nada aqui toca inscrição, documento, ordem, vaga ou prazo (FR-13932).
"""

from dataclasses import dataclass

from django.conf import settings
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.utils import timezone

from processo_seletivo.auditoria.application import record_event
from processo_seletivo.identidade.application import associacao, credenciais, mensagem
from processo_seletivo.identidade.domain.enderecos import canonizar, endereco_aceitavel
from processo_seletivo.identidade.models import (
    VALIDADE_DA_APROVACAO,
    CandidateIdentity,
    RecuperacaoDeAcesso,
)
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.seguranca.application.authorization import require_permission
from processo_seletivo.shared import requisicao
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.arquivos import aceitar, resumo, tamanho_legivel

PEDIR = "recuperacao:pedir"
APROVAR = "recuperacao:aprovar"

#: Por que a conta não cabe na recuperação (FR-13921).
SEM_INSCRICAO_ENVIADA = "sem_inscricao_enviada"
FORA_DA_UNIDADE = "fora_da_unidade"

APROVACAO_VENCIDA = "Aprovação vencida"

#: O que fazer com o arquivo que não serve. A regra é a de todo PDF do GPS, e o conselho dela não
#: serve aqui: converter a foto ou reduzir o arquivo regravaria o requerimento, e a assinatura se
#: perderia (240).
_PECA_O_ORIGINAL = (
    "Peça à pessoa o PDF original, com a assinatura eletrônica dentro: foto, impressão e arquivo "
    "convertido ou reduzido não a trazem."
)
_ARQUIVO_QUE_NAO_SERVE = {
    "file_is_an_image": f"Este arquivo é uma imagem. {_PECA_O_ORIGINAL}",
    "file_not_pdf": f"Este arquivo não é um PDF. {_PECA_O_ORIGINAL}",
    "file_incomplete": f"Este arquivo está incompleto e não abre. {_PECA_O_ORIGINAL}",
    "file_needs_password": f"Este arquivo pede senha para abrir. {_PECA_O_ORIGINAL} Sem senha.",
    "file_too_large": "Este arquivo passa do limite de {limite}. Não o reduza: a assinatura se "
    "perderia. Peça à pessoa um requerimento menor, assinado de novo, ou a prova presencial.",
}
_ABERTA = Q(encerrado_em__isnull=True, efetivado_em__isnull=True)


def impedimento(conta, escopo) -> str:
    """Por que esta conta não se recupera nesta unidade; vazio, se cabe (FR-13921).

    Só há participação a recuperar com inscrição enviada e não cancelada. E a conta abre **todas**
    as inscrições dela: havendo alguma noutra unidade, quem decide não é só esta.
    """
    dela = Inscricao.objects.filter(identity_subject=conta.subject)
    if dela.exclude(edital__institution_scope=escopo).exists():
        return FORA_DA_UNIDADE
    if not dela.filter(status=Inscricao.Status.SUBMETIDA).exists():
        return SEM_INSCRICAO_ENVIADA
    return ""


def pedir(ator, conta, *, email, prova, recebido_em, motivo, requerimento=None, agora=None):
    """Registra que a prova foi conferida. Nada muda no acesso até outra pessoa aprovar.

    `requerimento` é o PDF assinado, obrigatório quando é ele a prova, para a segunda pessoa
    conferir o que a primeira conferiu (240). O GPS não valida a assinatura (FR-14208).
    """
    require_permission(ator, PEDIR)
    agora = agora or timezone.now()
    motivo = (motivo or "").strip()
    informado = (email or "").strip()
    if not endereco_aceitavel(informado):
        raise DomainError("email_invalido", "Informe um e-mail válido.", campo="email")
    if prova not in RecuperacaoDeAcesso.Prova.values:
        raise DomainError("prova_obrigatoria", "Diga qual prova foi conferida.", campo="prova")
    _exigir_requerimento(prova, requerimento)
    if recebido_em is None:
        raise DomainError(
            "recebimento_obrigatorio",
            "Informe o dia e a hora em que a pessoa pediu.",
            campo="recebido_em",
        )
    if recebido_em > agora:
        raise DomainError(
            "recebimento_futuro", "A pessoa não pode ter pedido no futuro.", campo="recebido_em"
        )
    if not motivo:
        raise DomainError("motivo_obrigatorio", "Escreva o motivo.", campo="motivo")
    canonico = canonizar(informado)
    recuperacao = RecuperacaoDeAcesso(
        conta=conta,
        institution_scope=ator.institution_scope,
        email_canonico=canonico,
        email_como_informado=informado,
        prova=prova,
        recebido_em=recebido_em,
        motivo=motivo,
        pedido_por=ator.subject,
        pedido_em=agora,
    )
    try:
        avisados = _gravar_o_pedido(ator, conta, recuperacao, requerimento, agora)
    except IntegrityError as erro:
        # Dois pedidos ao mesmo tempo, de contas diferentes, para o mesmo e-mail novo: a trava da
        # conta não os serializa, e quem o faz é a restrição do banco.
        raise _email_indisponivel() from erro
    # Depois do commit: a falha do correio não desfaz o pedido (FR-13942).
    mensagem.avisar_pedido_de_recuperacao(
        destinatarios=avisados,
        endereco=informado,
        escopo=recuperacao.institution_scope,
        pessoa=conta.subject,
    )
    return recuperacao


def _exigir_requerimento(prova, arquivo):
    """O arquivo que a prova pede, e só ele (FR-14200, FR-14201)."""
    if prova == RecuperacaoDeAcesso.Prova.PRESENCIAL:
        if arquivo is not None:
            raise DomainError(
                "arquivo_na_prova_presencial",
                "Na conferência presencial nada se anexa: o GPS não recebe cópia de documento.",
                campo="requerimento",
            )
        return
    if arquivo is None:
        raise DomainError(
            "requerimento_obrigatorio", "Anexe o requerimento assinado.", campo="requerimento"
        )
    try:
        aceitar(
            arquivo,
            nome_original=arquivo.name,
            limite_em_bytes=settings.ARQUIVOS_CANDIDATOS_LIMITE_BYTES,
        )
    except DomainError as recusa:
        texto = _ARQUIVO_QUE_NAO_SERVE.get(recusa.code, recusa.detail)
        limite = tamanho_legivel(settings.ARQUIVOS_CANDIDATOS_LIMITE_BYTES)
        raise DomainError(
            recusa.code, texto.replace("{limite}", limite), recusa.status, campo="requerimento"
        ) from None


def _gravar_o_pedido(ator, conta, recuperacao, requerimento, agora):
    """O pedido e o arquivo dele, ou nenhum dos dois: o que se desfaz no banco sai do disco.

    Devolve os e-mails da conta, a avisar.
    """
    try:
        with transaction.atomic():
            conta = CandidateIdentity.objects.select_for_update().get(pk=conta.pk)
            canonico = recuperacao.email_canonico
            _exigir_que_caiba(conta, ator.institution_scope)
            _exigir_email_utilizavel(conta, canonico)
            _encerrar_as_vencidas(ator, conta, canonico, agora)
            abertas = RecuperacaoDeAcesso.objects.filter(_ABERTA)
            if abertas.filter(conta=conta).exists():
                raise _ja_ha_pedido()
            if abertas.filter(email_canonico=canonico).exists():
                raise _email_indisponivel()
            if requerimento is not None:
                recuperacao.content_hash = resumo(requerimento)
                recuperacao.tamanho = requerimento.size
                recuperacao.arquivo.save("requerimento.pdf", requerimento, save=False)
            recuperacao.save(force_insert=True)
            _registrar(ator, recuperacao, "RECUPERACAO_PEDIR", PEDIR, agora, recuperacao.motivo)
            # Ainda com a trava: o e-mail que sair da conta logo depois também precisa saber.
            return _enderecos(conta)
    except Exception:
        if recuperacao.arquivo:
            recuperacao.arquivo.storage.delete(recuperacao.arquivo.name)
        raise


def aprovar(ator, recuperacao_id, *, agora=None):
    """A decisão da segunda pessoa. O e-mail novo passa a poder abrir a conta, por cinco dias."""
    require_permission(ator, APROVAR)
    agora = agora or timezone.now()
    with transaction.atomic():
        conta, recuperacao = _travar(ator, recuperacao_id)
        if recuperacao.pedido_por == ator.subject:
            raise DomainError(
                "mesma_pessoa",
                "Quem registrou o pedido não o aprova. Peça a outra pessoa que possa aprovar.",
                403,
            )
        _exigir_situacao(recuperacao, agora, RecuperacaoDeAcesso.Situacao.A_ESPERA)
        if recuperacao.falta_o_requerimento:
            raise DomainError(
                "sem_requerimento",
                "Este pedido não tem o requerimento anexado. Encerre-o e registre outro.",
                409,
            )
        _exigir_que_caiba(conta, recuperacao.institution_scope)
        _exigir_email_utilizavel(conta, recuperacao.email_canonico)
        recuperacao.aprovado_por = ator.subject
        recuperacao.aprovado_em = agora
        recuperacao.save(update_fields=["aprovado_por", "aprovado_em"])
        _registrar(ator, recuperacao, "RECUPERACAO_APROVAR", APROVAR, agora, recuperacao.motivo)
    return recuperacao


def encerrar(ator, recuperacao_id, *, motivo, agora=None):
    """Fecha o pedido, ou a aprovação que a titular ainda não usou, com motivo (FR-13926)."""
    permissao = PEDIR if ator is not None and ator.can(PEDIR) else APROVAR
    require_permission(ator, permissao)
    agora = agora or timezone.now()
    motivo = (motivo or "").strip()
    if not motivo:
        raise DomainError(
            "motivo_obrigatorio", "Escreva o motivo para encerrar.", campo="encerramento"
        )
    with transaction.atomic():
        _, recuperacao = _travar(ator, recuperacao_id)
        _exigir_situacao(
            recuperacao,
            agora,
            RecuperacaoDeAcesso.Situacao.A_ESPERA,
            RecuperacaoDeAcesso.Situacao.APROVADA,
            RecuperacaoDeAcesso.Situacao.VENCIDA,
        )
        _encerrar(ator, recuperacao, motivo, permissao, agora)
    return recuperacao


def requerimento_ao_alcance(ator, conta, recuperacao_id):
    """O pedido com requerimento que este ator pode abrir, ou `None` (FR-14204)."""
    require_permission(ator, PEDIR if ator is not None and ator.can(PEDIR) else APROVAR)
    return (
        RecuperacaoDeAcesso.objects.filter(
            pk=recuperacao_id, conta=conta, institution_scope=ator.institution_scope
        )
        .exclude(arquivo="")
        .first()
    )


def registrar_abertura(ator, recuperacao, *, falha="", agora=None):
    """Quem abriu o requerimento, ou por que ele não pôde ser entregue (FR-14205)."""
    operacao = "RECUPERACAO_REQUERIMENTO_FALHA" if falha else "RECUPERACAO_REQUERIMENTO_ABRIR"
    permissao = PEDIR if ator.can(PEDIR) else APROVAR
    with transaction.atomic():
        _registrar(ator, recuperacao, operacao, permissao, agora or timezone.now(), falha)


@dataclass(frozen=True)
class Efetivada:
    """A conta que a titular acaba de recuperar, e desde quando as sessões dela valem."""

    conta: CandidateIdentity
    instante: object


def efetivar(conta, *, email_canonico, email_como_informado, agora=None):
    """A titular provou o e-mail e o CPF: ele passa a ser o único da conta (FR-13931).

    Devolve `None` quando a aprovação já não vale — encerrada, vencida, ou de outro endereço —, ou
    quando o e-mail passou a abrir uma conta com inscrição. Nada muda nesse caso.

    **A conta vazia se acha pela credencial, e não pela sessão**: a mesma pessoa pode ter o convite
    aberto em dois navegadores, e só um deles estar nela.
    """
    try:
        with transaction.atomic():
            conta = CandidateIdentity.objects.select_for_update().get(pk=conta.pk)
            # Lido já com a trava: é o corte das sessões, e o que se provou enquanto se esperava por
            # ela é de antes dele.
            agora = agora or timezone.now()
            recuperacao = (
                RecuperacaoDeAcesso.aprovadas(agora)
                .select_for_update()
                .filter(conta=conta, email_canonico=email_canonico)
                .first()
            )
            if recuperacao is None:
                return None
            sairam = _enderecos(conta)
            dona = associacao.identidade_da_credencial(email_canonico)
            if dona is None:
                associacao.associar_credencial(conta, email_canonico, email_como_informado)
            elif dona.pk != conta.pk and not associacao.retomar(vazia=dona, destino=conta):
                return None
            # **Só o aprovado fica.** A retomada traz todos os e-mails da conta vazia e promove o
            # mais antigo: um segundo, que ninguém aprovou, viraria o principal.
            conta.credenciais.exclude(email_canonico=email_canonico).delete()
            conta.credenciais.filter(email_canonico=email_canonico).update(principal=True)
            credenciais.encerrar_sessoes(conta, agora)
            recuperacao.efetivado_em = agora
            recuperacao.save(update_fields=["efetivado_em"])
            credenciais.registrar_ato(
                conta,
                operacao="RECUPERAR_ACESSO",
                detalhe={"recuperacao": str(recuperacao.pk)},
            )
    except IntegrityError:
        # O e-mail virou credencial de outra conta entre a leitura e a gravação.
        return None
    mensagem.avisar_recuperacao_concluida(
        destinatarios=sairam,
        endereco=email_como_informado,
        escopo=recuperacao.institution_scope,
        pessoa=conta.subject,
    )
    return Efetivada(conta, agora)


# --- O que os atos compartilham ------------------------------------------------------------------


def _travar(ator, recuperacao_id):
    """A conta e o pedido, travados nessa ordem; de outra unidade, 404, como o inexistente."""
    da_unidade = RecuperacaoDeAcesso.objects.filter(institution_scope=ator.institution_scope)
    conta_id = da_unidade.filter(pk=recuperacao_id).values_list("conta_id", flat=True).first()
    if conta_id is None:
        raise DomainError("not_found", "Recurso não encontrado.", 404)
    conta = CandidateIdentity.objects.select_for_update().get(pk=conta_id)
    return conta, da_unidade.select_for_update().get(pk=recuperacao_id)


def _exigir_que_caiba(conta, escopo):
    if impedimento(conta, escopo):
        raise DomainError("nao_cabe", "Esta conta não pode mais ser recuperada por aqui.", 409)


def _exigir_email_utilizavel(conta, canonico):
    dona = associacao.identidade_da_credencial(canonico)
    if dona is None:
        return
    if dona.pk == conta.pk:
        raise DomainError(
            "email_ja_e_da_conta",
            "Este e-mail já é desta conta: a pessoa pode entrar por ele.",
            409,
            campo="email",
        )
    if not associacao.esta_vazia(dona):
        raise _email_indisponivel()


def _email_indisponivel():
    # Sem dizer por quê: a outra conta pode ser de outra pessoa, ou de outra unidade (FR-13923).
    return DomainError(
        "email_indisponivel",
        "Este e-mail não pode ser usado. Peça outro à pessoa.",
        409,
        campo="email",
    )


def _ja_ha_pedido():
    return DomainError("ja_ha_pedido", "Já há um pedido em aberto para esta conta.", 409)


def _exigir_situacao(recuperacao, agora, *aceitas):
    situacao = recuperacao.situacao(agora)
    if situacao not in aceitas:
        raise DomainError(
            "situacao_mudou",
            f"O pedido já não está nessa situação: {situacao.label.lower()}.",
            409,
        )


def _encerrar(ator, recuperacao, motivo, permissao, agora):
    recuperacao.encerrado_por = ator.subject
    recuperacao.encerrado_em = agora
    recuperacao.motivo_do_encerramento = motivo
    recuperacao.save(update_fields=["encerrado_por", "encerrado_em", "motivo_do_encerramento"])
    _registrar(ator, recuperacao, "RECUPERACAO_ENCERRAR", permissao, agora, motivo)


def _encerrar_as_vencidas(ator, conta, canonico, agora):
    """A aprovação que ninguém usou não impede outro pedido (FR-13924)."""
    vencidas = RecuperacaoDeAcesso.objects.select_for_update().filter(
        _ABERTA,
        Q(conta=conta) | Q(email_canonico=canonico),
        aprovado_em__lte=agora - VALIDADE_DA_APROVACAO,
    )
    for vencida in vencidas:
        _encerrar(ator, vencida, APROVACAO_VENCIDA, PEDIR, agora)


def _enderecos(conta):
    return list(conta.credenciais.values_list("email_como_informado", flat=True))


def _registrar(ator, recuperacao, operacao, permissao, agora, motivo):
    """Quem, quando, a prova e o motivo — e nunca o e-mail, o CPF ou o telefone (FR-13951)."""
    record_event(
        actor=ator,
        permission=permissao,
        operation=operacao,
        aggregate=recuperacao,
        now=agora,
        correlation_id=requisicao.correlacao() or str(recuperacao.pk),
        reason=motivo,
        new_state=recuperacao.situacao(agora).value,
        new_revision=None,
        detalhe={"prova": recuperacao.prova, "conta": str(recuperacao.conta_id)},
    )
