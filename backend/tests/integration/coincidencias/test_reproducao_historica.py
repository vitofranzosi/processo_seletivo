from uuid import uuid4

import pytest
from django.utils import timezone

from processo_seletivo.coincidencias.application import decisao, divergencias, participacao, revisao
from processo_seletivo.coincidencias.application.instrucao import registrar_manifestacao
from processo_seletivo.coincidencias.models import ConclusaoDaIdentidade, ManifestacaoDoCaso
from processo_seletivo.divulgacao.models import PublicacaoDasInscricoes
from processo_seletivo.shared.api.problems import DomainError
from tests.builders.coincidencias import (
    acrescentar_inscricao,
    conclusao_da_outra,
    encerrar_inscricoes,
)
from tests.conftest import ator_institucional

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]
Compatibilidade = ConclusaoDaIdentidade.CompatibilidadeDaIdentificacao


def _publicar(cenario, assinatura, decisoes, *, anterior=None, bytes_do_ato=b"original"):
    return PublicacaoDasInscricoes.objects.create(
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
