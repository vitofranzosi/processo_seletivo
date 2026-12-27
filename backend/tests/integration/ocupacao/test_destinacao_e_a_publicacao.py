"""A vaga da cota espera a eliminação ser publicada, onde ela pode ser (155, revisão de 27/12/2026).

O prazo que ainda não começou impede tanto quanto o que corre: destinada antes, a vaga já tinha dono
quando quem foi indeferido ficava sabendo, e podia recorrer. Os cenários são do modelo de sorteio
com reserva, cuja análise documental vem depois do corte e se publica por leva (148, D-007).
"""

from datetime import timedelta
from uuid import uuid4

import pytest
from django.utils import timezone

from processo_seletivo.divulgacao.application.inscricoes import SEM_RECURSO, aferir
from processo_seletivo.divulgacao.models import InscricaoNaPublicacao
from processo_seletivo.interface.destinacao_da_vaga import Composicao
from processo_seletivo.ocupacao.application import destinacao
from processo_seletivo.ocupacao.application.efeitos import registrar_efeito
from processo_seletivo.ocupacao.domain import destinacao as conta
from processo_seletivo.ocupacao.domain import nomes
from tests.fixtures.inscricoes_publicadas import publicar
from tests.fixtures.modelos_de_edital import vazio_sem_publicado
from tests.fixtures.ocupacao_da_tela import encerrar_o_prazo
from tests.integration.editais.test_verificacao_antes_da_analise_nos_modelos import (
    SORTEIO,
    certame,
)
from tests.integration.ocupacao.test_destinacao_no_sorteio import publicar_a_analise

__all__ = ["certame", "vazio_sem_publicado"]

pytestmark = pytest.mark.django_db(transaction=True)


def recorte(c, lista="PPI"):
    return {"edital": c.edital, **c._recorte(lista)}


def impedimentos(c, at=None):
    lida = destinacao.leitura_da_vaga(**recorte(c), fatos_externos=Composicao(at=at), at=at)
    return {i.codigo for i in lida["situacao"]["impedimentos"]}


def publicar_a_leva(c, chave, *, sem_recurso=False):
    eventos = aferir(edital=c.edital, natureza="PRELIMINAR", at=timezone.now()).eventos
    return publicar(
        {"edital": c.edital},
        "PRELIMINAR",
        chave=chave,
        prazo=SEM_RECURSO if sem_recurso else eventos[-1]["id"],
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
