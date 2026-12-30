"""Quem da comissão ainda não consegue entrar no GPS, e quem resolve (248, FR-15108, FR-15109).

**Só diz; não decide nada.** Integrar a comissão não dá acesso à unidade: sem vínculo vigente nela
não há `Actor` (FR-3018 da `106`), e a pessoa lê "Sem acesso vigente". A comissão mostrava uma
equipe pronta, e a equipe não entrava. Mudar essa regra é outra decisão, que não se toma aqui.
"""

from dataclasses import dataclass

from django.contrib.auth import get_user_model
from django.db.models import Exists, OuterRef

from processo_seletivo.seguranca.acessos import ADMINISTRADOR_DE_ACESSOS
from processo_seletivo.seguranca.application.acessos import nome_legivel, vigentes
from processo_seletivo.seguranca.autenticacao import PREFIXO_DO_IDENTIFICADOR


@dataclass(frozen=True)
class Situacao:
    """Por que a pessoa não entra: `texto` vai junto do nome, e `resolve` diz o que fazer."""

    codigo: str
    texto: str
    resolve: str


SEM_CONTA = Situacao(
    "sem-conta",
    "sem conta institucional",
    "O que foi digitado não é de ninguém que já entrou no GPS. Remova e inclua pelo e-mail de quem "
    "já entrou.",
)
SEM_ACESSO = Situacao(
    "sem-acesso",
    "ainda sem acesso à unidade",
    "Falta o papel Integrante da unidade, ou outro, que a administração de acessos concede.",
)
SUSPENSA = Situacao(
    "suspensa", "com o acesso suspenso", "A administração institucional reativa o acesso."
)


#: Com o seletor de demonstração ligado, a identidade digitada entra por ele: não é falta de acesso.
DEMONSTRACAO = Situacao("demonstracao", "sem conta institucional", "")


def e_institucional(subject):
    return (subject or "").startswith(PREFIXO_DO_IDENTIFICADOR)


def marcar(membros, escopo, *, demonstracao):
    """Põe `acesso` em cada membro e devolve os que não entram, para o aviso da tela."""
    situacoes = sem_acesso_a_unidade({m.identity_subject for m in membros}, escopo)
    fora = []
    for membro in membros:
        situacao = situacoes.get(membro.identity_subject)
        if situacao is SEM_CONTA and demonstracao:
            situacao = DEMONSTRACAO
        membro.acesso = situacao
        if situacao is not None and situacao is not DEMONSTRACAO:
            fora.append(membro)
    # Juntas por motivo, para a tela explicar cada um uma vez; dentro dele, a ordem da comissão.
    return sorted(fora, key=lambda membro: membro.acesso.codigo)


def sem_acesso_a_unidade(subjects, escopo):
    """`{subject: Situacao}` dos que não entram na unidade, numa consulta. Quem entra não aparece.

    O texto que não é identificador institucional sai como `SEM_CONTA`, sem consulta: é a
    identidade de demonstração, ou o membro digitado antes da recusa (FR-15107).
    """
    situacoes = {s: SEM_CONTA for s in subjects if not e_institucional(s)}
    institucionais = [s for s in subjects if e_institucional(s)]
    if not institucionais:
        return situacoes
    contas = {
        username: (ativa, tem_vinculo)
        for username, ativa, tem_vinculo in get_user_model()
        .objects.filter(username__in=institucionais)
        .annotate(tem_vinculo=Exists(vigentes().filter(pessoa=OuterRef("pk"), escopo=escopo)))
        .values_list("username", "is_active", "tem_vinculo")
    }
    for subject in institucionais:
        ativa, tem_vinculo = contas.get(subject, (None, False))
        if ativa is None:
            situacoes[subject] = SEM_CONTA
        elif not ativa:
            situacoes[subject] = SUSPENSA
        elif not tem_vinculo:
            situacoes[subject] = SEM_ACESSO
    return situacoes


def quem_administra_os_acessos(escopo):
    """Os nomes de quem concede acesso na unidade, para a tela dizer a quem pedir."""
    return [
        nome_legivel(vinculo.pessoa)
        for vinculo in vigentes()
        .filter(escopo=escopo, papel=ADMINISTRADOR_DE_ACESSOS, pessoa__is_active=True)
        .select_related("pessoa")
        .order_by("pessoa__first_name", "pessoa__username")
    ]
