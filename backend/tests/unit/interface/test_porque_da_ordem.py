"""As frases da ordem, sem banco (228): a faixa em cada regra, os grupos e a falta de nota."""

from datetime import UTC, datetime
from decimal import Decimal
from types import SimpleNamespace

import pytest

from processo_seletivo.classificacao.domain import explicacao
from processo_seletivo.classificacao.domain.desempate import ordenar_com_trajetoria
from processo_seletivo.interface import porque_da_ordem as porque

PERFIL, MARCO, PCD, ENTREVISTA = "p", "m", "pcd", "e2"
CRITERIO = {
    "id": "c1",
    "order": 1,
    "type": "MAIOR_VALOR_DE_FATO",
    "parameters": {"factId": "f1"},
    "whenMissing": "ULTIMO_NO_CRITERIO",
}


def conteudo(quadro=((None, 2),), grupos=()):
    return {
        "stages": [{"id": "e1", "name": "Prova"}, {"id": ENTREVISTA, "name": "Entrevista"}],
        "priorityGroups": [
            {"id": id_, "name": nome, "position": lugar}
            for lugar, (id_, nome) in enumerate(grupos, 1)
        ],
        "profiles": [
            {
                "id": PERFIL,
                "vacancyTable": [
                    {"id": f"l{n}", "modalityId": lista, "immediateVacancies": vagas}
                    for n, (lista, vagas) in enumerate(quadro)
                ],
            }
        ],
    }


def marco(**corte):
    return {
        "id": MARCO,
        "stages": ["e1"],
        "cutRule": {
            "targetKind": "FROM_VACANCY_TABLE",
            "surplusCount": 0,
            "tieOutcome": "STRICT",
            "governedStage": "NONE",
            "continuation": "NONE",
            **corte,
        },
    }


def pessoa(nome, nota, fato=None, grupo=None):
    return {
        "inscricao_id": nome,
        "nome": nome.title(),
        "pontuacao": None if nota is None else Decimal(nota),
        "pontuacoes": {},
        "fatos": {} if fato is None else {"f1": fato},
        "grupo_id": grupo,
    }


def ordem(*pessoas, criterios=(CRITERIO,), precedencia=None):
    return ordenar_com_trajetoria(list(pessoas), list(criterios), precedencia=precedencia)


def faixa(linhas, publicado=None, regra=None, lista=None, geracao=()):
    return porque.faixa_da_ordem(
        conteudo=publicado or conteudo(),
        marco=regra or marco(),
        perfil_id=PERFIL,
        lista_id=lista,
        posicoes=linhas,
        sem_posicao=[],
        geracao=geracao,
    )


TRES = ordem(pessoa("ana", "9"), pessoa("bia", "8"), pessoa("caio", "7"))


def test_a_faixa_pelo_quadro_conta_as_vagas_da_lista():
    lida = faixa(TRES, conteudo(((None, 2), (PCD, 1))))

    assert (lida["especie"], lida["ultima"], lida["na_faixa"]) == (
        porque.PREVISTA,
        2,
        {"ana", "bia"},
    )
    assert porque.marca_da_faixa(lida) == (
        "Poderiam ser convocadas até aqui, por 2 vagas desta lista no quadro, sem suplentes. "
        "Poder ser convocado não é ter vaga."
    )
    assert faixa(TRES, conteudo(((None, 2), (PCD, 1))), lista=PCD)["ultima"] == 1


def test_os_suplentes_entram_na_faixa_e_sao_ditos():
    lida = faixa(TRES, regra=marco(surplusCount=1))

    assert lida["ultima"] == 3
    assert "mais 1 suplente" in porque.marca_da_faixa(lida)


@pytest.mark.parametrize(
    ("quadro", "especie"), [(((None, 0),), porque.NINGUEM), (((PCD, 1),), porque.SEM_LINHA)]
)
def test_sem_vaga_ou_sem_linha_nao_ha_marca(quadro, especie):
    """EC-9 e EC-10: a ausência é dita nas regras, e não vira uma marca na tabela."""
    lida = faixa(TRES, conteudo(quadro))

    assert lida["especie"] == especie
    assert porque.marca_da_faixa(lida) == ""


def test_marco_que_nao_corta_nao_tem_faixa():
    assert faixa(TRES, regra={"id": MARCO, "stages": ["e1"], "cutRule": None}) is None


def test_a_faixa_definida_em_varias_vezes_vai_ate_a_ultima():
    quando = datetime(2026, 12, 14, 15, tzinfo=UTC)
    geracao = [
        SimpleNamespace(ultima_posicao=2, emitido_em=quando),
        SimpleNamespace(ultima_posicao=3, emitido_em=quando),
    ]

    lida = faixa(TRES, geracao=geracao)

    assert porque.marca_da_faixa(lida) == (
        "Podem ser convocadas até aqui, como definido em 14/12/2026, em 2 chamadas. "
        "Poder ser convocado não é ter vaga."
    )


def test_estar_na_faixa_leva_a_etapa_ou_a_chamada():
    assert faixa(TRES)["destino"] == "poder ser chamado"
    assert (
        faixa(TRES, regra=marco(governedStage=ENTREVISTA))["destino"]
        == "seguir para a Etapa Entrevista"
    )


# --- as frases ----------------------------------------------------------------------------------


def frases(linhas, textos=None, publicado=None):
    explicada = {
        "por_inscricao": {
            item["inscricao_id"]: {
                "razao": razao,
                "conta": None,
                "comparacao": None,
            }
            for item, razao in zip(linhas, explicacao.razoes(linhas), strict=True)
        }
    }
    lidos = porque.porques(
        explicada,
        linhas,
        {"c1": "maior número de meses, informado na inscrição"} if textos is None else textos,
        {item["inscricao_id"]: item["nome"] for item in linhas},
        publicado or conteudo(),
    )
    return {
        nome: "".join(lido["frase"][parte] for parte in ("antes", "destaque", "depois"))
        for nome, lido in lidos.items()
    }


def test_quem_nao_informou_o_valor_le_isso():
    """EC-3."""
    lidas = frases(ordem(pessoa("ana", "9", 5), pessoa("bia", "9")))

    assert lidas["bia"] == (
        "Mesma nota de Ana, que tem maior número de meses (o desta pessoa não foi informado)"
    )
    assert lidas["ana"] == "Mesma nota de outra pessoa; está à frente por maior número de meses: 5"


def test_a_prioridade_por_grupo_e_dita_antes_da_nota():
    """EC-6: com nota maior, atrás, porque o grupo vem depois."""
    publicado = conteudo(grupos=(("g1", "Campus"), ("g2", "Externos")))
    lidas = frases(
        ordem(
            pessoa("ana", "5", grupo="g1"),
            pessoa("bia", "9", grupo="g2"),
            precedencia={"g1": 1, "g2": 2},
        ),
        publicado=publicado,
    )

    assert lidas["ana"] == "Pela nota"
    assert lidas["bia"] == ("Do grupo Externos, que vem depois na prioridade do Edital. Pela nota")


def test_sem_nota_nao_se_fala_em_nota():
    """EC-7: o marco só com Etapas de decisão."""
    lidas = frases(ordem(pessoa("ana", None, 5), pessoa("bia", None, 3)))

    assert lidas["bia"] == "Empate com Ana, que tem maior número de meses: 5, contra 3"


def test_sem_criterio_publicado_a_razao_e_o_edital():
    lidas = frases(ordem(pessoa("ana", "9"), pessoa("bia", "9"), criterios=()), textos={})

    assert lidas["ana"] == (
        "Mesma nota de Bia: dividem a posição, porque o Edital não publica critério de desempate"
    )


def test_muitos_na_mesma_posicao_nao_enchem_a_linha():
    linhas = ordem(*(pessoa(f"p{n}", "9") for n in range(9)), criterios=())

    assert "P1, P2, P3 e mais 5: dividem a posição" in frases(linhas, textos={})["p0"]


# --- a revisão de 27/12: a ordem publicada, e quem espera resultado -------------------------------


def test_os_criterios_se_numeram_pela_ordem_publicada_e_nao_pela_gravada():
    """FR-13010: gravados ao contrário, o motor aplica por `order`, e a página diz o mesmo."""
    publicado = conteudo()
    publicado["profiles"][0].update(
        declaredFacts=[
            {"id": "f1", "label": "Meses", "type": "INTEIRO"},
            {"id": "f2", "label": "Idade", "type": "INTEIRO"},
        ],
        classificationMilestones=[
            {
                "id": MARCO,
                "tiebreakers": [
                    {**CRITERIO, "id": "c2", "order": 2, "parameters": {"factId": "f2"}},
                    CRITERIO,
                ],
            }
        ],
    )

    textos = porque.textos_dos_criterios(publicado, perfil_id=PERFIL, marco_id=MARCO)

    assert list(textos) == ["c1", "c2"]


def test_a_origem_do_dado_nao_se_repete_em_cada_linha():
    for origem in (" informada na inscrição", ", registrada no cadastro do candidato"):
        textos = {"c1": f"data de nascimento mais antiga{origem}"}
        assert porque._curto(textos, CRITERIO) == "data de nascimento mais antiga"


PPI = "ppi"
PROVA, HETERO, ANALISE = "e1", "e2", "e3"


def alertas_de(posicoes=(), sem_posicao=()):
    """Um marco que enumera a Prova, a Heteroidentificação (só PPI) e a Análise, de decisão."""
    etapas = [
        {"id": PROVA, "name": "Prova"},
        {"id": HETERO, "name": "Heteroidentificação", "modalityCodes": ["PPI"]},
        {"id": ANALISE, "name": "Análise", "forma": "DECISORIA"},
    ]
    publicado = {
        "stages": etapas,
        "profiles": [{"id": PERFIL, "competitionModalities": [{"id": PPI, "code": "PPI"}]}],
    }
    proposta = {
        "versao": SimpleNamespace(content=publicado),
        "marco": {"id": MARCO, "stages": [PROVA, HETERO, ANALISE]},
        "etapas": {item["id"]: item for item in etapas},
        "posicoes": list(posicoes),
        "sem_posicao": list(sem_posicao),
    }
    return [
        item["forte"] + item["texto"].split(". ")[0]
        for item in porque.alertas(proposta, None, None, {})
    ]


def com_resultado_em(nome, *etapas, modalidade=None):
    return {
        "inscricao_id": nome,
        "nome": nome.title(),
        "modalidade_id": modalidade,
        "pontuacoes": dict.fromkeys(etapas),
        "consequencia": "",
    }


def test_quem_tem_posicao_sem_resultado_na_etapa_de_decisao_e_nomeado():
    """FR-13020: a Etapa de decisão não dá nota, e o cálculo dá posição a quem a espera."""
    completa = com_resultado_em("ana", PROVA, ANALISE)
    pendente = com_resultado_em("bia", PROVA)

    assert alertas_de([completa]) == []
    assert alertas_de([completa, pendente]) == [
        "Bia está na ordem sem resultado na Etapa Análise. Essa Etapa não dá nota, e por isso a "
        "pessoa tem posição mesmo assim"
    ]


def test_a_etapa_que_nao_alcanca_a_pessoa_nao_esta_pendente_para_ela():
    """FR-13020: a heteroidentificação não falta a quem concorre só pela ampla."""
    completa = com_resultado_em("ana", PROVA, ANALISE)
    da_ampla = com_resultado_em("bia", ANALISE)
    da_reserva = com_resultado_em("caio", ANALISE, modalidade=PPI)

    lidos = alertas_de([completa], [da_ampla, da_reserva])

    assert [lido.split(",")[0] for lido in lidos] == [
        "Bia e Caio ainda não têm resultado na Etapa Prova",
        "Caio ainda não tem resultado na Etapa Heteroidentificação",
    ]


def test_a_eliminada_nao_espera_resultado_e_a_falta_e_dita_mesmo_sem_ninguem_com_posicao():
    """126, FR-4035 e FR-4038: foi o resultado que a tirou da ordem; quem espera é outra pessoa."""
    eliminada = {**com_resultado_em("ana", PROVA), "consequencia": "ELIMINADA"}
    pendente = com_resultado_em("bia", ANALISE)

    lidos = alertas_de([], [eliminada, pendente])

    assert [lido.split(",")[0] for lido in lidos] == ["Bia ainda não tem resultado na Etapa Prova"]
