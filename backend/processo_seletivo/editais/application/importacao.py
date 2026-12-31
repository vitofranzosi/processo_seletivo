"""Iniciar um Edital a partir de um arquivo de configuração (183).

**O molde é o do reaproveitamento** (`editais/application/reaproveitamento.py`, `023`), e a frase
que o governa vale aqui palavra por palavra: o arquivo é ponto de partida, nunca continuação. Três
decisões vêm de lá, pelas mesmas razões:

- **a escrita entra por `replace_draft`**, onde moram as regras do rascunho — uma segunda porta para
  as mesmas invariantes é o defeito que o repositório mais evita (D-003);
- **a reserva da chave vem antes das precondições mutáveis**: a operação muda a precondição que
  seria conferida (depois da primeira importação o rascunho não está vazio);
- **uma transação, um evento de trilha** com a origem — aqui, o resumo do arquivo.

**A conferência é a importação desfeita** (D-004). `conferir_importacao` executa
`importar_configuracao` inteira num `atomic` e o desfaz por exceção própria. Lê, no meio, o que a
tela precisa dizer — as pendências do GPS, por uma função recebida, porque a aplicação não importa
a interface. Medido na prova de conceito: de 70 a 170 ms, sem resíduo. `replace_draft` registra só
um `on_commit` vazio, que não dispara num rollback, e nenhum comando daqui envia aviso.

**A proveniência mora na trilha** (D-009). O `detalhe` do evento `IMPORTAR_CONFIGURACAO` guarda de
onde veio cada objeto, por identidade, e o que a extração declarou que falta — e nenhum valor
normativo: a fonte autoritativa continua sendo o rascunho (Princípio II).
"""

import hashlib
import time
from dataclasses import dataclass, field

from django.conf import settings
from django.db import transaction

from processo_seletivo.auditoria.application import record_event
from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.editais.application.draft import replace_draft
from processo_seletivo.editais.application.reaproveitamento import rascunho_vazio
from processo_seletivo.editais.domain.teto import teto_declarado
from processo_seletivo.editais.importacao import CONTRATO, leitura
from processo_seletivo.editais.importacao.leitura import Problema, Recusa
from processo_seletivo.editais.importacao.traducao import resumo_das_decisoes, traduzir
from processo_seletivo.processos.domain.finalizacao import ensure_processo_accepts_changes
from processo_seletivo.processos.models import Edital
from processo_seletivo.seguranca.application.authorization import require_permission
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.application.commands import command_context
from processo_seletivo.shared.idempotency import finish as _finish_idempotency
from processo_seletivo.shared.idempotency import reserve

PERMISSAO = "edital:elaborar"
OPERACAO = "IMPORTAR_CONFIGURACAO"
OPERACAO_DA_MARCA = "CONFERIR_IMPORTACAO"
# A área da gravação do rascunho na trilha. Não é nome de etapa, de propósito, como a do reuso.
AREA = "Importação de arquivo de configuração"
VERSAO_DO_DETALHE = 1

TRADUCAO, DECISOES, DOMINIO = "traducao", "decisoes", "dominio"


@dataclass
class Preparo:
    documento: dict
    traducao: object
    sha256: str
    bytes: int


@dataclass
class Conferencia:
    preparo: Preparo | None = None
    recusa: Recusa | None = None
    pendencias_do_gps: list = field(default_factory=list)
    segundos: float = 0.0


class _Desfazer(Exception):
    pass


def resumo_do_conteudo(conteudo: bytes) -> str:
    return hashlib.sha256(conteudo).hexdigest()


def preparar(conteudo: bytes, *, edital, decisoes, provisorio=False) -> Preparo:
    """Leitura e tradução: as camadas que não leem o banco. Levanta `Recusa`."""
    documento = leitura.ler(
        conteudo,
        limite_bytes=settings.EDITAL_IMPORTACAO_LIMITE_BYTES,
        profundidade=settings.EDITAL_IMPORTACAO_PROFUNDIDADE,
    )
    traducao = traduzir(
        documento,
        decisoes,
        provisorio=provisorio,
        destino={"numero": edital.number, "ano": edital.year, "titulo": edital.title},
    )
    if traducao.bloqueios:
        raise Recusa(
            TRADUCAO,
            [Problema(f"«{b['rotulo']}»: {b['texto']}", b["ref"]) for b in traducao.bloqueios],
        )
    return Preparo(documento, traducao, resumo_do_conteudo(conteudo), len(conteudo))


def _recusa_do_dominio(exc: DomainError, traducao) -> Recusa:
    """A recusa de `replace_draft`, nomeando o objeto pela referência do arquivo (FR-8536)."""
    origem = traducao.origens.get(str(exc.identidade or ""))
    if origem is None:
        inverso = {uuid: ref for ref, uuid in traducao.mapa.items()}
        ref = inverso.get(str(exc.identidade or ""), "")
        onde, rotulo = ref, ""
    else:
        onde, rotulo = origem["ref"], origem["rotulo"]
    mensagem = f"«{rotulo}»: {exc.detail}" if rotulo else exc.detail
    return Recusa(DOMINIO, [Problema(mensagem, onde)])


def _detalhe(preparo: Preparo, nome_do_arquivo: str) -> dict:
    traducao, documento = preparo.traducao, preparo.documento
    return {
        "versao": VERSAO_DO_DETALHE,
        "contrato": CONTRATO,
        "arquivo": {
            "nome": nome_do_arquivo[:300],
            "sha256": preparo.sha256,
            "bytes": preparo.bytes,
        },
        "fonte": documento["fonte"],
        "produzido_por": documento["produzido_por"],
        "origens": traducao.origens,
        "pendencias": documento.get("pendencias") or [],
        "nao_importados": traducao.nao_importados,
        "derivados": traducao.derivados,
        "decisoes": traducao.decisoes,
        "avisos": traducao.avisos,
        "extensoes": traducao.extensoes,
        "resumo": traducao.resumo,
    }


def importar_configuracao(
    *,
    actor,
    edital_id,
    expected_revision,
    conteudo: bytes,
    decisoes: dict,
    nome_do_arquivo: str,
    idempotency_key: str,
    correlation_id: str = "",
    provisorio: bool = False,
):
    """Grava a configuração no rascunho vazio. Devolve `(edital, preparo)`; levanta `Recusa`.

    `provisorio` é só da conferência: completa as decisões em aberto com valores neutros, para o
    domínio dizer o que diria do resto. A importação definitiva com decisão pendente é recusada.
    """
    require_permission(actor, PERMISSAO, edital_id=edital_id)
    with command_context() as now:
        try:
            edital = (
                Edital.objects.select_for_update()
                .select_related("processo")
                .get(pk=edital_id, institution_scope=actor.institution_scope)
            )
        except Edital.DoesNotExist as exc:
            raise DomainError("not_found", "Recurso não encontrado.", 404) from exc
        preparo = preparar(conteudo, edital=edital, decisoes=decisoes, provisorio=provisorio)
        if preparo.traducao.pendentes and not provisorio:
            raise Recusa(
                DECISOES,
                [Problema(p.pergunta, p.ref) for p in preparo.traducao.pendentes],
            )
        # Antes das precondições mutáveis (023, FR-017a). O payload é o que vincula a repetição ao
        # mesmo arquivo e às mesmas decisões: outra combinação com a mesma chave é conflito.
        idem = reserve(
            actor=actor,
            operation=f"edital:importar:{edital.pk}",
            key=idempotency_key,
            payload={
                "sha256": preparo.sha256,
                "decisoes": resumo_das_decisoes(decisoes or {}),
                "revisao": expected_revision,
            },
        )
        if idem.result_id:
            return Edital.objects.get(pk=idem.result_id), preparo
        ensure_processo_accepts_changes(edital.processo)
        if edital.status != Edital.Status.EM_ELABORACAO:
            raise DomainError(
                "invalid_state", "Somente Edital em elaboração pode ser editado.", 409
            )
        if edital.revision != expected_revision:
            raise DomainError("stale_revision", "A revisão informada está obsoleta.", 412)
        if not rascunho_vazio(edital):
            raise DomainError(
                "draft_not_empty",
                "Este Edital já tem conteúdo composto, e a importação só parte de um rascunho "
                "vazio.",
                409,
            )
        # Pela regra do teto, e não pelo comando dele: o comando abriria outra transação e outra
        # revisão, como o reaproveitamento já recusou (A-10).
        Edital.objects.filter(pk=edital.pk).update(
            max_inscricoes_por_candidato=teto_declarado(preparo.traducao.teto),
            # A regra de validade (187, FR-8948): a forma já foi conferida pelo esquema, e o
            # comando dela não é chamado pela razão do teto, logo acima.
            validade=preparo.traducao.validade,
        )
        payload = preparo.traducao.payload
        try:
            replace_draft(
                actor=actor,
                edital_id=edital.pk,
                expected_revision=expected_revision,
                profiles=payload["profiles"],
                schedule=payload["schedule"],
                stages=payload["stages"],
                sections=payload["sections"],
                document_requirements=payload["documentRequirements"],
                draw_method=payload["drawMethod"],
                correlation_id=correlation_id,
                area=AREA,
            )
        except DomainError as exc:
            if exc.status == 422 or exc.code == "identifier_belongs_to_another_edital":
                raise _recusa_do_dominio(exc, preparo.traducao) from exc
            raise
        edital.refresh_from_db()
        record_event(
            actor=actor,
            permission=PERMISSAO,
            operation=OPERACAO,
            aggregate=edital,
            now=now,
            correlation_id=correlation_id,
            previous_state=edital.status,
            previous_revision=expected_revision,
            idempotency_key=idempotency_key,
            reason=f"{nome_do_arquivo[:120]} · {CONTRATO} · sha256 {preparo.sha256}",
            detalhe=_detalhe(preparo, nome_do_arquivo),
        )
        _finish_idempotency(idem, edital, 200)
        return edital, preparo


def conferir_importacao(
    *, actor, edital_id, expected_revision, conteudo, decisoes, nome_do_arquivo, depois=None
) -> Conferencia:
    """A importação inteira, desfeita: o que o GPS diria, sem gravar nada (FR-8534).

    `depois(edital)` é chamado dentro da transação, com o rascunho importado, e devolve as
    pendências que a tela mostra. A recusa de leitura, tradução ou domínio volta na conferência; a
    de permissão, escopo, estado, revisão e rascunho vazio sobe como `DomainError`, porque não é do
    arquivo.
    """
    conferencia = Conferencia()
    inicio = time.perf_counter()
    try:
        with transaction.atomic():
            edital, preparo = importar_configuracao(
                actor=actor,
                edital_id=edital_id,
                expected_revision=expected_revision,
                conteudo=conteudo,
                decisoes=decisoes,
                nome_do_arquivo=nome_do_arquivo,
                idempotency_key=f"conferencia-{time.time_ns()}",
                provisorio=True,
            )
            conferencia.preparo = preparo
            if depois is not None:
                conferencia.pendencias_do_gps = depois(edital)
            raise _Desfazer
    except _Desfazer:
        pass
    except Recusa as recusa:
        conferencia.recusa = recusa
        if recusa.camada == DOMINIO:
            # A tradução que o domínio recusou continua útil à tela: o que entraria, o que não.
            edital = Edital.objects.get(pk=edital_id)
            try:
                conferencia.preparo = preparar(
                    conteudo, edital=edital, decisoes=decisoes, provisorio=True
                )
            except Recusa:
                pass
    conferencia.segundos = round(time.perf_counter() - inicio, 3)
    return conferencia


# ---- a importação durante a elaboração ----------------------------------------------------------


def _modelos_por_tipo():
    from processo_seletivo.editais.models.cronograma import EventoCronograma
    from processo_seletivo.editais.models.documentos import DocumentoExigido
    from processo_seletivo.editais.models.etapas import CriterioAvaliacao, EtapaAvaliacao
    from processo_seletivo.editais.models.perfis import ModalidadeConcorrencia, PerfilVaga

    return {
        "perfil": (PerfilVaga, "edital"),
        "modalidade": (ModalidadeConcorrencia, "perfil__edital"),
        "evento": (EventoCronograma, "cronograma__edital"),
        "etapa": (EtapaAvaliacao, "edital"),
        "criterio": (CriterioAvaliacao, "etapa__edital"),
        "documento": (DocumentoExigido, "edital"),
    }


def importacao_do_edital(edital) -> dict | None:
    """A importação mais recente do Edital, com as marcas e a origem vigente (FR-8546 a FR-8549)."""
    evento = (
        RegistroAuditoria.objects.filter(
            aggregate_type="Edital", aggregate_id=edital.pk, operation=OPERACAO
        )
        .order_by("-occurred_at")
        .first()
    )
    if evento is None or not isinstance(evento.detalhe, dict):
        return None
    detalhe = evento.detalhe
    # Uma marca por pessoa e por item, na ordem em que foram feitas: outra pessoa pode registrar a
    # própria conferência de um item já conferido (FR-8550, clarificação de 10/12), e a primeira
    # continua sendo a que tira o item da contagem "a conferir".
    marcas = {}
    for marca in RegistroAuditoria.objects.filter(
        aggregate_type="Edital", aggregate_id=edital.pk, operation=OPERACAO_DA_MARCA
    ).order_by("occurred_at", "event_id"):
        dados = marca.detalhe or {}
        if dados.get("importacao") == str(evento.event_id):
            do_item = marcas.setdefault(dados.get("item"), [])
            if all(m.actor_subject != marca.actor_subject for m in do_item):
                do_item.append(marca)

    # A origem vigente: o objeto continua existindo com aquela identidade? Uma consulta por tipo.
    origens = detalhe.get("origens") or {}
    vivos = set()
    for tipo, (modelo, caminho) in _modelos_por_tipo().items():
        ids = [uuid for uuid, origem in origens.items() if origem.get("tipo") == tipo]
        if ids:
            vivos.update(
                str(i)
                for i in modelo.objects.filter(**{caminho: edital, "pk__in": ids}).values_list(
                    "pk", flat=True
                )
            )

    def itens(lista, prefixo):
        def com_marcas(item, chave):
            do_item = marcas.get(chave, [])
            return {
                **item,
                "chave": chave,
                "marca": do_item[0] if do_item else None,
                "marcas": do_item,
                "marcado_por": {m.actor_subject for m in do_item},
            }

        return [com_marcas(item, f"{prefixo}:{indice}") for indice, item in enumerate(lista)]

    pendencias = itens(detalhe.get("pendencias") or [], "pendencia")
    nao_importados = itens(detalhe.get("nao_importados") or [], "nao_importado")
    a_conferir = sum(1 for item in pendencias + nao_importados if item["marca"] is None)
    return {
        "evento": evento,
        "detalhe": detalhe,
        "pendencias": pendencias,
        "nao_importados": nao_importados,
        "decisoes": detalhe.get("decisoes") or [],
        "derivados": detalhe.get("derivados") or [],
        "avisos": detalhe.get("avisos") or [],
        "origens": [
            {**origem, "vigente": uuid in vivos}
            for uuid, origem in sorted(
                origens.items(), key=lambda par: (par[1].get("pagina") or 0, par[1].get("ref", ""))
            )
        ],
        "a_conferir": a_conferir,
    }


def marcar_conferido(*, actor, edital_id, item: str, correlation_id: str = ""):
    """Registra que alguém conferiu um item da importação (FR-8550, D-010). Não se desfaz."""
    require_permission(actor, PERMISSAO, edital_id=edital_id)
    with command_context() as now:
        try:
            # Com trava: dois cliques concorrentes leriam "sem marca" e gravariam dois eventos
            # append-only para o mesmo item (revisão do PR 593).
            edital = Edital.objects.select_for_update().get(
                pk=edital_id, institution_scope=actor.institution_scope
            )
        except Edital.DoesNotExist as exc:
            raise DomainError("not_found", "Recurso não encontrado.", 404) from exc
        if edital.status != Edital.Status.EM_ELABORACAO:
            raise DomainError(
                "invalid_state", "Somente Edital em elaboração pode ser editado.", 409
            )
        importacao = importacao_do_edital(edital)
        if importacao is None:
            raise DomainError("not_found", "Recurso não encontrado.", 404)
        alvo = next(
            (
                linha
                for linha in importacao["pendencias"] + importacao["nao_importados"]
                if linha["chave"] == item
            ),
            None,
        )
        if alvo is None:
            raise DomainError("not_found", "Recurso não encontrado.", 404)
        # Idempotente por pessoa, e não por item: o clique duplo de quem já marcou devolve a marca
        # dela; a conferência de outra pessoa grava a própria (FR-8550). A trava acima impede que
        # dois cliques concorrentes da mesma pessoa leiam "sem marca" e gravem dois eventos.
        da_pessoa = next((m for m in alvo["marcas"] if m.actor_subject == actor.subject), None)
        if da_pessoa is not None:
            return da_pessoa
        return record_event(
            actor=actor,
            permission=PERMISSAO,
            operation=OPERACAO_DA_MARCA,
            aggregate=edital,
            now=now,
            correlation_id=correlation_id,
            previous_state=edital.status,
            previous_revision=edital.revision,
            reason=(alvo.get("texto") or "")[:200],
            detalhe={"importacao": str(importacao["evento"].event_id), "item": item},
        )
