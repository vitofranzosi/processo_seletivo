"""Exportar um Edital para um arquivo e iniciar outro Edital a partir dele (255).

**O molde é o do modelo do GPS** (`modelos_de_referencia.py`, `201`): o conteúdo não vem de uma
versão publicada neste banco, e sim de um arquivo; daí em diante é `copiar_conteudo`, a rotina do
reaproveitamento (`023`) e do modelo da instituição (`188`), que grava só por `replace_draft`. A
frase que governa as quatro origens é a mesma: o arquivo é ponto de partida, nunca continuação.

**Exportar não muda nada no Edital** (FR-15907). Lê a versão que vigora, os bytes dos anexos e a
Unidade, monta o arquivo e grava um evento. O arquivo não é guardado (FR-15906): a origem fica com
o resumo, e o mesmo resumo aparece no registro de quem importar (D-002).

**A conferência é a importação desfeita** (FR-15922), como na `183`: a importação inteira roda
numa transação que termina em exceção própria. No meio, lê o que a tela precisa dizer. Nenhuma
linha, evento, reserva de chave nem avanço de revisão sobrevive.

**O registro é a memória da importação** (FR-15927). A faixa de origem da composição, a lista do
que se refaz depois de publicar e a comparação da Revisão leem só dele: o arquivo não existe mais
em lugar nenhum.

**Sem substituição** (D-009). As outras origens aceitam trocar um rascunho com conteúdo, com
confirmação; esta só entra em rascunho vazio, por decisão do usuário.
"""

import hashlib
import re
import time
import unicodedata
from dataclasses import dataclass, field
from decimal import InvalidOperation

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import DataError, IntegrityError, transaction
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from processo_seletivo.auditoria.application import record_event
from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.editais import exportacao as contrato
from processo_seletivo.editais.application.reaproveitamento import (
    ORIGENS_ELEGIVEIS,
    copiar_conteudo,
    rascunho_vazio,
)
from processo_seletivo.editais.domain import modelos as dominio_dos_modelos
from processo_seletivo.editais.exportacao import arquivo, instalacao, refazer, retrato
from processo_seletivo.editais.exportacao.arquivo import Aberto, Recusa
from processo_seletivo.editais.models.anexos import ArtefatoAnexo
from processo_seletivo.processos.domain.finalizacao import ensure_processo_accepts_changes
from processo_seletivo.processos.models import Edital
from processo_seletivo.publicacoes.application.selectors import effective_version
from processo_seletivo.publicacoes.domain.elevacao import VERSOES_ELEVAVEIS, elevar
from processo_seletivo.publicacoes.models_retificacao import VersaoConsolidada
from processo_seletivo.seguranca.application.authorization import require_permission
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.application.commands import command_context
from processo_seletivo.shared.canonical import SCHEMA_VERSION, canonical_sha256
from processo_seletivo.shared.idempotency import finish as _finish_idempotency
from processo_seletivo.shared.idempotency import reserve

PERMISSAO = "edital:elaborar"
OPERACAO_DE_EXPORTACAO = "EXPORTAR_EDITAL"
OPERACAO_DE_IMPORTACAO = "IMPORTAR_EDITAL_EXPORTADO"
# A área da gravação do rascunho na trilha. Não é nome de etapa, como a das outras origens.
AREA = "Importação de Edital exportado"
VERSAO_DO_DETALHE = 1
NAO_ENCONTRADO = ("not_found", "Recurso não encontrado.", 404)
# As mesmas situações que servem de origem ao reaproveitamento (023, D-008), e pela mesma razão:
# o conteúdo de um Edital publicado já é público. O rascunho fica para depois (spec, fora de
# escopo): as confirmações dos modelos de etapa moram fora do conteúdo.
SITUACOES_EXPORTAVEIS = ORIGENS_ELEGIVEIS
INCONSISTENTE = "arquivo_inconsistente"
FALTA_A_FONTE = "fonte_do_sorteio_obrigatoria"
MENSAGEM_DO_INCONSISTENTE = (
    "O arquivo não descreve um Edital que o GPS consiga montar: o conteúdo dele não tem a forma "
    "que o GPS grava, ou cita o que não traz. Exporte o Edital de novo na origem."
)
# **O resumo confere, e o conteúdo ainda pode não ser um Edital**: quem monta o arquivo à mão refaz
# o resumo. O que a leitura e a cópia levantam diante de texto onde se espera objeto, de data que
# não existe ou de referência que o mapa não conhece vira recusa, com frase, e nunca página de
# erro (FR-15914) — achado da revisão de código: só a cópia estava protegida, e a conferência caía.
ERROS_DE_FORMA = (ValueError, KeyError, TypeError, AttributeError, InvalidOperation, RecursionError)
# E o que o banco recusa do mesmo conteúdo: rótulo maior que a coluna, duas ordens iguais de
# anexo. **Só estes dois**: a falha de concorrência ou de conexão não é culpa do arquivo.
ERROS_DE_BANCO = (IntegrityError, DataError)


def _inconsistente():
    return DomainError(INCONSISTENTE, MENSAGEM_DO_INCONSISTENTE, 422)


def _nome_do_anexo(declarado) -> str:
    """O nome original do anexo, só se for o que o envio comum aceitaria; senão, `anexo.pdf`.

    O manifesto não entra em resumo nenhum, e o nome vai ao cabeçalho da resposta que serve o
    anexo: quebra de linha ali derruba a página, e publicado o artefato fica congelado com ela.
    """
    nome = declarado.strip() if isinstance(declarado, str) else ""
    proibido = any(ord(c) < 32 or ord(c) == 127 or c in '"/\\' for c in nome)
    if not nome or len(nome) > 255 or proibido or not nome.lower().endswith(".pdf"):
        return "anexo.pdf"
    return nome


# ---- exportar -----------------------------------------------------------------------------------


@dataclass
class Previa:
    """O que a tela de exportar diz antes de a pessoa baixar. Só leitura."""

    edital: Edital
    versao: VersaoConsolidada
    resumo: dict
    anexos: list
    bytes_dos_anexos: int
    retificacoes_futuras: list
    recusa: str = ""


@dataclass
class Exportado:
    dados: bytes
    nome: str
    resumo_do_conteudo: str
    sha256: str


def _edital_exportavel(actor, edital_id):
    """O Edital do escopo, publicado ou encerrado — ou o 404 indistinguível (FR-15900)."""
    try:
        edital = Edital.objects.select_related("processo").get(
            pk=edital_id, institution_scope=actor.institution_scope
        )
    except (Edital.DoesNotExist, ValidationError, ValueError, TypeError) as exc:
        raise DomainError(*NAO_ENCONTRADO) from exc
    if edital.status not in SITUACOES_EXPORTAVEIS:
        raise DomainError(*NAO_ENCONTRADO)
    return edital


def _nome_do_arquivo(edital):
    """`gps-edital-14-2027-cefor.gps`: só letras, números e hífen, para qualquer sistema."""
    partes = f"gps-edital-{edital.number}-{edital.year}-{edital.institution_scope}"
    sem_acento = unicodedata.normalize("NFKD", partes).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-zA-Z0-9]+", "-", sem_acento).strip("-").lower() + contrato.EXTENSAO


def _anexos_da_versao(conteudo):
    """`[(dados, bytes)]` dos anexos que a versão cita, lidos dos artefatos congelados."""
    anexos = []
    for anexo in conteudo.get("attachments") or []:
        try:
            artefato = ArtefatoAnexo.objects.get(pk=anexo["artifactId"])
        except (ArtefatoAnexo.DoesNotExist, KeyError, ValueError, TypeError) as exc:
            raise DomainError(
                "origin_artifact_missing",
                "Este Edital referencia um anexo que não existe mais.",
                409,
            ) from exc
        anexos.append(
            (
                {
                    "id": str(anexo["id"]),
                    "rotulo": anexo.get("label", ""),
                    "nome": artefato.nome_original,
                },
                bytes(artefato.bytes),
            )
        )
    return anexos


def _futuras(edital, agora):
    """As versões já publicadas que ainda não vigoram: não entram no arquivo (FR-15901)."""
    return list(
        VersaoConsolidada.objects.filter(edital=edital, valid_from__gt=agora)
        .order_by("valid_from")
        .values_list("valid_from", flat=True)
        .distinct()
    )


def _recusa_por_tamanho(anexos):
    """A frase da FR-15909, ou vazio: o arquivo precisa caber no que a importação aceita."""
    limites = contrato.limites()
    if len(anexos) > limites.anexos:
        return (
            f"Este Edital tem {len(anexos)} anexos, e o arquivo exportado leva até "
            f"{limites.anexos}."
        )
    maior = max((len(corpo) for _, corpo in anexos), default=0)
    if maior > limites.anexo:
        return (
            f"Um anexo deste Edital tem {contrato.megabytes(maior)}, e o arquivo exportado leva "
            f"anexos de até {contrato.megabytes(limites.anexo)}."
        )
    total = sum(len(corpo) for _, corpo in anexos)
    # O conteúdo é texto e comprime; os anexos, quase nada. A folga é o conteúdo e o manifesto.
    if total + limites.conteudo > limites.arquivo:
        return (
            f"Os anexos deste Edital somam {contrato.megabytes(total)}, e o arquivo exportado "
            f"leva até {contrato.megabytes(limites.arquivo)}."
        )
    return ""


def previa_da_exportacao(*, actor, edital_id, agora=None) -> Previa:
    """O que vai no arquivo, sem gravar nem montar nada (UX-4701)."""
    require_permission(actor, PERMISSAO, edital_id=edital_id)
    agora = agora or timezone.now()
    edital = _edital_exportavel(actor, edital_id)
    versao = effective_version(edital_id=edital.pk, at=agora)
    conteudo = elevar(versao.content)
    anexos = _anexos_da_versao(versao.content)
    return Previa(
        edital=edital,
        versao=versao,
        resumo=resumo_do_conteudo(conteudo),
        anexos=[
            {"rotulo": dados["rotulo"], "nome": dados["nome"], "bytes": len(corpo)}
            for dados, corpo in anexos
        ],
        bytes_dos_anexos=sum(len(corpo) for _, corpo in anexos),
        retificacoes_futuras=_futuras(edital, agora),
        recusa=_recusa_por_tamanho(anexos),
    )


def _origem(edital, versao, agora):
    from processo_seletivo.unidades.application import selectors as unidades

    unidade = unidades.unidade(edital.institution_scope)
    return {
        "edital": f"{edital.number}/{edital.year}",
        "titulo": edital.title,
        "situacao": edital.status,
        "unidade": {
            "codigo": edital.institution_scope,
            "sigla": getattr(unidade, "sigla", "") or "",
            "nome": getattr(unidade, "nome", "") or "",
        },
        "producao": bool(getattr(settings, "AMBIENTE_DE_PRODUCAO", False)),
        "exportado_em": agora.isoformat(),
        "vigente_desde": versao.valid_from.isoformat(),
        "publicacoes": len(versao.applied_publications or []),
    }


def exportar_edital(*, actor, edital_id, depois_de_publicar=None, correlation_id="") -> Exportado:
    """O arquivo da configuração que vigora agora, e o registro de que foi exportado.

    `depois_de_publicar` é o que a interface leu das configurações feitas depois da publicação
    (D-007): só a existência, pelo nome da Etapa ou do Perfil. É conferido aqui, na forma.
    """
    require_permission(actor, PERMISSAO, edital_id=edital_id)
    with command_context() as now:
        edital = _edital_exportavel(actor, edital_id)
        # **`at=now`**, pela razão do reaproveitamento: o instante do registro é o da abertura do
        # comando, e a versão que ele diz ter exportado é a que vigorava nele.
        versao = effective_version(edital_id=edital.pk, at=now)
        anexos = _anexos_da_versao(versao.content)
        recusa = _recusa_por_tamanho(anexos)
        if recusa:
            raise DomainError("exportacao_grande_demais", recusa, 422)
        dados = arquivo.empacotar(
            # **Fiel** (D-002): o conteúdo como foi publicado, sem elevar e sem retirar nada. É o
            # que faz o resumo do arquivo ser o `content_hash` da versão, conferível nas duas
            # instalações. O que não se aplica no destino é a cópia que descarta.
            conteudo=versao.content,
            resumo_do_conteudo=versao.content_hash,
            origem=_origem(edital, versao, now),
            instalacao=instalacao.desta_instalacao(),
            depois_de_publicar=refazer.normalizar(depois_de_publicar),
            anexos=anexos,
        )
        nome = _nome_do_arquivo(edital)
        sha = hashlib.sha256(dados).hexdigest()
        record_event(
            actor=actor,
            permission=PERMISSAO,
            operation=OPERACAO_DE_EXPORTACAO,
            aggregate=edital,
            now=now,
            correlation_id=correlation_id,
            previous_state=edital.status,
            previous_revision=edital.revision,
            # O resumo do conteúdo, como a `201`: é ele que liga este registro ao de quem importar.
            reason=versao.content_hash,
            detalhe={
                "versao": VERSAO_DO_DETALHE,
                "contrato": contrato.CONTRATO,
                "arquivo": {"nome": nome, "sha256": sha, "bytes": len(dados)},
                "resumo_do_conteudo": versao.content_hash,
                "versao_do_conteudo": versao.content.get("schemaVersion"),
                "vigente_desde": versao.valid_from.isoformat(),
                "anexos": len(anexos),
            },
        )
        return Exportado(dados=dados, nome=nome, resumo_do_conteudo=versao.content_hash, sha256=sha)


def exportacoes_do_edital(edital):
    """Os registros de exportação deste Edital, da mais recente à mais antiga."""
    return RegistroAuditoria.objects.filter(
        aggregate_type="Edital", aggregate_id=edital.id, operation=OPERACAO_DE_EXPORTACAO
    ).order_by("-occurred_at")


# ---- ler ----------------------------------------------------------------------------------------


def abrir(dados: bytes) -> Aberto:
    """O arquivo lido e conferido contra os limites e a versão desta instalação, ou `Recusa`."""
    return arquivo.abrir(
        dados,
        limites=contrato.limites(),
        versao_vigente=SCHEMA_VERSION,
        versoes_convertidas=VERSOES_ELEVAVEIS,
        resumir=canonical_sha256,
    )


def resumo_do_conteudo(conteudo) -> dict:
    """As contagens que a tela mostra: o que entra, em números."""
    perfis = [p for p in conteudo.get("profiles") or [] if isinstance(p, dict)]
    etapas = [e for e in conteudo.get("stages") or [] if isinstance(e, dict)]
    return {
        "perfis": len(perfis),
        "vagas": sum(int(p.get("immediateVacancies") or 0) for p in perfis),
        "modalidades": sum(len(p.get("competitionModalities") or []) for p in perfis),
        "marcos": sum(len(p.get("classificationMilestones") or []) for p in perfis),
        "eventos": len(conteudo.get("schedule") or []),
        "etapas": len(etapas),
        "criterios": sum(len(e.get("criteria") or []) for e in etapas),
        "documentos": len(conteudo.get("documentRequirements") or []),
        "secoes": sum(
            1
            for s in conteudo.get("sections") or []
            if isinstance(s, dict) and s.get("type") != "GENERATED" and s.get("content")
        ),
        "anexos": len(conteudo.get("attachments") or []),
    }


def datas_do_arquivo(conteudo, *, agora=None):
    """Da primeira à última data, e se as inscrições já terminaram (FR-15928; 244, FR-14603)."""
    eventos = [e for e in conteudo.get("schedule") or [] if isinstance(e, dict)]
    instantes = []
    for evento in eventos:
        for chave in ("startAt", "endAt"):
            instante = parse_datetime(evento[chave]) if isinstance(evento.get(chave), str) else None
            if instante is not None:
                instantes.append(instante)
    if not instantes:
        return None
    inscricoes = next((e for e in eventos if e.get("isRegistrationPeriod")), None)
    termino = (
        parse_datetime(inscricoes["endAt"])
        if inscricoes and isinstance(inscricoes.get("endAt"), str)
        else None
    )
    return {
        "primeira": min(instantes),
        "ultima": max(instantes),
        "encerradas": bool(termino and termino < (agora or timezone.now())),
        "termino_das_inscricoes": termino,
    }


def _anexos_do_arquivo(aberto):
    """De onde vêm os bytes de cada anexo, para a cópia: do arquivo, pelo resumo (D-008)."""

    def de_onde(anexo):
        corpo = aberto.anexos[str(anexo.get("artifactHash"))]
        nome = _nome_do_anexo(aberto.dados_do_anexo(anexo.get("id")).get("nome"))
        return corpo, "application/pdf", nome

    return de_onde


# ---- importar -----------------------------------------------------------------------------------


@dataclass
class Conferencia:
    """O que a conferência diz antes de gravar (FR-15922)."""

    aberto: Aberto | None = None
    recusa: Recusa | None = None
    resumo: dict = field(default_factory=dict)
    revisar: list = field(default_factory=list)
    diferencas: list | None = None
    refazer: list = field(default_factory=list)
    datas: dict | None = None
    convertido: bool = False
    #: As fontes do sorteio que o arquivo declara e esta instalação não oferece, e as que ela
    #: oferece: sem a escolha de uma destas, não há o que conferir nem importar (FR-15945).
    fontes_ausentes: list = field(default_factory=list)
    fontes_daqui: list = field(default_factory=list)
    falta_a_fonte: bool = False
    pendencias_do_gps: list = field(default_factory=list)
    segundos: float = 0.0


class _Desfazer(Exception):
    pass


def _leitura_do_arquivo(aberto, fonte_do_sorteio=""):
    """O que se lê do arquivo sem gravar: o que entra, o que revisar, o que difere e o que refazer.

    `fonte_do_sorteio` é a escolha de quem importa, quando o Edital sorteia por fonte que esta
    instalação não oferece (FR-15945). Só vale se for uma das que a instalação oferece.
    """
    conteudo = elevar(aberto.conteudo)
    desta = instalacao.desta_instalacao()
    ausentes = instalacao.fontes_ausentes(conteudo, desta["fontes_do_sorteio"])
    escolhida = fonte_do_sorteio if fonte_do_sorteio in desta["fontes_do_sorteio"] else ""
    return {
        # As diferenças se leem do conteúdo como veio: é o que a origem ensaiou.
        "diferencas": instalacao.diferencas(
            instalacao.declarada(aberto.manifesto), desta, conteudo
        ),
        "conteudo": (
            instalacao.com_a_fonte(conteudo, ausentes, escolhida)
            if ausentes and escolhida
            else conteudo
        ),
        "resumo": resumo_do_conteudo(conteudo),
        "revisar": dominio_dos_modelos.itens_a_revisar(conteudo),
        "refazer": refazer.normalizar(aberto.manifesto.get("depois_de_publicar")),
        "convertido": aberto.versao < SCHEMA_VERSION,
        "fontes_ausentes": ausentes,
        "fontes_daqui": desta["fontes_do_sorteio"],
        "fonte_trocada": {"de": ausentes, "para": escolhida} if ausentes and escolhida else None,
        "falta_a_fonte": bool(ausentes) and not escolhida,
    }


def _leitura_conferida(aberto, fonte_do_sorteio=""):
    """A leitura, com as datas, ou a recusa de arquivo inconsistente (FR-15914)."""
    try:
        leitura = _leitura_do_arquivo(aberto, fonte_do_sorteio)
        return {**leitura, "datas": datas_do_arquivo(leitura["conteudo"])}
    except ERROS_DE_FORMA as exc:
        raise _inconsistente() from exc


def _origem_declarada(manifesto):
    """A origem que o arquivo declara, só nas chaves conhecidas e com os textos cortados."""
    origem = manifesto.get("origem") if isinstance(manifesto.get("origem"), dict) else {}
    unidade = origem.get("unidade") if isinstance(origem.get("unidade"), dict) else {}

    def texto(valor, tamanho=255):
        return str(valor)[:tamanho] if isinstance(valor, (str, int)) else ""

    return {
        "edital": texto(origem.get("edital"), 40),
        "titulo": texto(origem.get("titulo")),
        "situacao": texto(origem.get("situacao"), 20),
        "unidade": {chave: texto(unidade.get(chave), 120) for chave in ("codigo", "sigla", "nome")},
        "producao": origem.get("producao") is True,
        "exportado_em": texto(origem.get("exportado_em"), 40),
        "vigente_desde": texto(origem.get("vigente_desde"), 40),
        "publicacoes": origem.get("publicacoes")
        if isinstance(origem.get("publicacoes"), int)
        else 0,
    }


def importar_edital_exportado(
    *,
    actor,
    edital_id,
    expected_revision,
    dados: bytes,
    nome_do_arquivo="",
    idempotency_key="",
    correlation_id="",
    aberto=None,
    fonte_do_sorteio="",
):
    """Grava no rascunho vazio a configuração do arquivo. Uma transação, um evento (FR-15925).

    `edital:elaborar` no escopo do destino, e nada mais (FR-15921). Levanta `Recusa` se o arquivo
    não passa na leitura, e `DomainError` pelas regras do rascunho. `aberto` é o arquivo já lido,
    quando quem chama acabou de lê-lo.
    """
    require_permission(actor, PERMISSAO, edital_id=edital_id)
    aberto = aberto or abrir(dados)
    leitura = _leitura_conferida(aberto, fonte_do_sorteio)
    if leitura["falta_a_fonte"]:
        raise DomainError(
            FALTA_A_FONTE,
            "O Edital do arquivo sorteia por uma fonte que esta instalação não oferece. Escolha a "
            "fonte do sorteio deste Edital para importar.",
            422,
        )
    with command_context() as now:
        try:
            edital = (
                Edital.objects.select_for_update()
                .select_related("processo")
                .get(pk=edital_id, institution_scope=actor.institution_scope)
            )
        except (Edital.DoesNotExist, ValidationError, ValueError, TypeError) as exc:
            raise DomainError(*NAO_ENCONTRADO) from exc
        # Antes das precondições mutáveis (023, FR-017a): depois da primeira importação o
        # rascunho não está mais vazio, e a repetição do mesmo pedido tem de terminar onde o
        # primeiro terminou.
        idem = reserve(
            actor=actor,
            operation=f"edital:importar-exportado:{edital.pk}",
            key=idempotency_key,
            payload={"sha256": aberto.sha256, "fonte": fonte_do_sorteio},
        )
        if idem.result_id:
            return Edital.objects.get(pk=idem.result_id)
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
                "Este Edital já tem conteúdo composto. A importação só entra em rascunho vazio.",
                409,
            )
        try:
            copiar_conteudo(
                actor=actor,
                edital=edital,
                conteudo=leitura["conteudo"],
                expected_revision=expected_revision,
                correlation_id=correlation_id,
                area=AREA,
                now=now,
                anexos_de=_anexos_do_arquivo(aberto),
            )
        except DomainError:
            raise
        except (*ERROS_DE_FORMA, *ERROS_DE_BANCO) as exc:
            # O resumo confere e, ainda assim, o conteúdo não tem a forma de um Edital: alguém o
            # montou à mão. `remapear` falha alto diante de referência que o mapa não conhece, e o
            # banco, diante de rótulo que não cabe ou de ordem repetida. É aqui que as duas falhas
            # viram recusa em vez de erro (FR-15914); a transação do comando se desfaz na saída.
            raise _inconsistente() from exc
        edital.refresh_from_db()
        from processo_seletivo.publicacoes.application.publish_edital import edital_snapshot

        record_event(
            actor=actor,
            permission=PERMISSAO,
            operation=OPERACAO_DE_IMPORTACAO,
            aggregate=edital,
            now=now,
            correlation_id=correlation_id,
            previous_state=edital.status,
            previous_revision=expected_revision,
            reason=str(aberto.manifesto.get("resumo_do_conteudo") or ""),
            idempotency_key=idempotency_key,
            detalhe={
                "versao": VERSAO_DO_DETALHE,
                "contrato": contrato.CONTRATO,
                "arquivo": {
                    "nome": str(nome_do_arquivo or "")[:255],
                    "sha256": aberto.sha256,
                    "bytes": aberto.bytes,
                },
                "resumo_do_conteudo": str(aberto.manifesto.get("resumo_do_conteudo") or ""),
                "versao_do_conteudo": {"do_arquivo": aberto.versao, "aplicada": SCHEMA_VERSION},
                "origem": _origem_declarada(aberto.manifesto),
                "resumo": leitura["resumo"],
                "revisar": leitura["revisar"],
                "diferencas": leitura["diferencas"],
                # A fonte do sorteio escolhida ao importar, no lugar da que a instalação não
                # oferece: é a única coisa que a importação grava diferente do arquivo.
                "fonte_trocada": leitura["fonte_trocada"],
                "refazer": leitura["refazer"],
                # O rascunho como ficou, item a item, em resumos (D-006). É contra isto que a
                # Revisão diz o que mudou desde a importação.
                "retrato": retrato.tirar(edital_snapshot(edital)),
            },
        )
        _finish_idempotency(idem, edital, 200)
        return edital


def conferir_edital_exportado(
    *,
    actor,
    edital_id,
    expected_revision,
    dados: bytes,
    nome_do_arquivo="",
    depois=None,
    fonte_do_sorteio="",
) -> Conferencia:
    """A importação inteira, desfeita: o que a tela diz antes de gravar (FR-15922).

    A recusa da leitura e a do domínio voltam na conferência, com a frase; permissão, escopo,
    estado, revisão e rascunho com conteúdo sobem, porque não são do arquivo. `depois` recebe o
    Edital já importado, dentro da transação, e devolve o que o GPS diria dele.
    """
    inicio = time.perf_counter()
    conferencia = Conferencia()
    try:
        aberto = abrir(dados)
    except Recusa as recusa:
        conferencia.recusa = recusa
        conferencia.segundos = round(time.perf_counter() - inicio, 3)
        return conferencia
    try:
        leitura = _leitura_conferida(aberto, fonte_do_sorteio)
    except DomainError as recusa:
        conferencia.recusa = Recusa(INCONSISTENTE, recusa.detail)
        conferencia.segundos = round(time.perf_counter() - inicio, 3)
        return conferencia
    conferencia.aberto = aberto
    conferencia.fontes_ausentes = leitura["fontes_ausentes"]
    conferencia.fontes_daqui = leitura["fontes_daqui"]
    conferencia.falta_a_fonte = leitura["falta_a_fonte"]
    conferencia.resumo = leitura["resumo"]
    conferencia.revisar = leitura["revisar"]
    conferencia.diferencas = leitura["diferencas"]
    conferencia.refazer = refazer.linhas(leitura["refazer"])
    conferencia.convertido = leitura["convertido"]
    conferencia.datas = leitura["datas"]
    if conferencia.falta_a_fonte:
        # Sem a fonte não há rascunho que se grave: a conferência diz o que já sabe, e pede a
        # escolha antes de dizer o que faltará compor.
        conferencia.segundos = round(time.perf_counter() - inicio, 3)
        return conferencia
    try:
        with transaction.atomic():
            edital = importar_edital_exportado(
                actor=actor,
                edital_id=edital_id,
                expected_revision=expected_revision,
                dados=dados,
                nome_do_arquivo=nome_do_arquivo,
                idempotency_key=f"conferencia-do-exportado-{time.time_ns()}",
                aberto=aberto,
                fonte_do_sorteio=fonte_do_sorteio,
            )
            if depois is not None:
                conferencia.pendencias_do_gps = depois(edital)
            raise _Desfazer
    except _Desfazer:
        pass
    except DomainError as recusa:
        if recusa.status in (403, 404, 412) or recusa.code in ("invalid_state", "draft_not_empty"):
            raise
        conferencia.recusa = Recusa(
            INCONSISTENTE if recusa.code == INCONSISTENTE else "recusa_do_gps",
            recusa.detail,
            "" if recusa.code == INCONSISTENTE else "O GPS não aceita esta configuração como está.",
        )
    conferencia.segundos = round(time.perf_counter() - inicio, 3)
    return conferencia


# ---- a memória da importação --------------------------------------------------------------------


def importacao_do_exportado(edital):
    """O registro da importação de arquivo exportado mais recente deste Edital, ou `None`."""
    return (
        RegistroAuditoria.objects.filter(
            aggregate_type="Edital", aggregate_id=edital.id, operation=OPERACAO_DE_IMPORTACAO
        )
        .order_by("-occurred_at")
        .first()
    )


def o_que_mudou(registro, conteudo) -> list:
    """Parte por parte, o que mudou no rascunho desde a importação (FR-15960)."""
    detalhe = registro.detalhe or {}
    return retrato.comparar(detalhe.get("retrato"), conteudo)


def o_que_refazer(registro) -> list:
    """As frases do que existia na origem e se refaz aqui, lidas do registro (FR-15951)."""
    return refazer.linhas((registro.detalhe or {}).get("refazer"))
