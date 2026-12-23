"""O marco que não diz se cabe recurso não publica (209, FR-11310 a FR-11312, FR-11315).

Até a `209` a ausência era resposta — a terceira opção da tela, e o padrão dela —, e o sistema a lia
como recurso sem prazo (`doc/achado-recurso-oferecido-no-silencio-do-marco.md`). A conferência de
publicação passa a recusá-la, **no Edital e na Retificação**, com código próprio e nomeando o marco.

O rascunho continua podendo ficar sem a resposta: quem cobra é o ato, e não a gravação (FR-11305).
"""

import pytest

from processo_seletivo.editais.domain.perfis import (
    ProfileValidationError,
    _validar_janela_recursal,
    validate_classification_milestones,
)
from processo_seletivo.editais.domain.validation import (
    ATO_DE_PUBLICACAO,
    ATO_DE_RETIFICACAO,
    CONFERENCIA_DO_RECURSO,
    RECURSO_SEM_RESPOSTA,
    blocking_findings,
    validate_for_publication,
)
from tests.fixtures.snapshot import PERFIL
from tests.unit.editais.test_marco_classificatorio import MARCO, conteudo_com_marco

CABE = {"admits": True, "durationDays": 2, "unit": "DIAS_CORRIDOS"}
NAO_CABE = {"admits": False, "durationDays": None, "unit": "DIAS_CORRIDOS"}
CAMINHO = f"/profiles/id={PERFIL['B']}/classificationMilestones/id={MARCO}/appealWindow"


def com_recurso(valor, *, remover=False):
    conteudo = conteudo_com_marco()
    marco = next(
        marco
        for perfil in conteudo["profiles"]
        for marco in perfil.get("classificationMilestones") or []
        if marco["id"] == MARCO
    )
    if remover:
        marco.pop("appealWindow", None)
    else:
        marco["appealWindow"] = valor
    return conteudo


def impeditivos(conteudo, ato=ATO_DE_PUBLICACAO):
    return [
        achado
        for achado in blocking_findings(validate_for_publication(conteudo, ato=ato))
        if achado.path.endswith("/appealWindow")
    ]


# ---------------------------------------------------------------------------
# As duas respostas publicam
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("resposta", [CABE, NAO_CABE], ids=["cabe", "nao-cabe"])
@pytest.mark.parametrize("ato", [ATO_DE_PUBLICACAO, ATO_DE_RETIFICACAO])
def test_as_duas_respostas_publicam_nos_dois_atos(resposta, ato):
    assert impeditivos(com_recurso(resposta), ato) == []


# ---------------------------------------------------------------------------
# A falta de resposta não publica — em nenhum ato
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "calado",
    [None, {}, {"unit": "DIAS_CORRIDOS"}, {"admits": None, "durationDays": 3}],
    ids=["nulo", "vazio", "so-a-unidade", "admits-nulo"],
)
@pytest.mark.parametrize("ato", [ATO_DE_PUBLICACAO, ATO_DE_RETIFICACAO])
def test_o_marco_que_cala_e_impeditivo_com_codigo_proprio(calado, ato):
    """FR-11310, FR-11312: um impeditivo, com o código da falta — e não o da declaração errada."""
    [achado] = impeditivos(com_recurso(calado), ato)

    assert achado.code == RECURSO_SEM_RESPOSTA == "appeal_declaration_required"
    assert achado.path == CAMINHO


def test_a_chave_ausente_e_a_mesma_falta():
    [achado] = impeditivos(com_recurso(None, remover=True))

    assert achado.code == RECURSO_SEM_RESPOSTA


def test_a_recusa_nomeia_o_marco_e_o_perfil_e_diz_onde_resolver():
    """UX-3003: o que falta, por quê e onde — na língua da tela, sem nome de campo."""
    conteudo = com_recurso(None)
    codigo_do_perfil = next(
        perfil["code"] for perfil in conteudo["profiles"] if perfil["id"] == PERFIL["B"]
    )

    [achado] = impeditivos(conteudo)

    assert achado.message.startswith(f"O marco FINAL, do Perfil {codigo_do_perfil}, não diz")
    assert "se cabe recurso contra o resultado" in achado.message
    assert "no cartão do marco" in achado.message
    assert "sem a resposta, o Edital não publica" in achado.message
    assert "appealWindow" not in achado.message and "admits" not in achado.message


def test_na_retificacao_a_recusa_diz_onde_se_declara_ali():
    """UX-3003: na Retificação não há cartão do marco, e o que não se publica é ela.

    Com uma frase só para os dois atos, quem retificava um Edital publicado em silêncio lia
    "Responda, no cartão do marco…" numa tela que não tem cartão. Achado da revisão do PR.
    """
    [achado] = impeditivos(com_recurso(None), ATO_DE_RETIFICACAO)

    assert achado.code == RECURSO_SEM_RESPOSTA
    assert "não diz se cabe recurso contra o resultado" in achado.message
    assert "Declare nesta Retificação" in achado.message
    assert "«Cabe recurso contra o resultado deste marco»" in achado.message
    assert "a Retificação não é publicada" in achado.message
    assert "cartão do marco" not in achado.message and "o Edital não publica" not in achado.message


def test_ha_um_impeditivo_por_marco_que_cala():
    conteudo = com_recurso(None)
    perfil = next(item for item in conteudo["profiles"] if item["id"] == PERFIL["B"])
    outro = {
        **perfil["classificationMilestones"][0],
        "id": "00000000-0000-0000-0000-000000000542",
        "code": "PARCIAL",
        "tiebreakers": [],
    }
    perfil["classificationMilestones"].append(outro)

    achados = impeditivos(conteudo)

    assert [achado.code for achado in achados] == [RECURSO_SEM_RESPOSTA] * 2
    assert "O marco PARCIAL" in achados[1].message


def test_a_resposta_dada_errado_continua_com_o_codigo_dela():
    """ "Falta responder" e "respondeu errado" pedem ações diferentes de quem lê."""
    for errada in (
        {"admits": True, "durationDays": None, "unit": "DIAS_CORRIDOS"},
        {"admits": True, "durationDays": 0, "unit": "DIAS_CORRIDOS"},
        {"admits": True, "durationDays": 5, "unit": "DIAS_UTEIS"},
        "cabe",
    ):
        [achado] = impeditivos(com_recurso(errada))
        assert achado.code == "appeal_window_invalid", errada


def test_a_forma_de_selecao_nao_decide_a_resposta():
    """Sorteio pode admitir recurso ou não: nenhuma das duas é presumida, e calar é recusado.

    Dos modelos de referência por sorteio, dois admitem e um não. O marco destes testes ordena por
    pontuação; o mínimo das fixtures, por sorteio — e a regra é a mesma nos dois.
    """
    from tests.fixtures.edital import complete_draft
    from tests.fixtures.snapshot import conteudo_normativo

    assert complete_draft()["profiles"][0]["classificationMilestones"][0]["orderProduction"] == (
        "POR_SORTEIO"
    )
    conteudo = conteudo_normativo()
    por_sorteio = [
        marco
        for perfil in conteudo["profiles"]
        for marco in perfil.get("classificationMilestones") or []
        if marco.get("orderProduction") == "POR_SORTEIO"
    ]
    assert por_sorteio, "a contraprova: o conteúdo normativo da suíte tem marco por sorteio"
    for resposta in (CABE, NAO_CABE):
        for marco in por_sorteio:
            marco["appealWindow"] = dict(resposta)
        assert impeditivos(conteudo) == []
    for marco in por_sorteio:
        marco["appealWindow"] = None
    assert {achado.code for achado in impeditivos(conteudo)} == {RECURSO_SEM_RESPOSTA}


# ---------------------------------------------------------------------------
# O rascunho pela metade se grava
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("calado", [None, {}])
def test_a_gravacao_do_rascunho_admite_a_falta_de_resposta(calado):
    """FR-11305: a fronteira é o ato de publicar, e não a gravação — nem o formulário."""
    _validar_janela_recursal(calado)
    with pytest.raises(ProfileValidationError, match="não diz se cabe recurso"):
        _validar_janela_recursal(calado, exigir_a_declaracao=True)


def test_a_validacao_de_elaboracao_do_perfil_nao_exige_a_resposta():
    conteudo = com_recurso(None)
    perfil = next(item for item in conteudo["profiles"] if item["id"] == PERFIL["B"])

    validate_classification_milestones(perfil["classificationMilestones"])


def test_o_prazo_pela_metade_continua_recusado_ja_no_rascunho():
    """O que a `018` já recusava: "cabe" sem dizer em quantos dias promete um prazo incontável."""
    with pytest.raises(ProfileValidationError, match="não declara por quantos dias"):
        _validar_janela_recursal({"admits": True, "durationDays": None, "unit": "DIAS_CORRIDOS"})


# ---------------------------------------------------------------------------
# A conferência com o Cronograma continua (067)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("resposta", [CABE, NAO_CABE], ids=["cabe", "nao-cabe"])
def test_a_conferencia_dos_prazos_com_o_cronograma_continua_sendo_aviso(resposta):
    """FR-11315: aviso, sempre que algum marco declara — e agora todo marco publicado declara."""
    achados = validate_for_publication(com_recurso(resposta))

    avisos = [achado for achado in achados if achado.code == CONFERENCIA_DO_RECURSO]
    assert len(avisos) == 1
    assert avisos[0] not in blocking_findings(achados)
