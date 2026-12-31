import json
from copy import deepcopy
from datetime import date, timedelta
from uuid import uuid4

import pytest
from django.db import connection, transaction
from django.utils import timezone

from processo_seletivo.coincidencias.application import decisao, participacao
from processo_seletivo.coincidencias.models import ConclusaoDaIdentidade, EfeitoDaInscricao
from processo_seletivo.inscricoes.models import Inscricao
from tests.builders.coincidencias import caso_com_solicitacao
from tests.conftest import ator_institucional
from tests.fixtures.candidato import PERFIL_DOCENTE

Compatibilidade = ConclusaoDaIdentidade.CompatibilidadeDaIdentificacao

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.contract]

CONSUMIDORES = (
    "publicacao-das-inscricoes",
    "sorteio",
    "distribuicao",
    "avaliacao",
    "resultado",
    "classificacao",
    "recurso",
    "ocupacao",
    "convocacao",
)


@pytest.fixture
def caso_de_cpf_da_maria(selecao):
    """Maria só: cada teste acrescenta a segunda identidade e mede o universo exato que montou."""
    return caso_com_solicitacao(selecao, outra_identidade=None)


def _segunda(cenario):
    primeira = cenario.inscricao
    instante = primeira.submitted_at + timedelta(seconds=1)
    return Inscricao.objects.create(
        identity_subject="cand:segunda-identidade",
        edital=primeira.edital,
        profile_id=PERFIL_DOCENTE,
        status=Inscricao.Status.SUBMETIDA,
        nome_civil="Segunda identidade",
        cpf=primeira.cpf,
        cpf_normalizado=primeira.cpf_normalizado,
        data_nascimento=date(1990, 5, 20),
        email="segunda@example.test",
        versao_reconhecida=primeira.versao_aceita,
        versao_aceita=primeira.versao_aceita,
        declaracoes_aceitas_em=instante,
        submitted_at=instante,
        protocolo="INS-2026-SEGUNDA",
        created_at=instante,
    )


def _regra_encerrada(versao):
    evento = str(uuid4())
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


@pytest.mark.parametrize("consumidor", CONSUMIDORES)
def test_todos_os_consumidores_recebem_o_mesmo_conjunto_e_assinatura(
    consumidor, caso_de_cpf_da_maria
):
    cenario = caso_de_cpf_da_maria
    segunda = _segunda(cenario)
    _regra_encerrada(cenario.inscricao.versao_aceita)
    ator = ator_institucional("presidente", "comissao:gerir")
    previa = decisao.preparar(
        ator=ator,
        caso=cenario.caso,
        conclusoes={
            cenario.inscricao.identity_subject: {
                "grupo_de_pessoa": 1,
                "situacao_do_cpf": ConclusaoDaIdentidade.SituacaoDoCpf.CONFIRMADO,
                "compatibilidade_da_identificacao": Compatibilidade.COMPATIVEL,
            },
            segunda.identity_subject: {
                "grupo_de_pessoa": 1,
                "situacao_do_cpf": ConclusaoDaIdentidade.SituacaoDoCpf.CONFIRMADO,
                "compatibilidade_da_identificacao": Compatibilidade.COMPATIVEL,
            },
        },
    )
    ato = decisao.confirmar(
        ator=ator,
        caso=cenario.caso,
        previa=previa,
        fundamentacao="A consulta cadastral e os documentos identificam a mesma pessoa.",
    )

    afericao = participacao.aferir(edital_id=cenario.inscricao.edital_id, instante=timezone.now())

    assert consumidor in CONSUMIDORES
    assert afericao.casos_pendentes == ()
    assert afericao.inscricoes_efetivas == (segunda.id,)
    assert afericao.inscricoes_substituidas == (cenario.inscricao.id,)
    assert afericao.inscricoes_sem_efeito == ()
    assert afericao.decisoes_aplicadas == (ato.id,)
    assert len(afericao.assinatura) == 64
    assert ato.efeitos.get(inscricao=cenario.inscricao).efeito == (
        EfeitoDaInscricao.Efeito.SUBSTITUIDA_POR_ENVIO_POSTERIOR
    )


def test_caso_pendente_retira_o_conjunto_e_impede_o_consumidor(caso_de_cpf_da_maria):
    cenario = caso_de_cpf_da_maria
    _segunda(cenario)
    _regra_encerrada(cenario.inscricao.versao_aceita)

    afericao = participacao.aferir(edital_id=cenario.inscricao.edital_id, instante=timezone.now())

    assert afericao.inscricoes_efetivas == ()
    assert afericao.inscricoes_substituidas == ()
    assert afericao.inscricoes_sem_efeito == ()
    assert afericao.casos_pendentes == (cenario.caso.id,)
    with pytest.raises(Exception, match="aguarda a conclusão institucional"):
        participacao.exigir_estavel(afericao, operacao="sortear")


def test_identificacao_incompativel_nao_concede_vantagem_e_preserva_a_compativel(
    caso_de_cpf_da_maria,
):
    cenario = caso_de_cpf_da_maria
    segunda = _segunda(cenario)
    _regra_encerrada(cenario.inscricao.versao_aceita)
    ator = ator_institucional("presidente", "comissao:gerir")
    previa = decisao.preparar(
        ator=ator,
        caso=cenario.caso,
        conclusoes={
            cenario.inscricao.identity_subject: {
                "grupo_de_pessoa": 1,
                "situacao_do_cpf": ConclusaoDaIdentidade.SituacaoDoCpf.CONFIRMADO,
                "compatibilidade_da_identificacao": Compatibilidade.COMPATIVEL,
            },
            segunda.identity_subject: {
                "grupo_de_pessoa": 2,
                "situacao_do_cpf": (ConclusaoDaIdentidade.SituacaoDoCpf.POSSIVEL_USO_INDEVIDO),
                "compatibilidade_da_identificacao": Compatibilidade.INCOMPATIVEL,
            },
        },
    )
    ato = decisao.confirmar(
        ator=ator,
        caso=cenario.caso,
        previa=previa,
        fundamentacao="Documento da segunda identidade incompatível com o CPF consultado.",
    )

    afericao = participacao.aferir(
        edital_id=cenario.inscricao.edital_id,
        instante=timezone.now(),
    )

    assert afericao.inscricoes_efetivas == (cenario.inscricao.id,)
    assert afericao.inscricoes_substituidas == ()
    assert afericao.inscricoes_sem_efeito == (segunda.id,)
    assert ato.efeitos.get(inscricao=segunda).efeito == (
        EfeitoDaInscricao.Efeito.SEM_EFEITO_IDENTIFICACAO_INCOMPATIVEL
    )
