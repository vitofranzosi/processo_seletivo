"""A renúncia não reordena ninguém: empate, eliminação em Etapa e mais de uma reserva (208).

**O próximo é o que já era**: a fila é a ordem publicada, sem quem saiu. Com empate, quem empatou
não sobe por ter empatado; com eliminação, quem foi eliminado não volta porque sobrou vaga.
"""

import pytest

from processo_seletivo.classificacao.models import AtoDeOrdenacao, PosicaoNaOrdem
from processo_seletivo.convocacao.application import selectors
from processo_seletivo.convocacao.models import Convocacao, DesfechoDaConvocacao
from processo_seletivo.ocupacao.models import ApuracaoDeOcupacao
from tests.fixtures.bolsista import RECORTES, apurar
from tests.fixtures.convocacao import apurar as apurar_a_ampla
from tests.fixtures.convocacao import montar_cenario_da_convocacao
from tests.fixtures.corte import MARCO as MARCO_DO_CORTE
from tests.fixtures.corte import regra
from tests.fixtures.documentos_da_convocacao import comunicar, convocar_primeira
from tests.fixtures.duas_listas import montar_duas_listas
from tests.fixtures.edital import PROFILE_ID
from tests.fixtures.renuncia import registrar_a_renuncia, renuncia_de
from tests.fixtures.sorteio import LISTA_PCD, LISTA_PPI

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


def leitura(edital):
    contexto = selectors.contexto_do_recorte(
        edital=edital, perfil_id=PROFILE_ID, marco_id=MARCO_DO_CORTE, lista_id=None
    )
    return [str(i) for i in contexto["fila"]], {str(i) for i in contexto["ocupando"]}


def posicoes():
    return list(PosicaoNaOrdem.objects.order_by("id").values())


def convocar_e_renunciar(cenario, gestor):
    pessoa, convocacao = convocar_primeira(cenario, gestor)
    comunicar(cenario[0], gestor, convocacao)
    return pessoa, renuncia_de(pessoa.pk)


def test_o_empate_atras_dela_nao_trava_o_registro_nem_escolhe_ninguem(
    gestor, api_client, manager_headers, process_payload, raiz_de_arquivos
):
    """Uma vaga, e as duas seguintes empatadas: decidir entre elas é da comissão, e não do registro.

    O registro se conclui e a apuração seguinte diz que falta uma pessoa, sem dizer qual: a janela
    de titulares não anda (R-001 da `016`), e por isso o empate não chega a disputar a vaga ali.
    """
    cenario = montar_cenario_da_convocacao(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        geral=1,
        cut=regra(targetCount=3),
        pontuacoes=("90.0000", "80.0000", "80.0000"),
    )
    edital = cenario[0]
    ordem, atos = posicoes(), AtoDeOrdenacao.objects.count()
    pessoa, renuncia = convocar_e_renunciar(cenario, gestor)

    registrar_a_renuncia(gestor, renuncia)

    assert DesfechoDaConvocacao.objects.filter(renuncia=renuncia).count() == 1
    seguinte = ApuracaoDeOcupacao.objects.get(apuracao_anterior__isnull=False)
    assert (seguinte.efetivas, seguinte.ocupadas, seguinte.faltando) == (1, 0, 1)
    fila, ocupando = leitura(edital)
    assert ocupando == set()
    assert len(fila) == 2
    assert str(pessoa.pk) not in fila
    assert (posicoes(), AtoDeOrdenacao.objects.count()) == (ordem, atos)
    assert Convocacao.objects.count() == 1


def test_quem_empatou_com_ela_nao_ganha_nem_perde(
    gestor, api_client, manager_headers, process_payload, raiz_de_arquivos
):
    """As duas primeiras empatadas têm vaga: sai uma, e a outra fica com a que já era dela."""
    cenario = montar_cenario_da_convocacao(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        geral=2,
        cut=regra(targetCount=3),
        pontuacoes=("80.0000", "80.0000", "70.0000"),
    )
    edital, _, inscricoes = cenario
    _fila, ocupando = leitura(edital)
    pessoa, renuncia = convocar_e_renunciar(cenario, gestor)
    outra = next(str(i.pk) for i in inscricoes[:2] if i.pk != pessoa.pk)
    assert {str(pessoa.pk), outra} <= ocupando

    registrar_a_renuncia(gestor, renuncia)

    _fila, depois = leitura(edital)
    assert outra in depois
    assert str(pessoa.pk) not in depois
    assert Convocacao.objects.count() == 1


def test_quem_foi_eliminado_na_etapa_nao_volta_pela_vaga_que_sobrou(
    gestor, api_client, manager_headers, process_payload, raiz_de_arquivos
):
    """A segunda da ordem foi eliminada na entrevista: a vaga fica livre, e a fila, vazia."""
    cenario = montar_cenario_da_convocacao(
        gestor, api_client, manager_headers, process_payload, geral=1, indeferidas=(1,)
    )
    edital, _, inscricoes = cenario
    eliminada = str(inscricoes[1].pk)
    _pessoa, renuncia = convocar_e_renunciar(cenario, gestor)

    registrar_a_renuncia(gestor, renuncia)
    apurar_a_ampla(edital, gestor, chave="depois-208", motivo="Renúncia registrada.")

    fila, ocupando = leitura(edital)
    assert eliminada not in fila
    assert ocupando == set()


def test_em_tres_listas_so_a_dela_perde_ocupante(
    gestor, api_client, manager_headers, process_payload
):
    """Ampla, PPI e PcD: quem ocupa a PcD e quem ocupa a ampla ficam onde estavam."""
    cenario = montar_duas_listas(gestor, api_client, manager_headers, process_payload)
    chamada = cenario.chamar(LISTA_PPI, cenario.pessoa, chave="so-a-ppi")
    cenario.publicar(chamada)
    antes = cenario.retrato()
    assert antes[None]
    assert antes[LISTA_PCD]

    registrar_a_renuncia(gestor, renuncia_de(cenario.pessoa))

    assert cenario.ocupando(None) == antes[None]
    assert cenario.ocupando(LISTA_PCD) == antes[LISTA_PCD]
    assert cenario.ocupando(LISTA_PPI) == set()
    # E a apuração seguinte de cada lista conta o mesmo, sem ninguém a mais nem a menos.
    for indice, lista in enumerate(RECORTES):
        apurar(cenario.certame, gestor, lista, chave=f"depois-{indice}", motivo="Renúncia.")
        assert cenario.ocupando(lista) == antes[lista] - {cenario.pessoa}
