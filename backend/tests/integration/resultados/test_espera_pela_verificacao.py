"""Quem a verificação da reserva alcança espera por ela, e a vaga dele também (FR-12767, FR-12768).

Os dois modelos do GPS são percorridos em
`tests/integration/editais/test_verificacao_antes_da_analise_nos_modelos.py`. Aqui, as outras formas
que um Edital pode ter: a ordem que lê a Etapa seguinte à verificação, a Etapa no meio, a lista sem
corte, e o Edital sem verificação nenhuma. Os cenários vieram da revisão independente de 26/12.
"""

import pytest

from processo_seletivo.classificacao.application import ordem_antes_da_verificacao
from processo_seletivo.classificacao.application.calculo import calcular_ordem
from processo_seletivo.classificacao.application.corte import calcular_corte
from processo_seletivo.classificacao.application.emissao import assinatura_da_proposta, emitir_ordem
from processo_seletivo.classificacao.application.emissao_do_corte import (
    assinatura_da_proposta as assinatura_do_corte,
)
from processo_seletivo.classificacao.application.emissao_do_corte import emitir_corte
from processo_seletivo.comissoes.domain.funcoes import Funcao
from processo_seletivo.interface import andamento, conducao_do_marco
from processo_seletivo.ocupacao.application import selectors as ocupacao
from processo_seletivo.ocupacao.application.emissao import emitir_apuracao
from processo_seletivo.resultados.application import prontidao
from processo_seletivo.resultados.application.consolidacao import consolidar
from processo_seletivo.resultados.models import ResultadoEtapa
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.sorteios.application.ocorrencia import observar_ocorrencia
from processo_seletivo.sorteios.application.relacao import publicar_relacao
from processo_seletivo.sorteios.application.sorteio import constituir_sorteio
from processo_seletivo.sorteios.infrastructure.fontes.loteria_federal import FonteDeTeste
from tests.conftest import ator_institucional
from tests.fixtures.comissao import alocar_em, constituir, inscrever, rascunho_com_etapas
from tests.fixtures.convocacao import convocar
from tests.fixtures.edital import NAO_CABE_RECURSO, PROFILE_ID
from tests.fixtures.mesa import concluir_como, distribuir_para
from tests.fixtures.publicacao import publish_original
from tests.fixtures.sorteio import METODO

pytestmark = [pytest.mark.integration, pytest.mark.django_db(transaction=True)]

MARCO = "00000000-0000-4000-8000-000000000461"
PPI = "00000000-0000-4000-8000-000000001631"
AMPLA_DECLARADA = "00000000-0000-4000-8000-000000000463"
MARCO_SEGUINTE = "00000000-0000-4000-8000-000000000462"
PCD = "00000000-0000-4000-8000-000000001632"
#: Prova, Verificação, a Etapa do meio e a que o corte alimenta.
ETAPAS = {
    letra: f"00000000-0000-4000-8000-0000000030{numero:02d}" for numero, letra in enumerate("PVXGY")
}
FAVORAVEL = "FAVORAVEL"


def _de_nota(letra, ordem):
    return {
        "id": ETAPAS[letra],
        "name": letra,
        "order": ordem,
        "eliminatory": True,
        "classificatory": True,
        "minimumScore": "60.0000",
        "maximumScore": "100.0000",
        "evaluationsPerRegistration": 1,
        "weight": "1.0000",
        "scheduleEventId": None,
    }


def _de_decisao(letra, ordem, *, codigos=None, eliminatoria=True):
    return {
        "id": ETAPAS[letra],
        "name": letra,
        "order": ordem,
        "eliminatory": eliminatoria,
        "classificatory": False,
        "evaluationsPerRegistration": 1,
        "forma": "DECISORIA",
        "rotuloFavoravel": "Deferido",
        "rotuloDesfavoravel": "Indeferido",
        "modalityCodes": codigos,
        "scheduleEventId": None,
    }


class Certame:
    """Duas pessoas da ampla e três PPI; uma vaga de cada, e a de PPI reverte pelo saldo."""

    def __init__(
        self,
        etapas,
        *,
        le,
        alimenta,
        fixtures,
        alvo=2,
        vagas_da_ppi=1,
        sorteia_quem_passou_em=None,
        reversao="ON_BALANCE",
        notas=("95", "90", "85", "80", "75"),
        vagas_da_ampla=1,
        pcd=(),
        segundo_le=None,
        ampla_declarada=False,
        muda=None,
    ):
        self.gestor, api_client, manager_headers, process_payload = fixtures
        self.passos = 0
        rascunho = rascunho_com_etapas(avaliacoes=1, maxima="100.0000", minima="60.0000")
        rascunho["stages"] = etapas
        perfil = rascunho["profiles"][0]
        perfil["competitionModalities"] = [
            {"id": PPI, "code": "PPI", "name": "Pretos, pardos e indígenas", "vacancies": 0}
        ]
        perfil["vacancyTable"] = [
            {"id": f"{PPI[:-4]}9001", "modalityId": None, "immediateVacancies": vagas_da_ampla},
            {"id": f"{PPI[:-4]}9002", "modalityId": PPI, "immediateVacancies": vagas_da_ppi},
        ]
        perfil["immediateVacancies"] = vagas_da_ampla + vagas_da_ppi
        if pcd:
            # A segunda reserva, com uma vaga: `pcd` são as posições de quem concorre por ela.
            perfil["competitionModalities"].append(
                {"id": PCD, "code": "PCD", "name": "Pessoas com deficiência", "vacancies": 0}
            )
            perfil["vacancyTable"].append(
                {"id": f"{PPI[:-4]}9003", "modalityId": PCD, "immediateVacancies": 1}
            )
            perfil["immediateVacancies"] += 1
        if ampla_declarada:
            # A Modalidade que o Perfil aponta como a ampla: declara-se, e não é lista.
            perfil["competitionModalities"].append(
                {"id": AMPLA_DECLARADA, "code": "AC", "name": "Ampla concorrência", "vacancies": 0}
            )
            perfil["generalCompetitionModalityId"] = AMPLA_DECLARADA
        perfil["vacancyReversion"] = {"kind": reversao}
        perfil["classificationMilestones"] = [
            {
                "id": MARCO,
                "code": "FINAL",
                "name": "Classificação",
                "orderProduction": "POR_PONTUACAO",
                "stages": [ETAPAS[letra] for letra in le],
                "operation": "SOMA_PONDERADA",
                "normalization": "NENHUMA",
                "rounding": {"scale": 2, "mode": "MEIO_PARA_CIMA"},
                "tiebreakers": [],
                "cutRule": {
                    "targetKind": "FIXED",
                    "targetCount": alvo,
                    "surplusCount": 0,
                    "tieOutcome": "STRICT",
                    "governedStage": ETAPAS[alimenta] if alimenta else "NONE",
                    "continuation": "ALLOWED",
                },
                "appealWindow": dict(NAO_CABE_RECURSO),
            }
        ]
        if segundo_le:
            # O marco seguinte, que lê o que o corte do primeiro mandou avaliar.
            primeiro = perfil["classificationMilestones"][0]
            perfil["classificationMilestones"].append(
                {
                    **primeiro,
                    "id": MARCO_SEGUINTE,
                    "code": "SEGUNDO",
                    "name": "Resultado final",
                    "stages": [ETAPAS[letra] for letra in segundo_le],
                    "cutRule": {**primeiro["cutRule"], "governedStage": "NONE"},
                }
            )
        if sorteia_quem_passou_em:
            metodo = {**METODO, "qualifyingStageId": ETAPAS[sorteia_quem_passou_em]}
            perfil["classificationMilestones"][0].update(
                orderProduction="POR_SORTEIO", drawMethod=metodo
            )
        if muda:
            muda(perfil)
        self.edital = publish_original(api_client, manager_headers, process_payload, draft=rascunho)
        self.processo = self.edital.processo
        self.membros = constituir(
            self.gestor, self.processo, [("maria", Funcao.PRESIDENTE), ("joao", Funcao.MEMBRO)]
        )
        for etapa in etapas:
            alocar_em(self.gestor, self.processo, self.membros["joao"], self.edital, etapa["id"])
        self.decisorias = {e["id"] for e in etapas if e.get("forma") == "DECISORIA"}
        self.inscricoes = inscrever(
            self.edital,
            5,
            modalidades={
                **(dict.fromkeys((0, 1), AMPLA_DECLARADA) if ampla_declarada else {}),
                **dict.fromkeys((2, 3, 4), PPI),
                **dict.fromkeys(pcd, PCD),
            },
        )
        self.ampla, self.ppi = self.inscricoes[:2], self.inscricoes[2:]
        # A nota ausente é de quem a banca ainda não avaliou.
        dadas = dict(zip(self.inscricoes, notas, strict=True))
        if any(nota is not None for nota in notas):
            self.avaliar("P", {i: nota for i, nota in dadas.items() if nota is not None})

    def _ato(self, comando, **campos):
        self.passos += 1
        return comando(
            actor=self.gestor,
            processo_id=self.processo.id,
            edital_id=self.edital.id,
            idempotency_key=f"espera-verificacao-{self.passos:04d}",
            correlation_id="teste",
            **campos,
        )

    def _recorte(self, lista, marco=MARCO):
        return {"perfil_id": PROFILE_ID, "marco_id": marco, "lista_id": lista}

    def avaliar(self, letra, valores):
        self.passos += 1
        cenario = {
            "edital": self.edital,
            "processo": self.processo,
            "membros": self.membros,
            "etapa": ETAPAS[letra],
        }
        distribuir_para(
            cenario, self.gestor, ["joao"], list(valores), chave=f"lote-espera-{self.passos:04d}"
        )
        campo = "sentido" if ETAPAS[letra] in self.decisorias else "pontuacao"
        for inscricao, valor in valores.items():
            concluir_como(cenario, "joao", inscricao, **{campo: valor})
        self._ato(consolidar, etapa_id=ETAPAS[letra], inscricao_ids=[i.id for i in valores])

    def quem_participa(self, letra):
        """As três formas da pergunta, que têm de dar a mesma resposta."""
        etapa = ETAPAS[letra]
        participantes, _, _ = prontidao.participacao(edital=self.edital, etapa_id=etapa)
        pela_consulta = prontidao.restringir_a_participantes(
            self.edital.inscricoes.all(), edital=self.edital, etapa_id=etapa, prefixo=""
        )
        assert {i.id for i in pela_consulta} == participantes
        for inscricao in self.inscricoes:
            uma = prontidao.participa_da_etapa(
                edital=self.edital, etapa_id=etapa, inscricao_id=inscricao.id
            )
            assert uma is (inscricao.id in participantes)
        return [i for i in self.inscricoes if i.id in participantes]

    def ordenar(self, *listas):
        for lista in listas:
            proposta = calcular_ordem(edital=self.edital, **self._recorte(lista))
            self._ato(
                emitir_ordem,
                **self._recorte(lista),
                confirmacao_do_calculo=assinatura_da_proposta(proposta),
            )

    def sortear(self, *listas, marco=MARCO):
        relacoes = [
            self._ato(publicar_relacao, **self._recorte(lista, marco))["relacao"]
            for lista in listas
        ]
        ocorrencia = observar_ocorrencia(
            actor=self.gestor,
            processo_id=self.processo.id,
            idempotency_key="espera-verificacao-ocorrencia",
            correlation_id="teste",
            fonte=METODO["source"],
            referencia=METODO["occurrence"],
            fonte_externa=FonteDeTeste(),
        )["ocorrencia"]
        for relacao in relacoes:
            self._ato(constituir_sorteio, relacao_id=relacao, ocorrencia_id=ocorrencia)

    def cortar(self, *listas):
        for lista in listas:
            proposta = calcular_corte(edital=self.edital, **self._recorte(lista))
            self._ato(
                emitir_corte,
                **self._recorte(lista),
                confirmacao_do_calculo=assinatura_do_corte(proposta),
            )

    def apurar(self, lista):
        self._ato(emitir_apuracao, **self._recorte(lista))
        return ocupacao.apuracao_vigente(edital=self.edital, **self._recorte(lista))

    def celula(self, tipo, lista=None, *, etapa=None):
        (perfil,) = andamento.do_edital(self.edital, ator_institucional("maria")).perfis
        (ponto,) = [
            p
            for p in perfil.pontos
            if p.tipo == tipo and (etapa is None or p.etapa["id"] == ETAPAS[etapa])
        ]
        return ponto.celula(lista)


@pytest.fixture
def montar(gestor, api_client, manager_headers, process_payload):
    def _montar(etapas, *, le="P", alimenta="G", **campos):
        fixtures = (gestor, api_client, manager_headers, process_payload)
        return Certame(etapas, le=le, alimenta=alimenta, fixtures=fixtures, **campos)

    return _montar


def _verificacao(ordem):
    return _de_decisao("V", ordem, codigos=["PPI"])


def test_a_ordem_que_le_a_etapa_seguinte_espera_os_cotistas(montar):
    """Sem isto, o Centro mandava declarar que ninguém concorreu na PPI, com três pessoas nela."""
    c = montar([_de_nota("P", 1), _verificacao(2), _de_nota("X", 3)], le="PX", alimenta=None)
    assert c.quem_participa("X") == c.ampla
    c.avaliar("X", dict.fromkeys(c.ampla, "90"))

    etapa = c.celula(andamento.ETAPA, etapa="X")
    assert (etapa.situacao, etapa.razao) == (
        andamento.DEPOIS,
        "3 inscrições ainda esperam a verificação",
    )
    assert c.celula(andamento.ORDEM).situacao == andamento.DEPOIS
    assert c.celula(andamento.ORDEM, PPI).situacao == andamento.DEPOIS

    # Quem vai pelo comando, ou pelo gesto do marco, é recusado: a ordem sairia sem os cotistas.
    for lista in (None, PPI):
        with pytest.raises(DomainError) as recusa:
            c.ordenar(lista)
        assert recusa.value.code == "ordem_antes_da_verificacao"
    assert recusa.value.detail.startswith("3 inscrições deste Perfil ainda esperam a verificação")
    conteudo = c.edital.versoes_consolidadas.latest("materialized_at").content
    (perfil,) = conteudo["profiles"]
    (marco,) = perfil["classificationMilestones"]
    itens = conducao_do_marco._alcance_da_ordem(c.edital, conteudo, perfil, marco)
    assert {item["situacao"] for item in itens} == {conducao_do_marco.IMPEDIDO}

    c.avaliar("V", dict.fromkeys(c.ppi, FAVORAVEL))
    c.avaliar("X", dict.fromkeys(c.ppi, "90"))
    c.ordenar(None, PPI)
    c.cortar(None, PPI)
    assert c.apurar(PPI).ocupadas == 1


@pytest.mark.parametrize("alimenta", [None, "G"], ids=["terminal", "com-etapa-alimentada"])
def test_o_sorteio_com_habilitacao_tambem_nao_cede_a_vaga(montar, monkeypatch, alimenta):
    """A relação só recebe quem passou pela habilitação, e quem espera nem chega a ela."""
    etapas = [_de_nota("P", 1), _verificacao(2), _de_nota("X", 3)]
    if alimenta:
        etapas.append(_de_nota("G", 4))
    c = montar(
        etapas, le="X", alimenta=alimenta, sorteia_quem_passou_em="X", vagas_da_ppi=2, alvo=3
    )
    verificada = c.ppi[0]
    c.avaliar("V", {verificada: FAVORAVEL})
    c.avaliar("X", {**dict.fromkeys(c.ampla, "90"), verificada: "90"})
    for lista in (None, PPI):
        with pytest.raises(DomainError) as recusa:
            c.sortear(lista)
        assert recusa.value.code == "ordem_antes_da_verificacao"

    # E a vaga não se perde sobre a relação que já estava congelada antes desta regra.
    with monkeypatch.context() as antes:
        antes.setattr(ordem_antes_da_verificacao, "recusar", lambda **_: None)
        c.sortear(None, PPI)
    c.cortar(None, PPI)
    if alimenta:
        c.avaliar("G", {**dict.fromkeys(c.ampla, "90"), verificada: "10"})

    da_ppi = c.celula(andamento.APURACAO, PPI)
    assert (da_ppi.situacao, da_ppi.razao) == (
        andamento.DEPOIS,
        "2 inscrições ainda esperam a verificação",
    )
    with pytest.raises(DomainError) as recusa:
        c.apurar(PPI)
    assert recusa.value.code == "cessao_antes_da_verificacao"
    assert recusa.value.detail.startswith("2 inscrições desta lista ainda esperam a verificação")


def test_quem_ficou_fora_do_corte_nao_segura_o_marco_seguinte(montar):
    """Dois marcos: o segundo lê a Etapa que o primeiro alimenta, e só quem foi à faixa concorre."""
    c = montar([_de_nota("P", 1), _verificacao(2), _de_nota("G", 3)], alvo=1)
    c.ordenar(None, PPI)
    c.cortar(None)
    conteudo = c.edital.versoes_consolidadas.latest("materialized_at").content
    segundo = {"orderProduction": "POR_PONTUACAO", "stages": [ETAPAS["G"]]}

    def esperam():
        return prontidao.esperam_fora_da_ordem(
            edital=c.edital, conteudo=conteudo, perfil_id=PROFILE_ID, marco=segundo
        )

    # Só com o corte da ampla, ninguém da PPI está fora ainda: o da lista pode alcançar qualquer um.
    assert set(esperam()) == {i.id for i in c.ppi}
    c.cortar(PPI)
    assert set(esperam()) == {c.ppi[0].id}
    c.avaliar("V", {c.ppi[0]: "DESFAVORAVEL"})
    assert esperam() == {}


def test_a_lista_sem_corte_tambem_nao_cede_a_vaga(montar):
    c = montar([_de_nota("P", 1), _verificacao(2), _de_nota("G", 3)])
    c.ordenar(None, PPI)
    c.cortar(None)

    with pytest.raises(DomainError) as recusa:
        c.apurar(PPI)
    assert recusa.value.code == "cessao_antes_da_verificacao"


@pytest.mark.parametrize(
    "do_meio",
    [_de_decisao("X", 3), _de_decisao("X", 3, codigos=["PPI"], eliminatoria=False)],
    ids=["para-todas", "so-ppi-e-nao-eliminatoria"],
)
def test_a_espera_vale_em_toda_etapa_seguinte(montar, do_meio):
    """Com uma Etapa no meio ainda sem resultado, o cotista não verificado ocupava a reserva."""
    c = montar([_de_nota("P", 1), _verificacao(2), do_meio, _de_nota("G", 4)])
    c.ordenar(None, PPI)
    c.cortar(None, PPI)

    assert c.quem_participa("G") == c.ampla


def test_quem_ja_foi_verificado_nao_conta_como_quem_espera(montar):
    """Falta a Etapa do meio, e não a verificação: a recusa mandaria registrar o que já está."""
    etapas = [_de_nota("P", 1), _verificacao(2), _de_decisao("X", 3), _de_nota("G", 4)]
    c = montar(etapas)
    c.ordenar(None, PPI)
    c.cortar(None, PPI)
    c.avaliar("V", dict.fromkeys(c.ppi, FAVORAVEL))
    c.avaliar("X", dict.fromkeys(c.ampla, FAVORAVEL))
    c.avaliar("G", dict.fromkeys(c.ampla, "90"))

    # Quem falta é a Etapa que o corte alimenta, e a recusa a nomeia, e não a verificação (265).
    with pytest.raises(DomainError) as recusa:
        c.apurar(PPI)
    assert recusa.value.code == "cessao_com_pendencia"
    assert "verificação" not in recusa.value.detail
    assert "na Etapa G" in recusa.value.detail


def test_quem_ja_foi_eliminado_na_analise_nao_segura_a_vaga(montar, monkeypatch):
    """O Edital em andamento, em que a análise correu antes de alguém verificar."""
    c = montar([_de_nota("P", 1), _verificacao(2), _de_nota("G", 3)])
    c.ordenar(None, PPI)
    c.cortar(None, PPI)
    with monkeypatch.context() as antes:
        antes.setattr(prontidao, "_verificacoes_anteriores", lambda *_: [])
        c.avaliar("G", dict(zip(c.inscricoes[:4], ("90", "90", "10", "20"), strict=True)))
    assert ResultadoEtapa.vigentes.filter(etapa_id=ETAPAS["G"], consequencia="ELIMINADA").count()

    assert c.apurar(PPI).efetivas == 0


def test_a_ampla_segue_enquanto_a_reserva_espera(montar):
    """Verificação feita em parte: a ampla apura e chama, e só a PPI espera a dela."""
    c = montar([_de_nota("P", 1), _verificacao(2), _de_nota("G", 3)])
    c.ordenar(None, PPI)
    c.cortar(None, PPI)
    c.avaliar("G", dict.fromkeys(c.ampla, "90"))

    assert c.celula(andamento.APURACAO).situacao == andamento.PENDENTE
    da_ppi = c.celula(andamento.APURACAO, PPI)
    assert (da_ppi.situacao, da_ppi.razao) == (
        andamento.DEPOIS,
        "2 inscrições ainda esperam a verificação",
    )

    c.apurar(None)
    convocar(c.edital, c.gestor, c.ampla[0], idempotency_key="espera-verificacao-convoca")
    assert c.celula(andamento.CONVOCACAO).situacao != andamento.DEPOIS


def test_sem_verificacao_a_ampla_segue_e_so_a_reserva_espera(montar):
    """Uma Etapa comum pela metade segura só a cessão da vaga reservada (265)."""
    c = montar([_de_nota("P", 1), _de_decisao("X", 2), _de_nota("G", 3)])
    c.ordenar(None, PPI)
    c.cortar(None, PPI)
    assert c.quem_participa("G") == [*c.ampla, *c.ppi[:2]]
    c.avaliar("X", {c.ampla[0]: FAVORAVEL})
    c.avaliar("G", {c.ampla[0]: "90"})

    assert c.celula(andamento.APURACAO).situacao == andamento.PENDENTE
    da_ppi = c.celula(andamento.APURACAO, PPI)
    assert da_ppi.situacao == andamento.DEPOIS
    assert da_ppi.razao.startswith("2 inscrições desta lista ainda esperam resultado na Etapa G")
    with pytest.raises(DomainError) as recusa:
        c.apurar(PPI)
    assert recusa.value.code == "cessao_com_pendencia"

    c.avaliar("X", {c.ppi[0]: "DESFAVORAVEL", c.ppi[1]: "DESFAVORAVEL"})
    # Decididos os dois que a faixa alcançou, a vaga cede como antes: quem ficou fora da faixa é a
    # D-015 da `155`, que continua em aberto.
    assert c.apurar(PPI).efetivas == 0


def test_por_esgotamento_a_vaga_nao_se_destina_antes_da_verificacao(montar, monkeypatch):
    """A segunda entrega da `155`: quem espera antes da ordem não está nela, e a lista parecia sem
    ninguém. A apuração não cede mais a vaga, e o ato que a leva à ampla espera do mesmo jeito."""
    from processo_seletivo.ocupacao.application.destinacao import previa_da_destinacao
    from processo_seletivo.ocupacao.domain import destinacao, nomes
    from tests.integration.ocupacao.test_condicao_do_esgotamento import DEFINITIVO

    c = montar(
        [_de_nota("P", 1), _verificacao(2), _de_nota("X", 3)],
        le="X",
        alimenta=None,
        sorteia_quem_passou_em="X",
        vagas_da_ppi=2,
        alvo=3,
        reversao="ON_EXHAUSTION",
    )
    c.avaliar("V", {c.ppi[0]: FAVORAVEL})
    c.avaliar("X", {**dict.fromkeys(c.ampla, "90"), c.ppi[0]: "90"})
    with monkeypatch.context() as antes:
        antes.setattr(ordem_antes_da_verificacao, "recusar", lambda **_: None)
        c.sortear(None, PPI)
    c.cortar(None, PPI)
    c.apurar(PPI)

    previa = previa_da_destinacao(edital=c.edital, **c._recorte(PPI), fatos_externos=DEFINITIVO)

    assert destinacao.VERIFICACAO_PENDENTE in [i.codigo for i in previa["situacao"]["impedimentos"]]
    codigo, _ = previa["recusa"]
    assert codigo == nomes.DESTINACAO_IMPEDIDA
