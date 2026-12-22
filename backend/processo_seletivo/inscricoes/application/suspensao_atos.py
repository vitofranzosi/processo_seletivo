"""A suspensão e a retomada das inscrições (194): o comando, a prévia e os dois atos.

**Módulo próprio, separado das leituras** (`suspensao.py`): as leituras são importadas pelo núcleo
do recebimento (rascunho, envio, cancelamento), e os atos puxam o compositor do documento, os
avisos e o registro de unidades. Juntos, o núcleo passaria a importar tudo isso, e o ciclo de
imports seria questão de tempo. Este módulo reexporta as leituras, para quem precisa das duas.
"""

import hashlib
import re
from contextlib import contextmanager
from dataclasses import dataclass, field
from types import SimpleNamespace

from django.conf import settings
from django.db import IntegrityError, InternalError, transaction
from django.db.models import Max
from django.utils import timezone

from processo_seletivo.avisos.application.comando import envio_habilitado
from processo_seletivo.inscricoes.application.suspensao import (  # noqa: F401 — reexportadas
    recusa_do_recebimento,
    suspensao_aberta,
    suspensoes_abertas,
)
from processo_seletivo.inscricoes.domain import suspensao as nomes
from processo_seletivo.inscricoes.domain.periodo import (
    ABERTO,
    ENCERRADO,
    FUTURO,
    evento_designado,
    periodo_de_inscricoes,
)
from processo_seletivo.inscricoes.domain.suspensao import (
    MOTIVO_MAXIMO,
    MOTIVO_MINIMO,
    Suspensao,
)
from processo_seletivo.inscricoes.infrastructure import documento_da_suspensao as documento
from processo_seletivo.inscricoes.models import RetomadaDasInscricoes, SuspensaoDasInscricoes
from processo_seletivo.processos.application.selectors import desfechos
from processo_seletivo.processos.domain.finalizacao import PROCESSO_FINAL
from processo_seletivo.processos.models import Edital, ProcessoSeletivo
from processo_seletivo.publicacoes.application.contexto_do_ato import (
    colunas_da_unidade,
    contexto_do_ato,
)
from processo_seletivo.seguranca.application.authorization import (
    base_de_permissao,
    require_authorization_base,
)
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.application.commands import command_context
from processo_seletivo.shared.canonical import canonical_bytes, canonical_sha256
from processo_seletivo.shared.idempotency import finish_batch, reserve
from processo_seletivo.shared.tempo import ZONA

SUSPENSAO_ATO = documento.SUSPENSAO
RETOMADA_ATO = documento.RETOMADA


# ---------------------------------------------------------------------------------------------
# A chave, a autorização e o comando (T-006, T-007, T-011)
# ---------------------------------------------------------------------------------------------

BASE_DE_SUSPENDER = base_de_permissao("suspender e retomar as inscrições do Edital")


def habilitado():
    """A chave por ambiente (FR-9692): ligada fora de produção, desligada nela até a G-2."""
    return bool(getattr(settings, "SUSPENSAO_DAS_INSCRICOES", False))


def nao_encontrado():
    return DomainError("not_found", "Recurso não encontrado.", 404)


def recusar_se_desligado():
    """Desligada a chave, as rotas da gestão respondem como recurso inexistente (FR-9692).

    **Só as ações**: a régua do período, o portal e os documentos não passam por aqui (FR-9693).
    Uma chave que desfizesse a suspensão seria uma retomada sem ato.
    """
    if not habilitado():
        raise nao_encontrado()


def pode_suspender(ator, edital):
    """O ator tem a capacidade, no escopo do Edital — para a tela desenhar a ação (FR-9680)."""
    return (
        ator is not None
        and ator.institution_scope == edital.institution_scope
        and ator.can(nomes.SUSPENDER)
    )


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


def exigir_capacidade(ator):
    require_authorization_base(ator.can(nomes.SUSPENDER), bases=(BASE_DE_SUSPENDER,))


def _exigir_estado(processo, edital):
    """Edital `PUBLICADO` num Processo que admite alteração (FR-9604, FR-9676)."""
    if edital.status == Edital.Status.PUBLICADO and processo.status not in PROCESSO_FINAL:
        return
    if edital.status == Edital.Status.CANCELADO:
        desfecho = desfechos([edital]).get(edital.id)
        quando = (
            f" em {timezone.localtime(desfecho.em):%d/%m/%Y}" if desfecho and desfecho.em else ""
        )
        frase = f"Este Edital foi cancelado{quando}."
    elif edital.status == Edital.Status.ENCERRADO or processo.status in PROCESSO_FINAL:
        frase = "Este Edital está encerrado."
    else:
        frase = "Este Edital não foi publicado."
    raise DomainError("edital_nao_publicado", frase, 409)


@dataclass
class Contexto:
    now: object
    processo: object
    edital: object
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
def comando_de_suspensao(*, actor, edital_id, operation, payload, idempotency_key):
    """Abre a transação, trava o Processo, autoriza, confere o estado e reserva (T-006).

    **A trava do Processo é a que serializa com o envio**: o envio trava o mesmo Processo
    `FOR SHARE` (`submissao.py`), e o `FOR UPDATE` daqui faz um esperar o outro. O envio que
    chega depois relê a régua já com a suspensão, e é recusado (FR-9670). A trava nunca recai na
    tabela append-only (`tests/guardiao_de_travas.py`).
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
            ProcessoSeletivo.objects.select_for_update().filter(pk=processo_id).first()
            if processo_id is not None
            else None
        )
        if processo is None:
            raise nao_encontrado()
        # Relido depois da trava: o cancelamento trava o mesmo Processo, e o estado que vale é o
        # de agora, e não o de antes da fila.
        edital = Edital.objects.get(pk=edital_id)
        exigir_capacidade(actor)
        _exigir_estado(processo, edital)
        reserva = reserve(actor=actor, operation=operation, key=idempotency_key, payload=payload)
        yield Contexto(now=now, processo=processo, edital=edital, reserva=reserva)


def _exigir_chave(idempotency_key):
    if not str(idempotency_key or "").strip():
        raise DomainError("idempotency_key_required", "Falta a chave de idempotência.", 400)


# ---------------------------------------------------------------------------------------------
# O que o ato alcança, o motivo e a autoridade
# ---------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Alcance:
    """Quantos o ato alcança, contados por pessoa (FR-9605, FR-9615)."""

    pessoas_com_rascunho: int
    inscricoes_enviadas: int
    pessoas_com_inscricao_enviada: int

    def avisados(self, *, com_enviadas):
        """Quantas pessoas o ato avisa — o mesmo número que `criar_avisos` alcança.

        Na suspensão, quem tem rascunho **e** inscrição enviada recebe um aviso só, o da enviada.
        Na retomada não há aviso de enviada, e toda pessoa com rascunho é avisada (FR-9646).
        """
        if not com_enviadas:
            return self.pessoas_com_rascunho
        return self.pessoas_com_inscricao_enviada + self.pessoas_so_com_rascunho

    pessoas_so_com_rascunho: int = 0

    @property
    def com_os_dois(self):
        """Pessoas com rascunho **e** inscrição enviada: na suspensão, recebem um e-mail só."""
        return self.pessoas_com_rascunho - self.pessoas_so_com_rascunho


def inscricoes_alcancadas(edital):
    """Os rascunhos e as inscrições enviadas do Edital, lidos **uma vez** por ato.

    O alcance gravado na linha do ato e os avisos saem desta mesma lista: abrir rascunho não trava
    o Processo, e duas leituras separadas podiam divergir por um rascunho aberto entre elas — a
    linha diria um número e os avisos, outro.
    """
    from processo_seletivo.inscricoes.models import Inscricao

    return list(
        Inscricao.objects.filter(
            edital=edital,
            status__in=(Inscricao.Status.RASCUNHO, Inscricao.Status.SUBMETIDA),
        ).order_by("created_at", "id")
    )


def alcance(edital, inscricoes=None):
    from processo_seletivo.inscricoes.models import Inscricao

    if inscricoes is None:
        linhas = list(
            Inscricao.objects.filter(
                edital=edital,
                status__in=(Inscricao.Status.RASCUNHO, Inscricao.Status.SUBMETIDA),
            ).values_list("identity_subject", "status")
        )
    else:
        linhas = [(i.identity_subject, i.status) for i in inscricoes]
    com_rascunho = {sujeito for sujeito, status in linhas if status == Inscricao.Status.RASCUNHO}
    com_enviada = {sujeito for sujeito, status in linhas if status == Inscricao.Status.SUBMETIDA}
    return Alcance(
        pessoas_com_rascunho=len(com_rascunho),
        inscricoes_enviadas=sum(1 for _s, status in linhas if status == Inscricao.Status.SUBMETIDA),
        pessoas_com_inscricao_enviada=len(com_enviada),
        pessoas_so_com_rascunho=len(com_rascunho - com_enviada),
    )


def normalizar_motivo(motivo):
    return str(motivo or "").replace("\r\n", "\n").strip()


# O padrão de CPF da detecção dos comunicados (a FR-9461 da `192`), repetido aqui de propósito:
# nenhum app do domínio pode importar o comunicado (FR-9402 da `192`, guardião
# `tests/test_dependencia_do_comunicado.py`), e a regra que importa — o dígito verificador — é a de
# `inscricoes/domain/pessoais.py`, que as duas leem.
_CPF = re.compile(r"(?<![\d.\-/])\d{3}\.?\d{3}\.?\d{3}-?\d{2}(?![\d/]|[.\-]\d)")


def _cpfs(texto):
    """`[(linha, mascarado)]` de cada CPF **válido** do texto; o número nunca sai inteiro."""
    from processo_seletivo.inscricoes.domain.pessoais import cpf_valido, mascarar_cpf

    return [
        (texto.count("\n", 0, casado.start()) + 1, mascarar_cpf(casado.group(0)))
        for casado in _CPF.finditer(texto)
        if cpf_valido(casado.group(0))
    ]


def problemas_do_motivo(motivo):
    """O que impede publicar o motivo, como `[(código, frase)]` (FR-9603, FR-9684).

    O motivo vai ao documento público e não se apaga: o CPF é detectado como no comunicado (a
    FR-9461 da `192`), e o caractere sem grafia é recusado antes de compor, como lá.
    """
    from processo_seletivo.publicacoes.domain import grafia

    texto = normalizar_motivo(motivo)
    problemas = []
    if not MOTIVO_MINIMO <= len(texto) <= MOTIVO_MAXIMO:
        problemas.append(
            (
                "motivo_invalido",
                f"O motivo precisa ter de {MOTIVO_MINIMO} a {MOTIVO_MAXIMO} caracteres; tem "
                f"{len(texto)}.",
            )
        )
    for linha, mascarado in _cpfs(texto):
        problemas.append(
            (
                "motivo_com_cpf",
                f"Motivo, linha {linha}: parece haver um CPF ({mascarado}). O motivo vai ao "
                "documento público, que não se apaga: retire-o ou, se for outro número, "
                "escreva-o com a pontuação habitual dele.",
            )
        )
    for caractere in sorted({c for linha in texto.split("\n") for c in grafia.sem_grafia(linha)}):
        problemas.append(
            (
                "motivo_sem_grafia",
                f"O caractere {grafia.descrever(caractere)} não pode sair no documento. Troque-o "
                "por palavras ou por um caractere comum.",
            )
        )
    return problemas


def _exigir_motivo(motivo):
    problemas = problemas_do_motivo(motivo)
    if problemas:
        codigo, frase = problemas[0]
        raise DomainError(codigo, frase, 422, campo="motivo")
    return normalizar_motivo(motivo)


_SEM_AUTORIDADE = SimpleNamespace(
    pk="", nome="", cargo="(a autoridade responsável escolhida)", ato_de_nomeacao=""
)


def _autoridade_para_a_previa(edital, autoridade_id, data):
    """A autoridade vigente escolhida, ou `None` — a prévia não trava nem grava nada."""
    from processo_seletivo.unidades.application import selectors as unidades
    from processo_seletivo.unidades.application.selectors import identificador

    if not autoridade_id:
        return None
    chave = identificador(autoridade_id)
    vigentes = unidades.autoridades_vigentes(edital.institution_scope, data)
    return next((autoridade for autoridade in vigentes if autoridade.pk == chave), None)


def _unidade_para_a_previa(edital):
    from processo_seletivo.unidades.application import selectors as unidades

    return unidades.unidade(edital.institution_scope) or SimpleNamespace(
        cabecalho=(), local="", sigla=edital.institution_scope, nome=""
    )


def _versao(edital, agora):
    from processo_seletivo.publicacoes.application.selectors import effective_version

    return effective_version(edital_id=edital.id, at=agora)


def proximo_numero(edital):
    """`max + 1` do Edital, sob a trava do Processo; a constraint é a segunda guarda."""
    maior = SuspensaoDasInscricoes.objects.filter(edital=edital).aggregate(maior=Max("numero"))
    return (maior["maior"] or 0) + 1


def aberta_no_historico(historico):
    """A suspensão sem retomada, tirada do histórico que a tela já leu — no máximo uma (FR-9602).

    `retomada` vem pelo `select_related` de `historico`; ausente, o acesso é `AttributeError`.
    """
    return next((ato for ato in historico if getattr(ato, "retomada", None) is None), None)


def _aberta(edital, historico):
    return _aberta_do_edital(edital) if historico is None else aberta_no_historico(historico)


def _aberta_do_edital(edital):
    return (
        SuspensaoDasInscricoes.objects.filter(edital=edital, retomada__isnull=True)
        .order_by("-numero")
        .first()
    )


# ---------------------------------------------------------------------------------------------
# A prévia e a assinatura (T-008)
# ---------------------------------------------------------------------------------------------


@dataclass
class Previa:
    ato: str
    numero: int
    conteudo: dict
    assinatura: str
    autoridade_id: str
    autoridade: object
    alcance: Alcance
    avisos_saem: bool
    periodo: object
    problemas: list = field(default_factory=list)
    termino_que_vale: object = None
    retificacao: object = None

    @property
    def avisados(self):
        return self.alcance.avisados(com_enviadas=self.ato == SUSPENSAO_ATO)


def assinatura(*, ato, edital, motivo, autoridade_id, numero, aberta, versao, data, avisados):
    """O resumo do que a pessoa conferiu: o que mudar entre a prévia e o POST recusa (FR-9679).

    A suspensão aberta (ou nenhuma) e a versão vigente entram porque é delas que sai o que o
    documento diz: outra suspensão, uma retomada ou uma Retificação do período no meio mudam o ato.
    **Quantas pessoas serão avisadas** também, porque a tela o mostra antes da confirmação
    (FR-9605, FR-9615): um rascunho aberto entre a prévia e o clique faria sair um aviso que a
    confirmação negava.
    """
    return canonical_sha256(
        {
            "ato": ato,
            "edital": str(edital.id),
            "motivo": normalizar_motivo(motivo),
            "autoridade": str(autoridade_id or ""),
            "numero": numero,
            "aberta": str(aberta.id) if aberta is not None else "",
            "versao": str(versao.id),
            "data": data.isoformat(),
            "avisados": avisados,
        }
    )


def _recusa_de_nada_a_suspender(periodo):
    if periodo.cancelado:
        motivo = "o período foi cancelado"
    elif not periodo.designado:
        motivo = "o Edital não recebe inscrições pelo GPS"
    else:
        motivo = f"o período terminou em {timezone.localtime(periodo.fim):%d/%m/%Y}"
    return DomainError("nada_a_suspender", f"Não há inscrições a suspender: {motivo}.", 409)


def _recusa_da_suspensao(edital, versao, agora, aberta):
    """Por que não se pode suspender agora, ou `None` (FR-9602, FR-9604, FR-9673).

    O período vem antes da suspensão aberta: com o período cancelado ou encerrado, "já estão
    suspensas" seria verdade sobre um recebimento que não volta mais, e a frase certa é a dele.
    """
    periodo = periodo_de_inscricoes(versao.content, agora, suspensao=None)
    if periodo.estado not in (ABERTO, FUTURO):
        return _recusa_de_nada_a_suspender(periodo)
    if aberta is not None:
        desde = timezone.localtime(aberta.desde)
        return DomainError(
            "ja_suspensas",
            f"As inscrições deste Edital já estão suspensas desde {desde:%d/%m/%Y}.",
            409,
        )
    return None


def motivo_para_nao_suspender(edital, agora=None, *, historico=None):
    """A frase da recusa, para o cartão do Centro dizer por que não há o que suspender (UX-1400).

    `historico`, o de `historico(edital)` que a tela já leu, poupa a consulta da suspensão aberta.
    """
    agora = agora or timezone.now()
    try:
        versao = _versao(edital, agora)
    except DomainError:
        return "O Edital não tem versão publicada."
    recusa = _recusa_da_suspensao(edital, versao, agora, _aberta(edital, historico))
    return recusa.detail if recusa is not None else ""


def previa_da_suspensao(*, actor, edital_id, motivo, autoridade_id, agora=None):
    """A prévia da suspensão: o documento marcado, o número, o alcance e a assinatura."""
    edital = edital_do_ator(actor, edital_id)
    recusar_se_desligado()
    exigir_capacidade(actor)
    _exigir_estado(edital.processo, edital)
    agora = agora or timezone.now()
    versao = _versao(edital, agora)
    aberta = _aberta_do_edital(edital)
    recusa = _recusa_da_suspensao(edital, versao, agora, aberta)
    if recusa is not None:
        raise recusa
    data = agora.astimezone(ZONA).date()
    numero = proximo_numero(edital)
    autoridade = _autoridade_para_a_previa(edital, autoridade_id, data)
    periodo = periodo_de_inscricoes(versao.content, agora, suspensao=None)
    lido = alcance(edital)
    conteudo = documento.conteudo_da_suspensao(
        edital=edital,
        versao=versao,
        numero=numero,
        agora=agora,
        periodo=periodo,
        motivo=normalizar_motivo(motivo),
        assinante=autoridade or _SEM_AUTORIDADE,
        unidade=_unidade_para_a_previa(edital),
    )
    return Previa(
        ato=SUSPENSAO_ATO,
        numero=numero,
        conteudo=conteudo,
        assinatura=assinatura(
            ato=SUSPENSAO_ATO,
            edital=edital,
            motivo=motivo,
            autoridade_id=autoridade.pk if autoridade else "",
            numero=numero,
            aberta=None,
            versao=versao,
            data=data,
            avisados=_avisos_previstos(lido, SUSPENSAO_ATO),
        ),
        autoridade_id=str(autoridade.pk) if autoridade else "",
        autoridade=autoridade,
        alcance=lido,
        avisos_saem=envio_habilitado(),
        periodo=periodo,
        problemas=problemas_do_motivo(motivo),
    )


def documento_da_previa(previa):
    """O PDF da prévia, com a marca PRÉVIA — composto na hora, nunca guardado (FR-9644)."""
    return documento.render_pdf(previa.conteudo, previa=True)


# ---------------------------------------------------------------------------------------------
# Os avisos (T-010)
# ---------------------------------------------------------------------------------------------


def _citacao(titulo_do_ato, rotulo_do_edital, agora):
    return (
        f"{titulo_do_ato} — {rotulo_do_edital}, publicada em {timezone.localtime(agora):%d/%m/%Y}"
    )


def _texto_do_aviso(*, ato, enviada, rotulo_do_edital, agora, termino, pagina):
    """Assunto e corpo, compostos pelo GPS (FR-9648): citam o documento e a página, não o motivo."""
    desde = timezone.localtime(agora)
    if ato == SUSPENSAO_ATO:
        assunto = f"Inscrições suspensas — {rotulo_do_edital}"
        if enviada:
            meio = (
                "A sua inscrição continua enviada. Se quiser desistir dela, você pode cancelá-la "
                "na área do candidato."
            )
        else:
            meio = (
                "O seu rascunho de inscrição fica guardado. Se as inscrições forem retomadas, você "
                "poderá continuar de onde parou."
            )
        corpo = (
            f"As inscrições do {rotulo_do_edital} estão suspensas desde {desde:%d/%m/%Y}, às "
            f"{desde:%H:%M}.\n\n{meio}\n\nO documento da suspensão está na página da seleção, "
            f"em “Edital e documentos”: {pagina}"
        )
    else:
        assunto = f"Inscrições retomadas — {rotulo_do_edital}"
        ate = (
            f" até {timezone.localtime(termino):%d/%m/%Y}, às {timezone.localtime(termino):%H:%M}"
            if termino
            else ""
        )
        corpo = (
            f"As inscrições do {rotulo_do_edital} voltaram a ser recebidas{ate}.\n\nO seu "
            "rascunho de inscrição está guardado, e você pode continuar de onde parou.\n\nO "
            "documento da retomada está na página da seleção, em “Edital e documentos”: "
            f"{pagina}"
        )
    return assunto, corpo


def criar_avisos(
    *,
    ato,
    registro,
    edital,
    rotulo_do_edital,
    actor,
    agora,
    idempotency_key,
    inscricoes,
    termino=None,
    correlation_id="",
):
    """Os avisos do ato, gravados dentro dele; devolve quantas pessoas alcançam (FR-9646).

    **Dois avisos na suspensão** — um para quem tem rascunho, outro para quem tem inscrição
    enviada —, porque o texto é outro; **um na retomada**, só para quem tem rascunho. Uma pessoa,
    um destinatário: quem tem rascunho e inscrição enviada recebe o da enviada. Com a chave dos
    avisos desligada, nada nasce, e o ato vale assim mesmo (FR-9647, FR-9678).
    """
    from django.urls import reverse

    from processo_seletivo.avisos.domain import nomes as nomes_dos_avisos
    from processo_seletivo.avisos.domain.variaveis import escapar
    from processo_seletivo.avisos.models import Aviso, DestinatarioDoAviso
    from processo_seletivo.identidade.application.endereco import enderecos_das_inscricoes
    from processo_seletivo.inscricoes.models import Inscricao

    if not envio_habilitado():
        return 0
    enviadas, rascunhos = {}, {}
    for inscricao in inscricoes:
        grupo = enviadas if inscricao.status == Inscricao.Status.SUBMETIDA else rascunhos
        grupo.setdefault(inscricao.identity_subject, inscricao)
    grupos = [(False, list(rascunhos.values()))]
    if ato == SUSPENSAO_ATO:
        # Uma pessoa, um aviso: na suspensão, o da enviada cobre também o rascunho. Na retomada não
        # há aviso de enviada, e quem tem rascunho precisa saber que pode continuar (FR-9646).
        grupos = [
            (False, [i for s, i in rascunhos.items() if s not in enviadas]),
            (True, list(enviadas.values())),
        ]
    origem = nomes_dos_avisos.SUSPENSAO if ato == SUSPENSAO_ATO else nomes_dos_avisos.RETOMADA
    pagina = reverse("portal:selecao", args=[edital.id])
    citacao = _citacao(documento.titulo(ato, registro_numero(registro)), rotulo_do_edital, agora)
    enderecos = enderecos_das_inscricoes(inscricoes)
    alcancados = 0
    for enviada, destinos in grupos:
        if not destinos:
            continue
        assunto, corpo = _texto_do_aviso(
            ato=ato,
            enviada=enviada,
            rotulo_do_edital=rotulo_do_edital,
            agora=agora,
            termino=termino,
            pagina=pagina,
        )
        aviso = Aviso.objects.create(
            edital=edital,
            institution_scope=edital.institution_scope,
            origem=origem,
            motivo=nomes_dos_avisos.PRIMEIRO_AVISO,
            perfil_id=None,
            marco_id=None,
            referencia_da_publicacao=citacao,
            ato_da_suspensao=registro.id,
            assunto=escapar(assunto),
            corpo=escapar(corpo),
            solicitado_por=actor.subject,
            solicitado_em=agora,
            idempotency_key=f"{idempotency_key}:{'enviadas' if enviada else 'rascunhos'}"[:128],
            correlation_id=correlation_id or "",
        )
        DestinatarioDoAviso.objects.bulk_create(
            DestinatarioDoAviso(
                aviso=aviso,
                inscricao=inscricao,
                elegibilidade=nomes_dos_avisos.ELEGIVEL,
                endereco=enderecos.get(inscricao.id, ""),
            )
            for inscricao in destinos
        )
        alcancados += len(destinos)
    return alcancados


def _avisos_previstos(lido, ato):
    """Quantas pessoas os avisos do ato alcançarão, para a linha do ato (FR-9605, FR-9682).

    **Calculado antes de gravar**, e não contado depois: a linha é append-only, e o número que
    `criar_avisos` devolve só existe depois dela. Os dois saem da mesma lista de inscrições
    (`inscricoes_alcancadas`), e por isso dão o mesmo número.
    """
    if not envio_habilitado():
        return 0
    return lido.avisados(com_enviadas=ato == SUSPENSAO_ATO)


def registro_numero(registro):
    """O número do documento: o da suspensão, também na retomada (`QE-5` da 194)."""
    return (
        registro.numero
        if isinstance(registro, SuspensaoDasInscricoes)
        else registro.suspensao.numero
    )


# ---------------------------------------------------------------------------------------------
# Suspender (FR-9600 a FR-9605)
# ---------------------------------------------------------------------------------------------


def _rotulo_do_edital(conteudo, edital):
    from processo_seletivo.classificacao.domain.nomes import edital_por_extenso

    return edital_por_extenso(conteudo or {}, edital)


def _colunas_do_ato(contexto):
    assinante = contexto.autoridade
    return {
        "signatario_id": assinante.pk,
        "signatario_nome": assinante.nome,
        "signatario_cargo": assinante.cargo,
        "signatario_ato_de_nomeacao": assinante.ato_de_nomeacao,
        **colunas_da_unidade(contexto.unidade),
    }


def _compor(conteudo):
    from processo_seletivo.publicacoes.infrastructure.pdf import CaractereSemGrafia

    try:
        return documento.render_pdf(conteudo)
    except (CaractereSemGrafia, ValueError) as erro:
        raise DomainError(
            "composicao_falhou",
            "O documento não pôde ser composto. Nada foi publicado.",
            409,
        ) from erro


def _conferir_assinatura(
    *, ato, edital, motivo, contexto, numero, aberta, versao, agora, dada, avisados
):
    esperada = assinatura(
        ato=ato,
        edital=edital,
        motivo=motivo,
        autoridade_id=contexto.autoridade.pk,
        numero=numero,
        aberta=aberta,
        versao=versao,
        data=agora.astimezone(ZONA).date(),
        avisados=avisados,
    )
    if esperada != str(dada or ""):
        raise DomainError(
            "previa_desatualizada",
            "Algo mudou desde a sua prévia — o motivo, a autoridade, a data, quem será avisado, "
            "outro ato sobre as inscrições ou uma Retificação do período. Veja a prévia de novo.",
            409,
        )


def suspender(
    *, actor, edital_id, motivo, autoridade_id, assinatura, idempotency_key, correlation_id=""
):
    """Publica a suspensão das inscrições (FR-9600). A repetição pela mesma chave devolve o ato."""
    _exigir_chave(idempotency_key)
    with comando_de_suspensao(
        actor=actor,
        edital_id=edital_id,
        operation=nomes.SUSPENDER_INSCRICOES,
        payload={"assinatura": str(assinatura or ""), "autoridade": str(autoridade_id or "")},
        idempotency_key=idempotency_key,
    ) as ctx:
        if ctx.repetido:
            return ctx.desfecho_anterior
        edital, agora = ctx.edital, ctx.now
        versao = _versao(edital, agora)
        aberta = _aberta_do_edital(edital)
        recusa = _recusa_da_suspensao(edital, versao, agora, aberta)
        if recusa is not None:
            raise recusa
        motivo = _exigir_motivo(motivo)
        contexto = _contexto_do_ato(edital, autoridade_id, agora)
        numero = proximo_numero(edital)
        inscricoes = inscricoes_alcancadas(edital)
        lido = alcance(edital, inscricoes)
        _conferir_assinatura(
            ato=SUSPENSAO_ATO,
            edital=edital,
            motivo=motivo,
            contexto=contexto,
            numero=numero,
            aberta=None,
            versao=versao,
            agora=agora,
            dada=assinatura,
            avisados=_avisos_previstos(lido, SUSPENSAO_ATO),
        )
        periodo = periodo_de_inscricoes(versao.content, agora, suspensao=None)
        conteudo = documento.conteudo_da_suspensao(
            edital=edital,
            versao=versao,
            numero=numero,
            agora=agora,
            periodo=periodo,
            motivo=motivo,
            assinante=contexto.autoridade,
            unidade=contexto.unidade,
        )
        arquivo = _compor(conteudo)
        try:
            with transaction.atomic():
                ato = SuspensaoDasInscricoes.objects.create(
                    edital=edital,
                    numero=numero,
                    desde=agora,
                    motivo=motivo,
                    versao_vigente=versao,
                    inicio_publicado=periodo.inicio,
                    termino_publicado=periodo.fim,
                    conteudo_publico=canonical_bytes(conteudo),
                    conteudo_publico_hash=canonical_sha256(conteudo),
                    documento=arquivo,
                    documento_hash=hashlib.sha256(arquivo).hexdigest(),
                    rascunhos_alcancados=lido.pessoas_com_rascunho,
                    inscricoes_alcancadas=lido.inscricoes_enviadas,
                    avisos_criados=_avisos_previstos(lido, SUSPENSAO_ATO),
                    publicado_por=actor.subject,
                    publicado_em=agora,
                    **_colunas_do_ato(contexto),
                )
        except (IntegrityError, InternalError) as erro:
            raise DomainError(
                "conflict",
                "Outro ato sobre as inscrições foi publicado agora. Recarregue a página.",
                409,
            ) from erro
        rotulo = _rotulo_do_edital(versao.content, edital)
        avisados = criar_avisos(
            ato=SUSPENSAO_ATO,
            registro=ato,
            edital=edital,
            rotulo_do_edital=rotulo,
            actor=actor,
            agora=agora,
            idempotency_key=idempotency_key,
            inscricoes=inscricoes,
            correlation_id=correlation_id,
        )
        _auditar(
            actor=actor,
            operacao=nomes.SUSPENDER_INSCRICOES,
            ato=ato,
            agora=agora,
            correlation_id=correlation_id,
            idempotency_key=idempotency_key,
            razao=(
                f"{documento.titulo(SUSPENSAO_ATO, numero)} do Edital "
                f"{edital.number}/{edital.year}."
            ),
            detalhe={
                "edital": str(edital.id),
                "numero": numero,
                "desde": agora.isoformat(),
                "motivo": motivo,
                "rascunhos": lido.pessoas_com_rascunho,
                "inscricoesEnviadas": lido.inscricoes_enviadas,
                "avisos": avisados,
                "documentoHash": ato.documento_hash,
            },
        )
        declarado = {"id": str(ato.id), "numero": numero, "avisos": avisados}
        ctx.concluir(201, declarado)
        return declarado


def _contexto_do_ato(edital, autoridade_id, agora):
    if not autoridade_id:
        raise DomainError(
            "autoridade_ausente", "Escolha a autoridade responsável.", 422, campo="autoridade"
        )
    return contexto_do_ato(edital, autoridade_id, agora)


def _auditar(*, actor, operacao, ato, agora, correlation_id, idempotency_key, razao, detalhe):
    from processo_seletivo.avaliacoes.application.trilha import auditar

    auditar(
        actor=actor,
        permissao=nomes.SUSPENDER,
        operation=operacao,
        aggregate=ato,
        now=agora,
        correlation_id=correlation_id or str(ato.id),
        reason=razao,
        idempotency_key=idempotency_key,
        detalhe=detalhe,
    )


# ---------------------------------------------------------------------------------------------
# Retomar (FR-9610 a FR-9616)
# ---------------------------------------------------------------------------------------------


def _designado(conteudo):
    evento = evento_designado(conteudo or {}) or {}
    return (evento.get("startAt"), evento.get("endAt"))


def retificacao_citada(edital, aberta, versao):
    """A Retificação que fixou o período que vale, se mudou durante a suspensão (FR-9613, T-014).

    Compara o Evento designado da versão sob a qual a suspensão foi praticada com o da versão
    vigente. Mudou, cita **a Retificação que produziu o período de agora** — e não a última
    publicada: uma Retificação posterior que só mexeu numa vaga, ou uma publicada com vigência que
    ainda não começou, faria o documento dizer que fixou o término quem não o fixou.

    Para achá-la, anda das versões vigentes para trás, a partir da de agora, enquanto o período
    for o mesmo; a mais antiga dessa sequência é a que o fixou. A ordem é a de `effective_version`.
    """
    from processo_seletivo.publicacoes.models_retificacao import Retificacao, VersaoConsolidada

    alvo = _designado(versao.content)
    if _designado(aberta.versao_vigente.content) == alvo:
        return None
    versoes = list(
        VersaoConsolidada.objects.filter(
            edital=edital,
            valid_from__lte=versao.valid_from,
            valid_from__gte=aberta.versao_vigente.valid_from,
        )
        .only("id", "content", "source_publication_id", "valid_from", "materialized_at")
        .order_by("-valid_from", "-materialized_at")
    )
    inicio = next((i for i, v in enumerate(versoes) if v.id == versao.id), None)
    if inicio is None:
        return None
    fixou = versoes[inicio]
    for anterior in versoes[inicio + 1 :]:
        if _designado(anterior.content) != alvo:
            break
        fixou = anterior
    return (
        Retificacao.objects.filter(
            publication_id=fixou.source_publication_id, status=Retificacao.Status.PUBLICADA
        )
        .select_related("publication")
        .first()
    )


def _recusa_da_retomada(edital, versao, agora, aberta):
    if aberta is None:
        return DomainError(
            "nao_ha_suspensao", "As inscrições deste Edital não estão suspensas.", 409
        )
    periodo = periodo_de_inscricoes(
        versao.content, agora, suspensao=Suspensao(aberta.desde, aberta.numero)
    )
    if periodo.cancelado:
        # Uma Retificação declarou o período cancelado durante a suspensão: não há recebimento a
        # devolver, e mandar retificar o término seria orientar para o caminho errado.
        return DomainError(
            "periodo_cancelado",
            "O período de inscrições foi cancelado por Retificação: não há recebimento a retomar.",
            409,
        )
    if periodo.estado == ENCERRADO and periodo.fim is not None:
        return DomainError(
            "termino_publicado_passou",
            f"O término publicado ({timezone.localtime(periodo.fim):%d/%m/%Y}) já passou. Para "
            "retomar com novo término, publique antes uma Retificação do período de inscrições.",
            409,
        )
    return None


def motivo_para_nao_retomar(edital, agora=None, *, historico=None):
    agora = agora or timezone.now()
    recusa = _recusa_da_retomada(edital, _versao(edital, agora), agora, _aberta(edital, historico))
    return recusa.detail if recusa is not None else ""


def previa_da_retomada(*, actor, edital_id, motivo, autoridade_id, agora=None):
    """A prévia da retomada: o término que volta a valer e a Retificação citada, se houver."""
    edital = edital_do_ator(actor, edital_id)
    recusar_se_desligado()
    exigir_capacidade(actor)
    _exigir_estado(edital.processo, edital)
    agora = agora or timezone.now()
    versao = _versao(edital, agora)
    aberta = _aberta_do_edital(edital)
    recusa = _recusa_da_retomada(edital, versao, agora, aberta)
    if recusa is not None:
        raise recusa
    data = agora.astimezone(ZONA).date()
    autoridade = _autoridade_para_a_previa(edital, autoridade_id, data)
    periodo = periodo_de_inscricoes(versao.content, agora, suspensao=None)
    retificacao = retificacao_citada(edital, aberta, versao)
    lido = alcance(edital)
    conteudo = documento.conteudo_da_retomada(
        edital=edital,
        versao=versao,
        numero=aberta.numero,
        agora=agora,
        termino=periodo.fim,
        retificacao_em=retificacao.publication.published_at if retificacao else None,
        inicio=periodo.inicio,
        antes_da_abertura=periodo.estado == FUTURO,
        motivo=normalizar_motivo(motivo),
        assinante=autoridade or _SEM_AUTORIDADE,
        unidade=_unidade_para_a_previa(edital),
    )
    return Previa(
        ato=RETOMADA_ATO,
        numero=aberta.numero,
        conteudo=conteudo,
        assinatura=assinatura(
            ato=RETOMADA_ATO,
            edital=edital,
            motivo=motivo,
            autoridade_id=autoridade.pk if autoridade else "",
            numero=aberta.numero,
            aberta=aberta,
            versao=versao,
            data=data,
            avisados=_avisos_previstos(lido, RETOMADA_ATO),
        ),
        autoridade_id=str(autoridade.pk) if autoridade else "",
        autoridade=autoridade,
        alcance=lido,
        avisos_saem=envio_habilitado(),
        periodo=periodo,
        problemas=problemas_do_motivo(motivo),
        termino_que_vale=periodo.fim,
        retificacao=retificacao,
    )


def retomar(
    *, actor, edital_id, motivo, autoridade_id, assinatura, idempotency_key, correlation_id=""
):
    """Publica a retomada da suspensão aberta (FR-9610). A repetição devolve o ato."""
    _exigir_chave(idempotency_key)
    with comando_de_suspensao(
        actor=actor,
        edital_id=edital_id,
        operation=nomes.RETOMAR_INSCRICOES,
        payload={"assinatura": str(assinatura or ""), "autoridade": str(autoridade_id or "")},
        idempotency_key=idempotency_key,
    ) as ctx:
        if ctx.repetido:
            return ctx.desfecho_anterior
        edital, agora = ctx.edital, ctx.now
        versao = _versao(edital, agora)
        aberta = _aberta_do_edital(edital)
        recusa = _recusa_da_retomada(edital, versao, agora, aberta)
        if recusa is not None:
            raise recusa
        motivo = _exigir_motivo(motivo)
        contexto = _contexto_do_ato(edital, autoridade_id, agora)
        inscricoes = inscricoes_alcancadas(edital)
        lido = alcance(edital, inscricoes)
        _conferir_assinatura(
            ato=RETOMADA_ATO,
            edital=edital,
            motivo=motivo,
            contexto=contexto,
            numero=aberta.numero,
            aberta=aberta,
            versao=versao,
            agora=agora,
            dada=assinatura,
            avisados=_avisos_previstos(lido, RETOMADA_ATO),
        )
        periodo = periodo_de_inscricoes(versao.content, agora, suspensao=None)
        retificacao = retificacao_citada(edital, aberta, versao)
        conteudo = documento.conteudo_da_retomada(
            edital=edital,
            versao=versao,
            numero=aberta.numero,
            agora=agora,
            termino=periodo.fim,
            retificacao_em=retificacao.publication.published_at if retificacao else None,
            inicio=periodo.inicio,
            antes_da_abertura=periodo.estado == FUTURO,
            motivo=motivo,
            assinante=contexto.autoridade,
            unidade=contexto.unidade,
        )
        arquivo = _compor(conteudo)
        try:
            with transaction.atomic():
                ato = RetomadaDasInscricoes.objects.create(
                    suspensao=aberta,
                    desde=agora,
                    motivo=motivo,
                    versao_vigente=versao,
                    termino_que_vale=periodo.fim,
                    retificacao_citada=retificacao,
                    conteudo_publico=canonical_bytes(conteudo),
                    conteudo_publico_hash=canonical_sha256(conteudo),
                    documento=arquivo,
                    documento_hash=hashlib.sha256(arquivo).hexdigest(),
                    rascunhos_alcancados=lido.pessoas_com_rascunho,
                    avisos_criados=_avisos_previstos(lido, RETOMADA_ATO),
                    publicado_por=actor.subject,
                    publicado_em=agora,
                    **_colunas_do_ato(contexto),
                )
        except IntegrityError as erro:
            raise DomainError(
                "conflict",
                "Outro ato sobre as inscrições foi publicado agora. Recarregue a página.",
                409,
            ) from erro
        avisados = criar_avisos(
            ato=RETOMADA_ATO,
            registro=ato,
            edital=edital,
            rotulo_do_edital=_rotulo_do_edital(versao.content, edital),
            actor=actor,
            agora=agora,
            idempotency_key=idempotency_key,
            inscricoes=inscricoes,
            termino=periodo.fim,
            correlation_id=correlation_id,
        )
        _auditar(
            actor=actor,
            operacao=nomes.RETOMAR_INSCRICOES,
            ato=ato,
            agora=agora,
            correlation_id=correlation_id,
            idempotency_key=idempotency_key,
            razao=(
                f"{documento.titulo(RETOMADA_ATO, aberta.numero)} do Edital "
                f"{edital.number}/{edital.year}."
            ),
            detalhe={
                "edital": str(edital.id),
                "numero": aberta.numero,
                "desde": agora.isoformat(),
                "motivo": motivo,
                "terminoQueVale": periodo.fim.isoformat() if periodo.fim else None,
                "retificacao": str(retificacao.id) if retificacao else None,
                "rascunhos": lido.pessoas_com_rascunho,
                "avisos": avisados,
                "documentoHash": ato.documento_hash,
            },
        )
        declarado = {"id": str(ato.id), "numero": aberta.numero, "avisos": avisados}
        ctx.concluir(201, declarado)
        return declarado


# ---------------------------------------------------------------------------------------------
# Leituras para as telas (FR-9640, FR-9658)
# ---------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class DocumentoPublico:
    ato: str
    numero: int
    titulo: str
    publicado_em: object
    endereco: str


def documentos_publicos(edital):
    """O **único** leitor público dos documentos (FR-9685): é onde a decisão da G-2 se encaixará.

    Suspensões e retomadas, mais recente primeiro. A página e a rota do PDF passam por aqui.
    """
    from django.urls import reverse

    edital = getattr(edital, "id", edital)
    itens = [
        DocumentoPublico(
            SUSPENSAO_ATO,
            s.numero,
            documento.titulo(SUSPENSAO_ATO, s.numero),
            s.publicado_em,
            reverse("portal:suspensao-documento", args=[edital, s.numero]),
        )
        for s in SuspensaoDasInscricoes.objects.filter(edital=edital).only("numero", "publicado_em")
    ]
    itens += [
        DocumentoPublico(
            RETOMADA_ATO,
            r.suspensao.numero,
            documento.titulo(RETOMADA_ATO, r.suspensao.numero),
            r.publicado_em,
            reverse("portal:retomada-documento", args=[edital, r.suspensao.numero]),
        )
        for r in RetomadaDasInscricoes.objects.filter(suspensao__edital=edital).select_related(
            "suspensao"
        )
    ]
    return sorted(itens, key=lambda item: item.publicado_em, reverse=True)


def documento_publico(edital, ato, numero):
    """Os bytes gravados no ato, pelo mesmo leitor da lista; `None` quando não há (404)."""
    if ato == SUSPENSAO_ATO:
        linha = SuspensaoDasInscricoes.objects.filter(edital=edital, numero=numero).first()
    else:
        linha = RetomadaDasInscricoes.objects.filter(
            suspensao__edital=edital, suspensao__numero=numero
        ).first()
    if linha is None:
        return None
    return bytes(linha.documento), documento.titulo(ato, numero)


def historico(edital):
    """Os pares suspensão–retomada do Edital, mais recente primeiro (FR-9658)."""
    return list(
        SuspensaoDasInscricoes.objects.filter(edital=edital)
        .select_related("retomada")
        .order_by("-numero")
    )


def periodo_publicado(edital, agora=None):
    """O período da versão vigente, sem a suspensão, ou `None` sem versão: para as telas dizerem
    o que a retomada devolve — o término, e o início quando o período ainda não abriu."""
    agora = agora or timezone.now()
    try:
        conteudo = _versao(edital, agora).content
    except DomainError:
        return None
    return periodo_de_inscricoes(conteudo, agora, suspensao=None)


def termino_vigente(edital, agora=None):
    """O término do período na versão vigente, para a tela da retomada dizer até quando."""
    agora = agora or timezone.now()
    try:
        conteudo = _versao(edital, agora).content
    except DomainError:
        return None
    return periodo_de_inscricoes(conteudo, agora, suspensao=None).fim


def retificacao_da_retomada(edital, agora=None):
    """A Retificação que a retomada citaria agora, ou `None` — para a tela dizer antes (FR-9613)."""
    agora = agora or timezone.now()
    aberta = _aberta_do_edital(edital)
    if aberta is None:
        return None
    try:
        return retificacao_citada(edital, aberta, _versao(edital, agora))
    except DomainError:
        return None
