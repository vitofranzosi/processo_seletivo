"""O C26: o Requerimento de Matrícula, da convocação ao quadro do setor (225, FR-12770).

Prova o estado inicial da ficha pelas leituras que as telas usam, e que a próxima ação dela — a 03
preencher, a presidência aceitar, o setor receber — é praticável pelos mesmos comandos.
"""

import re

import pytest
from django.urls import reverse

from processo_seletivo.convocacao.domain import nomes as da_convocacao
from processo_seletivo.convocacao.models import (
    ComunicacaoEmitida,
    Convocacao,
    PublicacaoDeConvocados,
)
from processo_seletivo.formalizacao.application import conjunto, definir
from processo_seletivo.formalizacao.domain import nomes as da_formalizacao
from processo_seletivo.requerimentos.application import exigencia
from processo_seletivo.requerimentos.domain import nomes
from processo_seletivo.treinamento import construcao as k
from processo_seletivo.treinamento.models import CenarioDeTreinamento
from tests.fixtures.autoridades import AUTORIDADE_DA_SUITE
from tests.fixtures.divulgacao import entrar_como_titular
from tests.fixtures.treinamento import carregar, restaurar, retomar, verificar
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.integration, pytest.mark.django_db]

AUTORIDADE = str(AUTORIDADE_DA_SUITE)


@pytest.fixture
def cenario(treinamento):
    treinamento.INTERFACE_SELETOR_IDENTIDADE = True
    saida = carregar("C26", autoridade=AUTORIDADE)
    assert "C26  CRIADO" in saida, saida
    return retomar(CenarioDeTreinamento.objects.get(codigo="C26"), autoridade=AUTORIDADE)


def convocacoes(m):
    return {
        c.inscricao_id: c
        for c in Convocacao.objects.filter(edital=m.edital).prefetch_related("desfechos")
    }


def situacoes(m):
    """`(requerimento enviado?, desfecho)` de cada pessoa convocada, na ordem do cenário."""
    por_inscricao = convocacoes(m)
    lidas = []
    for inscricao in m.inscricoes[:3]:
        requerimento = exigencia.vigente_de(inscricao)
        desfecho = por_inscricao[inscricao.id].desfechos.first()
        lidas.append(
            (
                requerimento is not None and requerimento.status == nomes.ENVIADO,
                desfecho.especie if desfecho else None,
            )
        )
    return lidas


def no_setor(m):
    return conjunto.aptos(m.edital, definicao=definir.vigente(m.edital))


def texto(resposta):
    corpo = resposta.content.decode().split("<main", 1)[1]
    return " ".join(re.sub(r"<[^>]+>", " ", corpo).split())


def test_cada_pessoa_convocada_esta_num_ponto_do_caminho(cenario):
    assert situacoes(cenario) == [(True, "ACEITE"), (True, None), (False, None)]
    [apta] = no_setor(cenario)
    assert apta.inscricao_id == str(cenario.inscricoes[0].id)
    assert da_formalizacao.NOME_DO_REQUERIMENTO in [d.nome for d in apta.documentos]


def test_o_setor_ve_no_quadro_quem_aceitou_com_o_requerimento(client, cenario):
    identificar(client, k.FORMALIZACAO, [da_formalizacao.PAPEL])
    lido = texto(client.get(reverse("interface:formalizacao-edital", args=[cenario.edital.id])))
    assert cenario.inscricoes[0].nome in lido
    assert cenario.inscricoes[1].nome not in lido
    assert da_formalizacao.NOME_DO_REQUERIMENTO in lido


def test_o_portal_pede_a_cada_uma_o_que_falta_com_a_orientacao_da_comissao(client, cenario):
    _, com_pendencia, sem_nada = cenario.inscricoes[:3]
    entrar_como_titular(client, com_pendencia)
    lida = texto(client.get(reverse("portal:convocacao", args=[com_pendencia.id])))
    assert "Falta o verso do documento" in lida
    assert "Participar do acolhimento da turma" in lida

    entrar_como_titular(client, sem_nada)
    lida = texto(client.get(reverse("portal:convocacao", args=[sem_nada.id])))
    assert "Requerimento de Matrícula" in lida
    assert "Falta o verso do documento" not in lida
    assert "Auditório (treinamento)" in lida


def test_a_convocacao_foi_publicada_no_gps_com_um_aviso_por_pessoa(cenario):
    """A T083 da `214`: por publicação, com a orientação dita no ato."""
    assert PublicacaoDeConvocados.objects.filter(edital=cenario.edital).count() == 1
    por_inscricao = convocacoes(cenario).values()
    assert {c.orientacao.local for c in por_inscricao} == {"Auditório (treinamento)"}
    comunicacoes = ComunicacaoEmitida.objects.filter(convocacao__in=por_inscricao)
    assert [c.aviso_ao_candidato for c in comunicacoes] == [da_convocacao.AVISO_CRIADO] * 3


def test_quem_faltava_preenche_e_chega_ao_setor(cenario):
    """O exercício da 03: sem o Requerimento o aceite é recusado; enviado, ela chega ao quadro."""
    from processo_seletivo.shared.api.problems import DomainError

    terceira = cenario.inscricoes[2]
    convocacao = convocacoes(cenario)[terceira.id]
    cenario.conferir(
        convocacao, k.DOC_QUITACAO_MILITAR, None, "NAO_SE_APLICA", motivo="Fora da condição."
    )
    with pytest.raises(DomainError, match="Requerimento de Matrícula"):
        cenario.desfechar(convocacao, 3)
    cenario.enviar_requerimento(terceira, nomes.FEMININO)
    cenario.desfechar(convocacao, 3)
    assert len(no_setor(cenario)) == 2


@pytest.mark.django_db(transaction=True)
def test_verifica_intacto_e_restaura_no_estado_inicial(cenario):
    assert "C26  INTACTO" in verificar("C26")
    cenario.enviar_requerimento(cenario.inscricoes[2], nomes.FEMININO)
    assert "C26  EXERCITADO" in verificar("C26")
    restaurar("C26", confirmar="C26", autoridade=AUTORIDADE)
    novo = CenarioDeTreinamento.objects.get(codigo="C26", situacao="PRONTO")
    assert novo.rodada == 2
    assert situacoes(retomar(novo, autoridade=AUTORIDADE)) == [
        (True, "ACEITE"),
        (True, None),
        (False, None),
    ]
