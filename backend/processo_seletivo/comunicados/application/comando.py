"""O contexto de um ato de comunicado: trava, autorização, estado, chave e reserva (T-005).

```text
command_context()                              # transação
  ↓
select_for_update() no Processo do Edital      # a trava que serializa número, sem efeito,
  ↓                                            # encerramento e cancelamento
base_do_comunicado(ator, processo, capacidade) # 404 fora do escopo; 403 no escopo, sem a base
  ↓
aceita_comunicado(processo, edital)            # o guardião do comunicado, onde mora a G-1
  ↓
chave COMUNICADOS_DO_EDITAL                    # desligada, ninguém escreve (FR-9481)
  ↓
reserve(...)                                   # idempotência, depois de autorizar
```

**Irmão de `comando_de_comissao`, e não ele** (plan, *Complexity Tracking*). Aquele autoriza
pela base da comissão — que aceita o Gestor — e chama `ensure_processo_accepts_changes`, a recusa
geral do Processo encerrado. Parametrizá-lo abriria a exceção da G-1 a todo ato da comissão, o
contrário da decisão de 16/12.

**Não usa `pode_gerir_comissao` nem `base_do_aviso`** (T-003): os dois aceitam `comissao:gerir`, que
é do Gestor, e daria a ele as duas capacidades contra a FR-9411. Do aviso vem só a ideia de a
presidência entrar pelo vínculo.

**A trava nunca recai sobre a tabela append-only**: o vigia `guardiao_de_travas.py` recusaria, e o
papel de execução não pode travar o que não pode alterar.
"""

from contextlib import contextmanager
from dataclasses import dataclass

from django.conf import settings

from processo_seletivo.comissoes.domain.autorizacao import (
    BASE_DA_PRESIDENCIA_DO_PROCESSO,
    Base,
    membro_ativo,
)
from processo_seletivo.comissoes.models import Funcao
from processo_seletivo.comunicados.domain import estado, nomes
from processo_seletivo.processos.models import Edital, ProcessoSeletivo
from processo_seletivo.seguranca.application.authorization import (
    base_de_permissao,
    require_authorization_base,
)
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.application.commands import command_context
from processo_seletivo.shared.idempotency import finish_batch, reserve

BASE_DE_ELABORAR = base_de_permissao("elaborar comunicados do Edital")
BASE_DE_PUBLICAR = base_de_permissao("publicar comunicados do Edital")
BASES = {
    nomes.ELABORAR: (BASE_DE_ELABORAR, BASE_DA_PRESIDENCIA_DO_PROCESSO),
    nomes.PUBLICAR: (BASE_DE_PUBLICAR, BASE_DA_PRESIDENCIA_DO_PROCESSO),
}
# Ler a página dos comunicados e abrir um rascunho: qualquer das duas (FR-9412).
LER = "ler"
BASES[LER] = (BASE_DE_ELABORAR, BASE_DE_PUBLICAR, BASE_DA_PRESIDENCIA_DO_PROCESSO)


def nao_encontrado():
    """A mesma resposta para tudo que o ator não alcança: existir já seria informação."""
    return DomainError("not_found", "Recurso não encontrado.", 404)


def habilitado():
    """A chave por ambiente (FR-9481, D-008): ligada fora de produção, desligada nela."""
    return bool(getattr(settings, "COMUNICADOS_DO_EDITAL", False))


def recusar_se_desligado():
    """Desligada a chave, as rotas da gestão respondem como recurso inexistente (T-011).

    404, e não 409: a funcionalidade não existe neste ambiente, e o inventário de negativas da `033`
    classifica a porta como as demais que não existem. Os já publicados continuam no portal, que não
    passa por aqui.
    """
    if not habilitado():
        raise nao_encontrado()


@dataclass(frozen=True)
class Permissoes:
    """O que o ator pode neste Processo — lido uma vez, para a tela desenhar (FR-9413, UX-1203)."""

    elabora: bool
    publica: bool

    @property
    def alguma(self):
        return self.elabora or self.publica


def _preside(ator, processo):
    membro = membro_ativo(ator, processo)
    return membro is not None and membro.funcao == Funcao.PRESIDENTE


def permissoes(ator, processo):
    """As duas perguntas numa leitura: a presidência custa uma consulta, e só se for preciso."""
    if ator is None or ator.institution_scope != processo.institution_scope:
        return Permissoes(False, False)
    ator = ator.no(processo.pk)
    elabora, publica = ator.can(nomes.ELABORAR), ator.can(nomes.PUBLICAR)
    if not (elabora and publica) and _preside(ator, processo):
        return Permissoes(True, True)
    return Permissoes(elabora, publica)


def base_do_comunicado(ator, processo, capacidade):
    """A base que autoriza a capacidade neste Processo, ou `None` (FR-9410, FR-9411).

    A capacidade do papel, ou a presidência da comissão **deste** Processo, que tem as duas pelo
    vínculo. `LER` aceita qualquer das duas capacidades.
    """
    if ator is None or ator.institution_scope != processo.institution_scope:
        return None
    ator = ator.no(processo.pk)
    pedidas = (nomes.ELABORAR, nomes.PUBLICAR) if capacidade == LER else (capacidade,)
    for pedida in pedidas:
        if ator.can(pedida):
            return Base(pedida)
    if _preside(ator, processo):
        return Base(nomes.BASE_PRESIDENCIA)
    return None


def exigir_base(ator, processo, capacidade):
    """A base, ou a recusa explicada (403): o ator está no escopo, e só lhe falta a permissão."""
    base = base_do_comunicado(ator, processo, capacidade)
    require_authorization_base(base is not None, bases=BASES[capacidade])
    return base


def edital_do_ator(ator, edital_id):
    """O Edital, se o ator o alcança pelo escopo — sem trava, para as leituras e as prévias."""
    if ator is None:
        raise nao_encontrado()
    edital = (
        Edital.objects.filter(pk=edital_id, institution_scope=ator.institution_scope)
        .select_related("processo")
        .first()
    )
    if edital is None:
        raise nao_encontrado()
    return edital


@dataclass
class Contexto:
    now: object
    processo: object
    edital: object
    base: object
    admissao: object
    reserva: object

    @property
    def repetido(self):
        return self.reserva is not None and self.reserva.response_status is not None

    @property
    def desfecho_anterior(self):
        return self.reserva.result_payload

    def concluir(self, status, payload):
        if self.reserva is not None:
            finish_batch(self.reserva, status, payload)


@contextmanager
def comando_de_comunicado(
    *,
    actor,
    edital_id,
    capacidade,
    operation=None,
    payload=None,
    idempotency_key="",
    so_descarte=False,
):
    """Abre a transação, trava, autoriza, confere o estado e a chave, e reserva. Cede o contexto.

    `so_descarte=True` é do descarte do rascunho (FR-9457): com o Edital cancelado, o estado não o
    recusa — é a única escrita que sai do rascunho de um Edital que não volta. A chave e a
    autorização continuam valendo.

    Sem `operation`, não reserva: a gravação do rascunho é protegida pela revisão, e não pela chave.
    """
    with command_context() as now:
        if actor is None:
            raise nao_encontrado()
        recusar_se_desligado()
        processo_id = (
            Edital.objects.filter(pk=edital_id, institution_scope=actor.institution_scope)
            .values_list("processo_id", flat=True)
            .first()
        )
        processo = (
            ProcessoSeletivo.objects.select_for_update()
            .filter(pk=processo_id, institution_scope=actor.institution_scope)
            .first()
            if processo_id is not None
            else None
        )
        if processo is None:
            raise nao_encontrado()
        # Relido depois da trava: o encerramento e o cancelamento travam o mesmo Processo, e o
        # estado que vale é o de agora, e não o de antes da fila.
        edital = Edital.objects.get(pk=edital_id)
        base = exigir_base(actor, processo, capacidade)
        if so_descarte and estado.so_descarte(processo, edital):
            admissao = estado.Admissao()
        else:
            admissao = estado.aceita_comunicado(processo, edital)
        reserva = (
            reserve(actor=actor, operation=operation, key=idempotency_key, payload=payload or {})
            if operation
            else None
        )
        yield Contexto(
            now=now,
            processo=processo,
            edital=edital,
            base=base,
            admissao=admissao,
            reserva=reserva,
        )
