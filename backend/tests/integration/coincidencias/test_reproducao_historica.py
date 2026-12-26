from copy import deepcopy
from datetime import timedelta
from uuid import uuid4

import pytest
from django.db import connection, transaction
from django.utils import timezone

from processo_seletivo.coincidencias.application import decisao, divergencias, participacao, revisao
from processo_seletivo.coincidencias.application.instrucao import registrar_manifestacao
from processo_seletivo.coincidencias.models import ConclusaoDaIdentidade, ManifestacaoDoCaso
from processo_seletivo.divulgacao.models import InscricaoNaPublicacao, PublicacaoDasInscricoes
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.shared.api.problems import DomainError
from tests.builders.coincidencias import (
    acrescentar_inscricao,
    conclusao_da_outra,
    encerrar_inscricoes,
)
from tests.conftest import ator_institucional
from tests.integration.coincidencias.test_cpf_coincidente_em_todo_edital import (
    _decidir,
    _pedido_de_revisao,
    _retificar,
    _vigente,
)

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]
Compatibilidade = ConclusaoDaIdentidade.CompatibilidadeDaIdentificacao


def _publicar(cenario, assinatura, decisoes, *, anterior=None, bytes_do_ato=b"original"):
    publicacao = PublicacaoDasInscricoes.objects.create(
        edital=cenario.inscricao.edital,
        natureza="RECEBIDAS",
        versao=cenario.inscricao.versao_aceita,
        publicacao_anterior=anterior,
        motivo_da_sucessao="Correção por revisão da decisão." if anterior else "",
        assinatura_da_participacao=assinatura,
        decisoes_de_cpf=[str(item) for item in decisoes],
        quantidade=2,
        conteudo_publico=bytes_do_ato,
        conteudo_publico_hash="a" * 64,
        documento=bytes_do_ato,
        documento_hash="b" * 64,
        publicado_por="presidente",
        publicado_em=timezone.now(),
        signatario_id=uuid4(),
        signatario_nome="Presidente",
        signatario_cargo="Presidente da comissão",
    )
    InscricaoNaPublicacao.objects.bulk_create(
        InscricaoNaPublicacao(publicacao=publicacao, inscricao=inscricao, situacao="RECEBIDA")
        for inscricao in Inscricao.objects.filter(
            edital=cenario.inscricao.edital, status=Inscricao.Status.SUBMETIDA
        )
    )
    return publicacao


def test_revisao_preserva_ato_e_exige_sucessor_antes_da_cadeia_seguinte(
    caso_de_cpf_da_maria,
):
    cenario = caso_de_cpf_da_maria
    segunda = acrescentar_inscricao(cenario)
    encerrar_inscricoes(cenario)
    ator = ator_institucional("presidente", "comissao:gerir")
    conclusoes = {
        **conclusao_da_outra(cenario),
        cenario.inscricao.identity_subject: {
            "grupo_de_pessoa": 1,
            "situacao_do_cpf": ConclusaoDaIdentidade.SituacaoDoCpf.CONFIRMADO,
            "compatibilidade_da_identificacao": Compatibilidade.COMPATIVEL,
        },
        segunda.identity_subject: {
            "grupo_de_pessoa": 2,
            "situacao_do_cpf": ConclusaoDaIdentidade.SituacaoDoCpf.CONTESTADO,
            "compatibilidade_da_identificacao": Compatibilidade.INCOMPATIVEL,
        },
    }
    decisao.confirmar(
        ator=ator,
        caso=cenario.caso,
        previa=decisao.preparar(ator=ator, caso=cenario.caso, conclusoes=conclusoes),
        fundamentacao="As identidades foram reconhecidas como pessoas distintas.",
    )
    antes = participacao.aferir(edital_id=cenario.inscricao.edital_id, instante=timezone.now())
    original = _publicar(cenario, antes.assinatura, antes.decisoes_aplicadas)
    bytes_originais = bytes(original.documento)

    cenario.caso.refresh_from_db()
    pedido = registrar_manifestacao(
        ator=ator,
        caso=cenario.caso,
        identity_subject=cenario.inscricao.identity_subject,
        natureza=ManifestacaoDoCaso.Natureza.REVISAO,
        resumo_do_contato="Documento tardio recebido.",
        recebida_em=timezone.now(),
    )
    cenario.caso.refresh_from_db()
    mesmas = {
        identidade: {
            "grupo_de_pessoa": 1,
            "situacao_do_cpf": ConclusaoDaIdentidade.SituacaoDoCpf.CONFIRMADO,
            "compatibilidade_da_identificacao": Compatibilidade.COMPATIVEL,
        }
        for identidade in conclusoes
    }
    revisao.confirmar(
        ator=ator,
        caso=cenario.caso,
        manifestacao=pedido,
        previa=decisao.preparar(ator=ator, caso=cenario.caso, conclusoes=mesmas),
        fundamentacao="Revisão baseada no documento oficial recebido depois da decisão.",
    )
    depois = participacao.aferir(edital_id=cenario.inscricao.edital_id, instante=timezone.now())

    assert divergencias.cadeias_divergentes(cenario.inscricao.edital) == {
        divergencias.PUBLICACAO_DAS_INSCRICOES: [original.id]
    }
    with pytest.raises(DomainError) as bloqueio:
        divergencias.exigir_cadeias_corrigidas(
            cenario.inscricao.edital,
            instante=timezone.now(),
            cadeia=divergencias.RESULTADO,
        )
    assert bloqueio.value.code == "ato_anterior_precisa_de_sucessor"

    sucessora = _publicar(
        cenario,
        depois.assinatura,
        depois.decisoes_aplicadas,
        anterior=original,
        bytes_do_ato=b"sucessor",
    )
    original.refresh_from_db()

    assert bytes(original.documento) == bytes_originais
    assert sucessora.publicacao_anterior_id == original.id
    assert divergencias.cadeias_divergentes(cenario.inscricao.edital) == {}


@pytest.fixture
def publicada_com_caso_decidido(caso_de_cpf_da_maria):
    """O Edital 101/2026 de 17/12: um caso decidido, com inscrição sem efeito, e a publicação."""
    cenario = caso_de_cpf_da_maria
    encerrar_inscricoes(cenario)
    _decidir(cenario)
    atual = participacao.aferir(edital_id=cenario.inscricao.edital_id, instante=timezone.now())
    assert atual.inscricoes_sem_efeito
    return cenario, _publicar(cenario, atual.assinatura, atual.decisoes_aplicadas)


def _avaliar(cenario):
    divergencias.exigir_cadeias_corrigidas(
        cenario.inscricao.edital, instante=timezone.now(), cadeia=divergencias.AVALIACAO
    )


def _divergentes(cenario):
    return divergencias.cadeias_divergentes(cenario.inscricao.edital).get(
        divergencias.PUBLICACAO_DAS_INSCRICOES, []
    )


def test_a_retificacao_de_cronograma_nao_faz_a_publicacao_divergir(publicada_com_caso_decidido):
    """Prorrogar data não muda a participação de ninguém, e as Etapas seguem (225, FR-12730)."""
    cenario, publicacao = publicada_com_caso_decidido
    conteudo = deepcopy(_vigente(cenario).content)
    conteudo["schedule"][-1]["endAt"] = (timezone.now() + timedelta(days=30)).isoformat()

    _retificar(cenario.inscricao.edital, conteudo)

    # A premissa do defeito: a assinatura mudou, porque leva a versão — e a prévia depende disso.
    agora = participacao.aferir(edital_id=cenario.inscricao.edital_id, instante=timezone.now())
    assert agora.assinatura != publicacao.assinatura_da_participacao
    assert _divergentes(cenario) == []
    _avaliar(cenario)


def test_a_retificacao_do_teto_continua_a_fazer_a_publicacao_divergir(publicada_com_caso_decidido):
    """O teto muda os efeitos da decisão (FR-8454): decidido de novo, o ato fica para trás."""
    cenario, publicacao = publicada_com_caso_decidido
    conteudo = deepcopy(_vigente(cenario).content)
    conteudo["maxInscricoesPorCandidato"] = (conteudo.get("maxInscricoesPorCandidato") or 1) + 1
    _retificar(cenario.inscricao.edital, conteudo)

    # Antes da decisão nova, o caso pende: nenhum efeito é certo, e o ato não descreve o certame.
    assert divergencias.publicacoes_das_inscricoes(cenario.inscricao.edital) == [publicacao]


def test_o_pedido_de_revisao_depois_da_retificacao_faz_divergir(publicada_com_caso_decidido):
    cenario, publicacao = publicada_com_caso_decidido
    _retificar(cenario.inscricao.edital, deepcopy(_vigente(cenario).content))
    assert divergencias.publicacoes_das_inscricoes(cenario.inscricao.edital) == []

    _pedido_de_revisao(cenario, timezone.now())

    assert divergencias.publicacoes_das_inscricoes(cenario.inscricao.edital) == [publicacao]


@pytest.mark.parametrize("movimento", ["cancelada", "acrescida"])
def test_a_inscricao_que_sai_ou_entra_depois_da_retificacao_faz_divergir(
    publicada_com_caso_decidido, movimento
):
    """A Retificação não absolve a mudança real: o conjunto publicado já não é o de agora."""
    cenario, publicacao = publicada_com_caso_decidido
    # CPF próprio: fora do caso, para que só o conjunto mude, e não a decisão.
    avulsa = acrescentar_inscricao(cenario, subject="cand:avulsa", cpf="11144477735")
    if movimento == "cancelada":
        atual = participacao.aferir(edital_id=publicacao.edital_id, instante=timezone.now())
        publicacao = _publicar(
            cenario, atual.assinatura, atual.decisoes_aplicadas, anterior=publicacao
        )
        assert _divergentes(cenario) == []
        # Só o estado importa aqui; o comando do cancelamento é da `190` e tem os testes dele.
        with transaction.atomic(), connection.cursor() as cursor:
            cursor.execute("SET LOCAL session_replication_role = replica")
            Inscricao.objects.filter(pk=avulsa.pk).update(status=Inscricao.Status.CANCELADA)
    _retificar(cenario.inscricao.edital, deepcopy(_vigente(cenario).content))

    assert _divergentes(cenario) == [publicacao.id]
    with pytest.raises(DomainError) as recusa:
        _avaliar(cenario)
    assert recusa.value.code == divergencias.CADEIA_SEM_SUCESSOR
