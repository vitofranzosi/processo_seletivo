"""A ponte dos roteiros desta prova com o GPS: só comandos da aplicação, em banco descartável.

**Código do estudo de 30/12/2026, fora do produto.** O molde é `gps.py`, do estudo de 16/12: cada
passo chama o comando que a tela chama, com um ator que tem só a permissão daquele passo. As duas
funções novas — `exportar` e `importar` — são o que o estudo mede: quanto código falta ao GPS para
levar a configuração de um Edital de uma instalação a outra.

Uso, a partir de `backend/`:

    POC_BANCO=ps_poc_exp_hml DB_NAME=ps_poc_exp_hml DB_USER=$USER DB_RUNTIME_USER=$USER \\
      uv run python ../doc/estudo-exportacao-importacao-de-editais-2026-12-30/poc/origem.py
"""

import hashlib
import os
import sys
from datetime import date
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[2]
BACKEND = RAIZ / "backend"
SAIDA = AQUI / "saida"

for caminho in (str(BACKEND), str(AQUI)):
    if caminho not in sys.path:
        sys.path.insert(0, caminho)
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.development")

import django  # noqa: E402

django.setup()

from django.conf import settings  # noqa: E402
from django.db import connection  # noqa: E402

import pacote  # noqa: E402
from processo_seletivo.seguranca.domain import Actor  # noqa: E402

CORRELACAO = "poc-exportacao-2026-12-30"
PREFIXO_DOS_BANCOS = "ps_poc_exp_"

_PERMISSOES = {
    "poc.gestao": {"processo:criar", "processo:ativar", "edital:criar"},
    "poc.elaboracao": {"edital:elaborar", "edital:submeter"},
    "poc.homologacao": {"edital:homologar"},
    "poc.publicacao": {"edital:publicar"},
    "poc.retificacao": {"retificacao:elaborar", "retificacao:submeter"},
    "poc.homologacao-r": {"retificacao:homologar"},
    "poc.publicacao-r": {"retificacao:publicar"},
    "poc.autoridades": {"autoridade:gerir"},
}


def exigir_banco_descartavel():
    nome = connection.settings_dict["NAME"]
    if getattr(settings, "AMBIENTE_DE_PRODUCAO", False):
        raise SystemExit("Recusado: este roteiro não roda em ambiente de produção.")
    if not nome.startswith(PREFIXO_DOS_BANCOS) or os.environ.get("POC_BANCO", "") != nome:
        raise SystemExit(f"Recusado: declare POC_BANCO={nome}, um banco {PREFIXO_DOS_BANCOS}*.")
    return nome


def ator(subject, unidade):
    return Actor(subject, unidade, frozenset(_PERMISSOES[subject]))


def chave(*partes):
    return ("poc-" + "-".join(str(p) for p in partes))[:128].ljust(16, "0")


def autoridade(unidade, cargo):
    from processo_seletivo.unidades.application import autoridades
    from processo_seletivo.unidades.models import AutoridadeHabilitada

    existente = AutoridadeHabilitada.objects.filter(unidade__codigo=unidade).first()
    if existente is not None:
        return existente
    return autoridades.cadastrar(
        actor=ator("poc.autoridades", unidade),
        cargo=cargo,
        inicio_vigencia=date(2026, 1, 1),
        idempotency_key=chave("autoridade", unidade),
        correlation_id=CORRELACAO,
    )


def criar_edital(*, unidade, codigo, numero, ano, titulo, email):
    from processo_seletivo.processos.application.commands import create_process_with_first_edital
    from processo_seletivo.processos.models import Edital

    processo, _ = create_process_with_first_edital(
        actor=ator("poc.gestao", unidade),
        data={
            "institutionalCode": codigo,
            "title": titulo,
            "firstEdital": {
                "number": str(numero),
                "year": ano,
                "title": titulo,
                "description": "Prova de conceito da exportação — não é processo seletivo.",
                "contactEmail": email,
            },
        },
        idempotency_key=chave("processo", codigo),
        correlation_id=CORRELACAO,
    )
    return Edital.objects.get(processo=processo)


def snapshot(edital):
    from processo_seletivo.publicacoes.application.publish_edital import edital_snapshot

    edital.refresh_from_db()
    return edital_snapshot(edital)


def rascunho_atual(edital):
    from processo_seletivo.editais.domain.reaproveitamento import (
        converter_valores,
        payload_do_conteudo,
    )

    return payload_do_conteudo(converter_valores(snapshot(edital)))


def gravar_rascunho(edital, payload, *, area):
    from processo_seletivo.editais.application.draft import replace_draft

    edital.refresh_from_db()
    replace_draft(
        actor=ator("poc.elaboracao", edital.institution_scope),
        edital_id=edital.id,
        expected_revision=edital.revision,
        profiles=payload["profiles"],
        schedule=payload["schedule"],
        stages=payload.get("stages") or [],
        sections=payload.get("sections") or [],
        document_requirements=payload.get("documentRequirements") or [],
        draw_method=payload.get("drawMethod"),
        correlation_id=CORRELACAO,
        area=area,
    )
    edital.refresh_from_db()
    return edital


def impeditivos(edital):
    from django.utils import timezone

    from processo_seletivo.editais.application import modelos_de_etapa
    from processo_seletivo.editais.domain.validation import (
        blocking_findings,
        validate_for_publication,
    )

    conteudo = snapshot(edital)
    achados = validate_for_publication(conteudo, agora=timezone.now())
    achados = achados + modelos_de_etapa.achados(edital, conteudo.get("stages") or [])
    return sorted({a.code for a in blocking_findings(achados)})


def publicar(edital, autoridade_id):
    from processo_seletivo.publicacoes.application.publish_edital import (
        homologate_edital,
        publish_edital,
        submit_edital,
    )

    unidade = edital.institution_scope
    edital.refresh_from_db()
    edital, _, _ = submit_edital(
        actor=ator("poc.elaboracao", unidade),
        edital_id=edital.id,
        expected_revision=edital.revision,
        idempotency_key=chave("submeter", edital.id),
        correlation_id=CORRELACAO,
    )
    edital, _ = homologate_edital(
        actor=ator("poc.homologacao", unidade),
        edital_id=edital.id,
        expected_revision=edital.revision,
        reason="Prova de conceito.",
        idempotency_key=chave("homologar", edital.id),
        correlation_id=CORRELACAO,
    )
    publish_edital(
        actor=ator("poc.publicacao", unidade),
        edital_id=edital.id,
        expected_revision=edital.revision,
        autoridade_id=autoridade_id,
        reason="Prova de conceito.",
        idempotency_key=chave("publicar", edital.id),
        correlation_id=CORRELACAO,
    )
    edital.refresh_from_db()
    return edital


# ---- o que o estudo mede ------------------------------------------------------------------------


def exportar(edital, *, ambiente) -> bytes:
    """O arquivo `.gps` do Edital: a versão vigente, se publicado; o rascunho, se não.

    Tudo o que há de novo aqui é a escolha da fonte e a leitura dos bytes dos anexos. A fonte do
    publicado é a do reaproveitamento (`023`, D-003): a versão vigente, e não as tabelas, que
    ficaram no dia da publicação.
    """
    from django.utils import timezone

    from processo_seletivo.editais.models.anexos import ArtefatoAnexo
    from processo_seletivo.processos.models import Edital
    from processo_seletivo.publicacoes.application.selectors import effective_version
    from processo_seletivo.shared.canonical import canonical_sha256

    edital.refresh_from_db()
    agora = timezone.now()
    if edital.status in (Edital.Status.PUBLICADO, Edital.Status.ENCERRADO):
        versao = effective_version(edital_id=edital.id, at=agora)
        conteudo, resumo = versao.content, versao.content_hash
        fonte = {
            "tipo": "versao_vigente",
            "vigente_desde": versao.valid_from.isoformat(),
            "publicacoes_aplicadas": len(versao.applied_publications or []),
        }
    else:
        conteudo = snapshot(edital)
        resumo = canonical_sha256(conteudo)
        fonte = {"tipo": "rascunho", "revisao": edital.revision}
    anexos = []
    for anexo in conteudo.get("attachments") or []:
        artefato = ArtefatoAnexo.objects.get(pk=anexo["artifactId"])
        anexos.append(
            (
                {
                    "id": anexo["id"],
                    "rotulo": anexo.get("label", ""),
                    "nome": artefato.nome_original,
                    "tipo": artefato.content_type,
                },
                bytes(artefato.bytes),
            )
        )
    return pacote.empacotar(
        conteudo=conteudo,
        resumo_do_conteudo=resumo,
        origem={
            "ambiente": ambiente,
            "unidade": edital.institution_scope,
            "edital": f"{edital.number}/{edital.year}",
            "titulo": edital.title,
            "situacao": edital.status,
            "exportado_em": agora.isoformat(),
            **fonte,
        },
        anexos=anexos,
    )


def abrir(dados: bytes):
    from processo_seletivo.publicacoes.domain.elevacao import VERSOES_ELEVAVEIS
    from processo_seletivo.shared.canonical import SCHEMA_VERSION, canonical_sha256

    return pacote.abrir(
        dados,
        esquema_vigente=SCHEMA_VERSION,
        esquemas_elevaveis=VERSOES_ELEVAVEIS,
        resumir=canonical_sha256,
    )


def importar(edital, dados: bytes, *, nome_do_arquivo):
    """Grava no rascunho vazio de `edital` a configuração do arquivo. Uma transação, um evento.

    O corpo é o de `aplicar_modelo_de_referencia` (`201`), com outra fonte: `elevar` e
    `copiar_conteudo`. **A única costura que o produto não tem** é a origem dos bytes dos anexos:
    `_copiar_anexos` os lê de `ArtefatoAnexo` no mesmo banco, e aqui eles vêm do arquivo. A prova a
    faz trocando a função durante a chamada — no produto seria um parâmetro.
    """
    from processo_seletivo.auditoria.application import record_event
    from processo_seletivo.editais.application import reaproveitamento
    from processo_seletivo.editais.models.anexos import AnexoEdital, ArtefatoAnexo
    from processo_seletivo.processos.models import Edital
    from processo_seletivo.publicacoes.domain.elevacao import elevar
    from processo_seletivo.shared.application.commands import command_context
    from processo_seletivo.shared.canonical import SCHEMA_VERSION

    manifesto, conteudo, corpos = abrir(dados)
    por_anexo = {str(a["id"]): a for a in manifesto.get("anexos") or []}
    quem = ator("poc.elaboracao", edital.institution_scope)

    def anexos_do_arquivo(edital, conteudo, mapa, *, actor, now):
        for anexo in conteudo.get("attachments") or []:
            corpo = corpos[anexo["artifactHash"]]
            dados_do_anexo = por_anexo.get(str(anexo["id"]), {})
            artefato = ArtefatoAnexo.objects.create(
                bytes=corpo,
                content_type="application/pdf",
                tamanho=len(corpo),
                document_hash=hashlib.sha256(corpo).hexdigest(),
                nome_original=dados_do_anexo.get("nome") or "anexo.pdf",
                enviado_por=actor.subject,
                enviado_em=now,
            )
            AnexoEdital.objects.create(
                id=mapa[str(anexo["id"])],
                edital=edital,
                rotulo=anexo.get("label", ""),
                order=anexo.get("order", 0),
                artefato=artefato,
            )

    original = reaproveitamento._copiar_anexos
    reaproveitamento._copiar_anexos = anexos_do_arquivo
    try:
        with command_context() as now:
            edital = Edital.objects.select_for_update().get(pk=edital.pk)
            if edital.status != Edital.Status.EM_ELABORACAO:
                raise SystemExit("Só Edital em elaboração recebe importação.")
            if not reaproveitamento.rascunho_vazio(edital):
                raise SystemExit("O rascunho do destino não está vazio.")
            revisao = edital.revision
            reaproveitamento.copiar_conteudo(
                actor=quem,
                edital=edital,
                conteudo=elevar(conteudo),
                expected_revision=revisao,
                correlation_id=CORRELACAO,
                area="Importação de Edital exportado (prova de conceito)",
                now=now,
            )
            edital.refresh_from_db()
            record_event(
                actor=quem,
                permission="edital:elaborar",
                operation="IMPORTAR_EDITAL_EXPORTADO_POC",
                aggregate=edital,
                now=now,
                correlation_id=CORRELACAO,
                previous_state=edital.status,
                previous_revision=revisao,
                reason=manifesto["resumo_do_conteudo"],
                detalhe={
                    "versao": 1,
                    "contrato": manifesto["contrato"],
                    "arquivo": {
                        "nome": nome_do_arquivo,
                        "sha256": hashlib.sha256(dados).hexdigest(),
                        "bytes": len(dados),
                    },
                    "esquema_do_arquivo": manifesto["esquema"],
                    "esquema_aplicado": SCHEMA_VERSION,
                    "resumo_do_conteudo": manifesto["resumo_do_conteudo"],
                    "origem": manifesto["origem"],
                },
            )
    finally:
        reaproveitamento._copiar_anexos = original
    edital.refresh_from_db()
    return edital, manifesto
