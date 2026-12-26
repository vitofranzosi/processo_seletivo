"""A revisão do não atendimento: a chamada reabre, e ninguém perde a vaga por ela (212).

O curso é o de `duas_listas`: uma vaga na ampla, uma na PPI e uma na PcD, com fila atrás das três.
"""

from datetime import timedelta
from unittest import mock

import pytest
from django.db import connection
from django.utils import timezone

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.convocacao.application import revisao, selectors
from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.convocacao.models import (
    Convocacao,
    DesfechoDaConvocacao,
    RevisaoDoNaoAtendimento,
)
from processo_seletivo.formalizacao.application import conjunto
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.ocupacao.application.destinacao import (
    declarar_nao_preenchida,
    desfazer_nao_preenchida,
    previa_da_nao_preenchida,
    previa_do_desfazimento_da_nao_preenchida,
)
from processo_seletivo.ocupacao.application.selectors import ocupacao_do_recorte
from processo_seletivo.ocupacao.domain import nomes as nomes_da_ocupacao
from processo_seletivo.ocupacao.models import (
    ApuracaoDeOcupacao,
    EfeitoDeOcupacao,
    VagaNaoPreenchida,
)
from processo_seletivo.processos.models import Edital
from processo_seletivo.shared.api.problems import DomainError
from tests.conftest import ator_institucional
from tests.fixtures.bolsista import apurar
from tests.fixtures.convocacao import convocar as praticar
from tests.fixtures.documentos_da_convocacao import (
    FICHA,
    apresentar,
    comunicar,
    conferir,
    documentos_do_bolsista,
)
from tests.fixtures.duas_listas import montar_duas_listas
from tests.fixtures.edital import PROFILE_ID
from tests.fixtures.jornada_do_convocado import certame, encerrar_o_processo
from tests.fixtures.jornada_do_convocado import convocar as convocar_a_primeira
from tests.fixtures.renuncia import registrar_a_renuncia, renuncia_de
from tests.fixtures.revisao import como_antes_da_211, confirmar, dar_por_ausente, rever
from tests.fixtures.sorteio import LISTA_PCD, LISTA_PPI, MARCO
from tests.integration.convocacao.test_alcance_da_desistencia import _ao_mesmo_tempo
from tests.integration.convocacao.test_lote_pela_resposta import gesto, previa, vencida
from tests.integration.matriculas.test_so_os_aceitos import dos_marcos
from tests.integration.ocupacao.test_condicao_do_esgotamento import DEFINITIVO

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

AMPLA = None
LISTAS = (AMPLA, LISTA_PPI, LISTA_PCD)


@pytest.fixture
def curso(gestor, api_client, manager_headers, process_payload):
    # Três PcD: o sorteio pode dar a ampla a uma delas, e ainda sobra quem chamar depois da titular.
    return montar_duas_listas(
        gestor, api_client, manager_headers, process_payload, prefixo="212", cotistas_pcd=3
    )


def recusa(funcao, *args, **kwargs):
    with pytest.raises(DomainError) as erro:
        funcao(*args, **kwargs)
    return erro.value


def titular_de(curso, lista):
    [titular] = curso.ocupando(lista)
    return titular


def numeros(curso, lista):
    """`(ocupadas, a ocupar, além das vagas, estado)` como a tela os lê."""
    lido = ocupacao_do_recorte(
        edital=curso.edital, perfil_id=PROFILE_ID, marco_id=MARCO, lista_id=lista
    )
    return lido["ocupadas"], lido["faltando"], lido["alemDasVagas"], lido["estado"]


def a_mais(curso, lista):
    return selectors.leitura_do_recorte(
        edital=curso.edital, perfil_id=PROFILE_ID, marco_id=MARCO, lista_id=lista
    )["aMais"]


def linhas_gravadas():
    """Tudo o que os atos anteriores gravaram, para provar que a revisão não toca em nada."""
    return {
        modelo: {linha.pop("id"): linha for linha in modelo._base_manager.values(*campos)}
        for modelo, campos in (
            (Convocacao, ["id", *_colunas(Convocacao)]),
            (DesfechoDaConvocacao, ["id", *_colunas(DesfechoDaConvocacao)]),
            (EfeitoDeOcupacao, ["id", *_colunas(EfeitoDeOcupacao)]),
            (ApuracaoDeOcupacao, ["id", *_colunas(ApuracaoDeOcupacao)]),
        )
    }


def _colunas(modelo):
    return [campo.attname for campo in modelo._meta.concrete_fields if campo.attname != "id"]


class TestAVagaAindaLivre:
    @pytest.mark.parametrize("lista", LISTAS)
    def test_a_conta_das_tres_listas_volta_ao_que_era(self, curso, gestor, lista):
        """FR-11610, US1.1: na ampla e em cada reservada, e as outras duas acompanham."""
        antes = curso.retrato()
        desfecho = dar_por_ausente(curso, lista, titular_de(curso, lista), chave="212-a")
        assert curso.retrato() != antes
        assert numeros(curso, lista)[:2] == (0, 1)

        declarado = rever(gestor, desfecho)

        assert curso.retrato() == antes
        assert (declarado["pessoas"], declarado["vagas"], declarado["falta"]) == (1, 1, 0)
        assert numeros(curso, lista) == (1, 0, 0, nomes_da_ocupacao.VIGENTE)
        assert all(curso.causas(outra) == [] for outra in LISTAS)
        assert a_mais(curso, lista) == 0

    def test_nada_do_que_estava_gravado_muda(self, curso, gestor):
        """FR-11602, SC-5402: só entram linhas."""
        desfecho = dar_por_ausente(curso, AMPLA, curso.titular, chave="212-b")
        antes = linhas_gravadas()

        rever(gestor, desfecho)

        depois = linhas_gravadas()
        for modelo, linhas in antes.items():
            assert linhas.items() <= depois[modelo].items(), modelo
        assert len(depois[EfeitoDeOcupacao]) == len(antes[EfeitoDeOcupacao]) + 1

    def test_a_chamada_reabre_e_o_desfecho_seguinte_continua_a_cadeia(self, curso, gestor):
        """US1.2, FR-11603, FR-11623: não atendimento, revisão e aceite, na mesma cadeia."""
        desfecho = dar_por_ausente(curso, AMPLA, curso.titular, chave="212-c")
        rever(gestor, desfecho)
        convocacao = Convocacao.objects.get(id=desfecho.convocacao_id)
        assert selectors.desfecho_de(convocacao) is None

        declarado = curso.desfechar(convocacao.id, nomes.ACEITE, chave="212-c-aceite")

        aceite = DesfechoDaConvocacao.objects.get(id=declarado["id"])
        assert aceite.desfecho_anterior_id == desfecho.id
        assert "tornado sem efeito" in aceite.motivo_da_sucessao
        assert selectors.desfecho_de(convocacao) == aceite
        assert numeros(curso, AMPLA) == (1, 0, 0, nomes_da_ocupacao.VIGENTE)

    def test_o_nao_atendimento_que_sucedeu_um_aceite_devolve_o_aceite(self, curso, gestor):
        """*Edge Cases*: volta a valer o que ele havia sucedido."""
        ato = curso.chamar(LISTA_PPI, curso.pessoa, chave="212-d")
        curso.publicar(ato)
        aceite = curso.desfechar(ato["id"], nomes.ACEITE, chave="212-d-aceite")
        ausente = curso.desfechar(
            ato["id"],
            nomes.NAO_ATENDIMENTO,
            chave="212-d-ausente",
            motivo="Não apareceu.",
            outros_canais=True,
        )

        rever(gestor, DesfechoDaConvocacao.objects.get(id=ausente["id"]))

        vigente = selectors.desfecho_de(Convocacao.objects.get(id=ato["id"]))
        assert str(vigente.id) == aceite["id"]
        assert numeros(curso, LISTA_PPI) == (1, 0, 0, nomes_da_ocupacao.VIGENTE)
        # E a desistência posterior continua a cadeia da ponta, e não do aceite já sucedido.
        curso.desfechar(ato["id"], nomes.INDEFERIMENTO, chave="212-d-fora", motivo="Documento.")
        assert numeros(curso, LISTA_PPI)[:2] == (0, 1)

    def test_a_reaberta_se_corrige_e_se_da_por_ausente_de_novo(self, curso, gestor):
        """FR-11604: prazo novo é o da correção, e o caminho de hoje continua inteiro."""
        desfecho = dar_por_ausente(curso, AMPLA, curso.titular, chave="212-e")
        assert (
            recusa(
                curso.chamar, AMPLA, curso.titular, chave="212-e-cedo", motivo="Prazo novo."
            ).code
            is not None
        )
        rever(gestor, desfecho)
        corrigida = curso.chamar(AMPLA, curso.titular, chave="212-e-corrige", motivo="Prazo novo.")
        assert corrigida["sucede"] == str(desfecho.convocacao_id)
        curso.publicar(corrigida)
        de_novo = curso.desfechar(
            corrigida["id"], nomes.NAO_ATENDIMENTO, chave="212-e-2", outros_canais=True
        )

        rever(gestor, DesfechoDaConvocacao.objects.get(id=de_novo["id"]), chave="212-e-3")

        assert numeros(curso, AMPLA) == (1, 0, 0, nomes_da_ocupacao.VIGENTE)

    def test_o_mesmo_registro_duas_vezes_na_mesma_convocacao(self, curso, gestor):
        """A segunda revisão reabre a chamada, e não ressuscita o primeiro não atendimento."""
        desfecho = dar_por_ausente(curso, LISTA_PPI, curso.pessoa, chave="212-f")
        rever(gestor, desfecho)
        de_novo = curso.desfechar(
            desfecho.convocacao_id, nomes.NAO_ATENDIMENTO, chave="212-f-2", outros_canais=True
        )
        assert numeros(curso, LISTA_PPI)[:2] == (0, 1)

        declarado = rever(
            gestor, DesfechoDaConvocacao.objects.get(id=de_novo["id"]), chave="212-f-3"
        )

        assert declarado["reabriu"] is True
        assert selectors.desfecho_de(Convocacao.objects.get(id=desfecho.convocacao_id)) is None
        assert numeros(curso, LISTA_PPI) == (1, 0, 0, nomes_da_ocupacao.VIGENTE)

    def test_o_que_sucedeu_um_indeferimento_devolve_o_indeferimento(self, curso, gestor):
        """A pessoa não volta a ocupar vaga nenhuma, e a conta não a soma."""
        ato = curso.chamar(LISTA_PPI, curso.pessoa, chave="212-g")
        curso.publicar(ato)
        curso.desfechar(ato["id"], nomes.INDEFERIMENTO, chave="212-g-2")
        ausente = curso.desfechar(
            ato["id"],
            nomes.NAO_ATENDIMENTO,
            chave="212-g-3",
            motivo="Era ausência.",
            outros_canais=True,
        )
        desfecho = DesfechoDaConvocacao.objects.get(id=ausente["id"])
        assert (revisao.a_vaga(desfecho).pessoas, revisao.a_vaga(desfecho).ocupa) == (0, False)

        declarado = rever(gestor, desfecho)

        assert declarado["reabriu"] is False
        vigente = selectors.desfecho_de(Convocacao.objects.get(id=ato["id"]))
        assert vigente.especie == nomes.INDEFERIMENTO
        assert numeros(curso, LISTA_PPI)[:3] == (0, 1, 0)


class TestAVagaQueJaTemOutraPessoa:
    """US2: a tela diz quantas pessoas há para quantas vagas, e ninguém é tirado de lugar nenhum."""

    @pytest.fixture
    def suplente(self, curso):
        def chamar(lista, *, aceita):
            ausente = titular_de(curso, lista)
            desfecho = dar_por_ausente(curso, lista, ausente, chave="212-s")
            proxima = next(i for i in curso.fila(lista) if i != curso.pessoa)
            ato = curso.chamar(lista, proxima, chave="212-s-2", justifica_precedencia=True)
            if aceita:
                curso.desfechar(ato["id"], nomes.ACEITE, chave="212-s-aceite")
            return desfecho, ato

        return chamar

    @pytest.mark.parametrize("lista", LISTAS)
    @pytest.mark.parametrize("aceita", [False, True])
    def test_so_com_ciencia_e_o_excesso_aparece(self, curso, gestor, suplente, lista, aceita):
        desfecho, ato = suplente(lista, aceita=aceita)
        antes = (Convocacao.objects.count(), numeros(curso, lista))

        negada = recusa(rever, gestor, desfecho)

        assert negada.code == nomes.CIENCIA_DA_VAGA_OBRIGATORIA
        assert "2 pessoas para 1 vaga(s)" in negada.detail
        assert not RevisaoDoNaoAtendimento.objects.exists()
        assert (Convocacao.objects.count(), numeros(curso, lista)) == antes

        rever(gestor, desfecho, chave="212-ciente", ciencia_da_vaga=True)

        # SC-5401: a chamada da outra pessoa continua a mesma, com o desfecho que tinha.
        dela = selectors.desfecho_de(Convocacao.objects.get(id=ato["id"]))
        assert (dela.especie if dela else None) == (nomes.ACEITE if aceita else None)
        ocupadas, faltando, alem, estado = numeros(curso, lista)
        assert (ocupadas, faltando, estado) == (1, 0, nomes_da_ocupacao.VIGENTE)
        # A suplente que não respondeu não ocupa pela conta; a que aceitou, sim.
        assert alem == (1 if aceita else 0)
        assert a_mais(curso, lista) == 1

    def test_as_duas_aceitas_ficam_ditas_ate_a_vaga_surgir(self, curso, gestor, suplente):
        desfecho, ato = suplente(LISTA_PPI, aceita=False)
        rever(gestor, desfecho, ciencia_da_vaga=True)
        curso.desfechar(desfecho.convocacao_id, nomes.ACEITE, chave="212-aceite-dela")
        assert numeros(curso, LISTA_PPI)[2] == 0

        curso.desfechar(ato["id"], nomes.ACEITE, chave="212-aceite-da-outra")

        assert numeros(curso, LISTA_PPI) == (1, 0, 1, nomes_da_ocupacao.VIGENTE)
        # A vaga que se abre resolve a diferença, e não chama ninguém.
        curso.desfechar(
            ato["id"], nomes.INDEFERIMENTO, chave="212-fora", motivo="Documento recusado."
        )
        assert numeros(curso, LISTA_PPI) == (1, 0, 0, nomes_da_ocupacao.VIGENTE)
        assert a_mais(curso, LISTA_PPI) == 0

    def test_quem_foi_chamado_depois_e_dito_com_a_situacao(self, curso, gestor, suplente):
        """FR-11612, UX-3201."""
        desfecho, ato = suplente(LISTA_PPI, aceita=True)

        vaga = revisao.a_vaga(desfecho)

        [outra] = vaga.chamadas_depois
        assert outra["situacao"].startswith("com aceite registrado em ")
        assert outra["protocolo"] == Convocacao.objects.get(id=ato["id"]).inscricao.protocolo
        assert (vaga.pessoas, vaga.vagas, vaga.ocupa) == (2, 1, True)

    def test_a_suplente_revista_volta_so_a_chamada_em_aberto(self, curso, gestor, suplente):
        """FR-11610: ela não ocupava, e a negação não a faz ocupar."""
        _, ato = suplente(LISTA_PPI, aceita=False)
        curso.publicar(ato)
        fora = curso.desfechar(
            ato["id"], nomes.NAO_ATENDIMENTO, chave="212-s-fora", outros_canais=True
        )
        desfecho = DesfechoDaConvocacao.objects.get(id=fora["id"])
        assert revisao.a_vaga(desfecho).ocupa is False

        rever(gestor, desfecho, chave="212-s-rever")

        assert numeros(curso, LISTA_PPI) == (0, 1, 0, nomes_da_ocupacao.VIGENTE)
        assert a_mais(curso, LISTA_PPI) == 0


class TestAVagaDeclaradaNaoPreenchida:
    def _declarar(self, curso, gestor):
        recorte = {"perfil_id": PROFILE_ID, "marco_id": MARCO, "lista_id": LISTA_PCD}
        previa = previa_da_nao_preenchida(edital=curso.edital, fatos_externos=DEFINITIVO, **recorte)
        assert previa["recusa"] is None, previa["recusa"]
        return declarar_nao_preenchida(
            actor=gestor,
            processo_id=curso.edital.processo_id,
            edital_id=curso.edital.id,
            fundamento="Ninguém mais nesta lista.",
            assinatura=previa["assinatura"],
            fatos_externos=DEFINITIVO,
            idempotency_key="212-np",
            correlation_id="teste-212",
            **recorte,
        )

    def test_a_conta_para_com_a_causa_dita_e_o_desfazimento_a_resolve(self, curso, gestor):
        """A vaga foi dada por perdida: a revisão não a desfaz calada, e diz o caminho."""
        # Confirmada na ampla: sem isso, a declaração espera por ela quando ela é da PcD.
        curso.desfechar(
            curso.chamar(AMPLA, curso.titular, chave="212-np-t")["id"], nomes.ACEITE, chave="np-t"
        )
        desfechos = []
        while curso.fila(LISTA_PCD):
            alvo = next(iter(curso.ocupando(LISTA_PCD)), None) or curso.fila(LISTA_PCD)[0]
            desfechos.append(
                dar_por_ausente(curso, LISTA_PCD, alvo, chave=f"212-np-{len(desfechos)}")
            )
        self._declarar(curso, gestor)
        assert numeros(curso, LISTA_PCD)[:3] == (0, 0, 0)

        vaga = revisao.a_vaga(desfechos[0])
        assert (vaga.pessoas, vaga.vagas, vaga.nao_preenchidas) == (1, 0, 1)
        assert recusa(rever, gestor, desfechos[0]).code == nomes.CIENCIA_DA_VAGA_OBRIGATORIA
        declarado = rever(gestor, desfechos[0], chave="212-np-rever", ciencia_da_vaga=True)

        pendente = declarado["apuracaoPendente"]
        assert pendente["codigo"] == nomes_da_ocupacao.NAO_PREENCHIDAS_ALEM_DAS_VAGAS
        assert numeros(curso, LISTA_PCD)[3] == nomes_da_ocupacao.OBSOLETO
        assert a_mais(curso, LISTA_PCD) == 1

        declaracao = VagaNaoPreenchida.objects.get()
        sem_chamada = {"chamadas_dependentes": lambda **_: []}
        desfazer_nao_preenchida(
            actor=gestor,
            processo_id=curso.edital.processo_id,
            edital_id=curso.edital.id,
            declaracao_id=declaracao.id,
            motivo="A pessoa voltou.",
            assinatura=previa_do_desfazimento_da_nao_preenchida(
                edital=curso.edital, declaracao_id=declaracao.id, **sem_chamada
            )["assinatura"],
            idempotency_key="212-np-desfaz",
            correlation_id="teste-212",
            **sem_chamada,
        )
        apurar(curso.certame, gestor, LISTA_PCD, chave="212-np-apura", motivo="Voltou.")
        assert numeros(curso, LISTA_PCD) == (1, 0, 0, nomes_da_ocupacao.VIGENTE)
        assert a_mais(curso, LISTA_PCD) == 0

    def test_o_que_sucedeu_outro_nao_atendimento_tem_saida(self, curso, gestor):
        """O primeiro volta a valer, com sucessor e tudo, e também se revê ou se confirma."""
        primeiro = dar_por_ausente(curso, LISTA_PPI, curso.pessoa, chave="212-n")
        segundo = curso.desfechar(
            primeiro.convocacao_id,
            nomes.NAO_ATENDIMENTO,
            chave="212-n-2",
            motivo="Registrado de novo.",
            outros_canais=True,
        )
        assert recusa(rever, gestor, primeiro, chave="0").code == nomes.NAO_ATENDIMENTO_SUPERADO
        rever(gestor, DesfechoDaConvocacao.objects.get(id=segundo["id"]), chave="212-n-3")
        convocacao = Convocacao.objects.get(id=primeiro.convocacao_id)
        assert selectors.desfecho_de(convocacao) == primeiro

        confirmar(gestor, primeiro)
        declarado = rever(gestor, primeiro, chave="212-n-4", motivo="Nem o primeiro valia.")

        assert declarado["reabriu"] is True
        assert selectors.desfecho_de(Convocacao.objects.get(id=convocacao.id)) is None
        assert numeros(curso, LISTA_PPI) == (1, 0, 0, nomes_da_ocupacao.VIGENTE)
        assert revisao.ultima_da_chamada(convocacao).motivo == "Nem o primeiro valia."


class TestAOutraChamadaMaisNova:
    """A reaberta não fica atrás da chamada de outra lista que se encerrou sem incluir."""

    def _reabrir(self, curso, gestor):
        """Ausente na PPI, indeferida na ampla, e a PPI reaberta."""
        curso.vagar_a_ampla()
        desfecho = dar_por_ausente(curso, LISTA_PPI, curso.pessoa, chave="212-m")
        na_ampla = curso.chamar(AMPLA, curso.pessoa, chave="212-m-2", justifica_precedencia=True)
        curso.publicar(na_ampla)
        curso.desfechar(na_ampla["id"], nomes.INDEFERIMENTO, chave="212-m-3")
        assert self._na_tela_dela(curso) == na_ampla["id"]
        rever(gestor, desfecho, chave="212-m-4")
        return desfecho

    def _na_tela_dela(self, curso):
        inscricao = Inscricao.objects.get(id=curso.pessoa)
        return str(selectors.vigentes_por_inscricao([inscricao.id])[inscricao.id].id)

    def _aptas(self, curso):
        return {p.inscricao_id: p for p in conjunto.aptos(curso.edital, definicao=None)}

    def test_o_portal_o_setor_e_a_matricula_leem_a_reaberta(self, curso, gestor):
        desfecho = self._reabrir(curso, gestor)
        assert self._na_tela_dela(curso) == str(desfecho.convocacao_id)
        assert curso.pessoa not in self._aptas(curso)

        curso.desfechar(desfecho.convocacao_id, nomes.ACEITE, chave="212-m-5")

        assert curso.pessoa in curso.ocupando(LISTA_PPI)
        assert self._na_tela_dela(curso) == str(desfecho.convocacao_id)
        assert self._aptas(curso)[curso.pessoa].convocacao_id == str(desfecho.convocacao_id)
        assert curso.pessoa in dos_marcos(curso.edital)[0]

        # Corrigir depois o fundamento do indeferimento da ampla não decide nada sobre ela.
        na_ampla = Convocacao.objects.get(inscricao_id=curso.pessoa, lista_id=None)
        curso.desfechar(
            na_ampla.id, nomes.INDEFERIMENTO, chave="212-m-6", motivo="O texto citava outro item."
        )
        assert curso.pessoa in self._aptas(curso)
        assert self._na_tela_dela(curso) == str(desfecho.convocacao_id)

    def test_o_aceite_que_a_revisao_devolve_tambem_vale(self, curso, gestor):
        """Registrado antes do indeferimento da outra lista, ele volta a valer depois dele."""
        curso.vagar_a_ampla()
        ato = curso.chamar(LISTA_PPI, curso.pessoa, chave="212-w")
        curso.publicar(ato)
        curso.desfechar(ato["id"], nomes.ACEITE, chave="212-w-2")
        ausente = curso.desfechar(
            ato["id"], nomes.NAO_ATENDIMENTO, chave="212-w-3", motivo="Sumiu.", outros_canais=True
        )
        na_ampla = curso.chamar(AMPLA, curso.pessoa, chave="212-w-4", justifica_precedencia=True)
        curso.publicar(na_ampla)
        curso.desfechar(na_ampla["id"], nomes.INDEFERIMENTO, chave="212-w-5")

        rever(gestor, DesfechoDaConvocacao.objects.get(id=ausente["id"]))

        assert self._na_tela_dela(curso) == ato["id"]
        assert self._aptas(curso)[curso.pessoa].convocacao_id == ato["id"]


class TestAsRecusas:
    def test_chamada_por_outra_lista_nao_fica_com_duas_abertas(self, curso, gestor):
        """223: em aberto ou aceita na outra, a revisão para."""
        curso.vagar_a_ampla()
        desfecho = dar_por_ausente(curso, LISTA_PPI, curso.pessoa, chave="212-o")
        na_ampla = curso.chamar(AMPLA, curso.pessoa, chave="212-o-2", justifica_precedencia=True)

        negada = recusa(rever, gestor, desfecho, ciencia_da_vaga=True)
        assert negada.code == nomes.CHAMADA_EM_OUTRO_RECORTE
        assert "convocação em aberto pela lista Ampla concorrência" in negada.detail
        curso.desfechar(na_ampla["id"], nomes.ACEITE, chave="212-o-aceite")
        negada = recusa(rever, gestor, desfecho, chave="212-o-3", ciencia_da_vaga=True)
        assert "aceite pela lista Ampla concorrência" in negada.detail
        # Encerrada a outra sem ela, a revisão volta a caber.
        curso.desfechar(
            na_ampla["id"], nomes.INDEFERIMENTO, chave="212-o-fora", motivo="Documento."
        )
        rever(gestor, desfecho, chave="212-o-4", ciencia_da_vaga=True)
        abertas = [
            c
            for c in selectors.vigentes(Convocacao.objects.filter(inscricao_id=curso.pessoa))
            if selectors.desfecho_de(c) is None
        ]
        assert [c.id for c in abertas] == [desfecho.convocacao_id]

    def test_quem_desistiu_ou_renunciou_depois_nao_volta(self, curso, gestor):
        curso.vagar_a_ampla()
        desfecho = dar_por_ausente(curso, LISTA_PPI, curso.pessoa, chave="212-r")
        na_ampla = curso.chamar(AMPLA, curso.pessoa, chave="212-r-2", justifica_precedencia=True)
        curso.publicar(na_ampla)
        renuncia = renuncia_de(curso.pessoa)

        assert recusa(rever, gestor, desfecho).code == nomes.DESISTENCIA_NO_PERFIL
        registrar_a_renuncia(gestor, renuncia)
        assert recusa(rever, gestor, desfecho, chave="2").code == nomes.DESISTENCIA_NO_PERFIL

    @pytest.mark.parametrize("especie", [nomes.INDEFERIMENTO, nomes.ACEITE])
    def test_so_o_nao_atendimento(self, curso, gestor, especie):
        ato = curso.chamar(LISTA_PPI, curso.pessoa, chave="212-i")
        declarado = curso.desfechar(ato["id"], especie, chave="212-i-2")
        desfecho = DesfechoDaConvocacao.objects.get(id=declarado["id"])

        assert recusa(rever, gestor, desfecho).code == nomes.REVISAO_SO_DO_NAO_ATENDIMENTO
        assert recusa(confirmar, gestor, desfecho).code == nomes.REVISAO_SO_DO_NAO_ATENDIMENTO

    def test_uma_vez_so_e_nunca_o_que_outro_ja_substituiu(self, curso, gestor):
        desfecho = dar_por_ausente(curso, LISTA_PPI, curso.pessoa, chave="212-u")
        rever(gestor, desfecho)
        assert recusa(rever, gestor, desfecho, chave="2").code == nomes.NAO_ATENDIMENTO_JA_REVISTO
        assert recusa(confirmar, gestor, desfecho).code == nomes.NAO_ATENDIMENTO_JA_REVISTO
        # A mesma chave devolve o que já se fez, sem segundo ato.
        rever(gestor, desfecho)
        assert RevisaoDoNaoAtendimento.objects.count() == 1

    def test_o_sucedido_por_outro_desfecho_nao_se_reve(self, curso, gestor):
        desfecho = dar_por_ausente(curso, LISTA_PPI, curso.pessoa, chave="212-v")
        curso.desfechar(
            desfecho.convocacao_id, nomes.INDEFERIMENTO, chave="212-v-2", motivo="Faltou."
        )
        assert recusa(rever, gestor, desfecho).code == nomes.NAO_ATENDIMENTO_SUPERADO

    def test_processo_encerrado_e_edital_cancelado(self, curso, gestor):
        desfecho = dar_por_ausente(curso, LISTA_PPI, curso.pessoa, chave="212-p")
        Edital.objects.filter(id=curso.edital.id).update(status="CANCELADO")
        assert recusa(rever, gestor, desfecho).code == "invalid_state"
        # O encerramento do Edital não: a convocação continua por toda a validade.
        Edital.objects.filter(id=curso.edital.id).update(status="ENCERRADO")
        assert revisao.impedimento(DesfechoDaConvocacao.objects.get(id=desfecho.id)) is None
        encerrar_o_processo(curso.edital)
        with pytest.raises(DomainError):
            rever(gestor, desfecho, chave="2")
        assert not RevisaoDoNaoAtendimento.objects.exists()

    def test_sem_hipotese_sem_motivo_e_sem_resposta(self, curso, gestor):
        desfecho = dar_por_ausente(curso, LISTA_PPI, curso.pessoa, chave="212-h")

        assert recusa(rever, gestor, desfecho, hipotese="").code == nomes.HIPOTESE_INVALIDA
        negada = recusa(rever, gestor, desfecho, hipotese="RESPONDEU", chave="2")
        assert negada.code == nomes.HIPOTESE_INVALIDA
        assert "não registra resposta" in negada.detail
        assert recusa(rever, gestor, desfecho, motivo=" ", chave="3").campo == "motivo"

    def test_quem_nao_gere_a_comissao_recebe_inexistente(self, curso, sem_nada):
        desfecho = dar_por_ausente(curso, LISTA_PPI, curso.pessoa, chave="212-x")
        de_outra_unidade = ator_institucional("gina", "comissao:gerir", escopo="outro")

        for ator in (sem_nada, de_outra_unidade):
            assert recusa(rever, ator, desfecho).status == 404
            assert recusa(confirmar, ator, desfecho).status == 404


class TestAConfirmacao:
    def test_guarda_o_motivo_e_nao_muda_a_vaga(self, curso, gestor):
        """FR-11621."""
        desfecho = dar_por_ausente(curso, LISTA_PPI, curso.pessoa, chave="212-k")
        antes = curso.retrato()

        confirmar(gestor, desfecho)

        assert curso.retrato() == antes
        [revisto] = RevisaoDoNaoAtendimento.objects.all()
        assert (revisto.decisao, revisto.efeito) == ("CONFIRMADO", None)
        assert recusa(confirmar, gestor, desfecho, chave="2").code == (
            nomes.NAO_ATENDIMENTO_JA_REVISTO
        )
        # Confirmado, um fato novo ainda pode tirar o efeito dele.
        rever(gestor, desfecho)
        assert selectors.desfecho_de(Convocacao.objects.get(id=desfecho.convocacao_id)) is None


class TestQuemTinhaRespondido:
    def test_da_entrega_ao_aceite_sem_sair_do_sistema(
        self, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos
    ):
        """SC-5400: o caso da auditoria, e a trilha do que se leu (FR-11606)."""
        from types import SimpleNamespace

        fx = SimpleNamespace(
            gestor=gestor,
            api_client=api_client,
            manager_headers=manager_headers,
            process_payload=process_payload,
        )
        cenario = certame(fx, prefixo="212-doc", documentos=documentos_do_bolsista())
        edital = cenario[0]
        pessoa, convocacao = convocar_a_primeira(cenario, gestor, letra="212")
        apresentar(pessoa, convocacao, FICHA)
        desfecho = como_antes_da_211(edital, gestor, convocacao)
        with pytest.raises(DomainError):
            conferir(gestor, convocacao, FICHA, "CONFORME", chave="212-cedo")

        rever(gestor, desfecho, hipotese="RESPONDEU")
        conferir(gestor, convocacao, FICHA, "CONFORME", chave="212-confere")
        from tests.fixtures.documentos_da_convocacao import desfechar

        desfechar(edital, gestor, convocacao, nomes.ACEITE, "212-aceita")

        assert selectors.desfecho_de(Convocacao.objects.get(id=convocacao.id)).especie == (
            nomes.ACEITE
        )
        [trilha] = RegistroAuditoria.objects.filter(operation=revisao.TORNAR_SEM_EFEITO)
        assert trilha.actor_subject == gestor.subject
        for parte in ("A pessoa tinha respondido", str(desfecho.id), "ENVIOU"):
            assert parte in trilha.reason


def test_a_reaberta_fica_fora_do_lote_ate_a_correcao(
    gestor, api_client, manager_headers, process_payload, raiz_de_arquivos
):
    """Quem reabriu decide uma a uma: o gesto em conjunto repetiria, no clique seguinte, o erro."""
    from types import SimpleNamespace

    fx = SimpleNamespace(
        gestor=gestor,
        api_client=api_client,
        manager_headers=manager_headers,
        process_payload=process_payload,
    )
    cenario = certame(fx, prefixo="212-lote", documentos=documentos_do_bolsista())
    edital = cenario[0]
    _, convocacao = convocar_a_primeira(cenario, gestor, letra="212l")
    with vencida():
        antiga = previa(edital)["assinatura"]
        gesto(edital, gestor, antiga)
        rever(gestor, DesfechoDaConvocacao.objects.get())

        lida = previa(edital)

        assert lida["linhas"] == []
        assert [x["convocacao"].id for x in lida["individuais"]] == [convocacao.id]
        assert lida["fora"]["reaberta"] == 1
        # Nem a aba aberta antes da revisão a alcança.
        with pytest.raises(DomainError):
            gesto(edital, gestor, antiga, chave="aba-antiga")
        assert DesfechoDaConvocacao.objects.count() == 1

        # Corrigida, é outra convocação, com prazo próprio: volta ao caminho de todas.
        nova = praticar(
            edital,
            gestor,
            convocacao.inscricao_id,
            idempotency_key="212-lote-corrige",
            motivo="Prazo novo.",
            vencimento=timezone.now() + timedelta(days=3),
        )
        comunicar(edital, gestor, Convocacao.objects.get(id=nova["id"]), chave="212-lote-com")
        depois = timezone.now() + timedelta(days=5)
    with mock.patch("django.utils.timezone.now", return_value=depois):
        assert [str(x["convocacao"].id) for x in previa(edital)["linhas"]] == [nova["id"]]


@pytest.mark.django_db(transaction=True)
@pytest.mark.skipif(connection.vendor != "postgresql", reason="a trava é do PostgreSQL")
def test_rever_e_chamar_a_suplente_ao_mesmo_tempo(curso, gestor):
    """Quem chega segundo lê o que o primeiro fez: nunca duas pessoas para a vaga sem ciência."""
    desfecho = dar_por_ausente(curso, LISTA_PPI, curso.pessoa, chave="212-z")
    proxima = next(i for i in curso.fila(LISTA_PPI) if i != curso.pessoa)

    revista, chamada = _ao_mesmo_tempo(
        lambda: rever(gestor, desfecho),
        lambda: curso.chamar(LISTA_PPI, proxima, chave="212-z-2", justifica_precedencia=True),
    )

    assert sorted([revista == "ok", chamada == "ok"]) == [False, True]
    if revista == "ok":
        assert chamada == nomes.SEM_DEFICIT
    else:
        assert revista == nomes.CIENCIA_DA_VAGA_OBRIGATORIA
    assert a_mais(curso, LISTA_PPI) == 0
