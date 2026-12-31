"""Os modelos de referência do GPS: leitura, aplicação, conferência e reconstrução (201).

**Aplicar é o núcleo da cópia com outra fonte** (D-003). O conteúdo vem do arquivo da versão atual
no catálogo, elevado na leitura como o de uma versão publicada (D-002) e deslocado pela data-âncora
(D-007); daí em diante é `copiar_conteudo`, o mesmo núcleo do reaproveitamento e do modelo da
instituição, que grava só por `replace_draft` (FR-10417). Trava, reserva da chave, precondições e o
evento de trilha ficam aqui, como na `188`, e pelas mesmas razões.

**O evento é a memória da aplicação** (FR-10424 a FR-10426, D-010). Grava a chave, a versão, o
resumo do arquivo, a versão de esquema do instante, a âncora e o resumo do conteúdo **aplicado** —
elevado e deslocado, antes das identidades novas, que são aleatórias. O banner e a trilha do
derivado leem só dele: uma versão nova, um nome novo ou a retirada do modelo não mudam o que o
derivado diz de si. E `reconstruir` refaz o conteúdo aplicado a partir dele, mesmo depois de uma
entrega que acrescentou degrau ao esquema.

**Nenhuma regra de submissão ou de publicação nasce aqui** (FR-10453). A âncora no passado aplica,
porque é rascunho: a submissão cobra o que já cobra.
"""

import copy
import hashlib
import json
import time
from dataclasses import dataclass, field
from datetime import date

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from processo_seletivo.auditoria.application import record_event
from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.editais.application.modelos import (
    ELABORAR,
    NAO_ENCONTRADO,
    Aplicabilidade,
    exigir_leitura,
)
from processo_seletivo.editais.application.reaproveitamento import (
    _descartar_anexos,
    copiar_conteudo,
    rascunho_vazio,
)
from processo_seletivo.editais.domain import modelos as dominio
from processo_seletivo.editais.domain import referencia
from processo_seletivo.editais.referencia import catalogo
from processo_seletivo.processos.domain.finalizacao import ensure_processo_accepts_changes
from processo_seletivo.processos.models import Edital
from processo_seletivo.publicacoes.domain.elevacao import elevar
from processo_seletivo.seguranca.application.authorization import require_permission
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.application.commands import command_context
from processo_seletivo.shared.canonical import SCHEMA_VERSION, canonical_sha256
from processo_seletivo.shared.idempotency import finish as _finish_idempotency
from processo_seletivo.shared.idempotency import reserve

OPERACAO = "APLICAR_MODELO_DE_REFERENCIA"
ORIGEM = "referencia"
# A área da gravação do rascunho, a mesma do modelo da instituição: para quem lê a trilha do
# Edital, a etapa que mudou é a mesma — o rascunho veio de um modelo.
AREA = "Modelo de Edital"
VERSAO_DO_DETALHE = 1

FALTA_A_ANCORA = (
    "ancora_obrigatoria",
    "Informe a data para calcular o Cronograma, entre 2000 e 2100: sem ela o modelo não tem como "
    "dar data aos Eventos.",
    422,
)


# ---- leitura ------------------------------------------------------------------------------------


def oferecidos():
    """Os modelos que esta entrega oferece, pelo nome, sem consulta ao banco (research T-010)."""
    return sorted(catalogo.atual().ofertas.values(), key=lambda oferta: oferta.modelo.nome)


def obter(actor, chave):
    """A oferta, ou o 404 indistinguível: chave inexistente, retirada ou arquivo que não confere.

    Os três respondem igual (FR-10435): distinguir diria que existe um arquivo corrompido, e não
    há nada que quem elabora possa fazer com isso.
    """
    exigir_leitura(actor)
    oferta = catalogo.atual().oferta(chave)
    if oferta is None:
        raise DomainError(*NAO_ENCONTRADO)
    return oferta


def origem_em_palavras(modelo, versao):
    """ "Adaptado do Edital 58/2026 do Cefor/Ifes · versão 1, de 21/12/2026" (UX-2100, UX-2101)."""
    return (
        f"Adaptado do {modelo.edital_de_referencia} · versão {versao.numero}, de "
        f"{versao.lancada_em.strftime('%d/%m/%Y')}"
    )


@dataclass
class FichaDeReferencia:
    """O modelo do GPS como a biblioteca e o detalhe o mostram."""

    oferta: catalogo.Oferta
    conteudo: dict
    caracteristicas: list = field(default_factory=list)
    resumo: dict = field(default_factory=dict)
    itens_a_revisar: list = field(default_factory=list)
    grupos_a_revisar: list = field(default_factory=list)
    sintese: dict = field(default_factory=dict)
    sorteia: bool = False
    distancias: list = field(default_factory=list)
    ancora: date | None = None
    datas: list | None = None
    secoes: list = field(default_factory=list)

    @property
    def modelo(self):
        return self.oferta.modelo

    @property
    def versao(self):
        return self.oferta.versao

    @property
    def origem(self):
        return origem_em_palavras(self.modelo, self.versao)

    @property
    def anexos_esperados(self):
        return self.oferta.arquivo.get("anexos_esperados") or []

    @property
    def nomes(self):
        """Os nomes de Perfis, Etapas e documentos, para a leitura do modelo inteiro (FR-10413)."""
        return {
            "perfis": [
                perfil.get("name") or perfil.get("code")
                for perfil in self.conteudo.get("profiles") or []
            ],
            "etapas": [
                etapa.get("name")
                for etapa in sorted(
                    self.conteudo.get("stages") or [], key=lambda e: e.get("order") or 0
                )
            ],
            "documentos": [
                documento.get("name")
                for documento in self.conteudo.get("documentRequirements") or []
            ],
        }


def _conteudo_elevado(oferta):
    # Cópia funda: a oferta é do catálogo, carregado uma vez por processo, e quem ler a ficha não
    # pode alterar o que a aplicação seguinte vai copiar.
    return elevar(copy.deepcopy(oferta.conteudo))


def itens_a_revisar(oferta, conteudo):
    return dominio.itens_a_revisar_da_referencia(
        conteudo, oferta.arquivo.get("trechos"), oferta.arquivo.get("anexos_esperados")
    )


def ficha(oferta, *, ancora=None, hoje=None):
    """A ficha do modelo; com a âncora, também as datas calculadas, sem gravar nada (FR-10454)."""
    conteudo = _conteudo_elevado(oferta)
    itens = itens_a_revisar(oferta, conteudo)
    modelo = oferta.modelo
    return FichaDeReferencia(
        oferta=oferta,
        conteudo=conteudo,
        caracteristicas=dominio.caracteristicas(conteudo),
        resumo=dominio.resumo_do_conteudo(conteudo),
        itens_a_revisar=itens,
        grupos_a_revisar=dominio.itens_por_categoria(itens),
        sintese=dominio.sintese_das_etapas(conteudo),
        sorteia=dominio.declara_sorteio(conteudo),
        distancias=referencia.distancias(
            conteudo, ancora_id=modelo.ancora, da_ancora=modelo.da_ancora
        ),
        ancora=ancora,
        datas=(
            referencia.datas_calculadas(
                conteudo,
                ancora_id=modelo.ancora,
                data=ancora,
                hoje=hoje or timezone.localdate(),
            )
            if ancora is not None
            else None
        ),
        secoes=[
            {"titulo": secao.get("title") or secao.get("key"), "texto": secao.get("content")}
            for secao in referencia.secoes_redigidas(conteudo)
        ],
    )


def biblioteca(actor, *, busca="", categoria=""):
    """Os modelos do GPS, com a busca e o filtro da `188` (FR-10410, FR-10411)."""
    exigir_leitura(actor)
    fichas = [ficha(oferta) for oferta in oferecidos()]
    if categoria:
        fichas = [item for item in fichas if item.modelo.categoria == categoria]
    return [
        item
        for item in fichas
        if dominio.corresponde_a_busca(
            busca,
            item.modelo.nome,
            item.modelo.finalidade,
            *(caracteristica.rotulo for caracteristica in item.caracteristicas),
        )
    ]


def aplicacoes_do_modelo_de_referencia(chave, versao=None):
    """As aplicações de um modelo do GPS, lidas da trilha, por chave e por versão (FR-10427)."""
    consulta = RegistroAuditoria.objects.filter(operation=OPERACAO, detalhe__chave=chave)
    if versao is not None:
        consulta = consulta.filter(detalhe__versao_do_modelo=versao)
    return consulta


# ---- aplicação ----------------------------------------------------------------------------------


def _data(valor):
    """A data informada, ou `None` quando falta, não é data ou cai fora da janela aceita."""
    if not isinstance(valor, date):
        try:
            valor = date.fromisoformat(str(valor or "").strip())
        except ValueError:
            return None
    return valor if referencia.ancora_aceitavel(valor) else None


def aplicar_modelo_de_referencia(
    *,
    actor,
    edital_id,
    chave,
    data_ancora,
    expected_revision,
    idempotency_key="",
    correlation_id="",
    substituindo=False,
):
    """Grava no rascunho vazio a versão atual do modelo, com o Cronograma na âncora informada.

    `edital:elaborar` no escopo do destino, e nada mais (FR-10420). Uma transação (FR-10418).
    """
    require_permission(actor, ELABORAR, edital_id=edital_id)
    data = _data(data_ancora)
    if data is None:
        # Sem data não há o que pedir: a recusa vem antes de qualquer leitura, e não grava nada.
        raise DomainError(*FALTA_A_ANCORA, campo="ancora")
    with command_context() as now:
        try:
            edital = (
                Edital.objects.select_for_update()
                .select_related("processo")
                .get(pk=edital_id, institution_scope=actor.institution_scope)
            )
        except (Edital.DoesNotExist, ValidationError, ValueError, TypeError) as exc:
            # `ValidationError` pela razão do `023`: o identificador chega de formulário, e
            # `UUIDField` a levanta para texto que não é UUID.
            raise DomainError(*NAO_ENCONTRADO) from exc
        # **Antes das precondições mutáveis e antes de ler o catálogo** (FR-10418), pela razão da
        # `188`: a repetição de uma aplicação concluída devolve o Edital, ainda que uma entrega
        # tenha trocado a versão ou retirado o modelo no intervalo. A versão não entra no payload —
        # é do catálogo, e a chave identifica o pedido —; **a data entra** (FR-10446): a mesma
        # chave com outra data é outro pedido, e responde conflito.
        idem = reserve(
            actor=actor,
            operation=f"edital:aplicar-modelo-de-referencia:{edital.pk}",
            key=idempotency_key,
            payload={"chave": chave, "ancora": data.isoformat()},
        )
        if idem.result_id:
            return Edital.objects.get(pk=idem.result_id)
        oferta = catalogo.atual().oferta(chave)
        if oferta is None:
            raise DomainError(*NAO_ENCONTRADO)
        ensure_processo_accepts_changes(edital.processo)
        if edital.status != Edital.Status.EM_ELABORACAO:
            raise DomainError(
                "invalid_state", "Somente Edital em elaboração pode ser editado.", 409
            )
        if edital.revision != expected_revision:
            raise DomainError("stale_revision", "A revisão informada está obsoleta.", 412)
        if not rascunho_vazio(edital):
            if not substituindo:
                raise DomainError(
                    "draft_not_empty",
                    "Este Edital já tem conteúdo composto. Para partir de um modelo é preciso "
                    "confirmar a substituição do que já está aqui.",
                    409,
                )
            _descartar_anexos(edital)
        modelo, versao = oferta.modelo, oferta.versao
        conteudo = referencia.deslocar(
            _conteudo_elevado(oferta), ancora_id=modelo.ancora, data=data
        )
        resumo_aplicado = canonical_sha256(conteudo)
        copiar_conteudo(
            actor=actor,
            edital=edital,
            conteudo=conteudo,
            expected_revision=expected_revision,
            correlation_id=correlation_id,
            area=AREA,
            now=now,
        )
        edital.refresh_from_db()
        ancora = referencia.evento_da_ancora(conteudo, modelo.ancora)
        record_event(
            actor=actor,
            permission=ELABORAR,
            operation=OPERACAO,
            aggregate=edital,
            now=now,
            correlation_id=correlation_id,
            previous_state=edital.status,
            previous_revision=expected_revision,
            # O resumo do conteúdo, como a `023` grava o identificador da versão: é ele que
            # responde de que versão o Edital partiu, e ele não muda com o nome do modelo.
            reason=versao.resumo_do_conteudo,
            idempotency_key=idempotency_key,
            detalhe={
                "versao": VERSAO_DO_DETALHE,
                "origem": ORIGEM,
                "chave": modelo.chave,
                "nome": modelo.nome,
                "versao_do_modelo": versao.numero,
                "lancada_em": versao.lancada_em.isoformat(),
                "resumo": versao.resumo_do_conteudo,
                "esquema": SCHEMA_VERSION,
                "resumo_aplicado": resumo_aplicado,
                "edital_de_referencia": modelo.edital_de_referencia,
                "ancora": {
                    "id": modelo.ancora,
                    "evento": (ancora or {}).get("description", ""),
                    "data": data.isoformat(),
                },
                "revisar": itens_a_revisar(oferta, conteudo),
            },
        )
        _finish_idempotency(idem, edital, 200)
        return edital


class _Desfazer(Exception):
    pass


def conferir_modelo_de_referencia(*, actor, edital_id, chave, expected_revision, data_ancora=None):
    """A aplicação inteira, desfeita: se o modelo se aplica a este Edital (FR-10414, FR-10447).

    Com a data informada, ou a do dia. A técnica da `188`: a recusa do domínio volta como
    inaplicável, com a mensagem; permissão, escopo, estado, revisão e modelo retirado sobem, porque
    não são do conteúdo do modelo. Nenhuma linha, evento, reserva de chave nem avanço de revisão
    sobrevive à transação desfeita.
    """
    inicio = time.perf_counter()
    resposta = Aplicabilidade(aplicavel=False)
    try:
        with transaction.atomic():
            aplicar_modelo_de_referencia(
                actor=actor,
                edital_id=edital_id,
                chave=chave,
                data_ancora=_data(data_ancora) or timezone.localdate(),
                expected_revision=expected_revision,
                idempotency_key=f"conferencia-de-referencia-{time.time_ns()}",
                substituindo=True,
            )
            resposta.aplicavel = True
            raise _Desfazer
    except _Desfazer:
        pass
    except DomainError as recusa:
        if recusa.status in (403, 404, 412) or recusa.code in ("invalid_state",):
            raise
        resposta.motivo = recusa.detail
    resposta.segundos = round(time.perf_counter() - inicio, 3)
    return resposta


# ---- a memória da aplicação ---------------------------------------------------------------------


def origem_por_modelo_de_referencia(edital):
    """O evento de aplicação de modelo do GPS mais recente deste Edital, ou `None`."""
    return (
        RegistroAuditoria.objects.filter(
            aggregate_type="Edital", aggregate_id=edital.id, operation=OPERACAO
        )
        .order_by("-occurred_at")
        .first()
    )


class ReconstrucaoImpossivel(Exception):
    """O evento aponta um arquivo que o repositório não tem, ou que não é o que foi lançado."""


def reconstruir(evento, *, ate=None):
    """O conteúdo que a aplicação gravou, refeito a partir do evento (FR-10426, D-010).

    Carrega o arquivo pela chave e pela versão registradas — do catálogo inteiro, e não só das
    ofertas: o modelo pode ter sido retirado —, confere o resumo do arquivo, eleva **até** a versão
    de esquema registrada e desloca pela âncora registrada. Devolve `(conteudo, resumo)`; quem
    chama compara o resumo com `resumo_aplicado`.
    """
    detalhe = evento.detalhe or {}
    modelo = catalogo.atual().modelo(detalhe.get("chave"))
    versao = modelo.versao(detalhe.get("versao_do_modelo")) if modelo is not None else None
    if versao is None:
        raise ReconstrucaoImpossivel(
            f"o catálogo não registra {detalhe.get('chave')}, versão "
            f"{detalhe.get('versao_do_modelo')}"
        )
    dados = catalogo.atual().bytes_do_arquivo(modelo.chave, versao.numero)
    if dados is None or hashlib.sha256(dados).hexdigest() != versao.resumo_do_arquivo:
        raise ReconstrucaoImpossivel(
            f"o arquivo de {modelo.chave}, versão {versao.numero}, falta ou não é o lançado"
        )
    arquivo = json.loads(dados)
    if canonical_sha256(arquivo["conteudo"]) != detalhe.get("resumo"):
        raise ReconstrucaoImpossivel("o resumo do conteúdo não é o que o evento gravou")
    ancora = detalhe.get("ancora") or {}
    conteudo = referencia.deslocar(
        elevar(arquivo["conteudo"], ate=ate if ate is not None else detalhe["esquema"]),
        ancora_id=ancora.get("id") or modelo.ancora,
        data=date.fromisoformat(ancora["data"]),
    )
    return conteudo, canonical_sha256(conteudo)
