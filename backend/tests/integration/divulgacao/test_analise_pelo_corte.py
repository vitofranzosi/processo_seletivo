"""O resultado da análise que vem depois da classificação (148, D-007, revista em 27/12/2026).

**O defeito que este arquivo prende deixava o indeferido sem saber e sem recorrer.** Nos Editais de
sorteio e de títulos, só quem o corte alcança passa pela análise dos documentos. O ato exigia
resultado de toda inscrição enviada, e por isso nunca saía: a área da pessoa dizia "Aguardando
chamada", e o recurso que o Edital promete não tinha contra o que ser interposto.
"""

import json

import pytest
from django.utils import timezone

from processo_seletivo.divulgacao.application.inscricoes import aferir, divergencia_do_vigente
from processo_seletivo.interface.andamento import ANALISE_DEPOIS, analise_das_inscricoes
from processo_seletivo.recursos.application.interpor import objetos_recorriveis
from processo_seletivo.resultados.application.prontidao import participacao
from tests.fixtures.inscricoes_publicadas import publicar
from tests.fixtures.modelos_de_edital import vazio_sem_publicado  # noqa: F401
from tests.integration.editais.test_verificacao_antes_da_analise_nos_modelos import (  # noqa: F401
    TITULOS,
    certame,
)

pytestmark = [pytest.mark.integration, pytest.mark.django_db(transaction=True)]


@pytest.fixture
def analisado(certame):  # noqa: F811
    """Títulos com reserva: o corte da ampla alcança uma pessoa, e ela é indeferida na análise."""
    c = certame(TITULOS)
    c.classificar()
    c.cortar()
    [participante] = [
        i
        for i in c.inscricoes
        if i.id in participacao(edital=c.edital, etapa_id=c.governada["id"])[0]
    ]
    return c, participante


def _publicar(c, chave, **campos):
    evento = aferir(edital=c.edital, natureza="PRELIMINAR", at=timezone.now()).eventos[-1]
    return publicar({"edital": c.edital}, "PRELIMINAR", chave=chave, prazo=evento["id"], **campos)


def test_so_quem_o_corte_alcancou_entra_no_ato_e_o_indeferido_recorre(analisado):
    c, participante = analisado
    antes = aferir(edital=c.edital, natureza="PRELIMINAR", at=timezone.now())
    assert (antes.projecao.total, antes.projecao.pendentes) == (0, 1), "só o alcançado é esperado"
    c.avaliar(c.governada, {participante: "DESFAVORAVEL"})

    ato = _publicar(c, "leva-1")

    assert [i.inscricao_id for i in ato.itens.all()] == [participante.id]
    assert [o["rotulo"] for o in objetos_recorriveis(participante)] == [c.governada["name"]]
    outra = next(i for i in c.inscricoes if i != participante)
    assert not objetos_recorriveis(outra)
    assert json.loads(bytes(ato.conteudo_publico))["cabecalho"]["pelo_corte"] is True
    assert divergencia_do_vigente(c.edital)["total"] == 0


def test_a_homologacao_de_todas_nao_existe_ali_e_a_recusa_diz_o_caminho(analisado):
    c, participante = analisado
    c.avaliar(c.governada, {participante: "FAVORAVEL"})

    afericao = aferir(edital=c.edital, natureza="HOMOLOGACAO", at=timezone.now())

    assert "inscricoes_homologacao_pelo_corte" in dict(afericao.impedimentos)


def test_sem_ninguem_alcancado_a_previa_diz_que_o_corte_falta(certame):  # noqa: F811
    c = certame(TITULOS)

    afericao = aferir(edital=c.edital, natureza="PRELIMINAR", at=timezone.now())

    assert dict(afericao.impedimentos).keys() == {"inscricoes_analise_sem_ninguem"}


def test_o_centro_cobra_o_preliminar_de_cada_leva(analisado, client, settings):
    from django.urls import reverse

    from tests.interface.conftest import identificar

    c, participante = analisado
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    conteudo = c.edital.versoes_consolidadas.latest("materialized_at").content
    assert analise_das_inscricoes(conteudo) == (ANALISE_DEPOIS, (c.governada["id"],))
    ato = "Publicar o resultado preliminar da análise das inscrições"
    identificar(client, "paula", ["publicador"])

    def centro():
        return client.get(reverse("interface:detalhe", args=[c.edital.id])).content.decode()

    assert ato not in centro(), "ninguém analisado ainda"
    c.avaliar(c.governada, {participante: "DESFAVORAVEL"})
    assert ato in centro()
    _publicar(c, "centro-1")
    assert ato not in centro()

    c.chamar_a_faixa_seguinte(None, 1)
    novos = c.analisar_quem_participa()
    if novos:
        assert ato in centro(), "a segunda leva também se publica"


def test_o_portal_diz_que_a_inscricao_nao_foi_aceita(analisado):
    from processo_seletivo.portal.views import _inscricao_publicada

    c, participante = analisado
    c.avaliar(c.governada, {participante: "DESFAVORAVEL"})
    _publicar(c, "portal-1")

    lida = _inscricao_publicada(participante)

    assert (lida["natureza"], lida["situacao"]) == ("PRELIMINAR", "NAO_ACEITA")
