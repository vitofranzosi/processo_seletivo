"""A qual identidade um endereço provado pertence — e como essa decisão é tomada.

**O CPF não participa da decisão.** Ele confirma uma correspondência que o sistema já encontrou por
outro caminho, e nada além disso (P-003). Quem chega sem participação anterior nunca o informa: a
tela que existiria para proteger seria a tela que sequestra, porque bastaria conhecer o CPF alheio e
provar um endereço próprio para ocupá-lo antes do titular (FR-049).

**A decisão acontece antes de o vínculo existir** (FR-052). Recusar o convite, errar o CPF ou
esgotar as tentativas produz identidade própria e sessão utilizável — nenhum caminho termina em
beco sem saída.
"""

import uuid
from datetime import timedelta

from django.db import IntegrityError, transaction
from django.db.models import F
from django.utils import timezone

from processo_seletivo.identidade.models import (
    TETO_DE_TENTATIVAS,
    VALIDADE_EM_MINUTOS,
    CandidateEmail,
    CandidateIdentity,
    DesafioDeAcesso,
    RecuperacaoDeAcesso,
    novo_subject,
)
from processo_seletivo.inscricoes.domain.pessoais import digitos
from processo_seletivo.inscricoes.models import Inscricao


def identidade_da_credencial(email_canonico: str) -> CandidateIdentity | None:
    credencial = (
        CandidateEmail.objects.filter(email_canonico=email_canonico)
        .select_related("identidade")
        .first()
    )
    return credencial.identidade if credencial else None


def quem_entra_por(email_canonico: str) -> CandidateIdentity | None:
    """A conta que o e-mail provado abre, relida com ela travada (237, FR-13931).

    Entre provar o código e abrir a sessão, a conta pode estar sendo recuperada: o e-mail ainda
    aparece nela, e a sessão nasceria com prova posterior ao corte. A trava espera o ato terminar, e
    a segunda leitura diz se o e-mail ficou.
    """
    with transaction.atomic():
        dona = identidade_da_credencial(email_canonico)
        if dona is None:
            return None
        CandidateIdentity.objects.select_for_update().filter(pk=dona.pk).first()
        return identidade_da_credencial(email_canonico)


def correspondencia_historica(email_canonico: str) -> list[CandidateIdentity]:
    """As identidades que aquele endereço, provado, pode convidar a retomar.

    **A recuperação aprovada vem antes, e sozinha** (237, FR-13931): duas pessoas da equipe disseram
    de que conta se trata, e uma inscrição antiga com o mesmo endereço não pode desviar para outra.
    """
    recuperacao = (
        RecuperacaoDeAcesso.aprovadas(timezone.now())
        .filter(email_canonico=email_canonico)
        .select_related("conta")
        .first()
    )
    if recuperacao is not None:
        return [recuperacao.conta]
    return pelo_historico(email_canonico)


def pelo_historico(email_canonico: str) -> list[CandidateIdentity]:
    """As identidades **sem e-mail provado** cujas inscrições anteriores trazem aquele endereço.

    É **indício**, e não autoridade: o endereço foi digitado num formulário, pode ter erro, pode
    pertencer a terceiro e pode ter sido reciclado pelo provedor anos depois (`FR-015`). O que ele
    permite é oferecer o convite; quem confirma é o CPF.

    **Quem já tem e-mail provado fica de fora** (237, FR-13910). O convite nasceu para as contas de
    antes do login por código, que não têm credencial nenhuma. Nas outras, a inscrição grava o
    principal da conta: um endereço dela que já não está na conta é um que **saiu** — e quem ficou
    com aquela caixa, sabendo o CPF, entrava.
    """
    subjects = (
        Inscricao.objects.filter(email__iexact=email_canonico)
        .values_list("identity_subject", flat=True)
        .distinct()
    )
    if not subjects:
        return []
    return list(
        CandidateIdentity.objects.filter(subject__in=list(subjects), credenciais__isnull=True)
    )


def criar_identidade_com(email_canonico: str, email_como_informado: str) -> CandidateIdentity:
    """Identidade nova, com a credencial que acabou de ser provada como principal (FR-013).

    **Perder a corrida não é erro.** Duas abas validando o código quase juntas leem, as duas, que o
    endereço ainda não tem credencial; a segunda esbarra na restrição de unicidade. Deixar a
    exceção subir devolvia erro de servidor a quem tinha acabado de acertar o código — quando o
    desfecho que ela esperava já existe. Quem chega depois entra na identidade que passou a existir.
    """
    agora = timezone.now()
    try:
        with transaction.atomic():
            identidade = CandidateIdentity.objects.create(subject=novo_subject(), created_at=agora)
            CandidateEmail.objects.create(
                id=uuid.uuid4(),
                identidade=identidade,
                email_canonico=email_canonico,
                email_como_informado=email_como_informado,
                principal=True,
                verified_at=agora,
                created_at=agora,
            )
    except IntegrityError:
        vencedora = identidade_da_credencial(email_canonico)
        if vencedora is None:
            # A violação não foi a que se esperava: não há credencial para aquele endereço, então
            # esconder a exceção seria esconder outro defeito.
            raise
        return vencedora
    return identidade


def associar_credencial(
    identidade: CandidateIdentity, email_canonico: str, email_como_informado: str
) -> CandidateEmail:
    agora = timezone.now()
    primeira = not identidade.credenciais.exists()
    return CandidateEmail.objects.create(
        id=uuid.uuid4(),
        identidade=identidade,
        email_canonico=email_canonico,
        email_como_informado=email_como_informado,
        principal=primeira,
        verified_at=agora,
        created_at=agora,
    )


def abrir_reconciliacao(desafio: DesafioDeAcesso, alvos: list[CandidateIdentity]) -> None:
    """O desafio consumido passa a portar a decisão pendente (FR-052a, D-016).

    A contagem de tentativas de CPF fica aqui, e não na sessão — que uma aba nova zeraria — e nunca
    na identidade alvo, o que deixaria um terceiro esgotar as tentativas e impedir o titular
    legítimo de reconciliar.

    Quando há mais de um alvo, nenhum é anotado: o CPF é que desempata, e anotar um deles agora
    seria escolher antes de saber (FR-051).
    """
    DesafioDeAcesso.objects.filter(pk=desafio.pk).update(
        reconciliacao_ate=timezone.now() + timedelta(minutes=VALIDADE_EM_MINUTOS),
        reconciliacao_alvo=alvos[0] if len(alvos) == 1 else None,
    )
    desafio.refresh_from_db()


def reconciliacao_pendente(desafio: DesafioDeAcesso | None) -> bool:
    return bool(
        desafio
        and desafio.reconciliacao_ate
        and desafio.reconciliacao_ate > timezone.now()
        and desafio.tentativas_cpf < TETO_DE_TENTATIVAS
    )


def confirmar_cpf(desafio: DesafioDeAcesso, cpf: str) -> CandidateIdentity | None:
    """Confere o CPF contra as identidades correspondentes — e conta a tentativa de qualquer jeito.

    Contar antes de decidir é o que impede a diferença de comportamento entre acerto e erro virar
    informação. E a contagem incide sobre **quem tenta**, através do desafio, nunca sobre o alvo
    (FR-052c).
    """
    # Reserva condicional, e não `valor lido + 1`: o segundo perde a corrida do mesmo jeito que o
    # contador de tentativas do código perdia — duas requisições que leem `tentativas_cpf = 4`
    # gravam as duas `5`, e a quinta e a sexta tentativas custam uma só. Quem não reserva não
    # confere CPF nenhum.
    reservada = DesafioDeAcesso.objects.filter(
        pk=desafio.pk,
        tentativas_cpf__lt=TETO_DE_TENTATIVAS,
        reconciliacao_ate__gt=timezone.now(),
    ).update(tentativas_cpf=F("tentativas_cpf") + 1)
    if reservada != 1:
        return None
    desafio.refresh_from_db()

    informado = digitos(cpf)
    if len(informado) != 11:
        return None

    # O alvo anotado quando o convite abriu **decide**, e não apenas informa. Refazer a busca
    # deixava o conjunto de candidatas mudar sob um desafio já aberto — uma inscrição nova com
    # aquele endereço, criada noutra sessão, e a identidade reconciliada podia não ser a que o
    # convite anunciou. Quando havia mais de uma candidata, nenhum alvo foi anotado, porque
    # escolher ali seria escolher antes de saber: aí o CPF desempata entre as candidatas de agora,
    # que é o que a FR-051 pede.
    #
    # **Mas a regra se relê** (237): o convite dura dez minutos, e nesse meio-tempo a recuperação
    # pode ter sido encerrada, ou a conta ter ganhado e-mail provado. O alvo decide entre as que
    # este endereço ainda alcança, e não no lugar delas.
    candidatas = correspondencia_historica(desafio.email_canonico)
    if desafio.reconciliacao_alvo_id is not None:
        candidatas = [item for item in candidatas if item.pk == desafio.reconciliacao_alvo_id]
    conferem = [identidade for identidade in candidatas if identidade.cpf_normalizado == informado]
    if len(conferem) != 1:
        return None
    return conferem[0]


def encerrar_reconciliacao(desafio: DesafioDeAcesso) -> None:
    DesafioDeAcesso.objects.filter(pk=desafio.pk).update(reconciliacao_ate=None)


def esta_vazia(identidade: CandidateIdentity) -> bool:
    return not Inscricao.objects.filter(identity_subject=identidade.subject).exists()


def credencial_com_correspondencia(identidade: CandidateIdentity) -> CandidateEmail | None:
    """A credencial desta identidade que alcança **outra** — se houver.

    É o que torna a retomada oferecível: sem endereço com correspondência, não há o que retomar.

    **Pergunta à mesma regra da entrada**, endereço por endereço, em vez de fazer consulta própria
    (237): com duas regras, quem já tinha entrado com o e-mail aprovado e ficado com uma conta vazia
    não via o convite. Só se chama para conta sem inscrição, que tem um ou dois endereços.
    """
    for credencial in identidade.credenciais.all():
        alcancadas = correspondencia_historica(credencial.email_canonico)
        if any(outra.pk != identidade.pk for outra in alcancadas):
            return credencial
    return None


def retomar(*, vazia: CandidateIdentity, destino: CandidateIdentity) -> bool:
    """Move todas as credenciais e descarta a identidade vazia — numa operação só (FR-054, FR-055).

    **Por que atômica, e por que sob bloqueio.** Verificar "está vazia" e descartar depois deixaria
    um rascunho nascer no intervalo, e ele ficaria órfão de uma identidade que deixou de existir —
    `Inscricao` não referencia a identidade por chave estrangeira, então nada além deste bloqueio
    impede isso. A abertura de rascunho toma a mesma linha (`rascunho._travar_a_identidade`).

    **Por que todas as credenciais.** Cada uma já foi provada por desafio, e a identidade não tem
    inscrição alguma: mover só a que carregava a correspondência perderia o que a pessoa comprovou,
    sem ganho nenhum de segurança.

    Devolve `False` quando a premissa deixou de valer dentro do bloqueio — que é exatamente o caso
    que o bloqueio existe para pegar.
    """
    with transaction.atomic():
        travada = CandidateIdentity.objects.select_for_update().filter(pk=vazia.pk).first()
        if travada is None or not esta_vazia(travada):
            return False
        principal_do_destino = destino.credenciais.filter(principal=True).exists()
        travada.credenciais.update(identidade=destino, principal=False)
        if not principal_do_destino:
            primeira = destino.credenciais.order_by("created_at").first()
            if primeira is not None:
                destino.credenciais.filter(pk=primeira.pk).update(principal=True)
        # Na conta que fica, com o identificador da que sai (235, FR-13750): é o único rastro dela.
        from processo_seletivo.identidade.application.credenciais import registrar_ato

        registrar_ato(
            destino, operacao="RETOMAR_CONTA", detalhe={"conta_descartada": str(travada.pk)}
        )
        if travada.nome_social:
            # O que ela acabou de informar vale mais que o que a conta antiga tinha (243):
            # descartado com a conta vazia, o nome civil voltaria a aparecer sem ninguém ter
            # pedido.
            from processo_seletivo.identidade.application import nome_social

            nome_social.gravar(
                destino,
                travada.nome_social,
                responsavel=nome_social.responsavel_de(travada.subject),
            )
        travada.delete()
    return True
