"""As TVs que mostram a central: criar o link, gerar outro, retirar (234).

**A chave é um segredo, e o GPS não a guarda** (FR-13605): só o resumo, que basta para conferi-la.
Quem a recebe é a resposta à criação, uma vez. São 128 bits sorteados, e não senha escolhida por
gente: um resumo simples basta (D-004).

**A última consulta mora aqui, e não na leitura** (FR-13610): é a única escrita que consultar a
central provoca, só quando quem consulta é uma TV, e no máximo uma por minuto.
"""

import hashlib
import secrets
from datetime import timedelta

from django.db import IntegrityError, transaction

from processo_seletivo.auditoria.application import record_event
from processo_seletivo.captacao import convites
from processo_seletivo.captacao.models import Televisao
from processo_seletivo.inscricoes.domain.periodo import ABERTO, FUTURO, SUSPENSO
from processo_seletivo.processos.models import Edital
from processo_seletivo.seguranca.application.authorization import (
    base_de_permissao,
    require_authorization_base,
)
from processo_seletivo.shared.api.problems import DomainError

#: Escrita também, por extenso, em `interface/identidade.py`; `tests/captacao/test_televisoes.py`
#: prende as duas pontas.
PERMISSAO = "captacao:gerir_televisoes"

LIMITE_DO_NOME = 80
INTERVALO_DO_REGISTRO = timedelta(minutes=1)

# Sem `i`, `l`, `o`, `0` e `1`: numa TV, o endereço às vezes é digitado no controle remoto.
ALFABETO = "abcdefghjkmnpqrstuvwxyz23456789"
TAMANHO_DA_CHAVE = 26

EM_VIGOR, RETIRADO = "vigente", "revogado"


def exigir_permissao(ator):
    require_authorization_base(
        ator.can(PERMISSAO), bases=[base_de_permissao("mostrar a central de captação numa TV")]
    )


# --- A chave --------------------------------------------------------------------------------------


def _nova_chave():
    return "".join(secrets.choice(ALFABETO) for _ in range(TAMANHO_DA_CHAVE))


def resumir(chave):
    return hashlib.sha256(chave.encode()).hexdigest()


def pelo_resumo(resumo):
    """A TV cujo link está em vigor, ou `None`. Lida a cada consulta: retirar vale na seguinte."""
    return em_vigor().filter(resumo=resumo).first() if resumo else None


# --- A lista --------------------------------------------------------------------------------------


def em_vigor():
    return Televisao.objects.filter(retirada_em__isnull=True)


def editais_a_escolher(unidade, agora):
    """Os publicados da unidade que recebem, podem voltar a receber ou ainda vão abrir."""
    ids = Edital.objects.filter(
        institution_scope__iexact=unidade, status=Edital.Status.PUBLICADO
    ).values_list("pk", flat=True)
    estados = (ABERTO, SUSPENSO, FUTURO)
    escolhiveis = [
        pk
        for pk, periodo in convites.periodos(list(ids), agora).items()
        if periodo.estado in estados
    ]
    return Edital.objects.filter(pk__in=escolhiveis).order_by("year", "number")


def _da_unidade(ator, televisao_id):
    televisao = em_vigor().filter(pk=televisao_id, unidade=ator.institution_scope).first()
    if televisao is None:
        raise convites.nao_encontrado()
    return televisao


# --- Os atos --------------------------------------------------------------------------------------


def _registrar(ator, televisao, operacao, de, para, agora, correlation_id):
    # O nome é o do aparelho, e diz de qual se trata. A chave e o resumo não vão à trilha.
    record_event(
        actor=ator,
        permission=PERMISSAO,
        operation=operacao,
        aggregate=televisao,
        now=agora,
        correlation_id=correlation_id,
        previous_state=de,
        new_state=para,
        new_revision=None,
        detalhe={"nome": televisao.nome},
    )


def criar(*, ator, nome, editais=(), rodizio=False, agora, correlation_id=""):
    """`(televisao, chave)`. A chave só existe aqui: depois, resta o resumo."""
    exigir_permissao(ator)
    nome = " ".join((nome or "").split())
    if not nome or len(nome) > LIMITE_DO_NOME:
        raise DomainError("nome_invalido", "Dê um nome à TV, com até 80 letras.", 422)
    pedidos = set(editais)
    escolhidos = [
        edital
        for edital in (editais_a_escolher(ator.institution_scope, agora) if pedidos else ())
        if str(edital.pk) in pedidos
    ]
    if len(escolhidos) != len(pedidos):
        raise DomainError(
            "edital_fora_da_escolha",
            "Um dos Editais marcados não está mais disponível. Confira a lista e crie de novo.",
            409,
        )
    chave = _nova_chave()
    try:
        with transaction.atomic():
            televisao = Televisao.objects.create(
                unidade=ator.institution_scope,
                nome=nome,
                rodizio=rodizio,
                resumo=resumir(chave),
                link_de=agora,
                criada_por=ator.subject,
                criada_em=agora,
            )
            televisao.editais.set(escolhidos)
            _registrar(ator, televisao, "televisao.criar", "", EM_VIGOR, agora, correlation_id)
    except IntegrityError as erro:
        raise DomainError(
            "nome_repetido",
            "Já existe uma TV com este nome. Se o link dela se perdeu, gere outro na lista.",
            409,
        ) from erro
    return televisao, chave


def gerar_outro(*, ator, televisao_id, link_de, agora, correlation_id=""):
    """`(televisao, chave)`: o link anterior para de valer, e o nome e as escolhas ficam.

    `link_de` é o instante do link que a pessoa via ao pedir. Sem ele, o segundo clique mataria o
    link que ela acabou de copiar (EC-7).
    """
    exigir_permissao(ator)
    televisao = _da_unidade(ator, televisao_id)
    chave = _nova_chave()
    with transaction.atomic():
        trocados = (
            em_vigor()
            .filter(pk=televisao.pk, link_de=link_de)
            .update(resumo=resumir(chave), link_de=agora, consultou_em=None)
        )
        if not trocados:
            raise DomainError(
                "link_ja_trocado",
                "O link desta TV já tinha sido trocado. Se você não copiou o novo, gere outro.",
                409,
            )
        _registrar(ator, televisao, "televisao.trocar", EM_VIGOR, EM_VIGOR, agora, correlation_id)
    return televisao, chave


def retirar(*, ator, televisao_id, agora, correlation_id=""):
    """A TV para na consulta seguinte; as outras não são tocadas (FR-13608)."""
    exigir_permissao(ator)
    televisao = _da_unidade(ator, televisao_id)
    with transaction.atomic():
        retiradas = (
            em_vigor().filter(pk=televisao.pk).update(retirada_em=agora, retirada_por=ator.subject)
        )
        if retiradas:
            _registrar(
                ator, televisao, "televisao.retirar", EM_VIGOR, RETIRADO, agora, correlation_id
            )
    return televisao


def registrar_consulta(televisao, agora):
    ultima = televisao.consultou_em
    if ultima is None or agora - ultima >= INTERVALO_DO_REGISTRO:
        # Pelo resumo, e não só pela TV: a consulta que estava em curso com o link antigo não pode
        # dizer que o novo, gerado no meio dela, já foi aberto.
        em_vigor().filter(pk=televisao.pk, resumo=televisao.resumo).update(consultou_em=agora)
