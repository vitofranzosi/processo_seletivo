"""Um Edital publicado **antes** do incremento canônico da `012`.

Simular a versão anterior é a única forma de exercitar a elevação, e ela não pode ser simulada por
`UPDATE`: `VersaoConsolidada` e `Publicacao` são append-only por trigger desde a `002`, e reescrever
uma linha publicada é exatamente o que a decisão D-002 promete nunca fazer. O caminho é montar a
Publicação como ela **teria sido** — conteúdo sem as duas propriedades, `schemaVersion` anterior — e
inseri-la, que é operação que a trigger admite.

O Edital atravessa o rascunho e a submissão pela API, de modo que a `RevisaoEdital` seja real: é
por `source_publication__revisao__isnull=False` que a consolidação encontra a versão original.
"""

import hashlib
from contextlib import ExitStack, contextmanager
from unittest import mock

from django.utils import timezone

from processo_seletivo.processos.models import Edital
from processo_seletivo.publicacoes.domain.elevacao import (
    DEGRAUS,
    DEGRAUS_DA_RAIZ,
    DEGRAUS_DE_PERFIL,
)
from processo_seletivo.publicacoes.models import DocumentoPublicado, Publicacao
from processo_seletivo.publicacoes.models_retificacao import VersaoConsolidada
from processo_seletivo.shared.canonical import canonical_bytes, canonical_sha256
from tests.fixtures.autoridades import COLUNAS_DO_CEFOR
from tests.fixtures.edital import (
    actor_headers,
    com_o_recurso_respondido,
    complete_draft,
    de_antes_da_pergunta_do_atendimento,
)
from tests.fixtures.publicacao import SIGNATORY

VERSAO_ANTERIOR = 4


# O que rebaixar tira: **tudo** o que os degraus acima da versão alvo escrevem, derivado da própria
# elevação. A lista literal aqui já ficou desatualizada uma vez — com o segundo incremento, ela
# deixava `forma` num conteúdo carimbado como 4, que é uma grafia que nunca existiu — e derivá-la
# é o que impede a terceira vez.
def _propriedades_acima(degraus, versao):
    return tuple(
        chave for numero, degrau in sorted(degraus.items()) if numero > versao for chave in degrau
    )


PROPRIEDADES_DO_INCREMENTO = _propriedades_acima(DEGRAUS, VERSAO_ANTERIOR)


def rebaixar(conteudo, *, para=VERSAO_ANTERIOR):
    """O conteúdo como ele era antes dos incrementos acima de `para`.

    **Três níveis, e não mais um.** Até a `012` todo degrau era de Etapa, e esta função só tirava
    chaves de `/stages`. O degrau 7 acrescentou coleções dentro do Perfil e um campo na raiz, e
    rebaixar sem tirar os três produziria um conteúdo carimbado com versão antiga e forma nova —
    grafia que nunca existiu, que é o defeito que o comentário acima já registrou uma vez.

    `para` existe porque cada incremento tem a sua "versão anterior": a elevação da `012` se
    exercita a partir da 4, e a da `015`, a partir da 6.
    """
    de_etapa = _propriedades_acima(DEGRAUS, para)
    de_perfil = _propriedades_acima(DEGRAUS_DE_PERFIL, para)
    da_raiz = _propriedades_acima(DEGRAUS_DA_RAIZ, para)
    return {
        **{chave: valor for chave, valor in conteudo.items() if chave not in da_raiz},
        "schemaVersion": para,
        "stages": [
            {chave: valor for chave, valor in etapa.items() if chave not in de_etapa}
            for etapa in conteudo.get("stages", [])
        ],
        "profiles": [
            {chave: valor for chave, valor in perfil.items() if chave not in de_perfil}
            for perfil in conteudo.get("profiles", [])
        ],
    }


@de_antes_da_pergunta_do_atendimento()
def publicar_na_versao_anterior(
    api_client, manager_headers, process_payload, *, draft=None, versao=VERSAO_ANTERIOR
):
    """Cria Processo e Edital e os publica com conteúdo da versão canônica anterior."""
    from processo_seletivo.publicacoes.application.publish_edital import edital_snapshot
    from processo_seletivo.publicacoes.models import RevisaoEdital

    criado = api_client.post(
        "/api/v1/admin/processos", process_payload, format="json", **manager_headers
    )
    assert criado.status_code == 201, criado.content
    edital = Edital.objects.get(processo_id=criado.json()["id"])
    preparer = actor_headers("preparador", ["edital:elaborar", "edital:submeter"])
    api_client.put(
        f"/api/v1/admin/editais/{edital.id}/rascunho",
        com_o_recurso_respondido(draft or complete_draft()),
        format="json",
        **{**preparer, "HTTP_IF_MATCH": '"1"'},
    )
    api_client.post(
        f"/api/v1/admin/editais/{edital.id}/submissoes",
        format="json",
        **{**preparer, "HTTP_IF_MATCH": '"2"'},
    )
    revisao = RevisaoEdital.objects.filter(edital=edital).latest("submitted_at")
    conteudo = rebaixar(edital_snapshot(edital), para=versao)
    agora = timezone.now()
    publicacao = Publicacao.objects.create(
        edital=edital,
        revisao=revisao,
        publication_order=edital.next_publication_order,
        published_at=agora,
        effective_at=agora,
        content_hash=canonical_sha256(conteudo),
        canonical_content=canonical_bytes(conteudo),
        canonical_schema_version=versao,
        published_by="publicador",
        signatory_id=SIGNATORY["authorityId"],
        # O signatário e a unidade como a Publicação da `AUTORIDADE_DA_SUITE` os congelaria (060).
        signatory_name="Diretora",
        signatory_role="Diretora-Geral",
        **COLUNAS_DO_CEFOR,
    )
    DocumentoPublicado.objects.create(
        publicacao=publicacao,
        bytes=b"documento da publicacao original",
        document_hash=hashlib.sha256(b"documento da publicacao original").hexdigest(),
    )
    VersaoConsolidada.objects.create(
        edital=edital,
        valid_from=agora,
        materialized_at=agora,
        source_publication=publicacao,
        content=conteudo,
        canonical_content=canonical_bytes(conteudo),
        content_hash=canonical_sha256(conteudo),
        applied_publications=[str(publicacao.id)],
    )
    Edital.objects.filter(pk=edital.pk).update(
        status=Edital.Status.PUBLICADO,
        next_publication_order=edital.next_publication_order + 1,
        revision=edital.revision + 1,
    )
    return Edital.objects.get(pk=edital.pk)


@de_antes_da_pergunta_do_atendimento()
def publicar_sem_aferir(
    api_client, manager_headers, process_payload, *, draft, degradar=None, versao=VERSAO_ANTERIOR
):
    """Publica um conteúdo que a aferição de publicabilidade de **hoje** recusaria.

    **Por que não dá para fazer isso pela submissão.** `publicar_na_versao_anterior` submete pela
    API, e a submissão afere: ela recusa o marco que não declara a forma da ordem (030, `FR-413`) e
    o que ordena por sorteio sem publicar método (032, `FR-467`). Uma fixture que atravesse a
    aferição não consegue, por construção, produzir o Edital que a aferição rejeita — e é
    exatamente esse Edital que existe no acervo e que os guardas de leitura precisam continuar
    alcançando.

    **A ordem é gravar, submeter, degradar e só então congelar.** A gravação e a submissão recebem
    o Edital completo, porque é assim que a composição de então o produzia. `degradar` recebe o
    Edital e devolve os marcos ao estado que a migration deixou — é `update()` sobre a
    **elaboração**, que é editável; o que é append-only é a Publicação, e ela ainda não existe
    neste ponto.
    """
    from processo_seletivo.publicacoes.application.publish_edital import edital_snapshot
    from processo_seletivo.publicacoes.models import RevisaoEdital

    criado = api_client.post(
        "/api/v1/admin/processos", process_payload, format="json", **manager_headers
    )
    assert criado.status_code == 201, criado.content
    edital = Edital.objects.get(processo_id=criado.json()["id"])
    preparador = actor_headers(
        "preparador", ["edital:elaborar", "edital:submeter"], key="acervo-sem-aferir-0001"
    )
    gravado = api_client.put(
        f"/api/v1/admin/editais/{edital.id}/rascunho",
        # O acervo destes cenários é anterior a outras regras, e não à do recurso (209): o marco
        # que a fixture não declarou responde "não cabe", como em `levar_a_publicacao`.
        com_o_recurso_respondido(draft),
        format="json",
        **{**preparador, "HTTP_IF_MATCH": '"1"'},
    )
    assert gravado.status_code == 200, gravado.content
    # O acervo publicado antes da `051` corta sem declarar como convoca (FR-943); a submissão de
    # hoje o recusaria por isso, e é só essa regra que o instante do acervo tira do caminho.
    with ExitStack() as pilha:
        for nome in REGRAS_DA_051:
            pilha.enter_context(
                mock.patch(f"processo_seletivo.editais.domain.validation.{nome}", return_value=[])
            )
        submetido = api_client.post(
            f"/api/v1/admin/editais/{edital.id}/submissoes",
            format="json",
            **{**preparador, "HTTP_IF_MATCH": '"2"'},
        )
    assert submetido.status_code in (200, 201), submetido.content

    if degradar is not None:
        degradar(edital)

    revisao = RevisaoEdital.objects.filter(edital=edital).latest("submitted_at")
    conteudo = rebaixar(edital_snapshot(edital), para=versao)
    agora = timezone.now()
    publicacao = Publicacao.objects.create(
        edital=edital,
        revisao=revisao,
        publication_order=edital.next_publication_order,
        published_at=agora,
        effective_at=agora,
        content_hash=canonical_sha256(conteudo),
        canonical_content=canonical_bytes(conteudo),
        canonical_schema_version=versao,
        published_by="publicador",
        signatory_id=SIGNATORY["authorityId"],
        # O signatário e a unidade como a Publicação da `AUTORIDADE_DA_SUITE` os congelaria (060).
        signatory_name="Diretora",
        signatory_role="Diretora-Geral",
        **COLUNAS_DO_CEFOR,
    )
    DocumentoPublicado.objects.create(
        publicacao=publicacao,
        bytes=b"documento do acervo",
        document_hash=hashlib.sha256(b"documento do acervo").hexdigest(),
    )
    VersaoConsolidada.objects.create(
        edital=edital,
        valid_from=agora,
        materialized_at=agora,
        source_publication=publicacao,
        content=conteudo,
        canonical_content=canonical_bytes(conteudo),
        content_hash=canonical_sha256(conteudo),
        applied_publications=[str(publicacao.id)],
    )
    Edital.objects.filter(pk=edital.pk).update(
        status=Edital.Status.PUBLICADO,
        next_publication_order=edital.next_publication_order + 1,
        revision=edital.revision + 1,
    )
    return Edital.objects.get(pk=edital.pk)


def hashes_publicados():
    """Os hashes de tudo que já está publicado, para afirmar depois que nada mudou."""
    return {
        "publicacoes": dict(Publicacao.objects.values_list("id", "content_hash")),
        "versoes": dict(VersaoConsolidada.objects.values_list("id", "content_hash")),
    }


# A versão canônica imediatamente anterior ao degrau que criou o quadro de vagas (027).
#
# **Rebaixar até a 4 não serve para todo cenário**: aquele degrau é tão antigo que leva junto os
# marcos classificatórios, e um cenário de corte publicado ali não encontra o marco que ele
# precisa. O que estes testes pedem é outra coisa — um Edital **com** tudo o que veio até o degrau
# 11 e **sem** o quadro, que é exatamente a condição do acervo real.
VERSAO_ANTES_DO_QUADRO = 11


def antes_do_quadro(api_client, manager_headers, process_payload, *, draft=None):
    """Publica o Edital como ele teria sido antes de o quadro de vagas existir.

    É o único jeito de ter, hoje, um Edital publicado sem linha nenhuma: desde a `027` a linha
    geral é materializada na gravação, e a composição não produz mais esse estado. Os guardas de
    "ausência de quadro não é zero" (FR-330) precisam dele para continuar guardando alguma coisa.
    """
    return publicar_na_versao_anterior(
        api_client, manager_headers, process_payload, draft=draft, versao=VERSAO_ANTES_DO_QUADRO
    )


# As duas verificações da `046` que o acervo publicado antes dela não atravessaria. Nomeadas aqui, e
# não descobertas por prefixo: neutralizar mais do que elas esconderia regressão de outra feature.
REGRAS_DA_046 = ("_etapa_sem_resultado", "_perfil_sem_corte")

# E a da `051` (FR-943), pela mesma razão: o acervo publicado antes dela corta sem declarar como
# convoca, e é ele que a Retificação e o reaproveitamento precisam continuar alcançando.
REGRAS_DA_051 = ("_perfil_que_corta_sem_forma_de_convocacao",)


@contextmanager
def sem_as_regras_da_046():
    """O instante do acervo: a publicação anterior à `046`, com todo o resto da aferição de pé.

    **Por que não `publicar_sem_aferir`.** Aquele rebaixa a versão canônica e insere a Publicação
    à mão — o que estes casos não querem: eles precisam do Edital **de hoje**, só que com uma Etapa
    que a consolidação recusa ou um Perfil que nenhum marco corta. Depois da `046`, esse Edital só
    existe no acervo; é ele que a Mesa distribui, que a consolidação recusa, e que a Retificação
    precisa continuar alcançando (`research.md`, `R-7`).

    **O `patch` é da validação, e só dela**, e só enquanto o bloco dura: a submissão e a publicação
    passam pelos mesmos comandos, idempotência e trilha de sempre.
    """
    with ExitStack() as pilha:
        for nome in REGRAS_DA_046 + REGRAS_DA_051:
            pilha.enter_context(
                mock.patch(
                    f"processo_seletivo.editais.domain.validation.{nome}",
                    return_value=[],
                )
            )
        yield


@contextmanager
def antes_da_116():
    """O instante do acervo anterior à `116`: sem a forma e sem a conferência do concurso (FR-3720).

    **Só para reconstituir o acervo.** Um Edital publicado antes da `116` pode declarar a Loteria
    Federal com `Concurso 6010` — é o caso do 91/2026 do corpus —, e republicá-lo na suíte pelo
    caminho real exige a gravação e a publicação **daquele** dia, quando a forma não era conferida e
    a Caixa não era consultada. Fora daqui, o acervo não se fabrica.

    **Nunca para o Edital novo.** O reaproveitamento cria um Edital de hoje, com as regras de hoje:
    o teste dele reconstitui a origem aqui dentro, e reaproveita do lado de fora (FR-3720). Desligar
    a forma na cópia é exatamente o que a revisão de 04/11/2026 proibiu, porque traria o concurso
    antigo junto (D-009).

    O `patch` é das duas perguntas à porta da fonte, e só delas, e só enquanto o bloco dura.
    """
    with (
        mock.patch(
            "processo_seletivo.sorteios.infrastructure.fontes.forma_da_referencia",
            return_value=None,
        ),
        mock.patch(
            "processo_seletivo.sorteios.infrastructure.fontes.sabe_conferir",
            return_value=False,
        ),
    ):
        yield


def publicar_como_acervo(api_client, manager_headers, process_payload, **kwargs):
    """`publish_original`, dentro do instante do acervo (`sem_as_regras_da_046`)."""
    from tests.fixtures.publicacao import publish_original

    with sem_as_regras_da_046():
        return publish_original(api_client, manager_headers, process_payload, **kwargs)


def sem_o_numero_digitado(rascunho):
    """O rascunho sem o número do limitado, e `{id do Perfil: número}` do que ele trazia (162).

    A gravação de hoje recusa o número (FR-6931); o acervo o publicou. Quem reconstitui o acervo
    grava o rascunho sem ele e devolve o número à linha dentro de `antes_da_162`, antes da
    submissão.
    """
    digitados = {}
    for perfil in rascunho.get("profiles") or []:
        if perfil.get("reserveType") == "LIMITED" and perfil.get("reserveLimit") is not None:
            digitados[str(perfil["id"])] = perfil["reserveLimit"]
            perfil["reserveLimit"] = None
    return rascunho, digitados


def devolver_o_numero_digitado(edital, digitados):
    """Escreve na linha do rascunho o número que o acervo publicou — o que a `0028` admite."""
    from processo_seletivo.editais.models.perfis import PerfilVaga

    for perfil_id, numero in digitados.items():
        PerfilVaga.objects.filter(edital=edital, id=perfil_id).update(reserve_limit=numero)


@contextmanager
def antes_da_238():
    """A publicação do acervo anterior à `238`: o Edital que não declara contato nenhum.

    **Só para reconstituir o acervo**, como `antes_da_116`. A falta do e-mail se perdoa; a forma
    errada continua recusada. Quem usa apaga o contato do Edital antes de submeter.
    """
    from processo_seletivo.editais.domain import validation

    original = validation._contato_do_edital

    def como_antes(snapshot, *, ato):
        return [a for a in original(snapshot, ato=ato) if a.code != "contact_email_missing"]

    with mock.patch.object(validation, "_contato_do_edital", como_antes):
        yield


@contextmanager
def antes_da_162():
    """A publicação do acervo anterior à `162`: o número digitado no conteúdo, sem a coerência nova.

    **Só para reconstituir o acervo**, como `antes_da_116`. O corpus da `070` é de Editais
    publicados antes da `162` — o 01/2026 com "limitado em 6" e um ilimitado sem continuação, o
    92/2026 com "limitado em 15" ao lado de corte com continuação —, e republicá-lo pelo caminho
    real exige a composição e a conferência **daquele** dia: o conteúdo lia a coluna, e a espécie
    não era confrontada com o corte. Fora daqui, o acervo não se fabrica (FR-6944, FR-6948).
    """
    from processo_seletivo.publicacoes.application import publish_edital

    original = publish_edital.edital_snapshot

    def como_antes(edital):
        from processo_seletivo.editais.models.perfis import PerfilVaga

        conteudo = original(edital)
        digitados = {
            str(ident): numero
            for ident, numero in PerfilVaga.objects.filter(edital=edital).values_list(
                "id", "reserve_limit"
            )
        }
        for perfil in conteudo.get("profiles") or []:
            if perfil.get("reserveType") == "LIMITED":
                perfil["reserveLimit"] = digitados.get(str(perfil["id"]))
        return conteudo

    with (
        mock.patch.object(publish_edital, "edital_snapshot", como_antes),
        mock.patch(
            "processo_seletivo.editais.domain.validation._coerencia_do_cadastro",
            return_value=[],
        ),
    ):
        yield
