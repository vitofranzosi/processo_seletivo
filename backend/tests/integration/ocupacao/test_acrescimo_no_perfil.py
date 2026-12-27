"""O acréscimo de vagas num Perfil com modalidades, pela sequência de convocação (184).

O cenário é o do Edital de bolsista: **zero vaga publicada em todo recorte**, cadastro de reserva
ilimitado, ampla + PPI + PcD, seis inscritos — os dois primeiros PPI, o terceiro PcD —, ordem por
sorteio em cada recorte e todos habilitados. A ordem vem do sorteio, e não se escolhe quem cai onde:
os testes leem a ordem e montam o caso a partir dela.
"""

import datetime

import pytest
from django.utils import timezone

from processo_seletivo.convocacao.application import selectors as convocacao
from processo_seletivo.convocacao.application.convocar import convocar as praticar
from processo_seletivo.convocacao.application.desfechar import desfechar as registrar_desfecho
from processo_seletivo.convocacao.domain import nomes as nomes_da_convocacao
from processo_seletivo.ocupacao.application import acrescimo_do_perfil as perfil
from processo_seletivo.ocupacao.application import destinacao, selectors, sequencia
from processo_seletivo.ocupacao.domain import nomes
from processo_seletivo.ocupacao.domain.apuracao import chave_da_inscricao
from processo_seletivo.ocupacao.models import (
    AcrescimoDeVagas,
    ApuracaoDeOcupacao,
    MovimentoDeVaga,
    SequenciaDeConvocacao,
)
from processo_seletivo.shared.api.problems import DomainError
from tests.fixtures.bolsista import RECORTES, apurar, montar_bolsista
from tests.fixtures.edital import PROFILE_ID
from tests.fixtures.ocupacao_sorteada import certame_sorteado_com_quadro
from tests.fixtures.sorteio import LISTA_PCD, LISTA_PPI, MARCO
from tests.integration.ocupacao.test_concomitancia import habilitar

pytestmark = pytest.mark.django_db(transaction=True)

ORIGEM = "Demanda da Administração, Memorando 12/2026"
FUNDAMENTO = "Bolsa disponível no curso"


@pytest.fixture
def bolsista(db, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    return montar_bolsista(gestor, api_client, manager_headers, process_payload)


def transcrever(certame, gestor, *codigos, regra=nomes.ENCERRA, chave="184-seq", **extra):
    texto = "\n".join(codigos)
    previa = sequencia.previa_da_transcricao(
        edital=certame["edital"], perfil_id=PROFILE_ID, texto=texto, regra_de_fim=regra
    )
    return sequencia.transcrever_sequencia(
        actor=gestor,
        processo_id=certame["processo"].id,
        edital_id=certame["edital"].id,
        perfil_id=PROFILE_ID,
        marco_id=MARCO,
        texto=texto,
        regra_de_fim=regra,
        fundamento=extra.pop("fundamento", "Item 10.5 do Edital"),
        leitura_confirmada=previa["assinatura"],
        idempotency_key=chave,
        correlation_id="teste-184",
        **extra,
    )


def previa(certame, quantidade, **extra):
    return perfil.previa_do_acrescimo_no_perfil(
        edital=certame["edital"],
        perfil_id=PROFILE_ID,
        marco_id=MARCO,
        quantidade=quantidade,
        chamadas_do_perfil=convocacao.chamadas_do_perfil,
        **extra,
    )


def acrescentar(certame, gestor, quantidade, *, chave, leitura=None, **extra):
    leitura = leitura if leitura is not None else previa(certame, quantidade, **extra)["assinatura"]
    return perfil.acrescentar_vagas_no_perfil(
        actor=gestor,
        processo_id=certame["processo"].id,
        edital_id=certame["edital"].id,
        perfil_id=PROFILE_ID,
        marco_id=MARCO,
        quantidade=quantidade,
        origem=ORIGEM,
        fundamento=FUNDAMENTO,
        chamadas_do_perfil=convocacao.chamadas_do_perfil,
        leitura_confirmada=leitura,
        idempotency_key=chave,
        correlation_id="teste-184",
        **extra,
    )


def desfazer(certame, gestor, lote, quantidade, *, chave, motivo="Registrado em dobro"):
    leitura = perfil.previa_do_desfazimento_do_lote(
        edital=certame["edital"],
        lote=lote,
        quantidade=quantidade,
        pessoas_chamadas=convocacao.pessoas_chamadas,
        chamadas_do_perfil=convocacao.chamadas_do_perfil,
    )["assinatura"]
    return perfil.desfazer_lote(
        actor=gestor,
        processo_id=certame["processo"].id,
        edital_id=certame["edital"].id,
        lote=lote,
        quantidade=quantidade,
        motivo=motivo,
        pessoas_chamadas=convocacao.pessoas_chamadas,
        chamadas_do_perfil=convocacao.chamadas_do_perfil,
        leitura_confirmada=leitura,
        idempotency_key=chave,
        correlation_id="teste-184",
    )


def efetivas(certame, lista):
    vigente = selectors.apuracao_vigente(
        edital=certame["edital"], perfil_id=PROFILE_ID, marco_id=MARCO, lista_id=lista
    )
    return vigente.efetivas


def ordem(certame, lista):
    progrediram, _, _ = selectors.progrediram_em_ordem(
        edital=certame["edital"], perfil_id=PROFILE_ID, marco_id=MARCO, lista_id=lista
    )
    return [chave_da_inscricao(i) for i in progrediram]


def ocupando(certame, lista):
    return {
        chave_da_inscricao(i)
        for i in convocacao.contexto_do_recorte(
            edital=certame["edital"], perfil_id=PROFILE_ID, marco_id=MARCO, lista_id=lista
        )["ocupando"]
    }


def chamar(certame, gestor, lista, inscricao, *, chave):
    return praticar(
        actor=gestor,
        processo_id=certame["processo"].id,
        edital_id=certame["edital"].id,
        perfil_id=PROFILE_ID,
        marco_id=MARCO,
        lista_id=lista,
        inscricao_id=inscricao,
        fundamento="Convocação pela sequência do item 10.5.",
        idempotency_key=chave,
        correlation_id="teste-184",
    )


def desfechar(certame, gestor, convocacao_id, especie, *, chave):
    return registrar_desfecho(
        actor=gestor,
        processo_id=certame["processo"].id,
        convocacao_id=convocacao_id,
        especie=especie,
        fundamento="Manifestação da pessoa convocada, registrada em processo.",
        idempotency_key=chave,
        correlation_id="teste-184",
        # O Edital destes casos nada pede pelo sistema (211, FR-11522).
        outros_canais=True,
    )


class TestATranscricao:
    def test_registra_a_sequencia_com_os_codigos_deste_perfil(self, bolsista, gestor):
        transcrever(bolsista, gestor, "1ª AC", "2ª PCD", "AMPLA", "PPI", "ac")

        vigente = sequencia.sequencia_vigente(edital=bolsista["edital"], perfil_id=PROFILE_ID)
        assert vigente.posicoes == ["", LISTA_PCD, "", LISTA_PPI, ""]
        leitura = sequencia.leitura_da_sequencia(
            edital=bolsista["edital"], perfil_id=PROFILE_ID, marco_id=MARCO
        )
        assert leitura["proxima"] == 1
        assert [p["rotulo"] for p in leitura["posicoes"]][:2] == [
            "Ampla concorrência",
            "Pessoas com deficiência",
        ]

    def test_codigo_que_o_quadro_nao_tem_e_recusado_sem_importar_outra_tabela(
        self, bolsista, gestor
    ):
        """Conferência 3: o subgrupo do 140/2025 não se transcreve num quadro de uma PPI só."""
        with pytest.raises(DomainError) as recusa:
            transcrever(bolsista, gestor, "AC", "PPIQ (Indígenas)")

        assert recusa.value.code == nomes.POSICAO_FORA_DO_QUADRO
        assert "AC" in recusa.value.detail and "PPI" in recusa.value.detail
        assert SequenciaDeConvocacao.objects.count() == 0

    @pytest.mark.parametrize(
        ("extra", "codigo"),
        [
            ({"fundamento": ""}, nomes.FUNDAMENTO_OBRIGATORIO),
            ({"regra": ""}, nomes.REGRA_DE_FIM_OBRIGATORIA),
            ({"reversao_transcrita_": "QUALQUER"}, nomes.REVERSAO_INVALIDA),
        ],
    )
    def test_as_recusas_da_transcricao(self, bolsista, gestor, extra, codigo):
        with pytest.raises(DomainError) as recusa:
            transcrever(bolsista, gestor, "AC", "PPI", **extra)

        assert recusa.value.code == codigo

    def test_segunda_sequencia_so_por_substituicao_que_preserva_as_consumidas(
        self, bolsista, gestor
    ):
        transcrever(bolsista, gestor, "AC", "PCD", "AC", "PPI")
        acrescentar(bolsista, gestor, 2, chave="184-dois")
        vigente = sequencia.sequencia_vigente(edital=bolsista["edital"], perfil_id=PROFILE_ID)

        with pytest.raises(DomainError) as sem_citar:
            transcrever(bolsista, gestor, "AC", "PCD", chave="184-seq-2")
        assert sem_citar.value.code == nomes.SEQUENCIA_VIGENTE_EXISTENTE

        with pytest.raises(DomainError) as altera:
            transcrever(
                bolsista,
                gestor,
                "AC",
                "PPI",
                chave="184-seq-3",
                substitui_id=vigente.id,
                motivo="Errata",
            )
        assert altera.value.code == nomes.SUBSTITUICAO_ALTERA_CONSUMIDAS

        transcrever(
            bolsista,
            gestor,
            "AC",
            "PCD",
            "PPI",
            "PPI",
            chave="184-seq-4",
            substitui_id=vigente.id,
            motivo="Erro de digitação na 3ª posição",
        )
        nova = sequencia.sequencia_vigente(edital=bolsista["edital"], perfil_id=PROFILE_ID)
        assert nova.substitui_id == vigente.id

    def test_perfil_so_com_a_linha_geral_continua_na_097(self, cenario_reserva, gestor):
        edital, _, _ = cenario_reserva
        texto = "AC"
        leitura = sequencia.previa_da_transcricao(
            edital=edital, perfil_id=PROFILE_ID, texto=texto, regra_de_fim=nomes.ENCERRA
        )["assinatura"]

        with pytest.raises(DomainError) as recusa:
            sequencia.transcrever_sequencia(
                actor=gestor,
                processo_id=edital.processo_id,
                edital_id=edital.id,
                perfil_id=PROFILE_ID,
                marco_id=MARCO,
                texto=texto,
                regra_de_fim=nomes.ENCERRA,
                fundamento="Item 7",
                leitura_confirmada=leitura,
                idempotency_key="184-geral",
                correlation_id="teste-184",
            )

        assert recusa.value.code == nomes.SEQUENCIA_SEM_MODALIDADE

    def test_quem_nao_gere_a_comissao_nao_transcreve(self, bolsista):
        from tests.conftest import ator_institucional

        with pytest.raises(DomainError) as recusa:
            transcrever(bolsista, ator_institucional("estranho"), "AC", "PPI")

        assert recusa.value.status == 404
        assert SequenciaDeConvocacao.objects.count() == 0


class TestOAcrescimo:
    def test_sem_sequencia_a_confirmacao_e_recusada(self, bolsista, gestor):
        """CA-15: o sistema não escolhe recorte."""
        assert previa(bolsista, 1)["recusa"][0] == nomes.SEQUENCIA_AUSENTE

        with pytest.raises(DomainError) as recusa:
            acrescentar(bolsista, gestor, 1, chave="184-sem", leitura="")

        assert recusa.value.code == nomes.SEQUENCIA_AUSENTE
        assert AcrescimoDeVagas.objects.count() == 0

    def test_cinco_vagas_vao_aos_recortes_da_sequencia(self, bolsista, gestor):
        transcrever(bolsista, gestor, "AC", "PCD", "AC", "PPI", "AC", regra=nomes.RECOMECA)

        declarado = acrescentar(bolsista, gestor, 5, chave="184-cinco")

        assert declarado["posicoes"] == [1, 2, 3, 4, 5]
        assert [efetivas(bolsista, lista) for lista in RECORTES] == [3, 1, 1]
        assert {r["apuracaoPendente"] for r in declarado["recortes"]} == {None}
        assert AcrescimoDeVagas.objects.filter(lote=declarado["lote"]).count() == 3

    def test_um_e_depois_quatro_da_o_mesmo_que_cinco(self, bolsista, gestor):
        """SC-3001, entre históricos equivalentes: sem desfazimento entre os dois."""
        transcrever(bolsista, gestor, "AC", "PCD", "AC", "PPI", "AC", regra=nomes.RECOMECA)

        acrescentar(bolsista, gestor, 1, chave="184-um")
        segundo = acrescentar(bolsista, gestor, 4, chave="184-quatro")

        assert segundo["posicoes"] == [2, 3, 4, 5]
        assert [efetivas(bolsista, lista) for lista in RECORTES] == [3, 1, 1]

    def test_a_sequencia_que_encerra_recusa_alem_da_ultima(self, bolsista, gestor):
        transcrever(bolsista, gestor, "AC", "PPI")
        acrescentar(bolsista, gestor, 1, chave="184-um")

        with pytest.raises(DomainError) as recusa:
            acrescentar(bolsista, gestor, 2, chave="184-dois", leitura="")

        assert recusa.value.code == nomes.SEQUENCIA_ESGOTADA
        assert "1" in recusa.value.detail

    def test_a_confirmacao_repetida_nao_consome_duas_vezes(self, bolsista, gestor):
        transcrever(bolsista, gestor, "AC", "PCD", "AC", regra=nomes.RECOMECA)
        leitura = previa(bolsista, 2)["assinatura"]

        primeiro = acrescentar(bolsista, gestor, 2, chave="184-repete", leitura=leitura)
        segundo = acrescentar(bolsista, gestor, 2, chave="184-repete", leitura=leitura)

        assert primeiro == segundo
        assert AcrescimoDeVagas.objects.count() == 2

    def test_a_previa_vencida_e_recusada_sem_gravar(self, bolsista, gestor):
        """Dois acréscimos sobre a mesma prévia: o segundo é recusado e reapresentado."""
        transcrever(bolsista, gestor, "AC", "PCD", "AC", regra=nomes.RECOMECA)
        leitura = previa(bolsista, 1)["assinatura"]
        acrescentar(bolsista, gestor, 1, chave="184-a", leitura=leitura)

        with pytest.raises(DomainError) as recusa:
            acrescentar(bolsista, gestor, 1, chave="184-b", leitura=leitura)

        assert recusa.value.code == nomes.LEITURA_DO_RECORTE_MUDOU
        assert AcrescimoDeVagas.objects.count() == 1

    def test_a_desistencia_devolve_a_vaga_ao_recorte_sem_consumir_posicao(self, bolsista, gestor):
        """FR-8610: a vaga devolvida por desfecho não é vaga nova."""
        transcrever(bolsista, gestor, "PPI", "AC", "AC", regra=nomes.RECOMECA)
        acrescentar(bolsista, gestor, 1, chave="184-ppi")
        primeira, segunda = ordem(bolsista, LISTA_PPI)[:2]
        chamada = chamar(bolsista, gestor, LISTA_PPI, primeira, chave="184-chama")

        desfechar(
            bolsista,
            gestor,
            chamada["id"],
            nomes_da_convocacao.DESISTENCIA_EXPRESSA,
            chave="184-desiste",
        )

        leitura = sequencia.leitura_da_sequencia(
            edital=bolsista["edital"], perfil_id=PROFILE_ID, marco_id=MARCO
        )
        assert leitura["consumidas"] == 1 and leitura["proxima"] == 2
        suplente = chamar(bolsista, gestor, LISTA_PPI, segunda, chave="184-suplente")
        assert suplente["id"], "o seguinte da PPI é chamado sem novo acréscimo"


class TestAConcorrenciaConcomitante:
    """FR-8613: a cotista que vira titular da ampla pela vaga acrescida sai da reservada."""

    def _caso(self, bolsista, gestor):
        transcrever(bolsista, gestor, "PPI", "PCD", *(["AC"] * 6))
        acrescentar(bolsista, gestor, 1, chave="184-ppi")
        cotista = ordem(bolsista, LISTA_PPI)[0]
        posicao_na_ampla = ordem(bolsista, None).index(cotista) + 1
        return cotista, posicao_na_ampla

    def test_antes_de_qualquer_chamada_ela_passa_a_ampla_e_a_ppi_chama_a_seguinte(
        self, bolsista, gestor
    ):
        cotista, posicao = self._caso(bolsista, gestor)
        assert ocupando(bolsista, LISTA_PPI) == {cotista}
        acrescentar(bolsista, gestor, 1, chave="184-pcd")

        declarado = acrescentar(bolsista, gestor, posicao, chave="184-ampla")

        pela_ampla = ocupando(bolsista, None)
        assert cotista in pela_ampla
        assert cotista not in ocupando(bolsista, LISTA_PPI)
        # A vaga da PPI vai à próxima autodeclarada que **não** ocupa pela ampla — ou a ninguém,
        # quando todas ocupam por lá. A ordem é do sorteio, e o esperado sai dela.
        seguintes = [p for p in ordem(bolsista, LISTA_PPI) if p not in pela_ampla]
        assert ocupando(bolsista, LISTA_PPI) == set(seguintes[:1])
        assert not pela_ampla & ocupando(bolsista, LISTA_PPI), "ninguém ocupa duas vagas"
        ppi = selectors.apuracao_vigente(
            edital=bolsista["edital"], perfil_id=PROFILE_ID, marco_id=MARCO, lista_id=LISTA_PPI
        )
        assert ppi.universo["acrescimosDaAmplaLidos"]
        assert selectors.causas_de_obsolescencia(ppi) == []
        assert any(r["listaId"] == LISTA_PPI for r in declarado["recortes"])

    def test_a_vaga_publicada_sem_acrescimo_da_o_numero_de_antes(
        self, db, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos
    ):
        """Regressão: sem vaga acrescida, a concomitância é a da `016`, número por número."""
        from tests.integration.ocupacao.test_concomitancia import apurar as apurar_016
        from tests.integration.ocupacao.test_concomitancia import emitir_cortes as cortes_016

        certame = certame_sorteado_com_quadro(
            gestor,
            api_client,
            manager_headers,
            process_payload,
            prefixo="184-reg",
            com_corte=True,
            quantos=4,
            geral=4,
        )
        cortes_016(certame, gestor)
        habilitar(certame, [certame["cotista_ppi"]])

        ampla = apurar_016(certame, gestor, chave="184-reg-ampla")
        cota = apurar_016(certame, gestor, lista_id=LISTA_PPI, chave="184-reg-ppi")

        assert (ampla["efetivas"], ampla["ocupadas"]) == (4, 1)
        assert (cota["efetivas"], cota["ocupadas"]) == (1, 0)
        assert cota["universo"]["acrescimosDaAmplaLidos"] == []

    def test_acrescimo_na_ampla_torna_a_reservada_obsoleta(self, bolsista, gestor):
        _, posicao = self._caso(bolsista, gestor)
        ppi = selectors.apuracao_vigente(
            edital=bolsista["edital"], perfil_id=PROFILE_ID, marco_id=MARCO, lista_id=LISTA_PPI
        )
        from processo_seletivo.publicacoes.application.selectors import effective_version

        AcrescimoDeVagas.objects.create(
            edital=bolsista["edital"],
            perfil_id=PROFILE_ID,
            marco_id=MARCO,
            lista_id=None,
            especie=nomes.ACRESCIMO,
            quantidade=1,
            origem=ORIGEM,
            fundamento=FUNDAMENTO,
            versao=effective_version(edital_id=bolsista["edital"].id),
            registrado_por="teste",
            registrado_em=timezone.now(),
        )

        assert nomes.CAUSA_ACRESCIMO_POSTERIOR in {
            c["causa"] for c in selectors.causas_de_obsolescencia(ppi)
        }


class TestAPrevalenciaPendente:
    """FR-8632, D-007: o ato que faria titular de um recorte quem já tem chamada noutro."""

    def _chamada_na_ppi(self, bolsista, gestor):
        transcrever(bolsista, gestor, "PPI", "PCD", *(["AC"] * 6))
        acrescentar(bolsista, gestor, 1, chave="184-ppi")
        cotista = ordem(bolsista, LISTA_PPI)[0]
        chamada = chamar(bolsista, gestor, LISTA_PPI, cotista, chave="184-chama-ppi")
        posicao = ordem(bolsista, None).index(cotista) + 1
        return cotista, chamada, posicao

    def test_com_chamada_pendente_a_confirmacao_e_recusada_e_nomeia_a_pessoa(
        self, bolsista, gestor
    ):
        cotista, _, _ = self._chamada_na_ppi(bolsista, gestor)
        acrescentar(bolsista, gestor, 1, chave="184-pcd")
        posicao = ordem(bolsista, None).index(cotista) + 1
        antes = AcrescimoDeVagas.objects.count()

        conferencia = previa(bolsista, posicao)

        assert conferencia["recusa"][0] == nomes.PREVALENCIA_PENDENTE
        [conflito] = conferencia["conflitos"]
        assert conflito["inscricao"] == cotista
        assert (conflito["recorte"], conflito["chamadaEm"]) == ("", LISTA_PPI)
        assert conflito["estado"] == "pendente"
        with pytest.raises(DomainError) as recusa:
            acrescentar(bolsista, gestor, posicao, chave="184-ampla", leitura="")
        assert recusa.value.code == nomes.PREVALENCIA_PENDENTE
        assert AcrescimoDeVagas.objects.count() == antes

    def test_a_ocupacao_confirmada_e_dita_como_tal(self, bolsista, gestor):
        cotista, chamada, _ = self._chamada_na_ppi(bolsista, gestor)
        desfechar(bolsista, gestor, chamada["id"], nomes_da_convocacao.ACEITE, chave="184-aceite")
        acrescentar(bolsista, gestor, 1, chave="184-pcd")
        posicao = ordem(bolsista, None).index(cotista) + 1

        [conflito] = previa(bolsista, posicao)["conflitos"]

        assert conflito["estado"] == "confirmada"

    def test_acrescimo_sem_relacao_com_o_caso_segue(self, bolsista, gestor):
        """A 2ª posição vai à PcD, e a ampla não muda: ninguém entra em lugar nenhum por ela."""
        self._chamada_na_ppi(bolsista, gestor)

        declarado = acrescentar(bolsista, gestor, 1, chave="184-pcd")

        assert declarado["posicoes"] == [2]
        assert efetivas(bolsista, LISTA_PCD) == 1


class TestAFaltaDeCandidato:
    """FR-8611, D-009: a vaga destinada à PcD, que tem uma pessoa só."""

    def test_sem_reversao_a_segunda_vaga_fica_faltando_e_a_previa_cita_a_pendencia(
        self, bolsista, gestor
    ):
        transcrever(bolsista, gestor, "PCD", "PCD", "AC")

        conferencia = previa(bolsista, 2)
        acrescentar(bolsista, gestor, 2, chave="184-pcd")

        assert [v["falta"] for v in conferencia["vagas"]] == [False, True]
        assert conferencia["vagas"][1]["reversao"] is None
        apuracao = selectors.apuracao_vigente(
            edital=bolsista["edital"], perfil_id=PROFILE_ID, marco_id=MARCO, lista_id=LISTA_PCD
        )
        assert (apuracao.efetivas, apuracao.faltando) == (2, 1)
        assert MovimentoDeVaga.objects.count() == 0

    def test_com_reversao_transcrita_a_vaga_sai_pela_apuracao(self, bolsista, gestor):
        transcrever(
            bolsista, gestor, "PCD", "PCD", "AC", reversao_transcrita_=nomes.REVERSAO_POR_SALDO
        )

        conferencia = previa(bolsista, 2)
        declarado = acrescentar(bolsista, gestor, 2, chave="184-pcd")

        assert conferencia["vagas"][1]["reversaoTranscrita"] is True
        [pcd] = [r for r in declarado["recortes"] if r["listaId"] == LISTA_PCD]
        assert pcd["apuracaoPendente"]["codigo"] == "reversao_pela_apuracao"
        apurar(bolsista, gestor, LISTA_PCD, chave="184-cede", motivo="Reversão transcrita")
        assert MovimentoDeVaga.objects.count() == 1
        leitura = sequencia.leitura_da_sequencia(
            edital=bolsista["edital"], perfil_id=PROFILE_ID, marco_id=MARCO
        )
        assert leitura["consumidas"] == 2, "a reversão não devolve nem consome posição"

    @pytest.mark.parametrize("publicada", [True, False], ids=["publicada", "transcrita"])
    def test_com_reversao_por_esgotamento_a_vaga_sai_pela_destinacao(
        self,
        db,
        gestor,
        api_client,
        manager_headers,
        process_payload,
        raiz_de_arquivos,
        publicada,
    ):
        """A reversão por esgotamento, publicada (o modelo 6 da `201`; 89/2026, 7.6) ou transcrita.

        **A apuração não a cede mais** (155, FR-6315): a vaga sem candidato vai à ampla pelo ato
        próprio, que conhece as mesmas duas fontes. A posição que a destinou continua consumida —
        nem devolvida, nem outra tomada (FR-8611).
        """
        from tests.integration.ocupacao.test_condicao_do_esgotamento import definitivo

        certame = montar_bolsista(
            gestor,
            api_client,
            manager_headers,
            process_payload,
            reversao=nomes.REVERSAO_POR_ESGOTAMENTO if publicada else None,
        )
        transcrever(
            certame,
            gestor,
            "PCD",
            "PCD",
            "AC",
            **({} if publicada else {"reversao_transcrita_": nomes.REVERSAO_POR_ESGOTAMENTO}),
        )

        conferencia = previa(certame, 2)
        acrescentar(certame, gestor, 2, chave="184-pcd")

        assert [v["falta"] for v in conferencia["vagas"]] == [False, True]
        assert conferencia["vagas"][1]["reversao"] == nomes.REVERSAO_POR_ESGOTAMENTO
        assert conferencia["vagas"][1]["reversaoTranscrita"] is not publicada
        assert MovimentoDeVaga.objects.count() == 0
        recorte = {"perfil_id": PROFILE_ID, "marco_id": MARCO, "lista_id": LISTA_PCD}
        da_vaga = destinacao.previa_da_destinacao(
            edital=certame["edital"], **recorte, fatos_externos=definitivo()
        )
        destinacao.destinar_vaga(
            actor=gestor,
            processo_id=certame["processo"].id,
            edital_id=certame["edital"].id,
            **recorte,
            assinatura=da_vaga["assinatura"],
            fatos_externos=definitivo(),
            idempotency_key="184-destina",
            correlation_id="teste-184",
        )
        movimento = MovimentoDeVaga.objects.get()
        assert movimento.quantidade == 1
        if not publicada:
            assert "Item 10.5 do Edital" in movimento.fundamento
        leitura = sequencia.leitura_da_sequencia(
            edital=certame["edital"], perfil_id=PROFILE_ID, marco_id=MARCO
        )
        assert leitura["consumidas"] == 2, "a reversão não devolve nem consome posição"

        # A vaga já não está na PcD, e a recusa diz isso, em vez de "0 pessoa(s) chamada(s)".
        lote = AcrescimoDeVagas.objects.values_list("lote", flat=True).distinct().get()
        with pytest.raises(DomainError) as erro:
            desfazer(certame, gestor, lote, 2, chave="184-desfaz-destinada")
        assert erro.value.code == nomes.DESFAZIMENTO_COM_PESSOAS_CHAMADAS
        assert "já foi destinada à ampla concorrência" in erro.value.detail
        assert "Desfaça antes a destinação" in erro.value.detail


class TestODesfazimento:
    def test_desfazer_o_anterior_preserva_o_posterior_e_a_posicao_volta(self, bolsista, gestor):
        transcrever(bolsista, gestor, "AC", "PCD", "AC", "PPI", "AC", regra=nomes.RECOMECA)
        a = acrescentar(bolsista, gestor, 3, chave="184-a")
        acrescentar(bolsista, gestor, 2, chave="184-b")
        # O primeiro da ampla é titular dela em qualquer sorteio: é a chamada do acréscimo
        # posterior que o desfazimento do anterior não pode alcançar.
        chamada = chamar(bolsista, gestor, None, ordem(bolsista, None)[0], chave="184-chama")

        desfeito = desfazer(bolsista, gestor, a["lote"], 1, chave="184-desfaz")

        assert desfeito["posicoesDevolvidas"] == [3]
        assert [efetivas(bolsista, lista) for lista in RECORTES] == [2, 1, 1]
        from processo_seletivo.convocacao.models import Convocacao

        assert Convocacao.objects.filter(id=chamada["id"]).exists()
        novo = acrescentar(bolsista, gestor, 1, chave="184-c")
        assert novo["posicoes"] == [3]
        assert [efetivas(bolsista, lista) for lista in RECORTES] == [3, 1, 1]

    def test_o_desfazimento_que_tiraria_vaga_de_quem_foi_chamado_e_recusado(self, bolsista, gestor):
        transcrever(bolsista, gestor, "PPI", "AC", regra=nomes.RECOMECA)
        a = acrescentar(bolsista, gestor, 1, chave="184-a")
        chamar(bolsista, gestor, LISTA_PPI, ordem(bolsista, LISTA_PPI)[0], chave="184-chama")

        with pytest.raises(DomainError) as recusa:
            desfazer(bolsista, gestor, a["lote"], 1, chave="184-desfaz")

        assert recusa.value.code == nomes.DESFAZIMENTO_COM_PESSOAS_CHAMADAS
        assert "Pretos" in recusa.value.detail

    def test_a_linha_do_lote_nao_se_desfaz_pela_097(self, bolsista, gestor):
        from processo_seletivo.ocupacao.application import acrescimo

        transcrever(bolsista, gestor, "AC", "PPI")
        a = acrescentar(bolsista, gestor, 1, chave="184-a")
        linha = AcrescimoDeVagas.objects.get(lote=a["lote"])

        with pytest.raises(DomainError) as recusa:
            acrescimo.previa_do_desfazimento(
                edital=bolsista["edital"],
                acrescimo_id=linha.id,
                quantidade=1,
                pessoas_chamadas=convocacao.pessoas_chamadas,
            )

        assert recusa.value.code == nomes.ACRESCIMO_DO_PERFIL


class TestAHistoriaExterna:
    def test_declarada_a_convocacao_externa_o_acrescimo_novo_espera_a_historia(
        self, bolsista, gestor
    ):
        transcrever(bolsista, gestor, "AC", "PPI", "AC", convocacao_externa=True)

        with pytest.raises(DomainError) as recusa:
            acrescentar(bolsista, gestor, 1, chave="184-novo", leitura="")
        assert recusa.value.code == nomes.HISTORIA_EXTERNA_PENDENTE

        ontem = timezone.localdate() - datetime.timedelta(days=30)
        historico = acrescentar(bolsista, gestor, 2, chave="184-hist", fato_em=ontem)
        assert AcrescimoDeVagas.objects.get(lote=historico["lote"], lista_id=None).fato_em == ontem

        sequencia.registrar_historia(
            actor=gestor,
            processo_id=bolsista["processo"].id,
            edital_id=bolsista["edital"].id,
            perfil_id=PROFILE_ID,
            fundamento="Conferidas as publicações de 03 e 17/11 no site do Cefor",
            idempotency_key="184-historia",
            correlation_id="teste-184",
        )
        with pytest.raises(DomainError) as tarde:
            acrescentar(bolsista, gestor, 1, chave="184-tarde", fato_em=ontem, leitura="")
        assert tarde.value.code == nomes.HISTORIA_JA_REGISTRADA
        novo = acrescentar(bolsista, gestor, 1, chave="184-depois")
        assert novo["posicoes"] == [3]

    def test_fato_no_futuro_e_recusado(self, bolsista, gestor):
        transcrever(bolsista, gestor, "AC", "PPI", convocacao_externa=True)
        amanha = timezone.localdate() + datetime.timedelta(days=1)

        with pytest.raises(DomainError) as recusa:
            acrescentar(bolsista, gestor, 1, chave="184-futuro", fato_em=amanha, leitura="")

        assert recusa.value.code == nomes.FATO_NO_FUTURO


def test_o_orcamento_de_consulta_nao_cresce_com_os_acrescimos(bolsista, gestor):
    """SC-3005: a prévia lê os acréscimos do Perfil de uma vez."""
    from django.db import connection
    from django.test.utils import CaptureQueriesContext

    transcrever(bolsista, gestor, "AC", "PCD", "AC", "PPI", regra=nomes.RECOMECA)
    acrescentar(bolsista, gestor, 1, chave="184-1")
    with CaptureQueriesContext(connection) as poucos:
        previa(bolsista, 2)
    for indice in range(2, 8):
        acrescentar(bolsista, gestor, 1, chave=f"184-{indice}")
    with CaptureQueriesContext(connection) as muitos:
        previa(bolsista, 2)

    assert len(muitos.captured_queries) == len(poucos.captured_queries)
    assert ApuracaoDeOcupacao.objects.exists()


class TestAChamadaExterna:
    """FR-8624, conferência 2: data do ato, data do registro, documento e responsável."""

    def _externa(
        self, certame, gestor, lista, inscricao, *, dias, chave, vencimento_em=None, ato=None
    ):
        from processo_seletivo.convocacao.application.externa import registrar_chamada_externa
        from processo_seletivo.publicacoes.models_retificacao import VersaoConsolidada

        # **Entre a publicação e agora**: o Edital do teste nasce no próprio teste, e a chamada
        # anterior à publicação é recusada (`ato_antes_da_publicacao`). `dias` negativo é futuro.
        publicado = (
            VersaoConsolidada.objects.filter(edital=certame["edital"])
            .order_by("valid_from")
            .first()
            .valid_from
        )
        agora = timezone.now()

        def instante(offset):
            if offset < 0:
                return agora + datetime.timedelta(days=-offset)
            return publicado + (agora - publicado) * (1 - offset / 100)

        return registrar_chamada_externa(
            actor=gestor,
            processo_id=certame["processo"].id,
            edital_id=certame["edital"].id,
            perfil_id=PROFILE_ID,
            marco_id=MARCO,
            lista_id=lista,
            inscricao_id=inscricao,
            fundamento="Convocação publicada no site do Cefor, item 10.5 do Edital.",
            ato_em=ato or instante(dias),
            documento=f"Publicação no site do Cefor, {dias} dias atrás",
            vencimento=instante(vencimento_em) if vencimento_em is not None else None,
            idempotency_key=chave,
            correlation_id="teste-184",
        )

    def test_guarda_as_tres_datas_e_nao_envia_nada(self, bolsista, gestor, mailoutbox):
        from processo_seletivo.convocacao.models import (
            ComunicacaoEmitida,
            Convocacao,
            RegistroDeChamadaExterna,
        )

        transcrever(bolsista, gestor, "AC", "PPI", "AC", convocacao_externa=True)
        fato = timezone.localdate()
        acrescentar(bolsista, gestor, 1, chave="184-hist", fato_em=fato)
        primeira = ordem(bolsista, None)[0]

        declarado = self._externa(
            bolsista, gestor, None, primeira, dias=20, chave="184-ext", vencimento_em=15
        )

        convocada = Convocacao.objects.get(id=declarado["id"])
        registro = RegistroDeChamadaExterna.objects.get(convocacao=convocada)
        comunicacao = ComunicacaoEmitida.objects.get(convocacao=convocada)
        assert registro.ato_em < registro.registrado_em
        assert convocada.criado_em == registro.registrado_em
        assert comunicacao.enviado_em == registro.ato_em
        assert registro.registrado_por == gestor.subject
        assert declarado["externa"]["documento"].startswith("Publicação")
        assert mailoutbox == []
        desfechar(
            bolsista,
            gestor,
            declarado["id"],
            nomes_da_convocacao.NAO_ATENDIMENTO,
            chave="184-nao-atendeu",
        )

    def test_a_repeticao_nao_duplica(self, bolsista, gestor):
        from processo_seletivo.convocacao.models import Convocacao

        transcrever(bolsista, gestor, "AC", "PPI", convocacao_externa=True)
        fato = timezone.localdate()
        acrescentar(bolsista, gestor, 1, chave="184-hist", fato_em=fato)
        primeira = ordem(bolsista, None)[0]

        um = self._externa(bolsista, gestor, None, primeira, dias=20, chave="184-ext")
        ato = datetime.datetime.fromisoformat(um["externa"]["atoEm"])
        dois = self._externa(bolsista, gestor, None, primeira, dias=20, chave="184-ext", ato=ato)

        assert um == dois
        assert Convocacao.objects.count() == 1

    def test_quem_nao_gere_a_comissao_recebe_404_antes_da_conferencia(self, bolsista):
        """Achado da revisão: a conferência lia a publicação antes de autorizar."""
        from processo_seletivo.convocacao.application.externa import registrar_chamada_externa
        from tests.conftest import ator_institucional

        with pytest.raises(DomainError) as recusa:
            registrar_chamada_externa(
                actor=ator_institucional("estranho"),
                processo_id=bolsista["processo"].id,
                edital_id=bolsista["edital"].id,
                perfil_id=PROFILE_ID,
                marco_id=MARCO,
                inscricao_id=ordem(bolsista, None)[0],
                fundamento="Item 10.5",
                ato_em=timezone.now() - datetime.timedelta(days=3650),
                documento="Site",
                idempotency_key="184-estranho",
                correlation_id="teste-184",
            )

        assert recusa.value.status == 404

    def test_data_futura_e_recusada(self, bolsista, gestor):
        transcrever(bolsista, gestor, "AC", "PPI", convocacao_externa=True)
        acrescentar(
            bolsista,
            gestor,
            1,
            chave="184-hist",
            fato_em=timezone.localdate() - datetime.timedelta(days=3),
        )

        with pytest.raises(DomainError) as recusa:
            self._externa(bolsista, gestor, None, ordem(bolsista, None)[0], dias=-2, chave="x")

        assert recusa.value.code == "ato_no_futuro"

    def test_a_mesma_pessoa_noutro_recorte_e_recusada(self, bolsista, gestor):
        """CA-06: a história é onde a mesma pessoa pode ter sido chamada por duas listas."""
        from processo_seletivo.convocacao.models import Convocacao

        transcrever(bolsista, gestor, "PPI", "PPI", *(["AC"] * 6), convocacao_externa=True)
        fato = timezone.localdate()
        acrescentar(bolsista, gestor, 2, chave="184-ppi", fato_em=fato)
        na_ampla = ordem(bolsista, None)
        cotista = max(ordem(bolsista, LISTA_PPI), key=na_ampla.index)
        k = na_ampla.index(cotista) + 1
        outra = next(p for p in ordem(bolsista, LISTA_PPI) if p != cotista)
        if ordem(bolsista, LISTA_PPI).index(outra) == 0:
            # A ordem da PPI não se fura: a outra cotista vem antes, é chamada e sai desta lista.
            # Indeferimento, e não desistência: esta valeria também na ampla (208), e a outra
            # cotista pode ser uma das chamadas de lá, mais abaixo.
            antes = self._externa(bolsista, gestor, LISTA_PPI, outra, dias=35, chave="184-ext-0")
            desfechar(
                bolsista,
                gestor,
                antes["id"],
                nomes_da_convocacao.INDEFERIMENTO,
                chave="184-desiste-0",
            )
        self._externa(bolsista, gestor, LISTA_PPI, cotista, dias=30, chave="184-ext-ppi")
        acrescentar(bolsista, gestor, k - 1, chave="184-ampla", fato_em=fato)
        # Quem vem antes dela na ampla é chamado antes — a ordem não se fura —, e o primeiro
        # desiste.
        chamadas = [
            self._externa(bolsista, gestor, None, titular, dias=25, chave=f"184-ext-ampla-{i}")
            for i, titular in enumerate(na_ampla[: k - 1])
        ]
        chamada = chamadas[0]
        desfechar(
            bolsista,
            gestor,
            chamada["id"],
            nomes_da_convocacao.DESISTENCIA_EXPRESSA,
            chave="184-desiste",
        )
        antes = Convocacao.objects.count()

        with pytest.raises(DomainError) as recusa:
            self._externa(bolsista, gestor, None, cotista, dias=20, chave="184-ext-dupla")

        assert recusa.value.code == "chamada_em_outro_recorte"
        assert Convocacao.objects.count() == antes


class TestASequenciaPublicada:
    """FR-8628 e FR-8630: o Edital que publica a sequência dispensa e recusa a transcrição."""

    @pytest.fixture
    def publicado(self, db, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
        return montar_bolsista(
            gestor,
            api_client,
            manager_headers,
            process_payload,
            prefixo="184p",
            sequencia={"positions": [None, LISTA_PCD, None, LISTA_PPI], "endRule": "RESTART"},
        )

    def test_a_ocupacao_usa_a_publicada_sem_transcricao(self, publicado, gestor):
        vigente = sequencia.sequencia_vigente(edital=publicado["edital"], perfil_id=PROFILE_ID)
        assert vigente.publicada
        assert vigente.posicoes == ["", LISTA_PCD, "", LISTA_PPI]

        declarado = acrescentar(publicado, gestor, 4, chave="184p-quatro")

        assert declarado["posicoes"] == [1, 2, 3, 4]
        assert [efetivas(publicado, lista) for lista in RECORTES] == [2, 1, 1]
        assert AcrescimoDeVagas.objects.filter(sequencia__isnull=False).count() == 0

    def test_a_transcricao_e_recusada(self, publicado, gestor):
        with pytest.raises(DomainError) as recusa:
            transcrever(publicado, gestor, "AC", "PPI")

        assert recusa.value.code == nomes.SEQUENCIA_PUBLICADA
        assert SequenciaDeConvocacao.objects.count() == 0

    def test_o_conteudo_publicado_guarda_as_identidades(self, publicado):
        from processo_seletivo.publicacoes.application.selectors import effective_version

        conteudo = effective_version(edital_id=publicado["edital"].id).content
        [perfil_] = [p for p in conteudo["profiles"] if p["id"] == PROFILE_ID]

        assert perfil_["convocationSequence"] == {
            "positions": [None, LISTA_PCD, None, LISTA_PPI],
            "endRule": "RESTART",
        }


class TestODesfechoNaAmpla:
    """Achado anterior à `184` (FR-252 da `016`): o desfecho na ampla não tornava a reservada
    obsoleta, e ela continuava excluindo quem já não ocupava pela ampla."""

    def test_a_desistencia_na_ampla_reapura_a_reservada_no_mesmo_ato(self, bolsista, gestor):
        transcrever(bolsista, gestor, "PPI", *(["AC"] * 6))
        acrescentar(bolsista, gestor, 1, chave="184-ppi")
        cotista = ordem(bolsista, LISTA_PPI)[0]
        posicao = ordem(bolsista, None).index(cotista) + 1
        acrescentar(bolsista, gestor, posicao, chave="184-ampla")
        assert cotista in ocupando(bolsista, None)
        assert cotista not in ocupando(bolsista, LISTA_PPI)
        antes = ordem(bolsista, None)[:posicao]
        for indice, pessoa in enumerate(antes):
            chamada = chamar(bolsista, gestor, None, pessoa, chave=f"184-amp-{indice}")
            if pessoa == cotista:
                da_cotista = chamada

        desfechar(
            bolsista,
            gestor,
            da_cotista["id"],
            nomes_da_convocacao.DESISTENCIA_EXPRESSA,
            chave="184-desiste-ampla",
        )

        ppi = selectors.apuracao_vigente(
            edital=bolsista["edital"], perfil_id=PROFILE_ID, marco_id=MARCO, lista_id=LISTA_PPI
        )
        assert selectors.causas_de_obsolescencia(ppi) == []
        assert ppi.universo["efeitosDaAmplaLidos"]
        # Até a `208` ela **voltava** à reservada, ocupava lá e empurrava para fora quem já ocupava,
        # sem ato nenhum. Desistir da vaga é desistir do curso: ela sai das duas listas (D-003).
        assert cotista not in ocupando(bolsista, LISTA_PPI)

    def test_o_efeito_da_ampla_torna_a_reservada_obsoleta(self, bolsista, gestor):
        from processo_seletivo.ocupacao.models import EfeitoDeOcupacao

        transcrever(bolsista, gestor, "PPI", "AC")
        acrescentar(bolsista, gestor, 2, chave="184-dois")
        ppi = selectors.apuracao_vigente(
            edital=bolsista["edital"], perfil_id=PROFILE_ID, marco_id=MARCO, lista_id=LISTA_PPI
        )
        assert selectors.causas_de_obsolescencia(ppi) == []

        # Gravado à mão, como o 097 grava o acréscimo nos testes da leitura: o que se prende aqui é
        # a leitura da reservada, e não o ato que produz o efeito.
        EfeitoDeOcupacao.objects.create(
            edital=bolsista["edital"],
            perfil_id=PROFILE_ID,
            marco_id=MARCO,
            lista_id=None,
            inscricao_id=ordem(bolsista, None)[0],
            especie=EfeitoDeOcupacao._meta.get_field("especie").choices[0][0],
            fundamento="Desfecho registrado na ampla.",
            ato_de_origem_id=ppi.id,
            rotulo_da_origem="teste",
            registrado_por="teste",
            registrado_em=timezone.now(),
        )

        assert nomes.CAUSA_EFEITO_POSTERIOR in {
            c["causa"] for c in selectors.causas_de_obsolescencia(ppi)
        }
