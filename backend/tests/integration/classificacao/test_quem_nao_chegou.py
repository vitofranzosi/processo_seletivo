"""Por que alguém não chegou à classificação (228, FR-13050, FR-13051), pelos registros reais.

A regra é a da participação: a página não pode dizer "sem resultado" de quem a faixa deixou de fora,
nem de quem a análise de CPF deixou sem efeito. Os dois mandariam procurar uma avaliação que não
existe.
"""

import uuid
from dataclasses import replace

import pytest
from django.utils import timezone

from processo_seletivo.classificacao.application import explicacao
from processo_seletivo.classificacao.application.calculo import calcular_ordem
from processo_seletivo.classificacao.application.corte import calcular_corte
from processo_seletivo.classificacao.application.emissao import assinatura_da_proposta, emitir_ordem
from processo_seletivo.classificacao.application.emissao_do_corte import (
    assinatura_da_proposta as assinatura_do_corte,
)
from processo_seletivo.classificacao.application.emissao_do_corte import (
    emitir_corte,
)
from processo_seletivo.coincidencias.application import decisao, revisao
from processo_seletivo.coincidencias.application.instrucao import registrar_manifestacao
from processo_seletivo.coincidencias.models import ConclusaoDaIdentidade, ManifestacaoDoCaso
from processo_seletivo.resultados.application.consolidacao import consolidar
from processo_seletivo.resultados.models import ResultadoEtapa
from tests.builders.coincidencias import (
    OUTRA_IDENTIDADE,
    acrescentar_inscricao,
    caso_com_solicitacao,
)
from tests.conftest import ator_institucional
from tests.fixtures.alcance import MODALIDADE_PPI, montar_com_alcance
from tests.fixtures.comissao import inscrever
from tests.fixtures.corte import ENTREVISTA, montar_cenario_do_corte
from tests.fixtures.corte import emitir as emitir_o_corte
from tests.fixtures.edital import NAO_CABE_RECURSO, PROFILE_ID
from tests.fixtures.mesa import concluir_como, distribuir_para

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

MARCO = "00000000-0000-4000-8000-000000022810"
Compatibilidade = ConclusaoDaIdentidade.CompatibilidadeDaIdentificacao
Situacao = ConclusaoDaIdentidade.SituacaoDoCpf


def _conteudo(edital):
    return edital.versoes_consolidadas.latest("materialized_at").content


# --- a faixa ------------------------------------------------------------------------------------


@pytest.fixture
def com_verificacao(gestor, api_client, manager_headers):
    """Análise, faixa por lista para a Prova, e a Heteroidentificação entre as duas.

    Bia, da ampla, ocupa a faixa da ampla; Maria, a de PPI. Ana, de PPI, fica fora das duas.
    """

    def com_o_corte(rascunho):
        analise, _, prova = rascunho["stages"]
        analise.update(classificatory=True, weight="1.0000")
        rascunho["profiles"][0]["classificationMilestones"] = [
            {
                "id": MARCO,
                "code": "ANALISE",
                "name": "Classificação pela análise",
                "orderProduction": "POR_PONTUACAO",
                "stages": [analise["id"]],
                "operation": "SOMA_PONDERADA",
                "normalization": "NENHUMA",
                "rounding": {"scale": 2, "mode": "MEIO_PARA_CIMA"},
                "tiebreakers": [],
                "cutRule": {
                    "targetKind": "FROM_VACANCY_TABLE",
                    "surplusCount": 0,
                    "tieOutcome": "STRICT",
                    "governedStage": prova["id"],
                    "continuation": "NONE",
                },
                "appealWindow": dict(NAO_CABE_RECURSO),
            }
        ]

    cenario = montar_com_alcance(
        gestor,
        api_client,
        manager_headers,
        seed=2281,
        codigo="2281",
        completar_rascunho=com_o_corte,
    )
    maria, ana, bia = inscrever(
        cenario["edital"],
        3,
        primeiro=1,
        modalidades={0: MODALIDADE_PPI, 1: MODALIDADE_PPI},
        perfil=cenario["perfil"],
    )
    distribuir_para(cenario, gestor, ["joao"], [maria, ana, bia], chave="analise-2281")
    for inscricao, nota in ((maria, "80"), (ana, "70"), (bia, "90")):
        concluir_como(cenario, "joao", inscricao, pontuacao=nota)
    _consolidar(cenario, cenario["analise"], [maria, ana, bia], chave="consolidar-2281")
    for lista in (None, MODALIDADE_PPI):
        _classificar_e_cortar(cenario, gestor, lista)
    return {**cenario, "maria": maria, "ana": ana, "bia": bia}


def _consolidar(cenario, etapa, inscricoes, *, chave):
    consolidar(
        actor=ator_institucional("maria"),
        processo_id=cenario["processo"].id,
        edital_id=cenario["edital"].id,
        etapa_id=etapa,
        inscricao_ids=[item.id for item in inscricoes],
        idempotency_key=chave,
        correlation_id="teste",
    )


def _classificar_e_cortar(cenario, gestor, lista):
    recorte = {
        "perfil_id": cenario["perfil"],
        "marco_id": MARCO,
        "lista_id": lista,
    }
    edital = cenario["edital"]
    ato = {
        "actor": gestor,
        "processo_id": cenario["processo"].id,
        "edital_id": edital.id,
        "correlation_id": "teste",
        **recorte,
    }
    emitir_ordem(
        **ato,
        idempotency_key=f"ordem-2281-{lista}",
        confirmacao_do_calculo=assinatura_da_proposta(calcular_ordem(edital=edital, **recorte)),
    )
    emitir_corte(
        **ato,
        idempotency_key=f"corte-2281-{lista}",
        confirmacao_do_calculo=assinatura_do_corte(calcular_corte(edital=edital, **recorte)),
    )


def _motivos_da_final(cenario, *, em=None):
    """A classificação final da ampla, que leria a Prova, com Bia dentro."""
    lido = explicacao.quem_nao_chegou(
        edital=cenario["edital"],
        conteudo=_conteudo(cenario["edital"]),
        perfil_id=cenario["perfil"],
        marco={"stages": [str(cenario["prova"])]},
        lista_id=None,
        participantes={str(cenario["bia"].id)},
        em=em,
    )
    return {pessoa["id"]: motivo for motivo, pessoas in lido for pessoa in pessoas}


def test_a_faixa_da_reserva_deixa_de_contar_para_quem_saiu_dela(com_verificacao, gestor):
    """164, FR-7013: Maria estava na faixa de PPI, e a verificação a tirou da reserva."""
    maria, ana = com_verificacao["maria"], com_verificacao["ana"]
    antes = timezone.now()
    assert maria.id not in {
        pessoa
        for pessoa, motivo in _motivos_da_final(com_verificacao).items()
        if motivo.startswith("Fora da faixa")
    }, "enquanto está na reserva, a faixa de PPI a leva"
    na_hetero = {**com_verificacao, "etapa": com_verificacao["hetero"]}
    distribuir_para(na_hetero, gestor, ["joao"], [maria, ana], chave="hetero-2281")
    concluir_como(na_hetero, "joao", maria, sentido="DESFAVORAVEL")
    concluir_como(na_hetero, "joao", ana, sentido="FAVORAVEL")
    _consolidar(com_verificacao, com_verificacao["hetero"], [maria, ana], chave="hetero-c-2281")

    lidos = _motivos_da_final(com_verificacao)

    assert lidos[maria.id] == "Fora da faixa que leva à Etapa Prova didática"
    assert lidos[ana.id] == "Fora da faixa que leva à Etapa Prova didática"
    # Na data de antes da verificação, a faixa de PPI ainda a levava.
    assert not _motivos_da_final(com_verificacao, em=antes)[maria.id].startswith("Fora da faixa")


def test_quem_a_faixa_nem_considerou_nao_aparece_como_pendente(
    gestor, api_client, manager_headers, process_payload
):
    """Quem voltou por recurso depois da faixa não tem item nela, e está fora do mesmo jeito."""
    edital, _, _ = montar_cenario_do_corte(gestor, api_client, manager_headers, process_payload)
    emitir_o_corte(edital, gestor)
    etapas = {str(item["id"]): item for item in _conteudo(edital)["stages"]}
    [tardia] = inscrever(edital, 1, primeiro=699)

    faixas = explicacao._fora_da_faixa(
        edital,
        PROFILE_ID,
        {tardia.id: {"modality_id": None}},
        etapas,
        {},
        None,
        conteudo=_conteudo(edital),
    )

    assert faixas == {tardia.id: {ENTREVISTA: explicacao.SEM_ITEM}}
    anteriores = {
        etapa: ResultadoEtapa.Consequencia.HABILITADA for etapa in etapas if etapa != ENTREVISTA
    }
    _, motivo = explicacao._motivo(etapas, set(etapas), anteriores, faixas[tardia.id], None)
    assert motivo == (
        "A faixa que leva à Etapa Entrevista foi definida sem esta inscrição, que não estava na "
        "ordem naquele momento"
    )
    # Faltando um resultado antes da faixa, é ele que a parou.
    _, pendente = explicacao._motivo(etapas, set(etapas), {}, faixas[tardia.id], None)
    assert pendente.startswith("Sem resultado na Etapa") and "Entrevista" not in pendente


def test_enquanto_a_faixa_nao_sai_a_pessoa_espera_por_ela(
    gestor, api_client, manager_headers, process_payload
):
    """014, FR-214, emendada: o Perfil que corta não entra na Etapa antes do corte."""
    edital, pontuada, inscricoes = montar_cenario_do_corte(
        gestor, api_client, manager_headers, process_payload
    )
    conteudo = _conteudo(edital)
    # A classificação seguinte lê a Entrevista, e ninguém foi chamado para ela ainda.
    lido = explicacao.quem_nao_chegou(
        edital=edital,
        conteudo={
            **conteudo,
            "stages": [e for e in conteudo["stages"] if e["id"] in (pontuada["id"], ENTREVISTA)],
        },
        perfil_id=PROFILE_ID,
        marco={"stages": [ENTREVISTA]},
        lista_id=None,
        participantes=set(),
    )

    motivos = {pessoa["id"]: motivo for motivo, pessoas in lido for pessoa in pessoas}
    assert motivos[inscricoes[0].id] == (
        "À espera da faixa que leva à Etapa Entrevista, ainda não definida"
    )
    # A última do cenário não tem nota na Etapa que a faixa lê: é isso que falta antes.
    assert motivos[inscricoes[-1].id] == f"Sem resultado na Etapa {pontuada['name']}"


def test_a_faixa_de_outro_perfil_nao_alcanca_ninguem_daqui(
    gestor, api_client, manager_headers, process_payload
):
    edital, _, inscricoes = montar_cenario_do_corte(
        gestor, api_client, manager_headers, process_payload
    )
    emitir_o_corte(edital, gestor)
    etapas = {str(item["id"]): item for item in _conteudo(edital)["stages"]}

    assert (
        explicacao._fora_da_faixa(
            edital,
            uuid.uuid4(),
            {inscricoes[0].id: {"modality_id": None}},
            etapas,
            {},
            None,
            conteudo=_conteudo(edital),
        )
        == {}
    )


# --- o CPF coincidente ----------------------------------------------------------------------------


def _conclusoes(cenario, *, compativel):
    """Só uma das duas identidades é a dona do CPF; a outra fica sem efeito."""
    return {
        inscricao.identity_subject: {
            "grupo_de_pessoa": grupo,
            "situacao_do_cpf": (
                Situacao.CONFIRMADO
                if inscricao == compativel
                else Situacao.INFORMADO_INCORRETAMENTE
            ),
            "compatibilidade_da_identificacao": (
                Compatibilidade.COMPATIVEL
                if inscricao == compativel
                else Compatibilidade.INCOMPATIVEL
            ),
        }
        for grupo, inscricao in enumerate((cenario.inscricao, cenario.outra), 1)
    }


def test_o_motivo_do_cpf_e_o_da_decisao_que_valia_na_data(selecao):
    """FR-13051: antes de decidir não há motivo; depois da revisão, vale a nova decisão."""
    cenario = caso_com_solicitacao(selecao, outra_identidade=None)
    # Enviada antes, e não um minuto depois: aqui se pergunta pelo que valia em cada instante.
    cenario = replace(
        cenario, outra=acrescentar_inscricao(cenario, subject=OUTRA_IDENTIDADE, segundos=-60)
    )
    ator = ator_institucional("presidente", "comissao:gerir")
    maria, outra = cenario.inscricao, cenario.outra
    fora = {maria.id: {}, outra.id: {}}

    def sem_efeito(em=None):
        return explicacao._sem_efeito_pelo_cpf(maria.edital, fora, em)

    antes = timezone.now()
    decisao.confirmar(
        ator=ator,
        caso=cenario.caso,
        previa=decisao.preparar(
            ator=ator, caso=cenario.caso, conclusoes=_conclusoes(cenario, compativel=maria)
        ),
        fundamentacao="Documento de Maria confere.",
    )
    entre = timezone.now()
    assert sem_efeito() == {outra.id}

    cenario.caso.refresh_from_db()
    pedido = registrar_manifestacao(
        ator=ator,
        caso=cenario.caso,
        identity_subject=outra.identity_subject,
        natureza=ManifestacaoDoCaso.Natureza.REVISAO,
        resumo_do_contato="Pedido recebido no canal institucional.",
        recebida_em=timezone.now(),
    )
    revisao.confirmar(
        ator=ator,
        caso=cenario.caso,
        manifestacao=pedido,
        previa=decisao.preparar(
            ator=ator, caso=cenario.caso, conclusoes=_conclusoes(cenario, compativel=outra)
        ),
        fundamentacao="O documento era da outra pessoa.",
    )

    assert sem_efeito() == {maria.id}, "a decisão revista deixou de valer"
    assert sem_efeito(entre) == {outra.id}, "o ato emitido entre as duas leu a primeira"
    assert sem_efeito(antes) == set()


def test_quem_ficou_sem_efeito_nao_aparece_como_pendente():
    """O que foi decidido vem antes do que falta, e a eliminação anterior vem antes dos dois."""
    etapas = {
        "e1": {"id": "e1", "name": "Análise", "order": 1},
        "e2": {"id": "e2", "name": "Prova", "order": 2},
    }

    def motivo(resultados):
        return explicacao._motivo(etapas, {"e1"}, resultados, {}, None, sem_efeito=True)[1]

    assert motivo({}) == explicacao.SEM_EFEITO
    assert motivo({"e1": ResultadoEtapa.Consequencia.ELIMINADA}) == "Eliminação na Etapa Análise"
