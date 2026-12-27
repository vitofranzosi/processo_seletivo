"""A configuração que o GPS aceitava em silêncio, dita na Revisão (225, FR-12715).

O Edital 101/2026 publicou com as três: uma verificação de PPIQ que não tirava ninguém da reserva,
recurso e convocação cadastrados como Etapas, e uma Etapa eliminatória de nota mínima 0
(`doc/achado-configuracao-aceita-em-silencio.md`, M-1, M-2 e M-6). As três são advertência: o Edital
pode querer exatamente aquilo.
"""

import pytest

from processo_seletivo.editais.domain import grupos
from processo_seletivo.editais.domain.validation import (
    ATO_DE_PUBLICACAO,
    ATO_DE_RETIFICACAO,
    ELIMINATORIA_COM_MINIMA_ZERO,
    ETAPA_SEM_ATO_DEPENDENTE,
    Severity,
    validate_for_publication,
)
from processo_seletivo.interface.andamento import SEM_EFEITO, expectativa_das_etapas
from tests.unit.interface.test_andamento_composicao import conteudo, etapa, pontuacao, sorteio


def _da(codigo, snapshot, ato=ATO_DE_PUBLICACAO):
    return [
        achado for achado in validate_for_publication(snapshot, ato=ato) if achado.code == codigo
    ]


def _decisoria(ident, nome, ordem, *, eliminatoria=True, **extra):
    return etapa(ident, nome, ordem, forma="DECISORIA", eliminatoria=eliminatoria, **extra)


# --- a Etapa de que nenhum ato depende (M-2) ---------------------------------------------------


def _com_recurso_como_etapa():
    return conteudo(
        [
            etapa("p", "Prova de títulos", 1),
            _decisoria("r", "Análise de recurso da prova de títulos", 2),
        ],
        [pontuacao(stages=["p"])],
    )


def test_a_etapa_de_que_nada_depende_e_dita_antes_de_publicar():
    achados = _da(ETAPA_SEM_ATO_DEPENDENTE, _com_recurso_como_etapa())

    assert [achado.path for achado in achados] == ["/stages/id=r"]
    assert achados[0].severity == Severity.WARNING
    frase = achados[0].message
    assert "«Análise de recurso da prova de títulos»" in frase
    assert "nenhuma classificação, corte ou sorteio lê o resultado dela" in frase
    assert "etapa Classificação" in frase and "Evento no Cronograma" in frase


def test_a_resposta_e_a_mesma_do_andamento():
    """Uma regra só: a "Atenção" do Edital publicado e o aviso da Revisão não podem divergir."""
    snapshot = _com_recurso_como_etapa()

    sem_efeito = {k for k, v in expectativa_das_etapas(snapshot).items() if v == SEM_EFEITO}

    assert sem_efeito == {
        achado.path.removeprefix("/stages/id=")
        for achado in _da(ETAPA_SEM_ATO_DEPENDENTE, snapshot)
    }


@pytest.mark.parametrize("publicacao_propria", [False, True])
def test_a_verificacao_depois_da_classificacao_diz_que_o_indeferido_continua_na_lista(
    publicacao_propria,
):
    """Depois da Etapa que o corte alimenta, a retirada vale para a vaga, e não para a lista já
    classificada (164, FR-7027, emendada). A publicação própria não muda isso."""

    def _conteudo(ordem_da_verificacao):
        return conteudo(
            [
                _decisoria("a", "Análise documental", 2),
                _decisoria(
                    "v",
                    "Verificação PPI",
                    ordem_da_verificacao,
                    modalityCodes=["PPI"],
                    ownResultPublication=publicacao_propria,
                ),
            ],
            [sorteio(cut={"governedStage": "a", "targetKind": "FROM_VACANCY_TABLE"})],
        )

    depois = _da(ETAPA_SEM_ATO_DEPENDENTE, _conteudo(3))

    assert [achado.path for achado in depois] == ["/stages/id=v"]
    assert "não é chamado pela vaga reservada" in depois[0].message
    assert "continua na lista classificada" in depois[0].message
    assert "antes da que o corte do marco alimenta" in depois[0].message
    assert _da(ETAPA_SEM_ATO_DEPENDENTE, _conteudo(1)) == []


@pytest.mark.parametrize(
    "etapas",
    [
        # Não terá Resultado: `stage_without_result` já diz que nada depende dele.
        [etapa("p", "Prova", 1), _decisoria("x", "Análise", 2, eliminatoria=False)],
        # Classificatória fora dos marcos: a `199` já diz que a nota não entra em conta nenhuma.
        [etapa("p", "Prova", 1), etapa("x", "Didática", 2)],
        # A da comprovação do grupo (204): o GPS registra nela o grupo comprovado.
        [
            etapa("p", "Prova", 1),
            _decisoria("x", "Comprovação", 2, **{grupos.CHAVE_DA_ETAPA: True}),
        ],
    ],
)
def test_onde_outro_achado_ja_diz_a_causa_ou_ha_ato_ela_se_cala(etapas):
    assert _da(ETAPA_SEM_ATO_DEPENDENTE, conteudo(etapas, [pontuacao(stages=["p"])])) == []


def test_sem_marco_nenhum_e_na_retificacao_ela_se_cala():
    """Sem marco, a causa é outra; na Retificação, a Etapa não se retira."""
    sem_marco = conteudo([_decisoria("r", "Recurso", 1)], [])

    assert _da(ETAPA_SEM_ATO_DEPENDENTE, sem_marco) == []
    assert _da(ETAPA_SEM_ATO_DEPENDENTE, _com_recurso_como_etapa(), ATO_DE_RETIFICACAO) == []


def test_o_conteudo_malformado_nao_derruba_a_conferencia():
    snapshot = _com_recurso_como_etapa()
    snapshot["stages"] += ["torta", {"name": "sem identidade"}]
    snapshot["profiles"][0]["classificationMilestones"].append("torto")

    assert len(_da(ETAPA_SEM_ATO_DEPENDENTE, snapshot)) == 1

    snapshot["stages"][0]["order"] = "primeira"
    assert _da(ETAPA_SEM_ATO_DEPENDENTE, snapshot) == []


# --- a verificação que indefere e não tira ninguém (M-1) ---------------------------------------


@pytest.mark.parametrize("ato", [ATO_DE_PUBLICACAO, ATO_DE_RETIFICACAO])
def test_a_verificacao_sem_efeito_diz_que_o_indeferido_continua_na_reserva(ato):
    snapshot = conteudo(
        [
            etapa("p", "Prova", 1),
            _decisoria("v", "Verificação PPIQ", 2, eliminatoria=False, modalityCodes=["PPIQ"]),
        ],
        [pontuacao(stages=["p"])],
    )

    achados = _da("stage_without_result", snapshot, ato)

    assert [achado.severity for achado in achados] == [Severity.WARNING]
    assert "continua concorrendo na lista reservada" in achados[0].message


def test_a_que_alcanca_todos_nao_fala_de_lista_reservada():
    snapshot = conteudo(
        [etapa("p", "Prova", 1), _decisoria("v", "Análise", 2, eliminatoria=False)],
        [pontuacao(stages=["p"])],
    )

    assert "lista reservada" not in _da("stage_without_result", snapshot)[0].message


# --- a eliminatória de nota mínima zero (M-6) --------------------------------------------------


@pytest.mark.parametrize("ato", [ATO_DE_PUBLICACAO, ATO_DE_RETIFICACAO])
@pytest.mark.parametrize("minima", ["0", "0.0000"])
def test_a_eliminatoria_de_minima_zero_diz_que_nao_elimina(ato, minima):
    snapshot = conteudo(
        [etapa("p", "Prova de títulos", 1, eliminatoria=True, minimumScore=minima)],
        [pontuacao(stages=["p"])],
    )

    achados = _da(ELIMINATORIA_COM_MINIMA_ZERO, snapshot, ato)

    assert [achado.path for achado in achados] == ["/stages/id=p/minimumScore"]
    assert achados[0].severity == Severity.WARNING
    assert "ninguém é eliminado pela nota" in achados[0].message


@pytest.mark.parametrize(
    "da_etapa",
    [
        {"eliminatoria": True, "minimumScore": "60.0000"},
        {"eliminatoria": False, "minimumScore": "0.0000"},
        # Sem mínima nenhuma já é recusa própria.
        {"eliminatoria": True, "minimumScore": None},
        {"eliminatoria": True, "minimumScore": "0", "forma": "DECISORIA"},
    ],
)
def test_fora_desse_caso_nao_ha_aviso(da_etapa):
    snapshot = conteudo([etapa("p", "Prova", 1, **da_etapa)], [pontuacao(stages=["p"])])

    assert _da(ELIMINATORIA_COM_MINIMA_ZERO, snapshot) == []
