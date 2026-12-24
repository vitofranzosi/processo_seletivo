"""A desistência expressa vale para o curso inteiro (208, US1).

Os sete cenários da história, com o que cada um protege: ninguém além da pessoa entra ou sai de
vaga, cada convocação ganha o próprio desfecho, e nenhuma lista volta a chamá-la.
"""

import threading

import pytest
from django.core.management import call_command
from django.db import connection
from django.test.utils import CaptureQueriesContext

from processo_seletivo.convocacao.application import fluxo
from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.convocacao.models import Convocacao, DesfechoDaConvocacao
from processo_seletivo.ocupacao.application import efeitos, selectors
from processo_seletivo.ocupacao.domain import nomes as nomes_da_ocupacao
from processo_seletivo.ocupacao.domain.apuracao import chave_da_inscricao
from processo_seletivo.ocupacao.models import EfeitoDeOcupacao, MovimentoDeVaga
from processo_seletivo.shared.api.problems import DomainError
from tests.fixtures.bolsista import RECORTES
from tests.fixtures.duas_listas import montar_duas_listas
from tests.fixtures.edital import PROFILE_ID
from tests.fixtures.sorteio import LISTA_PPI, MARCO

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def curso(db, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    return montar_duas_listas(gestor, api_client, manager_headers, process_payload)


def desfechos_de(pessoa):
    return list(
        DesfechoDaConvocacao.objects.filter(convocacao__inscricao_id=pessoa).order_by(
            "registrado_em", "convocacao__lista_id"
        )
    )


def recusa_de(ato):
    with pytest.raises(DomainError) as recusa:
        ato()
    return recusa.value


class TestSaiDeTodasAsListas:
    def test_pela_ampla_ela_sai_da_reserva_e_quem_ocupa_continua(self, curso):
        """Cenários 1 e 2, com SC-5000 e SC-5008."""
        na_ampla, _ = curso.chamar_nas_duas()
        antes = curso.retrato()

        curso.desfechar(na_ampla["id"], nomes.DESISTENCIA_EXPRESSA, chave="208-d")

        depois = curso.retrato()
        assert depois == {lista: antes[lista] - {curso.pessoa} for lista in RECORTES}
        assert all(curso.pessoa not in curso.fila(lista) for lista in RECORTES)
        assert curso.vigente(LISTA_PPI).faltando == 1, "a vaga da reserva fica livre"

    def test_pela_reserva_ela_sai_da_fila_da_ampla(self, curso):
        """Cenário 3: a desistência na reserva alcança a ampla, que é o sentido que não existia."""
        chamada = curso.chamar(LISTA_PPI, curso.pessoa, chave="208-ppi")
        antes = curso.retrato()
        assert curso.pessoa in curso.fila(None)

        curso.desfechar(chamada["id"], nomes.DESISTENCIA_EXPRESSA, chave="208-d")

        assert curso.pessoa not in curso.fila(None)
        assert curso.retrato() == {lista: antes[lista] - {curso.pessoa} for lista in RECORTES}

    def test_a_proxima_da_reserva_e_chamada_por_ato(self, curso):
        """FR-11202: a vaga é da mesma lista, e ocupá-la pede convocação."""
        chamada = curso.chamar(LISTA_PPI, curso.pessoa, chave="208-ppi")
        curso.desfechar(chamada["id"], nomes.DESISTENCIA_EXPRESSA, chave="208-d")
        [proxima, *_] = curso.fila(LISTA_PPI)
        assert proxima not in curso.ocupando(LISTA_PPI)

        seguinte = curso.chamar(LISTA_PPI, proxima, chave="208-proxima")
        curso.desfechar(seguinte["id"], nomes.ACEITE, chave="208-aceite")

        assert proxima in curso.ocupando(LISTA_PPI)


class TestAsConvocacoesQueSeEncerram:
    def test_as_duas_em_aberto_se_encerram_cada_uma_com_o_seu_desfecho(self, curso):
        """Cenário 4 e FR-11203."""
        na_ampla, na_ppi = curso.chamar_nas_duas()

        declarado = curso.desfechar(na_ampla["id"], nomes.DESISTENCIA_EXPRESSA, chave="208-d")

        gravados = desfechos_de(curso.pessoa)
        assert {str(d.convocacao_id) for d in gravados} == {na_ampla["id"], na_ppi["id"]}
        assert {d.especie for d in gravados} == {nomes.DESISTENCIA_EXPRESSA}
        assert {d.efeito.alcance for d in gravados} == {nomes_da_ocupacao.ALCANCE_PERFIL}
        assert [d["convocacao"] for d in declarado["encerradasJunto"]] == [na_ppi["id"]]

    def test_as_apuracoes_das_listas_saem_no_mesmo_ato_e_nenhuma_vaga_muda_de_lista(self, curso):
        """FR-11208, nos dois sentidos."""
        chamada = curso.chamar(LISTA_PPI, curso.pessoa, chave="208-ppi")
        vagas = {lista: curso.vigente(lista).efetivas for lista in RECORTES}

        curso.desfechar(chamada["id"], nomes.DESISTENCIA_EXPRESSA, chave="208-d")

        assert {lista: curso.causas(lista) for lista in RECORTES} == dict.fromkeys(RECORTES, [])
        assert {lista: curso.vigente(lista).efetivas for lista in RECORTES} == vagas
        assert not MovimentoDeVaga.objects.exists()

    def test_o_aceite_em_outra_lista_pede_ciencia_e_deixa_de_valer(self, curso):
        """FR-11209: a mesma decisão encerra uma vaga já aceita, e quem registra diz que sabe."""
        na_ampla, na_ppi = curso.chamar_nas_duas()
        curso.desfechar(na_ppi["id"], nomes.ACEITE, chave="208-aceite")

        recusa = recusa_de(
            lambda: curso.desfechar(na_ampla["id"], nomes.DESISTENCIA_EXPRESSA, chave="208-sem")
        )
        assert recusa.code == nomes.CIENCIA_DO_ACEITE_OBRIGATORIA
        assert curso.pessoa in curso.ocupando(LISTA_PPI), "a recusa não muda nada"

        curso.desfechar(
            na_ampla["id"], nomes.DESISTENCIA_EXPRESSA, chave="208-com", ciencia_do_aceite=True
        )

        da_ppi = DesfechoDaConvocacao.objects.filter(convocacao_id=na_ppi["id"])
        aceite = da_ppi.get(especie=nomes.ACEITE)
        sucessor = da_ppi.get(especie=nomes.DESISTENCIA_EXPRESSA)
        assert sucessor.desfecho_anterior_id == aceite.id, "o aceite continua legível, sucedido"
        assert "Desistência posterior ao registro de aceite" in sucessor.motivo_da_sucessao
        assert curso.pessoa not in curso.ocupando(LISTA_PPI)

    def test_repetir_o_clique_devolve_o_mesmo_ato(self, curso):
        na_ampla, _ = curso.chamar_nas_duas()
        primeiro = curso.desfechar(na_ampla["id"], nomes.DESISTENCIA_EXPRESSA, chave="208-d")

        segundo = curso.desfechar(na_ampla["id"], nomes.DESISTENCIA_EXPRESSA, chave="208-d")

        assert segundo == primeiro
        assert len(desfechos_de(curso.pessoa)) == 2


class TestNaoEChamadaDeNovo:
    def test_por_nenhuma_lista_do_curso(self, curso):
        """Cenário 5, FR-11205 e SC-5001."""
        curso.vagar_a_ampla()
        chamada = curso.chamar(LISTA_PPI, curso.pessoa, chave="208-ppi")
        curso.desfechar(chamada["id"], nomes.DESISTENCIA_EXPRESSA, chave="208-d")
        antes = Convocacao.objects.count()

        for lista in (None, LISTA_PPI):
            recusa = recusa_de(
                lambda lista=lista: curso.chamar(
                    lista, curso.pessoa, chave=f"208-de-novo-{lista}", justifica_precedencia=True
                )
            )
            assert recusa.code == nomes.DESISTENCIA_NO_PERFIL
            assert "em nenhuma lista" in recusa.detail
        assert Convocacao.objects.count() == antes

    def test_um_aceite_nao_a_traz_de_volta(self, curso):
        """D-023: suceder a desistência a incluiria numa lista e a deixaria fora das outras."""
        chamada = curso.chamar(LISTA_PPI, curso.pessoa, chave="208-ppi")
        curso.desfechar(chamada["id"], nomes.DESISTENCIA_EXPRESSA, chave="208-d")

        recusa = recusa_de(
            lambda: curso.desfechar(
                chamada["id"], nomes.ACEITE, chave="208-volta", motivo="Mudou de ideia"
            )
        )

        assert recusa.code == nomes.DESISTENCIA_NAO_SE_SUCEDE


class TestOQueNaoMuda:
    def test_nem_outra_inscricao_nem_outro_perfil(self, curso):
        """Cenário 6 e FR-11204."""
        na_ampla, _ = curso.chamar_nas_duas()
        curso.desfechar(na_ampla["id"], nomes.DESISTENCIA_EXPRESSA, chave="208-d")

        do_curso = EfeitoDeOcupacao.objects.filter(alcance=nomes_da_ocupacao.ALCANCE_PERFIL)
        alcancadas = {chave_da_inscricao(e.inscricao_id) for e in do_curso}
        assert alcancadas == {curso.pessoa, curso.titular}, "só quem desistiu"
        outro = "00000000-0000-4000-8000-0000000000ff"
        assert (
            efeitos.efeitos_do_recorte(
                edital=curso.edital, perfil_id=outro, marco_id=MARCO, lista_id=None
            )
            == []
        )

    def test_o_indeferimento_continua_valendo_so_na_lista(self, curso):
        """Cenário 7 e FR-11206."""
        chamada = curso.chamar(LISTA_PPI, curso.pessoa, chave="208-ppi")

        curso.desfechar(chamada["id"], nomes.INDEFERIMENTO, chave="208-i")

        [desfecho] = desfechos_de(curso.pessoa)
        assert desfecho.efeito.alcance == nomes_da_ocupacao.ALCANCE_RECORTE
        assert curso.pessoa in curso.fila(None)


class TestOAcervo:
    """FR-11207 e D-005: a desistência de antes vale o que valia, e quem convoca é avisado."""

    @pytest.fixture
    def antiga(self, curso, settings):
        curso.vagar_a_ampla()
        settings.RENUNCIA_A_VAGA = False
        chamada = curso.chamar(LISTA_PPI, curso.pessoa, chave="208-ppi")
        curso.desfechar(chamada["id"], nomes.DESISTENCIA_EXPRESSA, chave="208-antiga")
        settings.RENUNCIA_A_VAGA = True
        return curso

    def test_ela_segue_na_fila_da_outra_lista_e_a_conferencia_avisa(self, antiga):
        assert antiga.pessoa in antiga.fila(None)

        conferencia = fluxo.conferencia_da_chamada(
            edital=antiga.edital,
            perfil_id=PROFILE_ID,
            marco_id=MARCO,
            lista_id=None,
            inscricao_id=antiga.pessoa,
            justifica_precedencia=True,
        )

        assert conferencia["recusa"] is None
        [aviso] = conferencia["desistencias_anteriores"]
        assert "teve desistência registrada em" in aviso["frase"]
        assert "Confirme com a pessoa antes de convocar." in aviso["frase"]
        antiga.chamar(None, antiga.pessoa, chave="208-mesmo-assim", justifica_precedencia=True)

    def test_o_inventario_a_mostra_pelo_protocolo_e_sem_nome(self, antiga, capsys):
        antes = DesfechoDaConvocacao.objects.count()

        call_command("inventariar_desistencias")

        saida = capsys.readouterr().out
        inscricao = next(i for i in antiga.certame["inscricoes"] if str(i.id) == antiga.pessoa)
        assert inscricao.protocolo in saida
        assert inscricao.nome not in saida
        assert "Desistências que valem só na própria lista: 1." in saida
        assert DesfechoDaConvocacao.objects.count() == antes

    def test_o_inventario_nao_lista_a_que_vale_para_o_curso(self, curso, capsys):
        chamada = curso.chamar(LISTA_PPI, curso.pessoa, chave="208-ppi")
        curso.desfechar(chamada["id"], nomes.DESISTENCIA_EXPRESSA, chave="208-d")

        call_command("inventariar_desistencias")

        assert "Desistências que valem só na própria lista: 0." in capsys.readouterr().out


def test_a_leitura_da_obsolescencia_nao_ganha_consulta(curso):
    """D-006: a porta do efeito passa a olhar também o alcance, na mesma consulta."""
    vigente = curso.vigente(None)
    selectors.causas_de_obsolescencia(vigente)  # o Edital da apuração fica carregado
    with CaptureQueriesContext(connection) as antes:
        selectors.causas_de_obsolescencia(vigente)
    chamada = curso.chamar(LISTA_PPI, curso.pessoa, chave="208-ppi")
    curso.desfechar(chamada["id"], nomes.DESISTENCIA_EXPRESSA, chave="208-d")

    with CaptureQueriesContext(connection) as depois:
        causas = selectors.causas_de_obsolescencia(vigente)

    assert {c["causa"] for c in causas} >= {nomes_da_ocupacao.CAUSA_EFEITO_POSTERIOR}
    assert len(depois.captured_queries) == len(antes.captured_queries)


def _ao_mesmo_tempo(*atos):
    """Os atos em threads que largam juntas; devolve o código de cada um, `ok` ou o da recusa."""
    largada = threading.Barrier(len(atos))
    resultados = [None] * len(atos)

    def correr(indice, ato):
        try:
            largada.wait(timeout=10)
            ato()
            resultados[indice] = "ok"
        except DomainError as recusa:
            resultados[indice] = recusa.code
        finally:
            connection.close()

    threads = [threading.Thread(target=correr, args=(i, a)) for i, a in enumerate(atos)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=30)
    assert None not in resultados, "um dos atos não terminou"
    return resultados


class TestAtosSimultaneos:
    def test_desistir_e_convocar_por_outra_lista_nunca_deixam_chamada_aberta(self, curso):
        """A chamada é recusada nas duas ordens: pela PPI em aberto (223), ou pela desistência."""
        curso.vagar_a_ampla()
        na_ppi = curso.chamar(LISTA_PPI, curso.pessoa, chave="208-ppi")

        desistir, chamar = _ao_mesmo_tempo(
            lambda: curso.desfechar(na_ppi["id"], nomes.DESISTENCIA_EXPRESSA, chave="208-d"),
            lambda: curso.chamar(None, curso.pessoa, chave="208-ampla", justifica_precedencia=True),
        )

        assert desistir == "ok"
        assert chamar in {nomes.CHAMADA_EM_OUTRO_RECORTE, nomes.DESISTENCIA_NO_PERFIL}
        em_aberto = Convocacao.objects.filter(inscricao_id=curso.pessoa, desfechos__isnull=True)
        assert not em_aberto.exists()
        assert all(curso.pessoa not in curso.ocupando(lista) for lista in RECORTES)

    def test_dois_registros_da_mesma_desistencia_gravam_um_desfecho_por_convocacao(self, curso):
        na_ampla, na_ppi = curso.chamar_nas_duas()

        resultados = _ao_mesmo_tempo(
            lambda: curso.desfechar(na_ampla["id"], nomes.DESISTENCIA_EXPRESSA, chave="208-a"),
            lambda: curso.desfechar(na_ppi["id"], nomes.DESISTENCIA_EXPRESSA, chave="208-b"),
        )

        assert sorted(resultados) == sorted(["ok", nomes.DESFECHO_JA_REGISTRADO])
        assert len(desfechos_de(curso.pessoa)) == 2
