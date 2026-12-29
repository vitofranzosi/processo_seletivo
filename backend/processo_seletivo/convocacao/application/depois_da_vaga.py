"""O que acontece depois da vaga confirmada, escrito pela comissão (241, US3).

Em parte dos Editais o próximo passo não está escrito, e a página só sabia mandar perguntar. Quem
sabe é a comissão, e aqui ela o diz uma vez, por Perfil, para todos.

**Não é ato do certame**: não muda prazo, vaga nem resultado, não manda e-mail e não é exigido por
ato nenhum. Por isso não tem conferência antes de gravar, e se refaz quando for preciso.
"""

from processo_seletivo.avaliacoes.application.trilha import auditar
from processo_seletivo.comissoes.application import comando_de_comissao, nao_encontrado
from processo_seletivo.convocacao.models import TextoDepoisDaVaga
from processo_seletivo.processos.domain.finalizacao import PROCESSO_FINAL
from processo_seletivo.processos.models import Edital
from processo_seletivo.publicacoes.application.selectors import effective_version
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.canonical import canonical_sha256

ESCREVER = "CONVOCACAO_DEPOIS_DA_VAGA"
TEXTO_MUDOU = "texto_depois_da_vaga_mudou"
TEXTO_INVALIDO = "texto_depois_da_vaga_invalido"


def ultimos(edital_id):
    """`{perfil_id: registro}` do último de cada Perfil, inclusive a retirada. Uma consulta."""
    registros = {}
    for registro in TextoDepoisDaVaga.objects.filter(edital_id=edital_id).order_by("criado_em"):
        registros[str(registro.perfil_id)] = registro
    return registros


def vigente(edital_id, perfil_id):
    """O texto que vale para o Perfil, ou `None`: nunca escrito, ou retirado."""
    ultimo = (
        TextoDepoisDaVaga.objects.filter(edital_id=edital_id, perfil_id=perfil_id)
        .order_by("-criado_em")
        .first()
    )
    return ultimo if ultimo is not None and ultimo.texto else None


def assinatura(registros):
    """O estado dos textos de todo o Edital, para o ato que alcança todos os Perfis."""
    return canonical_sha256(sorted(str(registro.id) for registro in registros.values()))


def admite_escrita(edital):
    """Se o ato ainda cabe. A tela pergunta o mesmo, e não oferece o que ele recusaria."""
    return edital.processo.status not in PROCESSO_FINAL and edital.status != Edital.Status.CANCELADO


def escrever(
    *,
    actor,
    processo_id,
    edital_id,
    perfil_id,
    texto,
    lido,
    em_todos=False,
    lido_de_todos="",
    idempotency_key,
    correlation_id,
):
    """Grava o texto do Perfil, ou o de todos os Perfis do Edital; vazio, retira (FR-14310).

    `lido` é o identificador do último registro que a tela mostrou: quem escreve sobre um texto que
    mudou depois disso é avisado, e não o apaga sem saber. `lido_de_todos` é a `assinatura` da mesma
    tela, e só se confere quando o ato alcança os outros Perfis.
    """
    texto = "\n".join((texto or "").splitlines()).strip()
    with comando_de_comissao(
        actor=actor,
        processo_id=processo_id,
        operation=ESCREVER,
        payload={
            "edital": str(edital_id),
            "perfil": str(perfil_id),
            "texto": texto,
            "em_todos": bool(em_todos),
        },
        idempotency_key=idempotency_key,
    ) as ctx:
        if ctx.repetido:
            return ctx.desfecho_anterior
        edital = Edital.objects.filter(pk=edital_id, processo=ctx.processo).first()
        if edital is None:
            raise nao_encontrado()
        versao = effective_version(edital_id=edital.id, at=ctx.now)
        perfis = [str(p["id"]) for p in versao.content.get("profiles") or []]
        if str(perfil_id) not in perfis:
            raise nao_encontrado()
        if edital.status == Edital.Status.CANCELADO:
            raise DomainError("invalid_state", "Este Edital foi cancelado.", 409)
        if len(texto) > TextoDepoisDaVaga.LIMITE:
            raise DomainError(
                TEXTO_INVALIDO,
                f"O texto tem {len(texto)} caracteres, e o limite é {TextoDepoisDaVaga.LIMITE}.",
                422,
                campo="texto",
            )
        atuais = ultimos(edital.id)
        ultimo = atuais.get(str(perfil_id))
        if (str(ultimo.id) if ultimo else "") != (lido or ""):
            raise DomainError(
                TEXTO_MUDOU,
                "Outra pessoa mudou este texto depois que você abriu a página. Confira o que está "
                "publicado agora, antes de salvar o seu.",
                409,
            )
        if em_todos and assinatura(atuais) != lido_de_todos:
            raise DomainError(
                TEXTO_MUDOU,
                "O texto de outro Perfil mudou depois que você abriu a página. Confira em quantos "
                "ele será substituído, antes de salvar o seu.",
                409,
            )
        alvos = [
            alvo
            for alvo in (perfis if em_todos else [str(perfil_id)])
            if texto != (atuais[alvo].texto if alvo in atuais else "")
        ]
        if not alvos:
            raise DomainError(
                TEXTO_INVALIDO,
                "Este já é o texto publicado. Nada foi gravado."
                if texto
                else "Escreva o que acontece depois da vaga confirmada.",
                422,
                campo="texto",
            )
        for alvo in alvos:
            registro = TextoDepoisDaVaga.objects.create(
                edital=edital,
                perfil_id=alvo,
                texto=texto,
                criado_por=str(getattr(actor, "subject", actor)),
                criado_em=ctx.now,
            )
            auditar(
                actor=actor,
                permissao=ctx.base.permissao,
                operation=ESCREVER,
                aggregate=registro,
                now=ctx.now,
                correlation_id=correlation_id,
                reason=(
                    f"Texto para depois da vaga confirmada, Perfil {alvo}, "
                    + ("publicado." if texto else "retirado.")
                ),
                idempotency_key=idempotency_key,
            )
        declarado = {"perfis": len(alvos), "retirado": not texto}
        ctx.concluir_sem_resultado(201, declarado)
        return declarado


__all__ = [
    "ESCREVER",
    "TEXTO_INVALIDO",
    "TEXTO_MUDOU",
    "admite_escrita",
    "assinatura",
    "escrever",
    "ultimos",
    "vigente",
]
