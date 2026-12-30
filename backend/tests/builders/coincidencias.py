import json
import uuid
from copy import deepcopy
from dataclasses import dataclass, replace
from datetime import date, timedelta

from django.db import connection, transaction
from django.utils import timezone

from processo_seletivo.coincidencias.models import (
    CasoDeCpfCoincidente,
    ConclusaoDaIdentidade,
    SolicitacaoDeEvidencia,
)
from processo_seletivo.inscricoes.models import Inscricao
from tests.fixtures.candidato import MARIA, PERFIL_DOCENTE, registrar

#: A outra pessoa com o CPF de Maria. Sem ela o caso teria uma identidade só — e desde a `190`
#: (FR-9226) um caso assim é lido como dissolvido, que não pende nem recebe registro: os testes
#: deixariam de exercitar o caso que dizem exercitar.
OUTRA_IDENTIDADE = "cand:outra-pessoa-com-o-cpf"


@dataclass(frozen=True)
class CenarioDeCoincidencia:
    inscricao: Inscricao
    caso: CasoDeCpfCoincidente
    solicitacao: SolicitacaoDeEvidencia
    outra: Inscricao | None = None


def caso_com_solicitacao(
    selecao, *, identidade=MARIA, cpf="12345678909", outra_identidade=OUTRA_IDENTIDADE
):
    """Monta somente o estado anterior ao upload; a jornada testada cria o restante.

    O caso nasce como a detecção o abre: duas identidades com o mesmo CPF. A segunda envia um minuto
    depois e não tem solicitação — os testes falam da de Maria. `outra_identidade=None` monta o caso
    com uma identidade só, que é o caso dissolvido (190).
    """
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
        nome_civil=identidade.nome,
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
    # O Evento das inscrições, como a detecção grava desde a `193` (FR-9520): é ele o prazo.
    evento = next(item for item in versao.content["schedule"] if item.get("isRegistrationPeriod"))
    solicitacao = SolicitacaoDeEvidencia.objects.create(
        caso=caso,
        identity_subject=identidade.subject,
        evento_id_publicado=evento["id"],
        versao_consolidada=versao,
        motivo=SolicitacaoDeEvidencia.Motivo.INICIAL,
        solicitada_por="sistema:teste",
        solicitada_em=agora,
    )
    cenario = CenarioDeCoincidencia(inscricao, caso, solicitacao)
    if outra_identidade is None:
        return cenario
    return replace(
        cenario, outra=acrescentar_inscricao(cenario, subject=outra_identidade, segundos=60)
    )


def conclusao_da_outra(cenario):
    """A conclusão da outra pessoa, para a decisão cobrir o universo inteiro.

    Neutra para o que os testes medem: grupo próprio, CPF informado incorretamente e identificação
    incompatível — outra pessoa, que não disputa o CPF com o grupo de Maria.
    """
    if cenario.outra is None:
        return {}
    return {
        cenario.outra.identity_subject: {
            "grupo_de_pessoa": 99,
            "situacao_do_cpf": ConclusaoDaIdentidade.SituacaoDoCpf.INFORMADO_INCORRETAMENTE,
            "compatibilidade_da_identificacao": (
                ConclusaoDaIdentidade.CompatibilidadeDaIdentificacao.INCOMPATIVEL
            ),
        }
    }


def acrescentar_inscricao(
    cenario, *, subject="cand:segunda-identidade", segundos=1, perfil=None, cpf=None
):
    primeira = cenario.inscricao
    instante = primeira.submitted_at + timedelta(seconds=segundos)
    return Inscricao.objects.create(
        identity_subject=subject,
        edital=primeira.edital,
        profile_id=perfil or primeira.profile_id,
        status=Inscricao.Status.SUBMETIDA,
        nome_civil="Segunda identidade",
        cpf=cpf or primeira.cpf,
        cpf_normalizado=cpf or primeira.cpf_normalizado,
        data_nascimento=date(1990, 5, 20),
        email=f"{subject.removeprefix('cand:')}@example.test",
        versao_reconhecida=primeira.versao_aceita,
        versao_aceita=primeira.versao_aceita,
        declaracoes_aceitas_em=instante,
        submitted_at=instante,
        protocolo=f"INS-{instante.year}-{uuid.uuid4().hex[:8].upper()}",
        created_at=instante,
    )


def republicar(versao, conteudo):
    """O snapshot publicado é append-only: a troca só passa com os gatilhos desligados."""
    with transaction.atomic(), connection.cursor() as cursor:
        cursor.execute("SET LOCAL session_replication_role = replica")
        cursor.execute(
            f"UPDATE {versao._meta.db_table} SET content = %s::jsonb WHERE id = %s",
            [json.dumps(conteudo), versao.id],
        )
    versao.refresh_from_db()
    return versao


def encerrar_inscricoes(cenario, *, dias=1):
    """Encerra o período de inscrições no snapshot sintético: é o que a trava espera (193).

    Desde a `193` a porta só libera o recorte com o período encerrado (FR-9540), e o envio do
    documento fecha junto (FR-9522). A `182` encerrava aqui o Evento de revisão da regra.
    """
    versao = cenario.inscricao.versao_aceita
    conteudo = deepcopy(versao.content)
    for evento in conteudo["schedule"]:
        if evento.get("isRegistrationPeriod"):
            evento["startAt"] = (timezone.now() - timedelta(days=dias + 2)).isoformat()
            evento["endAt"] = (timezone.now() - timedelta(days=dias)).isoformat()
    return republicar(versao, conteudo)


def com_regra_legada(conteudo):
    """O conteúdo com a regra de CPF coincidente que a `182` publicava (193, FR-9503, FR-9504).

    A publicação já não a emite, mas as versões publicadas antes da `193` a carregam, e a Revisão,
    a Retificação e o PDF delas ainda a leem. Os guardiões do Edital **máximo** a declaram assim,
    como um Edital legado a publicou, para continuar alcançando os campos dela.
    """
    assert conteudo["coincidentCpfRule"] is None
    evento = conteudo["schedule"][0]["id"]
    conteudo["coincidentCpfRule"] = {
        "evidenceEventId": evento,
        "reviewEventId": evento,
        "institutionalEmail": "selecao@ifes.edu.br",
        "instructions": "Envie documento oficial e informe o protocolo da inscrição.",
        "retentionDays": 90,
        "effectiveRegistrationRule": "LATEST_PER_PROFILE_THEN_EDITAL_LIMIT",
    }
    return conteudo
