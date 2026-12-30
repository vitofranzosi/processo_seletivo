"""O nome social da conta: informar, mudar, retirar, e qual valia numa data (243).

**Vale na hora, e em todas as inscrições da pessoa** (FR-14501), inclusive as enviadas: o decreto
garante o pedido a qualquer tempo. A inscrição guarda uma cópia, para que toda lista a traga na
linha que já lê, e só este módulo a grava.

**Ninguém confere, aprova nem telefona** (FR-14509). De quem tem menos de 18 anos, a pessoa declara
que o pedido é feito com o responsável, e diz o nome dele.

**A trilha diz o ato, e nunca o nome** (FR-14508).
"""

from django.db import transaction
from django.utils import timezone

from processo_seletivo.identidade.application.credenciais import registrar_ato
from processo_seletivo.identidade.models import CandidateIdentity, NomeSocialRegistrado
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.shared.idade import e_menor
from processo_seletivo.shared.nome_social import LIMITE
from processo_seletivo.shared.texto import dobrar

INFORMAR, MUDAR, RETIRAR = "INFORMAR_NOME_SOCIAL", "MUDAR_NOME_SOCIAL", "RETIRAR_NOME_SOCIAL"


def limpo(texto) -> str:
    """Um espaço só entre as palavras, e nenhum caractere que não se vê."""
    return " ".join("".join(c if c.isprintable() else " " for c in texto or "").split())


def pede_o_responsavel(*, novo, atual, nascimento, hoje) -> bool:
    """Só de quem informa ou muda o nome, tendo menos de 18 anos. Retirar não pede ninguém."""
    return bool(novo) and novo != atual and e_menor(nascimento, hoje)


def recusas(*, novo, atual, nome_civil, nascimento, responsavel, declarou, hoje) -> dict:
    """As recusas que a pessoa lê. **Nenhuma repete o que ela escreveu.**"""
    recusado = {}
    if len(novo) > LIMITE:
        recusado["nome_social"] = f"O nome social pode ter no máximo {LIMITE} caracteres."
    elif novo and not any(c.isalpha() for c in novo):
        recusado["nome_social"] = "Escreva o nome social com letras."
    elif novo and dobrar(novo) == dobrar(limpo(nome_civil)):
        # Quem não tem nome social costuma repetir o que acabou de escrever.
        recusado["nome_social"] = (
            "É igual ao nome civil. Se você não usa nome social, deixe este campo em branco."
        )
    if not recusado and pede_o_responsavel(
        novo=novo, atual=atual, nascimento=nascimento, hoje=hoje
    ):
        if not responsavel:
            recusado["responsavel_do_nome"] = "Informe o nome do seu responsável legal."
        elif len(responsavel) > LIMITE:
            recusado["responsavel_do_nome"] = (
                f"O nome do responsável pode ter no máximo {LIMITE} caracteres."
            )
        if not declarou:
            recusado["pedido_com_o_responsavel"] = (
                "Marque a declaração de que o pedido é feito com o seu responsável legal."
            )
    return recusado


def gravar(identidade, novo, *, responsavel="") -> bool:
    """Grava o nome e o leva às inscrições da pessoa. Devolve se alguma coisa mudou.

    `novo` vazio é a retirada. A conta fica travada: quem abre inscrição trava a mesma linha
    (`rascunho._travar_a_identidade`), e nenhuma nasce com o nome de antes.
    """
    with transaction.atomic():
        conta = CandidateIdentity.objects.select_for_update().get(pk=identidade.pk)
        if conta.nome_social == novo:
            return False
        operacao = RETIRAR if not novo else (MUDAR if conta.nome_social else INFORMAR)
        CandidateIdentity.objects.filter(pk=conta.pk).update(nome_social=novo)
        # Depois da conta: o gatilho da enviada só aceita o valor que ela tem.
        Inscricao.objects.filter(identity_subject=conta.subject).exclude(nome_social=novo).update(
            nome_social=novo
        )
        NomeSocialRegistrado.objects.create(
            subject=conta.subject,
            nome_social=novo,
            responsavel=responsavel if novo else "",
            registrado_em=timezone.now(),
        )
        registrar_ato(conta, operacao=operacao)
    return True


def valia_em(subject, instante) -> str:
    """O nome social que valia naquele instante, ou `""` (FR-14505)."""
    return (
        NomeSocialRegistrado.objects.filter(subject=subject, registrado_em__lte=instante)
        .order_by("-registrado_em", "-id")
        .values_list("nome_social", flat=True)
        .first()
        or ""
    )


def responsavel_de(subject) -> str:
    """Com quem o último pedido foi feito, ou `""`."""
    ultimo = NomeSocialRegistrado.objects.filter(subject=subject).order_by("-registrado_em", "-id")
    return ultimo.values_list("responsavel", flat=True).first() or ""


__all__ = [
    "INFORMAR",
    "MUDAR",
    "RETIRAR",
    "gravar",
    "limpo",
    "pede_o_responsavel",
    "recusas",
    "responsavel_de",
    "valia_em",
]
