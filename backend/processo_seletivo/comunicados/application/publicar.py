"""A prévia assinada e a publicação, com e sem substituto (contracts/atos.md, T-006, T-012).

**A prévia é leitura, e a confirmação confere a assinatura dela** (FR-9452, T-006). A assinatura
cobre o rascunho e a revisão (ou o alvo, no "Só tornar sem efeito"), o título, o texto, a
autoridade, o alvo e o motivo, o número que o comunicado receberia e a data civil de hoje. Deixa o
instante fora, porque ele só existe no POST; a data entra, porque aparece no documento; o número
entra, porque outra publicação no meio o muda.

**Uma transação, sob a trava do Processo** (FR-9434): conteúdo, autoridade, alvo, número,
assinatura, declaração, composição, gravação e trilha. A falha de composição não grava nada, nem a
trilha (FR-9455). A trilha guarda número, resumos, autoridade, alvo e motivo — **nunca o texto**
(FR-9464).

**Nada aqui cria aviso** (FR-9403): o comunicado vive na página pública, e o e-mail é do aviso aos
candidatos, que é outro ato.
"""

import hashlib
from dataclasses import dataclass, field
from types import SimpleNamespace

from django.db import IntegrityError
from django.db.models import Max
from django.utils import timezone

from processo_seletivo.avaliacoes.application.trilha import auditar
from processo_seletivo.comunicados.application.comando import (
    LER,
    comando_de_comunicado,
    edital_do_ator,
    exigir_base,
    recusar_se_desligado,
)
from processo_seletivo.comunicados.application.rascunhos import (
    _exigir_aberto,
    _exigir_chave,
    _rascunho,
    alvo_do_edital,
    exigir_alvo_valido,
    exigir_motivo,
)
from processo_seletivo.comunicados.domain import estado, nomes
from processo_seletivo.comunicados.domain import texto as dominio_do_texto
from processo_seletivo.comunicados.infrastructure.documento import (
    conteudo_do_comunicado,
    enderecos_sem_link,
    render_comunicado_pdf,
    texto_do_so_sem_efeito,
)
from processo_seletivo.comunicados.models import Comunicado
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.canonical import canonical_bytes, canonical_sha256
from processo_seletivo.shared.tempo import ZONA
from processo_seletivo.unidades.application import selectors as unidades
from processo_seletivo.unidades.application.selectors import identificador


@dataclass
class Previa:
    """O que a página mostra antes da confirmação (FR-9429, contracts/atos.md, `previa`)."""

    numero: int
    titulo: str
    conteudo: dict
    assinatura: str
    autoridade_id: str
    autoridade: object
    problemas: list = field(default_factory=list)
    sem_link: list = field(default_factory=list)
    data: object = None

    @property
    def impede(self):
        return bool(self.problemas) or self.autoridade is None

    @property
    def blocos(self):
        return self.conteudo["blocos"]


def _conteudo_da_versao(edital, agora):
    from processo_seletivo.publicacoes.application.selectors import effective_version

    try:
        return effective_version(edital_id=edital.id, at=agora).content or {}
    except DomainError:
        return {}


def proximo_numero(edital):
    """`max + 1` do Edital. Sob a trava do Processo, e com a constraint como segunda guarda."""
    maior = Comunicado.objects.filter(edital=edital).aggregate(maior=Max("numero"))["maior"]
    return (maior or 0) + 1


def assinatura_da_previa(
    *, origem, revisao, titulo, texto, autoridade_id, alvo, motivo, so, numero, data
):
    """O resumo do que a pessoa conferiu (T-006): o que mudar entre a prévia e o POST recusa."""
    return canonical_sha256(
        {
            "origem": str(origem),
            "revisao": revisao,
            "titulo": dominio_do_texto.normalizar(titulo),
            "texto": dominio_do_texto.normalizar(texto),
            "autoridade": str(autoridade_id or ""),
            "alvo": alvo,
            "motivo": str(motivo or "").strip(),
            "so": bool(so),
            "numero": numero,
            "data": data.isoformat(),
        }
    )


def _autoridade_para_a_previa(edital, autoridade_id, data):
    """A autoridade vigente escolhida, ou `None` — a prévia não trava nem grava nada."""
    vigentes = unidades.autoridades_vigentes(edital.institution_scope, data)
    chave = identificador(autoridade_id)
    return next((autoridade for autoridade in vigentes if autoridade.pk == chave), None)


_SEM_AUTORIDADE = SimpleNamespace(
    nome="", cargo="(a autoridade responsável escolhida)", ato_de_nomeacao=""
)


def _sem_efeito_do_alvo(alvo, motivo, *, so):
    return {
        "numero": alvo.numero,
        "titulo": alvo.titulo,
        "publicadoEm": timezone.localtime(alvo.publicado_em).isoformat(),
        "motivo": str(motivo or "").strip(),
        "so": so,
    }


def _montar_previa(
    *, edital, agora, origem, revisao, titulo, texto, autoridade_id, alvo, motivo, so
):
    data = agora.astimezone(ZONA).date()
    numero = proximo_numero(edital)
    autoridade = _autoridade_para_a_previa(edital, autoridade_id, data)
    unidade = unidades.unidade(edital.institution_scope)
    sem_efeito = _sem_efeito_do_alvo(alvo, motivo, so=so) if alvo is not None else None
    conteudo = conteudo_do_comunicado(
        edital=edital,
        conteudo_da_versao=_conteudo_da_versao(edital, agora),
        numero=numero,
        titulo=titulo,
        texto=texto,
        agora=agora,
        assinante=autoridade or _SEM_AUTORIDADE,
        unidade=unidade
        or SimpleNamespace(cabecalho=(), local="", sigla=edital.institution_scope, nome=""),
        sem_efeito=sem_efeito,
    )
    problemas = dominio_do_texto.problemas(titulo, texto, motivo if alvo is not None else None)
    return Previa(
        numero=numero,
        titulo=dominio_do_texto.normalizar(titulo),
        conteudo=conteudo,
        assinatura=assinatura_da_previa(
            origem=origem,
            revisao=revisao,
            titulo=titulo,
            texto=texto,
            autoridade_id=autoridade.pk if autoridade else "",
            alvo=alvo.numero if alvo is not None else None,
            motivo=motivo,
            so=so,
            numero=numero,
            data=data,
        ),
        autoridade_id=str(autoridade.pk) if autoridade else "",
        autoridade=autoridade,
        problemas=problemas,
        sem_link=enderecos_sem_link(conteudo) if not problemas else [],
        data=data,
    )


def _exigir_leitura(actor, edital):
    recusar_se_desligado()
    exigir_base(actor, edital.processo, LER)
    estado.aceita_comunicado(edital.processo, edital)


def previa(*, actor, edital_id, rascunho_id, autoridade_id=None, agora=None):
    """A prévia de um rascunho (FR-9429). Leitura: quem elabora ou quem publica.

    `autoridade_id` é a escolhida na tela por quem publica; sem ela, a gravada no rascunho.
    """
    edital = edital_do_ator(actor, edital_id)
    _exigir_leitura(actor, edital)
    rascunho = _rascunho(edital, rascunho_id)
    _exigir_aberto(rascunho)
    return _montar_previa(
        edital=edital,
        agora=agora or timezone.now(),
        origem=rascunho.pk,
        revisao=rascunho.revisao,
        titulo=rascunho.titulo,
        texto=rascunho.texto,
        autoridade_id=autoridade_id or rascunho.autoridade_id,
        alvo=rascunho.alvo,
        motivo=rascunho.motivo_do_sem_efeito,
        so=False,
    )


def _texto_gerado(alvo, motivo):
    return texto_do_so_sem_efeito(alvo.numero, alvo.titulo, alvo.publicado_em, motivo)


def previa_do_sem_efeito(*, actor, edital_id, numero, motivo, autoridade_id=None, agora=None):
    """A prévia do "Só tornar sem efeito", sem rascunho (FR-9442). Só quem publica."""
    edital = edital_do_ator(actor, edital_id)
    recusar_se_desligado()
    exigir_base(actor, edital.processo, nomes.PUBLICAR)
    estado.aceita_comunicado(edital.processo, edital)
    alvo = alvo_do_edital(edital, numero)
    exigir_alvo_valido(alvo)
    motivo = exigir_motivo(motivo)
    titulo, texto = _texto_gerado(alvo, motivo)
    return _montar_previa(
        edital=edital,
        agora=agora or timezone.now(),
        origem=alvo.pk,
        revisao=0,
        titulo=titulo,
        texto=texto,
        autoridade_id=autoridade_id,
        alvo=alvo,
        motivo=motivo,
        so=True,
    )


def _recusa_da_autoridade(edital, autoridade_id, recusa):
    """`autoridade_nao_habilitada`, nomeando-a quando é desta unidade (FR-9456)."""
    autoridade = unidades.autoridade_da_unidade(autoridade_id, edital.institution_scope)
    nome = f" ({autoridade.nome or autoridade.cargo})" if autoridade is not None else ""
    return DomainError(
        nomes.AUTORIDADE_NAO_HABILITADA,
        f"A autoridade escolhida{nome} não está habilitada para publicar hoje. {recusa.detail}",
        409,
        campo="autoridade",
    )


def _publicar(
    *,
    actor,
    ctx,
    origem,
    revisao,
    titulo,
    texto,
    alvo,
    motivo,
    so,
    assinatura,
    declaracao_marcada,
    autoridade_id,
    correlation_id,
    idempotency_key,
):
    from processo_seletivo.publicacoes.application.contexto_do_ato import (
        colunas_da_unidade,
        contexto_do_ato,
    )
    from processo_seletivo.publicacoes.infrastructure.pdf import CaractereSemGrafia

    edital = ctx.edital
    # 2. Conteúdo: a primeira recusa é a que a tela já mostrava como aviso.
    problemas = dominio_do_texto.problemas(titulo, texto, motivo if alvo is not None else None)
    if problemas:
        primeiro = problemas[0]
        raise DomainError(primeiro.codigo, primeiro.mensagem, 422, campo=primeiro.campo)
    # 3. Autoridade: habilitada e vigente na unidade, no instante. Trava e congela.
    try:
        contexto = contexto_do_ato(edital, autoridade_id, ctx.now)
    except DomainError as recusa:
        raise _recusa_da_autoridade(edital, autoridade_id, recusa) from recusa
    # 4. Alvo: o mesmo Edital também pela FK composta.
    if alvo is not None:
        exigir_alvo_valido(alvo)
    # 5. Número.
    numero = proximo_numero(edital)
    # 6. Assinatura.
    data = ctx.now.astimezone(ZONA).date()
    esperada = assinatura_da_previa(
        origem=origem,
        revisao=revisao,
        titulo=titulo,
        texto=texto,
        autoridade_id=contexto.autoridade.pk,
        alvo=alvo.numero if alvo is not None else None,
        motivo=motivo,
        so=so,
        numero=numero,
        data=data,
    )
    if esperada != str(assinatura or ""):
        raise DomainError(
            nomes.PREVIA_DESATUALIZADA,
            f"Algo mudou desde a sua prévia — o texto, a autoridade, a data ou outro comunicado "
            f"publicado no meio —, e este passaria a ser o nº {numero}. Confira a prévia abaixo.",
            409,
        )
    # 7. Declaração.
    if not declaracao_marcada:
        raise DomainError(
            nomes.DECLARACAO_AUSENTE,
            "Marque a declaração de que o comunicado apenas informa.",
            422,
            campo="declaracao",
        )
    # 8. Composição: a falha não grava nada (FR-9455).
    assinante = contexto.autoridade
    conteudo = conteudo_do_comunicado(
        edital=edital,
        conteudo_da_versao=_conteudo_da_versao(edital, ctx.now),
        numero=numero,
        titulo=titulo,
        texto=texto,
        agora=ctx.now,
        assinante=assinante,
        unidade=contexto.unidade,
        sem_efeito=_sem_efeito_do_alvo(alvo, motivo, so=so) if alvo is not None else None,
    )
    try:
        documento = render_comunicado_pdf(conteudo)
    except (CaractereSemGrafia, ValueError) as erro:
        raise DomainError(
            nomes.COMPOSICAO_FALHOU,
            "O documento do comunicado não pôde ser composto. Nada foi publicado.",
            409,
        ) from erro
    # 9. Gravação.
    try:
        ato = Comunicado.objects.create(
            edital=edital,
            numero=numero,
            titulo=dominio_do_texto.normalizar(titulo),
            conteudo_publico=canonical_bytes(conteudo),
            conteudo_publico_hash=canonical_sha256(conteudo),
            documento=documento,
            documento_hash=hashlib.sha256(documento).hexdigest(),
            publicado_por=actor.subject,
            publicado_em=ctx.now,
            signatario_id=assinante.pk,
            signatario_nome=assinante.nome,
            signatario_cargo=assinante.cargo,
            signatario_ato_de_nomeacao=assinante.ato_de_nomeacao,
            **colunas_da_unidade(contexto.unidade),
            declaracao=nomes.DECLARACAO,
            torna_sem_efeito=alvo,
            motivo_do_sem_efeito=str(motivo or "").strip() if alvo is not None else "",
            so_sem_efeito=so,
            processo_encerrado=ctx.admissao.processo_encerrado,
        )
    except IntegrityError as erro:
        raise DomainError(
            nomes.CONFLITO,
            "Outro comunicado foi publicado agora neste Edital. Confira a prévia de novo.",
            409,
        ) from erro
    # 10. Trilha, sem o texto.
    detalhe = {
        "edital": str(edital.id),
        "numero": numero,
        "conteudoHash": ato.conteudo_publico_hash,
        "documentoHash": ato.documento_hash,
        "autoridade": str(assinante.pk),
        "tornaSemEfeito": alvo.numero if alvo is not None else None,
        "motivoDoSemEfeito": ato.motivo_do_sem_efeito or None,
        "soSemEfeito": so,
        "processoEncerrado": ctx.admissao.processo_encerrado,
    }
    razao = f"Comunicado nº {numero} publicado no Edital {edital.number}/{edital.year}."
    if alvo is not None:
        razao += f" Torna sem efeito o Comunicado nº {alvo.numero}."
    if ctx.admissao.processo_encerrado:
        razao += " Publicado com o Processo encerrado."
    auditar(
        actor=actor,
        permissao=ctx.base.permissao,
        operation=nomes.PUBLICAR_OPERACAO,
        aggregate=ato,
        now=ctx.now,
        correlation_id=correlation_id,
        reason=razao,
        idempotency_key=idempotency_key,
        detalhe=detalhe,
    )
    declarado = {"id": str(ato.id), "numero": numero}
    ctx.concluir(201, declarado)
    return declarado


def publicar(
    *,
    actor,
    edital_id,
    rascunho_id,
    assinatura_da_previa,
    declaracao_marcada,
    autoridade_id,
    idempotency_key,
    correlation_id="",
):
    """Publica o rascunho: comunicado comum, ou substituto que torna o alvo sem efeito (FR-9441).

    A repetição pela mesma chave devolve o comunicado já publicado (FR-9451).
    """
    _exigir_chave(idempotency_key)
    with comando_de_comunicado(
        actor=actor,
        edital_id=edital_id,
        capacidade=nomes.PUBLICAR,
        operation=nomes.IDEMPOTENCIA_PUBLICAR,
        payload={
            "rascunho": str(rascunho_id),
            "assinatura": str(assinatura_da_previa or ""),
            "autoridade": str(autoridade_id or ""),
        },
        idempotency_key=idempotency_key,
    ) as ctx:
        if ctx.repetido:
            return ctx.desfecho_anterior
        # 1. Rascunho: deste Edital, aberto.
        rascunho = _rascunho(ctx.edital, rascunho_id)
        _exigir_aberto(rascunho)
        declarado = _publicar(
            actor=actor,
            ctx=ctx,
            origem=rascunho.pk,
            revisao=rascunho.revisao,
            titulo=rascunho.titulo,
            texto=rascunho.texto,
            alvo=rascunho.alvo,
            motivo=rascunho.motivo_do_sem_efeito,
            so=False,
            assinatura=assinatura_da_previa,
            declaracao_marcada=declaracao_marcada,
            autoridade_id=autoridade_id,
            correlation_id=correlation_id,
            idempotency_key=idempotency_key,
        )
        rascunho.publicado_como_id = declarado["id"]
        rascunho.save(update_fields=["publicado_como"])
        return declarado


def publicar_sem_efeito(
    *,
    actor,
    edital_id,
    numero,
    motivo,
    assinatura_da_previa,
    declaracao_marcada,
    autoridade_id,
    idempotency_key,
    correlation_id="",
):
    """O "Só tornar sem efeito": o comunicado de texto gerado, sem rascunho (FR-9442)."""
    _exigir_chave(idempotency_key)
    with comando_de_comunicado(
        actor=actor,
        edital_id=edital_id,
        capacidade=nomes.PUBLICAR,
        operation=nomes.IDEMPOTENCIA_PUBLICAR,
        payload={
            "alvo": str(numero),
            "motivo": str(motivo or "").strip(),
            "assinatura": str(assinatura_da_previa or ""),
            "autoridade": str(autoridade_id or ""),
        },
        idempotency_key=idempotency_key,
    ) as ctx:
        if ctx.repetido:
            return ctx.desfecho_anterior
        alvo = alvo_do_edital(ctx.edital, numero)
        exigir_alvo_valido(alvo)
        motivo = exigir_motivo(motivo)
        titulo, texto = _texto_gerado(alvo, motivo)
        return _publicar(
            actor=actor,
            ctx=ctx,
            origem=alvo.pk,
            revisao=0,
            titulo=titulo,
            texto=texto,
            alvo=alvo,
            motivo=motivo,
            so=True,
            assinatura=assinatura_da_previa,
            declaracao_marcada=declaracao_marcada,
            autoridade_id=autoridade_id,
            correlation_id=correlation_id,
            idempotency_key=idempotency_key,
        )


def documento_da_previa(previa_montada):
    """O PDF da prévia, com a marca PRÉVIA — composto na hora, nunca guardado (T-006)."""
    return render_comunicado_pdf(previa_montada.conteudo, previa=True)
