"""A ponte entre os roteiros desta pasta e o GPS: só comandos da aplicação, num banco local.

**Nenhuma linha de domínio é escrita por aqui**, pela mesma regra dos cenários de treinamento
(`treinamento/construcao.py`): cada passo chama o comando que a tela chama — criar o Processo,
importar o arquivo, gravar o rascunho, submeter, homologar, publicar, disponibilizar e aplicar o
modelo —, com um ator que tem só a permissão daquele passo. A recusa do domínio chega a quem rodou
o roteiro com a frase do domínio, e é a regra funcionando.

**Só em banco local, nomeado.** O roteiro exige `BIBLIOTECA_BANCO` igual ao banco conectado e
recusa ambiente de produção. O que ele grava são Editais-base de modelo, marcados como tais no
título e na descrição: não são processos seletivos conduzidos, e não devem parecer.

Uso, a partir de `backend/`:

    BIBLIOTECA_BANCO=ps_modelos DB_NAME=ps_modelos DB_RUNTIME_USER=<superusuário local> \\
      uv run python ../doc/biblioteca-de-modelos-2026-12-16/scripts/<roteiro>.py
"""

import os
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[2]
BACKEND = RAIZ / "backend"
PASTA = AQUI.parent

if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.development")

import django  # noqa: E402

django.setup()

from django.conf import settings  # noqa: E402
from django.db import connection  # noqa: E402

from processo_seletivo.seguranca.domain import Actor  # noqa: E402

UNIDADE = "cefor"
UNIDADE_DE_TESTE = "unidade-de-teste"
MARCA = "BASE DE MODELO — NÃO É PROCESSO SELETIVO EM CURSO"
CORRELACAO = "biblioteca-de-modelos-2026-12-16"

# Quem pratica cada passo. Identificadores que se denunciam na trilha.
GESTAO = "biblioteca.gestao"
ELABORACAO = "biblioteca.elaboracao"
HOMOLOGACAO = "biblioteca.homologacao"
PUBLICACAO = "biblioteca.publicacao"
CURADORIA = "biblioteca.curadoria"

_PERMISSOES = {
    GESTAO: {"processo:criar", "processo:ativar", "edital:criar"},
    ELABORACAO: {"edital:elaborar", "edital:submeter"},
    HOMOLOGACAO: {"edital:homologar"},
    PUBLICACAO: {"edital:publicar"},
}


def exigir_banco_local():
    nome = connection.settings_dict["NAME"]
    declarado = os.environ.get("BIBLIOTECA_BANCO", "")
    if getattr(settings, "AMBIENTE_DE_PRODUCAO", False):
        raise SystemExit("Recusado: este roteiro não roda em ambiente de produção.")
    if not declarado or declarado != nome:
        raise SystemExit(f"Recusado: declare BIBLIOTECA_BANCO={nome} para confirmar o banco em que vai gravar.")
    return nome


def ator(subject, *extras, unidade=UNIDADE):
    return Actor(subject, unidade, frozenset(_PERMISSOES.get(subject, set())) | frozenset(extras))


def curador():
    """O curador: `modelo:curar` no escopo institucional, e nada sobre Edital (188, D-003)."""
    return Actor(CURADORIA, "institucional", frozenset({"modelo:curar"}))


def chave(*partes):
    """Chave de idempotência do passo: estável entre execuções, de 16 a 128 caracteres."""
    return ("biblioteca-" + "-".join(str(p) for p in partes))[:128].ljust(16, "0")


def autoridade_da_unidade():
    """A autoridade vigente do Cefor no banco local. A fictícia é criada por `preparar_banco.py`."""
    from processo_seletivo.unidades.models import AutoridadeHabilitada

    existente = (
        AutoridadeHabilitada.objects.filter(unidade__codigo=UNIDADE, fim_vigencia__isnull=True)
        .order_by("cadastrada_em")
        .first()
    )
    if existente is None:
        raise SystemExit("O banco local não tem autoridade vigente no Cefor. Rode preparar_banco.py antes.")
    return existente


def criar_edital(*, codigo, numero, ano, titulo, descricao, unidade=UNIDADE):
    from processo_seletivo.processos.application.commands import create_process_with_first_edital
    from processo_seletivo.processos.models import Edital

    processo, _ = create_process_with_first_edital(
        actor=ator(GESTAO, unidade=unidade),
        data={
            "institutionalCode": codigo,
            "title": titulo[:255],
            "firstEdital": {
                "number": str(numero),
                "year": ano,
                "title": titulo[:255],
                "description": descricao,
            },
        },
        idempotency_key=chave("processo", codigo),
        correlation_id=CORRELACAO,
    )
    return Edital.objects.get(processo=processo)


def importar(edital, conteudo: bytes, decisoes: dict, nome_do_arquivo: str, *, sufixo=""):
    """A importação oficial (183). Devolve `(edital, preparo)`; a recusa sobe como `Recusa`."""
    from processo_seletivo.editais.application.importacao import importar_configuracao

    edital.refresh_from_db()
    return importar_configuracao(
        actor=ator(ELABORACAO),
        edital_id=edital.id,
        expected_revision=edital.revision,
        conteudo=conteudo,
        decisoes=decisoes,
        nome_do_arquivo=nome_do_arquivo,
        idempotency_key=chave("importar", edital.id, sufixo),
        correlation_id=CORRELACAO,
    )


def conteudo_atual(edital):
    """O conteúdo canônico do rascunho: o que a submissão congelaria agora."""
    from processo_seletivo.publicacoes.application.publish_edital import edital_snapshot

    edital.refresh_from_db()
    return edital_snapshot(edital)


def previa_do_documento(edital) -> bytes:
    """A prévia do documento, como a tela a gera (`interface.views.previa_documento`)."""
    from django.utils import timezone

    from processo_seletivo.publicacoes.application.contexto_do_ato import (
        fechos_previstos,
        unidade_para_o_compositor,
    )
    from processo_seletivo.publicacoes.application.publish_edital import edital_snapshot
    from processo_seletivo.publicacoes.infrastructure.pdf import MODO_PREVIA, render_edital_pdf
    from processo_seletivo.shared.tempo import ZONA
    from processo_seletivo.unidades.application import selectors

    edital.refresh_from_db()
    unidade = selectors.exigir_unidade(edital.institution_scope)
    hoje = timezone.now().astimezone(ZONA).date()
    return render_edital_pdf(
        edital_snapshot(edital),
        "",
        modo=MODO_PREVIA,
        unidade=unidade_para_o_compositor(unidade),
        fechos_previstos=fechos_previstos(unidade, hoje),
    )


def rascunho_atual(edital):
    """O rascunho gravado, na forma que `replace_draft` recebe — como a tela o relê a cada etapa."""
    from processo_seletivo.editais.domain.reaproveitamento import (
        converter_valores,
        payload_do_conteudo,
    )
    from processo_seletivo.publicacoes.application.publish_edital import edital_snapshot

    edital.refresh_from_db()
    return payload_do_conteudo(converter_valores(edital_snapshot(edital)))


def gravar_rascunho(edital, payload, *, area="Composição pela biblioteca de modelos"):
    from processo_seletivo.editais.application.draft import replace_draft

    edital.refresh_from_db()
    replace_draft(
        actor=ator(ELABORACAO, unidade=edital.institution_scope),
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


def achados(edital, *, agora=None):
    """Os achados que a submissão leria agora: impeditivos e advertências da `028`."""
    from django.utils import timezone

    from processo_seletivo.editais.domain.validation import validate_for_publication
    from processo_seletivo.publicacoes.application.publish_edital import edital_snapshot

    edital.refresh_from_db()
    return validate_for_publication(edital_snapshot(edital), agora=agora or timezone.now())


def publicar(edital, autoridade_id, *, motivo):
    from processo_seletivo.publicacoes.application.publish_edital import (
        homologate_edital,
        publish_edital,
        submit_edital,
    )

    edital.refresh_from_db()
    edital, _, _ = submit_edital(
        actor=ator(ELABORACAO),
        edital_id=edital.id,
        expected_revision=edital.revision,
        idempotency_key=chave("submeter", edital.id),
        correlation_id=CORRELACAO,
    )
    edital, _ = homologate_edital(
        actor=ator(HOMOLOGACAO),
        edital_id=edital.id,
        expected_revision=edital.revision,
        reason=motivo,
        idempotency_key=chave("homologar", edital.id),
        correlation_id=CORRELACAO,
    )
    publish_edital(
        actor=ator(PUBLICACAO),
        edital_id=edital.id,
        expected_revision=edital.revision,
        autoridade_id=autoridade_id,
        reason=motivo,
        idempotency_key=chave("publicar", edital.id),
        correlation_id=CORRELACAO,
    )
    edital.refresh_from_db()
    return edital
