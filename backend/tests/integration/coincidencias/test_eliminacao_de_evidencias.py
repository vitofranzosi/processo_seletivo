import json
from copy import deepcopy
from datetime import timedelta
from io import StringIO
from pathlib import Path
from unittest.mock import patch

import pytest
from django.core.management import call_command
from django.db import connection, transaction
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.coincidencias.models import EliminacaoDeEvidencia, EvidenciaDeIdentificacao
from processo_seletivo.inscricoes.storage import ArmazenamentoPrivado
from processo_seletivo.processos.models import ProcessoSeletivo
from tests.fixtures.candidato import MARIA, identificar, pdf

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


def _evidencia(client, cenario):
    identificar(client, MARIA)
    client.post(
        reverse("portal:identificacao", args=[cenario.inscricao.id]),
        {
            "tipo": EvidenciaDeIdentificacao.Tipo.DOCUMENTO_COM_FOTO,
            "arquivo": pdf("identidade.pdf", b"retencao"),
        },
    )
    return EvidenciaDeIdentificacao.objects.get()


def _encerrar(cenario):
    versao = cenario.inscricao.versao_aceita
    conteudo = deepcopy(versao.content)
    conteudo["coincidentCpfRule"] = {
        "retentionDays": 90,
        "effectiveRegistrationRule": "LATEST_PER_PROFILE_THEN_TOTAL_LIMIT",
    }
    with transaction.atomic(), connection.cursor() as cursor:
        cursor.execute("SET LOCAL session_replication_role = replica")
        cursor.execute(
            f"UPDATE {versao._meta.db_table} SET content = %s::jsonb WHERE id = %s",
            [json.dumps(conteudo), versao.id],
        )
    ProcessoSeletivo.objects.filter(pk=cenario.inscricao.edital.processo_id).update(
        status=ProcessoSeletivo.Status.ENCERRADO,
        last_changed_at=timezone.now() - timedelta(days=5000),
    )


def test_dry_run_execucao_e_repeticao_preservam_metadados(client, caso_de_cpf_da_maria, settings):
    evidencia = _evidencia(client, caso_de_cpf_da_maria)
    _encerrar(caso_de_cpf_da_maria)
    caminho = Path(settings.ARQUIVOS_CANDIDATOS_RAIZ, evidencia.arquivo.name)
    banco = settings.DATABASES["default"]["NAME"]
    saida = StringIO()

    call_command("eliminar_evidencias_de_cpf_coincidente", banco=banco, dry_run=True, stdout=saida)
    assert caminho.exists() and "1 arquivo" in saida.getvalue()

    call_command("eliminar_evidencias_de_cpf_coincidente", banco=banco)
    evidencia.refresh_from_db()
    assert not caminho.exists()
    assert evidencia.sha256 and evidencia.tamanho
    assert EliminacaoDeEvidencia.objects.filter(evidencia=evidencia).count() == 1

    saida = StringIO()
    call_command("eliminar_evidencias_de_cpf_coincidente", banco=banco, stdout=saida)
    assert "0 arquivo" in saida.getvalue()


def test_falha_do_storage_nao_grava_eliminacao(client, caso_de_cpf_da_maria, settings):
    evidencia = _evidencia(client, caso_de_cpf_da_maria)
    _encerrar(caso_de_cpf_da_maria)
    banco = settings.DATABASES["default"]["NAME"]
    with patch.object(ArmazenamentoPrivado, "delete", side_effect=OSError("storage indisponível")):
        with pytest.raises(OSError, match="storage indisponível"):
            call_command("eliminar_evidencias_de_cpf_coincidente", banco=banco)
    assert not EliminacaoDeEvidencia.objects.filter(evidencia=evidencia).exists()
