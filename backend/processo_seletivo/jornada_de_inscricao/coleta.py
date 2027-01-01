"""O que o portal conta à medição, passo a passo (266).

**Nada aqui muda a resposta à pessoa.** Cada passo é uma gravação própria, fora da transação de
qualquer ato, com espera curta e sem exceção: se não der, a jornada fica sem aquele passo, ou sem
linha, e a inscrição segue. O relatório compara as jornadas com as inscrições abertas e diz quando a
medição falhou (`leitura.py`).

**A linha se acha pela sessão**, que guarda só o identificador dela, por vaga. Quem sai da conta, ou
troca de aparelho, começa outra; as duas se juntam na leitura, pela conta ou pelo e-mail.
"""

import logging
import uuid
from contextlib import contextmanager
from datetime import timedelta

from django.conf import settings
from django.db import connection, transaction
from django.db.models import Case, F, Q, Value, When
from django.db.models.functions import Coalesce
from django.utils import timezone

from processo_seletivo.identidade.models import CandidateEmail, DesafioDeAcesso
from processo_seletivo.jornada_de_inscricao.models import Comeco, JornadaDeInscricao, PassoPerdido

logger = logging.getLogger("processo_seletivo.jornada_de_inscricao")

CHAVE = "portal_jornadas"
#: Quantas vagas uma sessão guarda. Ninguém escolhe vinte: é o teto do que a sessão cresce.
VAGAS_POR_SESSAO = 20
ESPERA_POR_TRAVA_MS = 100
DURACAO_MAXIMA_MS = 300
#: A conta criada há menos que isto ainda é "primeiro acesso": quem entrou e só depois escolheu.
CONTA_NOVA = timedelta(days=1)


def ligada() -> bool:
    return bool(getattr(settings, "JORNADA_DE_INSCRICAO", False))


@contextmanager
def _transacao_curta():
    """Desiste em vez de esperar."""
    # Os dois limites valem até o fim da transação. Dentro da de outro, valeriam para ela.
    de_fora = not connection.in_atomic_block
    with transaction.atomic():
        if de_fora and connection.vendor == "postgresql":
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT set_config('lock_timeout', %s, true),"
                    " set_config('statement_timeout', %s, true)",
                    [f"{ESPERA_POR_TRAVA_MS}ms", f"{DURACAO_MAXIMA_MS}ms"],
                )
        yield


@contextmanager
def _sem_atrapalhar(passo, vaga=None):
    """Engole a própria falha, e deixa anotado que ela houve."""
    try:
        with _transacao_curta():
            yield
    except Exception as erro:  # noqa: BLE001 — a medição não pode mudar a resposta à pessoa
        _anotar_a_perda(passo, vaga)
        # Só a classe: a mensagem de um erro de banco repete o que se quis gravar.
        logger.error(
            "O passo da jornada não foi gravado (%s).",
            type(erro).__name__,
            extra={"code": "jornada_nao_gravada", "operation": passo},
        )


def _anotar_a_perda(passo, vaga):
    """Noutra tabela, que pode estar livre quando a da jornada não está."""
    if vaga is None:
        return
    try:
        with _transacao_curta():
            PassoPerdido.objects.create(edital_id=vaga[0], passo=passo, ocorrido_em=timezone.now())
    except Exception:  # noqa: BLE001 — o log que vem a seguir é o que resta
        return


def _vaga(edital_id, perfil_id):
    return f"{edital_id}:{perfil_id}"


def _da_vaga(session, vaga):
    return (session.get(CHAVE) or {}).get(_vaga(*vaga)) if vaga else None


def _comeco(conta, completo, agora):
    if completo:
        return Comeco.COMPLETO
    return Comeco.PRIMEIRO_ACESSO if conta.created_at > agora - CONTA_NOVA else Comeco.INCOMPLETO


def clicou(session, vaga, *, conta=None, completo=False, recebe, anota_a_perda=True):
    """O clique em "Inscrever-se nesta vaga", o primeiro e os seguintes.

    `recebe` é uma pergunta, e não um valor: só se faz ao criar a linha, porque lê o Edital. Clique
    em vaga que não existe ou não recebe inscrição não é começo de jornada.
    """
    if not ligada():
        return
    agora = timezone.now()
    with _sem_atrapalhar("clicou", vaga if anota_a_perda else None):
        if _continua(_da_vaga(session, vaga), conta, completo, agora) or not recebe():
            return
        nova = JornadaDeInscricao.objects.create(
            id=uuid.uuid4(),
            edital_id=vaga[0],
            perfil_id=vaga[1],
            clicou_em=agora,
            movimento_em=agora,
            pessoa=conta.subject if conta else "",
            ja_identificada=conta is not None,
            comeco=_comeco(conta, completo, agora) if conta else "",
        )
        guardadas = list((session.get(CHAVE) or {}).items())[-(VAGAS_POR_SESSAO - 1) :]
        session[CHAVE] = {**dict(guardadas), _vaga(*vaga): str(nova.pk)}


def _continua(jornada, conta, completo, agora):
    """O clique repetido é da jornada que a sessão já tem? Então só dá sinal de vida.

    **Sem conta, e com o e-mail já informado, não é**: num laboratório, quem clica é a pessoa
    seguinte. Sendo a mesma, ela informa o mesmo e-mail, e a leitura junta as duas linhas.

    **Com conta, e sem código confirmado a caminho daqui**, a pessoa entrou por outra porta: o
    e-mail e o código foram dispensados. Se ela o tinha informado para esta vaga, foi por ele.
    """
    if jornada is None:
        return False
    linha = JornadaDeInscricao.objects.filter(pk=jornada, fechada=False)
    if conta is None:
        return linha.filter(pessoa="", email_em__isnull=True).update(movimento_em=agora)
    return linha.filter(pessoa__in=["", conta.subject]).update(
        movimento_em=agora,
        pessoa=conta.subject,
        codigo_em=Case(
            When(email_em__isnull=False, then=Coalesce("codigo_em", Value(agora))),
            default=F("codigo_em"),
        ),
        ja_identificada=Case(
            When(email_em__isnull=True, codigo_em__isnull=True, then=Value(True)),
            default=F("ja_identificada"),
        ),
        comeco=_se_vazio(conta, completo, agora),
    )


def _se_vazio(conta, completo, agora):
    return Case(When(comeco="", then=Value(_comeco(conta, completo, agora))), default=F("comeco"))


def pediu_codigo(session, vaga, pedido_id, *, recebe):
    """O e-mail foi informado a caminho desta vaga.

    Sem `pedido_id`, o limite de envios barrou o código: o e-mail foi informado do mesmo jeito, e o
    pedido anterior, se houve, continua sendo o que leva a ele.

    **Quem chegou por um endereço recebido não clicou na vaga**, e a jornada dele começa aqui (274):
    o botão do código já abre a inscrição, e sem isto ela não teria começo.
    """
    if not ligada() or vaga is None:
        return
    if _da_vaga(session, vaga) is None:
        # Sem anotar a perda: se o clique já falhou, ela é da mesma pessoa, e contaria em dobro.
        clicou(session, vaga, recebe=recebe, anota_a_perda=False)
    jornada = _da_vaga(session, vaga)
    if jornada is None:
        return
    agora = timezone.now()
    campos = {"movimento_em": agora, "email_em": Coalesce("email_em", Value(agora))}
    if pedido_id is not None:
        campos["pedido_id"] = pedido_id
    with _sem_atrapalhar("pediu_codigo", vaga):
        JornadaDeInscricao.objects.filter(pk=jornada, fechada=False).update(**campos)


def entrou(session, vaga, *, conta, completo):
    """O código foi confirmado.

    O passo é da vaga a caminho da qual a pessoa entrou. As outras são dela, e ganham só a conta: as
    que esta sessão clicou sem informar e-mail, e as de qualquer aparelho em que ela pediu o código
    por um e-mail desta conta — que amanhã pode ter outro.
    """
    if not ligada():
        return
    agora = timezone.now()
    guardadas = list((session.get(CHAVE) or {}).values())
    jornada = _da_vaga(session, vaga)
    with _sem_atrapalhar("entrou", vaga if jornada else None):
        abertas = JornadaDeInscricao.objects.filter(fechada=False)
        if jornada:
            abertas.filter(pk=jornada).update(
                movimento_em=agora,
                pessoa=conta.subject,
                email_em=Coalesce("email_em", Value(agora)),
                codigo_em=Coalesce("codigo_em", Value(agora)),
                comeco=_se_vazio(conta, completo, agora),
            )
        abertas.filter(
            Q(pk__in=guardadas, pedido_id__isnull=True, email_em__isnull=True)
            | Q(
                pedido_id__in=DesafioDeAcesso.objects.filter(
                    email_canonico__in=CandidateEmail.objects.filter(
                        identidade__subject=conta.subject
                    ).values("email_canonico")
                ).values("pk")
            ),
            pessoa="",
        ).update(pessoa=conta.subject)


def juntou_as_contas(de, para):
    """A conta vazia foi descartada, e o que ela começou é da conta que ficou (010, FR-053)."""
    if not ligada():
        return
    with _sem_atrapalhar("juntou_as_contas"):
        JornadaDeInscricao.objects.filter(pessoa=de, fechada=False).update(pessoa=para)


def completou_o_cadastro(session, vaga):
    jornada = _da_vaga(session, vaga)
    if not ligada() or jornada is None:
        return
    agora = timezone.now()
    with _sem_atrapalhar("completou_o_cadastro", vaga):
        JornadaDeInscricao.objects.filter(pk=jornada, fechada=False).update(
            movimento_em=agora, cadastro_em=Coalesce("cadastro_em", Value(agora))
        )


def esquecer(session):
    """Quem usar o computador depois começa a própria jornada."""
    session.pop(CHAVE, None)


__all__ = [
    "CHAVE",
    "clicou",
    "completou_o_cadastro",
    "entrou",
    "esquecer",
    "juntou_as_contas",
    "ligada",
    "pediu_codigo",
]
