"""Publicar um comunicado: a sequência, as recusas e o efeito nulo (192, FR-9401, SC-3202).

O retrato do estado — Edital, Processo, período, Cronograma, inscrições, resultados, convocações,
validade e avisos — é o mesmo antes e depois de publicar e de tornar sem efeito: a fronteira do
efeito é por construção, e este é o teste que a fotografa.
"""

import json
from unittest import mock

import pytest
from django.db import connection

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.comunicados.application import publicar as publicacao
from processo_seletivo.comunicados.domain import nomes
from processo_seletivo.comunicados.models import Comunicado, RascunhoDeComunicado
from processo_seletivo.processos.models import Edital, ProcessoSeletivo
from processo_seletivo.shared.api.problems import DomainError

from .conftest import AUTORIDADE, chave, novo_rascunho, publicar_comunicado, publicar_rascunho

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

TABELAS_DO_RETRATO = (
    "processos_processoseletivo",
    "processos_edital",
    "editais_evento",
    "inscricoes_inscricao",
    "resultados_resultadoetapa",
    "divulgacao_publicacaoresultado",
    "convocacao_convocacao",
    "divulgacao_iniciodavalidade",
    "divulgacao_prorrogacaodavalidade",
    "avisos_aviso",
    "avisos_mensagemdeaviso",
    "publicacoes_publicacao",
    "publicacoes_versaoconsolidada",
)


def _retrato():
    """Cada tabela inteira, como texto: qualquer linha que mude, apareça ou suma aparece aqui."""
    retrato = {}
    with connection.cursor() as cursor:
        for tabela in TABELAS_DO_RETRATO:
            cursor.execute("SELECT to_regclass(%s) IS NOT NULL", [f"public.{tabela}"])
            if not cursor.fetchone()[0]:
                continue
            cursor.execute(f"SELECT row_to_json(t)::text FROM {tabela} t ORDER BY 1")
            retrato[tabela] = [linha[0] for linha in cursor.fetchall()]
    return retrato


def test_publicar_grava_o_ato_com_numero_um_e_o_documento(edital, ambos):
    publicado = publicar_comunicado(ambos, edital)

    ato = Comunicado.objects.get(pk=publicado["id"])
    assert publicado["numero"] == ato.numero == 1
    assert bytes(ato.documento).startswith(b"%PDF")
    assert ato.declaracao == nomes.DECLARACAO
    assert ato.publicado_por == "carla.publicadora"
    assert str(ato.signatario_id) == AUTORIDADE
    assert ato.processo_encerrado is False
    conteudo = json.loads(bytes(ato.conteudo_publico))
    assert conteudo["blocos"] == [{"paragrafo": "Será no dia 03/09/2026."}]
    assert conteudo["caraterInformativo"] == nomes.CARATER_INFORMATIVO
    assert RascunhoDeComunicado.objects.get(publicado_como=ato).aberto is False


def test_os_numeros_seguem_por_edital(edital, ambos):
    assert [publicar_comunicado(ambos, edital)["numero"] for _ in range(3)] == [1, 2, 3]


def test_publicar_com_edital_encerrado_e_processo_ativo(edital, ambos):
    Edital.objects.filter(pk=edital.pk).update(status=Edital.Status.ENCERRADO)

    assert publicar_comunicado(ambos, edital)["numero"] == 1
    assert Edital.objects.get(pk=edital.pk).status == Edital.Status.ENCERRADO


def test_edital_cancelado_recusa(edital, ambos):
    rascunho = novo_rascunho(ambos, edital)
    Edital.objects.filter(pk=edital.pk).update(status=Edital.Status.CANCELADO)

    with pytest.raises(DomainError) as erro:
        publicar_rascunho(ambos, edital, rascunho)

    assert erro.value.code == nomes.EM_EDITAL_CANCELADO
    assert not Comunicado.objects.exists()


def test_previa_desatualizada_pelo_texto(edital, ambos):
    from processo_seletivo.comunicados.application import rascunhos

    rascunho = novo_rascunho(ambos, edital)
    previa = publicacao.previa(actor=ambos, edital_id=edital.id, rascunho_id=rascunho)
    rascunhos.gravar_rascunho(
        actor=ambos,
        edital_id=edital.id,
        rascunho_id=rascunho,
        revisao_lida=2,
        titulo="Aula inaugural",
        texto="Mudou depois da prévia.",
        autoridade_id=AUTORIDADE,
    )

    with pytest.raises(DomainError) as erro:
        publicacao.publicar(
            actor=ambos,
            edital_id=edital.id,
            rascunho_id=rascunho,
            assinatura_da_previa=previa.assinatura,
            declaracao_marcada=True,
            autoridade_id=AUTORIDADE,
            idempotency_key=chave(),
        )

    assert erro.value.code == nomes.PREVIA_DESATUALIZADA


def test_previa_desatualizada_pelo_numero(edital, ambos):
    """Outro comunicado publicado no meio muda o número que este receberia (FR-9452)."""
    primeiro = novo_rascunho(ambos, edital)
    previa = publicacao.previa(actor=ambos, edital_id=edital.id, rascunho_id=primeiro)
    assert previa.numero == 1
    publicar_comunicado(ambos, edital, titulo="Outro no meio")

    with pytest.raises(DomainError) as erro:
        publicacao.publicar(
            actor=ambos,
            edital_id=edital.id,
            rascunho_id=primeiro,
            assinatura_da_previa=previa.assinatura,
            declaracao_marcada=True,
            autoridade_id=AUTORIDADE,
            idempotency_key=chave(),
        )

    assert erro.value.code == nomes.PREVIA_DESATUALIZADA
    assert "nº 2" in erro.value.detail


def test_previa_desatualizada_pela_data(edital, ambos):
    from datetime import timedelta

    from django.utils import timezone

    rascunho = novo_rascunho(ambos, edital)
    ontem = publicacao.previa(
        actor=ambos,
        edital_id=edital.id,
        rascunho_id=rascunho,
        agora=timezone.now() - timedelta(days=1),
    )

    with pytest.raises(DomainError) as erro:
        publicacao.publicar(
            actor=ambos,
            edital_id=edital.id,
            rascunho_id=rascunho,
            assinatura_da_previa=ontem.assinatura,
            declaracao_marcada=True,
            autoridade_id=AUTORIDADE,
            idempotency_key=chave(),
        )

    assert erro.value.code == nomes.PREVIA_DESATUALIZADA


def test_declaracao_ausente(edital, ambos):
    rascunho = novo_rascunho(ambos, edital)
    previa = publicacao.previa(actor=ambos, edital_id=edital.id, rascunho_id=rascunho)

    with pytest.raises(DomainError) as erro:
        publicacao.publicar(
            actor=ambos,
            edital_id=edital.id,
            rascunho_id=rascunho,
            assinatura_da_previa=previa.assinatura,
            declaracao_marcada=False,
            autoridade_id=AUTORIDADE,
            idempotency_key=chave(),
        )

    assert erro.value.code == nomes.DECLARACAO_AUSENTE
    assert not Comunicado.objects.exists()


def test_autoridade_inabilitada_recusa_nomeando(edital, ambos):
    rascunho = novo_rascunho(ambos, edital)
    previa = publicacao.previa(actor=ambos, edital_id=edital.id, rascunho_id=rascunho)

    with pytest.raises(DomainError) as erro:
        publicacao.publicar(
            actor=ambos,
            edital_id=edital.id,
            rascunho_id=rascunho,
            assinatura_da_previa=previa.assinatura,
            declaracao_marcada=True,
            autoridade_id="00000000-0000-0000-0000-00000000dead",
            idempotency_key=chave(),
        )

    assert erro.value.code == nomes.AUTORIDADE_NAO_HABILITADA


def test_titulo_vazio_recusa_na_publicacao(edital, ambos):
    rascunho = novo_rascunho(ambos, edital, titulo="", texto="texto")
    previa = publicacao.previa(actor=ambos, edital_id=edital.id, rascunho_id=rascunho)
    assert previa.impede

    with pytest.raises(DomainError) as erro:
        publicar_rascunho(ambos, edital, rascunho)

    assert erro.value.code == nomes.TITULO_INVALIDO


def test_caractere_sem_grafia_recusa_nomeando(edital, ambos):
    rascunho = novo_rascunho(ambos, edital, titulo="Nota ≥ 7")

    with pytest.raises(DomainError) as erro:
        publicar_rascunho(ambos, edital, rascunho)

    assert erro.value.code == nomes.CARACTERE_SEM_GRAFIA
    assert "≥" in erro.value.detail


def test_falha_de_composicao_nao_grava_nem_audita(edital, ambos):
    rascunho = novo_rascunho(ambos, edital)
    antes = RegistroAuditoria.objects.filter(operation=nomes.PUBLICAR_OPERACAO).count()

    with (
        mock.patch.object(
            publicacao, "render_comunicado_pdf", side_effect=ValueError("compositor quebrado")
        ),
        pytest.raises(DomainError) as erro,
    ):
        publicar_rascunho(ambos, edital, rascunho)

    assert erro.value.code == nomes.COMPOSICAO_FALHOU
    assert not Comunicado.objects.exists()
    assert RegistroAuditoria.objects.filter(operation=nomes.PUBLICAR_OPERACAO).count() == antes
    assert RascunhoDeComunicado.objects.get(pk=rascunho).aberto


def test_a_trilha_grava_o_resumo_e_nunca_o_texto(edital, ambos):
    texto = "Um texto que não pode ir à trilha: frase-sentinela-192."
    publicado = publicar_comunicado(ambos, edital, texto=texto)

    eventos = RegistroAuditoria.objects.filter(operation__in=nomes.OPERACOES).values_list(
        "operation", "reason", "detalhe"
    )
    operacoes = [operacao for operacao, _, _ in eventos]
    assert operacoes.count(nomes.RASCUNHO_CRIAR) == 1
    assert operacoes.count(nomes.PUBLICAR_OPERACAO) == 1
    for _, razao, detalhe in eventos:
        assert "sentinela" not in razao
        assert "sentinela" not in json.dumps(detalhe or {})
    detalhe = next(d for op, _, d in eventos if op == nomes.PUBLICAR_OPERACAO)
    ato = Comunicado.objects.get(pk=publicado["id"])
    assert detalhe["documentoHash"] == ato.documento_hash
    assert detalhe["conteudoHash"] == ato.conteudo_publico_hash
    assert detalhe["processoEncerrado"] is False


def test_a_repeticao_pela_chave_devolve_o_mesmo(edital, ambos):
    rascunho = novo_rascunho(ambos, edital)
    previa = publicacao.previa(actor=ambos, edital_id=edital.id, rascunho_id=rascunho)
    pedido = {
        "actor": ambos,
        "edital_id": edital.id,
        "rascunho_id": rascunho,
        "assinatura_da_previa": previa.assinatura,
        "declaracao_marcada": True,
        "autoridade_id": AUTORIDADE,
        "idempotency_key": "mesma-chave",
    }
    primeira = publicacao.publicar(**pedido)
    # O rascunho já está publicado e a prévia já diria nº 2: a repetição devolve o desfecho
    # guardado pela chave, sem conferir nada de novo.
    segunda = publicacao.publicar(**pedido)

    assert primeira == segunda
    assert Comunicado.objects.count() == 1


def test_publicar_e_tornar_sem_efeito_nao_mudam_estado_nenhum(edital, ambos):
    """SC-3202, FR-9401: o retrato antes e depois é idêntico, linha a linha."""
    antes = _retrato()
    publicado = publicar_comunicado(ambos, edital)
    publicacao_sem_efeito = publicacao.previa_do_sem_efeito(
        actor=ambos,
        edital_id=edital.id,
        numero=publicado["numero"],
        motivo="Motivo de teste.",
        autoridade_id=AUTORIDADE,
    )
    publicacao.publicar_sem_efeito(
        actor=ambos,
        edital_id=edital.id,
        numero=publicado["numero"],
        motivo="Motivo de teste.",
        assinatura_da_previa=publicacao_sem_efeito.assinatura,
        declaracao_marcada=True,
        autoridade_id=AUTORIDADE,
        idempotency_key=chave(),
    )

    assert _retrato() == antes


def test_nenhum_aviso_nem_mensagem_na_fila(edital, ambos):
    """FR-9403: publicar e tornar sem efeito não criam aviso, e nada entra no despacho."""
    from processo_seletivo.avisos import models as avisos

    antes = {modelo.__name__: modelo.objects.count() for modelo in _modelos_dos_avisos(avisos)}
    publicado = publicar_comunicado(ambos, edital)
    previa = publicacao.previa_do_sem_efeito(
        actor=ambos,
        edital_id=edital.id,
        numero=publicado["numero"],
        motivo="Motivo de teste.",
        autoridade_id=AUTORIDADE,
    )
    publicacao.publicar_sem_efeito(
        actor=ambos,
        edital_id=edital.id,
        numero=publicado["numero"],
        motivo="Motivo de teste.",
        assinatura_da_previa=previa.assinatura,
        declaracao_marcada=True,
        autoridade_id=AUTORIDADE,
        idempotency_key=chave(),
    )

    depois = {modelo.__name__: modelo.objects.count() for modelo in _modelos_dos_avisos(avisos)}
    assert depois == antes


def _modelos_dos_avisos(modulo):
    from django.db import models

    return [
        valor
        for valor in vars(modulo).values()
        if isinstance(valor, type)
        and issubclass(valor, models.Model)
        and valor.__module__ == modulo.__name__
        and not valor._meta.abstract
    ]


def _gestora(*permissoes):
    from processo_seletivo.seguranca.domain import Actor

    return Actor("gabi.gestora", "cefor", frozenset(permissoes))


def test_encerrar_o_edital_e_o_processo_com_rascunho_aberto_nao_e_impedido(edital, ambos):
    """FR-9459: o rascunho não é pendência do encerramento do Edital nem do Processo."""
    from processo_seletivo.processos.application.finalizacao import close_edital, close_process

    novo_rascunho(ambos, edital)
    edital.refresh_from_db()
    close_edital(
        actor=_gestora("edital:encerrar"),
        edital_id=edital.id,
        expected_revision=edital.revision,
        reason="Etapas concluídas",
        idempotency_key=chave("encerrar"),
        correlation_id="192",
    )
    processo = ProcessoSeletivo.objects.get(pk=edital.processo_id)
    close_process(
        actor=_gestora("processo:encerrar"),
        processo_id=processo.id,
        expected_revision=processo.revision,
        reason="Certame concluído",
        idempotency_key=chave("encerrar-processo"),
        correlation_id="192",
    )

    assert Edital.objects.get(pk=edital.pk).status == Edital.Status.ENCERRADO
    assert ProcessoSeletivo.objects.get(pk=processo.pk).status == ProcessoSeletivo.Status.ENCERRADO
    assert RascunhoDeComunicado.objects.get(edital=edital).aberto


def test_cancelar_o_edital_com_rascunho_aberto_nao_e_impedido(edital, ambos):
    """FR-9459: nem o cancelamento; o rascunho fica, e só se descarta (FR-9457)."""
    from processo_seletivo.processos.application.finalizacao import cancel_edital

    novo_rascunho(ambos, edital)
    edital.refresh_from_db()
    cancel_edital(
        actor=_gestora("edital:cancelar"),
        edital_id=edital.id,
        expected_revision=edital.revision,
        reason="Cancelado por decisão da direção",
        idempotency_key=chave("cancelar"),
        correlation_id="192",
    )

    assert Edital.objects.get(pk=edital.pk).status == Edital.Status.CANCELADO
    assert RascunhoDeComunicado.objects.get(edital=edital).aberto
