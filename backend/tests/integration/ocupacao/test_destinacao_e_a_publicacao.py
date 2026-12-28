"""A vaga da cota espera a eliminação ser publicada, onde ela pode ser (155, revisão de 27/12/2026).

O prazo que ainda não começou impede tanto quanto o que corre: destinada antes, a vaga já tinha dono
quando quem foi indeferido ficava sabendo, e podia recorrer. Os cenários são do modelo de sorteio
com reserva, cuja análise documental vem depois do corte e se publica por leva (148, D-007).
"""

from datetime import timedelta
from uuid import uuid4

import pytest
from django.utils import timezone

from processo_seletivo.avaliacoes.application.avaliacao import concluir
from processo_seletivo.divulgacao.application.inscricoes import SEM_RECURSO, aferir
from processo_seletivo.divulgacao.models import InscricaoNaPublicacao
from processo_seletivo.interface.destinacao_da_vaga import Composicao
from processo_seletivo.ocupacao.application import destinacao
from processo_seletivo.ocupacao.application.efeitos import registrar_efeito
from processo_seletivo.ocupacao.domain import destinacao as conta
from processo_seletivo.ocupacao.domain import nomes
from processo_seletivo.recursos.application.julgar import julgar
from processo_seletivo.recursos.models import DecisaoRecurso
from processo_seletivo.resultados.application.consolidacao import consolidar
from tests.conftest import ator_institucional
from tests.fixtures.inscricoes_publicadas import publicar
from tests.fixtures.mesa import distribuir_para
from tests.fixtures.modelos_de_edital import vazio_sem_publicado
from tests.fixtures.ocupacao_da_tela import encerrar_o_prazo
from tests.fixtures.recursos import admitir, interpor
from tests.fixtures.recursos_us4 import julgador
from tests.integration.editais.test_verificacao_antes_da_analise_nos_modelos import (
    SORTEIO,
    TITULOS,
    certame,
)
from tests.integration.ocupacao.test_destinacao_no_sorteio import publicar_a_analise
from tests.integration.resultados.test_reavaliacao import _segundo_avaliador

__all__ = ["certame", "vazio_sem_publicado"]

pytestmark = pytest.mark.django_db(transaction=True)


def recorte(c, lista="PPI"):
    return {"edital": c.edital, **c._recorte(lista)}


def impedimentos(c, at=None):
    lida = destinacao.leitura_da_vaga(**recorte(c), fatos_externos=Composicao(at=at), at=at)
    return {i.codigo for i in lida["situacao"]["impedimentos"]}


def publicar_a_leva(c, chave, *, sem_recurso=False, **campos):
    eventos = aferir(edital=c.edital, natureza="PRELIMINAR", at=timezone.now()).eventos
    return publicar(
        {"edital": c.edital},
        "PRELIMINAR",
        chave=chave,
        prazo=SEM_RECURSO if sem_recurso else eventos[-1]["id"],
        **campos,
    )


def fora_da_ampla(c, inscricao):
    registrar_efeito(
        **recorte(c, None),
        inscricao_id=inscricao.id,
        especie=nomes.EFEITO_EXCLUSAO,
        fundamento="Fato registrado no teste da 155",
        ato_de_origem_id=uuid4(),
        rotulo_da_origem="desfecho de convocação",
        registrado_por="teste",
        registrado_em=timezone.now(),
    )


@pytest.fixture
def indeferidas(certame, monkeypatch):
    """A PPI inteira indeferida na análise, com o resultado ainda por publicar."""

    def montar(quantos_ppi):
        # Só o prazo do marco: o da análise e o da própria Etapa continuam valendo.
        encerrar_o_prazo(monkeypatch)
        c = certame(SORTEIO, quantos_ppi=quantos_ppi)
        c.classificar()
        c.cortar()
        ppi = c.ordem("PPI")
        c.avaliar(c.verificacao, dict.fromkeys(ppi, "FAVORAVEL"))
        for inscricao in ppi:
            fora_da_ampla(c, inscricao)
        c.avaliar(
            c.governada,
            {i: "DESFAVORAVEL" if i in ppi else "FAVORAVEL" for i in c.inscricoes},
        )
        c.apurar()
        return c, ppi

    return montar


@pytest.mark.parametrize("sem_recurso", [False, True], ids=["com-prazo", "nega-o-recurso"])
def test_a_vaga_espera_a_publicacao_da_analise(indeferidas, sem_recurso):
    c, _ = indeferidas(2)
    assert conta.ELIMINACAO_NAO_PUBLICADA in impedimentos(c)

    ato = publicar_a_leva(c, "leva-1", sem_recurso=sem_recurso)

    achados = impedimentos(c)
    assert conta.ELIMINACAO_NAO_PUBLICADA not in achados
    assert (conta.PRAZO_DA_ELIMINACAO_ABERTO in achados) is not sem_recurso
    if not sem_recurso:
        depois = impedimentos(c, at=ato.recurso_ate + timedelta(days=1))
        assert not depois & {conta.ELIMINACAO_NAO_PUBLICADA, conta.PRAZO_DA_ELIMINACAO_ABERTO}


def test_a_segunda_leva_nao_se_vale_da_publicacao_da_primeira(indeferidas):
    """A Etapa já teve ato, com o prazo vencido, e uma das indeferidas não está nele.

    O ato é gravado à mão: no modelo a faixa é larga, e a primeira leva já alcança todo mundo."""
    c, (primeira, segunda) = indeferidas(2)
    ato = publicar_a_analise(
        c.edital, c.governada["id"], timezone.now() - timedelta(days=1), primeira
    )

    assert conta.ELIMINACAO_NAO_PUBLICADA in impedimentos(c)

    InscricaoNaPublicacao.objects.create(
        publicacao=ato,
        inscricao=segunda,
        situacao="INDEFERIDA",
        resultado=segunda.resultados.get(etapa_id=c.governada["id"]),
    )
    assert not impedimentos(c) & {conta.ELIMINACAO_NAO_PUBLICADA, conta.PRAZO_DA_ELIMINACAO_ABERTO}


def test_a_leva_seguinte_nao_adia_o_prazo_de_quem_saiu_na_primeira(indeferidas):
    """O ato novo é de outra pessoa, e a data dele não é de ninguém desta lista."""
    c, ppi = indeferidas(1)
    ontem, amanha = (timezone.now() + timedelta(days=dias) for dias in (-1, 1))
    primeiro = publicar_a_analise(c.edital, c.governada["id"], ontem, ppi[0])
    outra = next(i for i in c.inscricoes if i not in ppi)

    seguinte = publicar_a_analise(c.edital, c.governada["id"], amanha, outra, anterior=primeiro)
    # Cada leva republica as anteriores: a primeira pessoa também está no ato novo.
    InscricaoNaPublicacao.objects.create(
        publicacao=seguinte,
        inscricao=ppi[0],
        situacao="INDEFERIDA",
        resultado=ppi[0].resultados.get(etapa_id=c.governada["id"]),
    )

    assert not impedimentos(c) & {conta.ELIMINACAO_NAO_PUBLICADA, conta.PRAZO_DA_ELIMINACAO_ABERTO}


# --- a reavaliação que o recurso mandou fazer -----------------------------------------------------


def _reavaliar(c, gestor, inscricao, sentido):
    """Cumpre a reavaliação com outra pessoa avaliando, como a decisão pede."""
    cenario = {
        "edital": c.edital,
        "processo": c.processo,
        "membros": c.membros,
        "etapa": c.governada["id"],
    }
    outra = _segundo_avaliador(cenario)
    distribuir_para(cenario, gestor, [outra], [inscricao], chave="reavaliacao")
    concluir(
        ator=ator_institucional(outra),
        edital=c.edital,
        etapa_id=c.governada["id"],
        inscricao_id=inscricao.id,
        pontuacao=None,
        sentido=sentido,
        criterios=None,
        parecer="Reavaliado.",
        expected_revision=1,
        versao_reconhecida=c.edital.versoes_consolidadas.latest("materialized_at").id,
        correlation_id="teste",
    )
    c._ato(
        consolidar,
        edital_id=c.edital.id,
        etapa_id=c.governada["id"],
        inscricao_ids=[inscricao.id],
    )


@pytest.fixture
def em_reavaliacao(indeferidas):
    """A única da PPI indeferida, publicada, com o prazo vencido e a reavaliação determinada."""
    c, (pessoa,) = indeferidas(1)
    publicar_a_analise(c.edital, c.governada["id"], timezone.now() - timedelta(days=1), pessoa)
    assert not impedimentos(c) & {conta.ELIMINACAO_NAO_PUBLICADA, conta.PRAZO_DA_ELIMINACAO_ABERTO}
    _determinar_a_reavaliacao(c, pessoa, c.governada["id"])
    return c, pessoa


def _determinar_a_reavaliacao(c, pessoa, etapa_id):
    resultado = pessoa.resultados.get(etapa_id=etapa_id)
    recurso = interpor(
        inscricao=pessoa,
        versao=c.edital.versoes_consolidadas.latest("materialized_at"),
        resultado=resultado,
    )
    admitir(recurso)
    julgar(
        actor=julgador(),
        recurso_id=recurso.id,
        especie=DecisaoRecurso.Especie.REAVALIACAO_DETERMINADA,
        motivacao="Reavalie-se.",
        etapa_id=etapa_id,
        assinatura_do_resultado=str(resultado.id),
        idempotency_key="reavaliacao-determinada",
    )


def test_a_reavaliacao_determinada_segura_a_vaga(em_reavaliacao):
    """O recurso já tem decisão, e a pessoa ainda consta eliminada: ela pode voltar."""
    c, _ = em_reavaliacao

    assert conta.RECURSO_DA_ELIMINACAO_PENDENTE in impedimentos(c)


def test_a_nova_eliminacao_espera_a_publicacao_dela(em_reavaliacao, gestor):
    """A pessoa estava num ato antigo, mas com o resultado que a reavaliação substituiu."""
    c, pessoa = em_reavaliacao

    _reavaliar(c, gestor, pessoa, "DESFAVORAVEL")

    achados = impedimentos(c)
    assert conta.RECURSO_DA_ELIMINACAO_PENDENTE not in achados
    assert conta.ELIMINACAO_NAO_PUBLICADA in achados

    publicar_a_leva(c, "depois-da-reavaliacao", motivo="Reavaliação cumprida.")
    achados = impedimentos(c)
    assert conta.ELIMINACAO_NAO_PUBLICADA not in achados
    assert conta.PRAZO_DA_ELIMINACAO_ABERTO in achados, "e o prazo do resultado novo corre"


def test_a_nota_em_reavaliacao_segura_a_vaga(certame):
    """A nota pode subir e devolver à lista quem a faixa não alcançou: o recurso contra ela já tem
    decisão, e o que a decisão manda fazer ainda não foi feito."""
    c = certame(TITULOS, quantos_ppi=2)
    c.classificar()
    pessoa = c.ordem("PPI")[-1]
    alvo = {"edital": c.edital, **c._recorte("PPI")}
    assert Composicao()(**alvo)["recursos_pendentes"] == 0

    _determinar_a_reavaliacao(c, pessoa, c.titulos["id"])

    assert Composicao()(**alvo)["recursos_pendentes"] == 1
