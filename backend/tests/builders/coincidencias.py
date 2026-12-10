import json
import uuid
from copy import deepcopy
from dataclasses import dataclass
from datetime import date, timedelta

from django.db import connection, transaction
from django.utils import timezone

from processo_seletivo.coincidencias.models import (
    CasoDeCpfCoincidente,
    SolicitacaoDeEvidencia,
)
from processo_seletivo.inscricoes.models import Inscricao
from tests.fixtures.candidato import MARIA, PERFIL_DOCENTE, registrar


@dataclass(frozen=True)
class CenarioDeCoincidencia:
    inscricao: Inscricao
    caso: CasoDeCpfCoincidente
    solicitacao: SolicitacaoDeEvidencia


def caso_com_solicitacao(selecao, *, identidade=MARIA, cpf="12345678909"):
    """Monta somente o estado anterior ao upload; a jornada testada cria o restante."""
    registro = registrar(identidade)
    if registro.data_nascimento is None:
        registro.data_nascimento = date(1990, 5, 20)
        registro.save(update_fields=["data_nascimento"])
    agora = timezone.now()
    versao = selecao.versoes_consolidadas.latest("materialized_at")
    inscricao = Inscricao.objects.create(
        identity_subject=identidade.subject,
        edital=selecao,
        profile_id=PERFIL_DOCENTE,
        status=Inscricao.Status.SUBMETIDA,
        nome=identidade.nome,
        cpf=identidade.cpf,
        cpf_normalizado=cpf,
        data_nascimento=registro.data_nascimento,
        email=identidade.email,
        versao_reconhecida=versao,
        versao_aceita=versao,
        declaracoes_aceitas_em=agora,
        submitted_at=agora,
        protocolo=f"INS-{agora.year}-{uuid.uuid4().hex[:8].upper()}",
        created_at=agora,
    )
    caso = CasoDeCpfCoincidente.objects.create(
        edital=selecao,
        cpf_normalizado=cpf,
        detectado_em=agora,
        alterado_em=agora,
    )
    evento = next(item for item in versao.content["schedule"] if item.get("id"))
    solicitacao = SolicitacaoDeEvidencia.objects.create(
        caso=caso,
        identity_subject=identidade.subject,
        evento_id_publicado=evento["id"],
        versao_consolidada=versao,
        motivo=SolicitacaoDeEvidencia.Motivo.INICIAL,
        solicitada_por="sistema:teste",
        solicitada_em=agora,
    )
    return CenarioDeCoincidencia(inscricao, caso, solicitacao)


def acrescentar_inscricao(cenario, *, subject="cand:segunda-identidade", segundos=1, perfil=None):
    primeira = cenario.inscricao
    instante = primeira.submitted_at + timedelta(seconds=segundos)
    return Inscricao.objects.create(
        identity_subject=subject,
        edital=primeira.edital,
        profile_id=perfil or primeira.profile_id,
        status=Inscricao.Status.SUBMETIDA,
        nome="Segunda identidade",
        cpf=primeira.cpf,
        cpf_normalizado=primeira.cpf_normalizado,
        data_nascimento=date(1990, 5, 20),
        email=f"{subject.removeprefix('cand:')}@example.test",
        versao_reconhecida=primeira.versao_aceita,
        versao_aceita=primeira.versao_aceita,
        declaracoes_aceitas_em=instante,
        submitted_at=instante,
        protocolo=f"INS-{instante.year}-{uuid.uuid4().hex[:8].upper()}",
        created_at=instante,
    )


def encerrar_regra(cenario):
    """Publica no snapshot sintético os prazos já encerrados exigidos pelo gate."""
    versao = cenario.inscricao.versao_aceita
    evento = str(uuid.uuid4())
    conteudo = deepcopy(versao.content)
    conteudo["schedule"] = [
        {
            "id": evento,
            "type": "CPF_REVIEW",
            "description": "Revisão da coincidência",
            "startAt": (timezone.now() - timedelta(days=3)).isoformat(),
            "endAt": (timezone.now() - timedelta(days=1)).isoformat(),
        }
    ]
    conteudo["coincidentCpfRule"] = {
        "evidenceEventId": evento,
        "reviewEventId": evento,
        "institutionalEmail": "selecao@example.test",
        "instructions": "Envie documento oficial.",
        "retentionDays": 90,
        "effectiveRegistrationRule": "LATEST_PER_PROFILE_THEN_TOTAL_LIMIT",
    }
    with transaction.atomic(), connection.cursor() as cursor:
        cursor.execute("SET LOCAL session_replication_role = replica")
        cursor.execute(
            f"UPDATE {versao._meta.db_table} SET content = %s::jsonb WHERE id = %s",
            [json.dumps(conteudo), versao.id],
        )
    versao.refresh_from_db()
    return versao
