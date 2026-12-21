"""A Etapa classificatória que nenhum marco usa é advertência de composição (199, FR-10148).

Nasceu do teste visual do mapa, em 21/12/2026: a Prova didática do 76/2027, "classificatória · peso
2", vinha depois do único marco, e a nota dela não entrava em classificação nenhuma. O usuário
decidiu que é advertência, e ela sai de onde as advertências saem; o mapa só a põe no ponto.
"""

from processo_seletivo.classificacao.domain.desempate import MAIOR_PONTUACAO_NA_ETAPA
from processo_seletivo.editais.domain.alcance import CHAVE as ALCANCE
from processo_seletivo.editais.domain.validation import (
    ATO_DE_PUBLICACAO,
    ATO_DE_RETIFICACAO,
    ETAPA_CLASSIFICATORIA_FORA_DOS_MARCOS,
    Severity,
    blocking_findings,
    validate_for_publication,
)

PROVA = "00000000-0000-0000-0000-000000000a01"
DIDATICA = "00000000-0000-0000-0000-000000000a02"
ENTREVISTA = "00000000-0000-0000-0000-000000000a03"


def _etapa(identidade, nome, ordem, **extra):
    return {
        "id": identidade,
        "name": nome,
        "order": ordem,
        "classificatory": True,
        "weight": 1,
        **extra,
    }


def _conteudo(*, etapas=None, marcos=None, perfis=1):
    etapas = (
        etapas
        if etapas is not None
        else [_etapa(PROVA, "Prova objetiva", 1), _etapa(DIDATICA, "Prova didática", 2)]
    )
    marcos = marcos if marcos is not None else [{"id": "m1", "code": "M1", "stages": [PROVA]}]
    return {
        "schemaVersion": 17,
        "stages": etapas,
        "profiles": [
            {"id": f"p{n}", "code": f"P{n}", "classificationMilestones": marcos}
            for n in range(perfis)
        ],
    }


def _da_regra(achados):
    return [achado for achado in achados if achado.code == ETAPA_CLASSIFICATORIA_FORA_DOS_MARCOS]


def test_a_classificatoria_que_nenhum_marco_enumera_e_advertencia():
    achados = _da_regra(validate_for_publication(_conteudo(), ato=ATO_DE_PUBLICACAO))

    assert len(achados) == 1
    assert achados[0].severity == Severity.WARNING
    assert achados[0].path == f"/stages/id={DIDATICA}/classificatory"
    # A Etapa nomeada, e os dois caminhos que resolvem — a mensagem vai crua pela API.
    assert "«Prova didática»" in achados[0].message
    assert "etapa Classificação" in achados[0].message
    assert "etapa Etapas" in achados[0].message
    assert "/stages/" not in achados[0].message


def test_a_etapa_enumerada_nao_produz_o_aviso():
    marcos = [{"id": "m1", "code": "M1", "stages": [PROVA, DIDATICA]}]

    assert _da_regra(validate_for_publication(_conteudo(marcos=marcos))) == []


def test_a_etapa_enumerada_por_outro_perfil_basta():
    """A Etapa é do Edital: basta um marco, de qualquer Perfil, usar a nota dela."""
    conteudo = _conteudo(perfis=2)
    conteudo["profiles"][1]["classificationMilestones"] = [
        {"id": "m2", "code": "M2", "stages": [DIDATICA]}
    ]

    assert _da_regra(validate_for_publication(conteudo)) == []


def test_a_etapa_que_so_desempata_nao_produz_o_aviso():
    """Desempatar usa a nota (114): avisar que ela não vai a lugar nenhum seria falso."""
    marcos = [
        {
            "id": "m1",
            "code": "M1",
            "stages": [PROVA],
            "tiebreakers": [
                {
                    "order": 1,
                    "type": MAIOR_PONTUACAO_NA_ETAPA,
                    "parameters": {"stageId": DIDATICA},
                }
            ],
        }
    ]

    assert _da_regra(validate_for_publication(_conteudo(marcos=marcos))) == []


def test_a_etapa_nao_classificatoria_nao_produz_o_aviso():
    etapas = [
        _etapa(PROVA, "Prova objetiva", 1),
        {"id": ENTREVISTA, "name": "Entrevista", "order": 2, "classificatory": False},
    ]

    assert _da_regra(validate_for_publication(_conteudo(etapas=etapas))) == []


def test_sem_marco_nenhum_a_regra_cala():
    """O Perfil sem marco já é recusa; um aviso por Etapa em cima dela seria a mesma causa."""
    achados = validate_for_publication(_conteudo(marcos=[]))

    assert _da_regra(achados) == []
    assert "profile_without_milestone" in {achado.code for achado in achados}


def test_a_etapa_restrita_fica_com_o_impeditivo_que_ja_tem():
    etapas = [
        _etapa(PROVA, "Prova objetiva", 1),
        _etapa(DIDATICA, "Prova didática", 2, **{ALCANCE: ["PPI"]}),
    ]

    assert _da_regra(validate_for_publication(_conteudo(etapas=etapas))) == []


def test_na_retificacao_o_aviso_nao_aparece():
    assert _da_regra(validate_for_publication(_conteudo(), ato=ATO_DE_RETIFICACAO)) == []


def test_o_aviso_nunca_impede_e_tem_codigo_proprio():
    """Com código de impeditivo, `advertencias_do_ato` o descartaria."""
    achados = validate_for_publication(_conteudo())

    assert ETAPA_CLASSIFICATORIA_FORA_DOS_MARCOS not in {
        achado.code for achado in blocking_findings(achados)
    }


def test_uma_advertencia_por_etapa():
    etapas = [
        _etapa(PROVA, "Prova objetiva", 1),
        _etapa(DIDATICA, "Prova didática", 2),
        _etapa(ENTREVISTA, "Entrevista", 3),
    ]

    achados = _da_regra(validate_for_publication(_conteudo(etapas=etapas)))

    assert [achado.path for achado in achados] == [
        f"/stages/id={DIDATICA}/classificatory",
        f"/stages/id={ENTREVISTA}/classificatory",
    ]
