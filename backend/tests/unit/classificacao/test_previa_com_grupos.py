"""A prévia com grupos de prioridade: o corte por grupo sobre candidatos fictícios (204, T024)."""

import pytest

from processo_seletivo.classificacao.application import previa
from processo_seletivo.classificacao.domain import cenarios_da_previa as cenarios
from processo_seletivo.interface.previa_da_classificacao import apurar_vagas
from tests.unit.classificacao.test_previa import ETAPAS, FATOS, marco

GRUPOS = [{"id": "g1", "name": "Servidores"}, {"id": "g2", "name": "Rede"}, {"id": "g3"}]


def simular(com=True, grupos=GRUPOS, **opcoes):
    declarado = {**marco(), "groupPriority": com}
    return previa.simular(
        declarado, ETAPAS, FATOS, vagas=10, apurar_vagas=apurar_vagas, grupos=grupos, **opcoes
    )


def retrato(p):
    return [(i["inscricao_id"], i["posicao"]) for i in p["ordem"]]


def test_o_grupo_vem_antes_da_nota_e_o_seguinte_completa_o_alvo():
    p = simular()
    grupos = [i["grupo_id"] for i in p["ordem"]]
    assert grupos == sorted(grupos), "um grupo inteiro antes do seguinte"
    assert {"g1", "g2"} <= set(grupos[: p["alvo"]]), "o segundo grupo completa o alvo"
    notas = [i["pontuacao"] for i in p["ordem"]]
    assert notas != sorted(notas, reverse=True), "alguém de nota maior ficou atrás, pelo grupo"


def test_sem_prioridade_no_marco_a_previa_e_a_de_um_edital_sem_grupos():
    """FR-10816: os grupos existem no Edital, e o marco não os usa."""
    sem = simular(com=False)
    assert retrato(sem) == retrato(simular(com=False, grupos=None))
    assert previa.estado(sem) == previa.estado(simular(com=False, grupos=None))
    assert all(i["grupo_id"] is None for i in sem["ordem"])


@pytest.mark.parametrize("caso", ["", *cenarios.CASOS, *cenarios.CASOS_DO_DESEMPATE])
def test_os_empates_plantados_continuam_onde_estavam(caso):
    """Só dois candidatos trocam de lugar: o resto da explicação da prévia continua verdade."""
    opcoes = {"modo": previa.CASO_LIMITE, "caso": caso} if caso else {}
    antes = dict(retrato(simular(com=False, **opcoes)))
    depois = dict(retrato(simular(**opcoes)))
    assert len([i for i in antes if antes[i] != depois[i]]) == 2


def test_a_reservada_tambem_ordena_pelo_grupo():
    p = simular(
        recortes=[
            {"lista_id": None, "rotulo": "Ampla", "vagas": 10},
            {"lista_id": "ppi", "rotulo": "PPI", "vagas": 5},
        ]
    )
    grupos = [i["grupo_id"] for i in p["recortes"][0]["ordem"]]
    assert grupos == sorted(grupos) and len(set(grupos)) > 1


@pytest.mark.parametrize("alvo", [1, 2, 3])
def test_alvo_pequeno_nao_quebra(alvo):
    declarado = {**marco(), "groupPriority": True}
    declarado["cutRule"] = {**declarado["cutRule"], "targetCount": alvo}
    p = previa.simular(
        declarado, ETAPAS, FATOS, vagas=alvo, apurar_vagas=apurar_vagas, grupos=GRUPOS
    )
    assert all(i["grupo_id"] for i in p["ordem"])
