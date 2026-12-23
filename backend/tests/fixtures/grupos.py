"""O Edital com grupos de prioridade (204): o 14/2026 reduzido, sobre o cenário de dois marcos.

- a **prova** (títulos) pontua e comprova o grupo; o **marco 1** a lê, observa a prioridade e corta
  para a Entrevista;
- o **marco 2**, terminal, lê a prova e a Entrevista e observa a prioridade (a publicação recusaria
  sem ela, FR-10831);
- três grupos, na ordem: do campus, de outros campi, externos.

**Funções, e não fixtures** — a regra de `tests/fixtures/corte.py`.
"""

from processo_seletivo.classificacao.application.calculo import calcular_ordem
from processo_seletivo.classificacao.application.corte import calcular_corte
from processo_seletivo.classificacao.application.emissao import assinatura_da_proposta, emitir_ordem
from processo_seletivo.classificacao.application.emissao_do_corte import (
    assinatura_da_proposta as assinatura_do_corte,
)
from processo_seletivo.classificacao.application.emissao_do_corte import emitir_corte
from processo_seletivo.classificacao.application.selectors import ato_vigente
from processo_seletivo.editais.application.grupos import gravar_grupos, grupos_declarados
from processo_seletivo.resultados.application.consolidacao import consolidar
from tests.fixtures.corte import entrevistar, montar_cenario_do_corte
from tests.fixtures.edital import PROFILE_ID
from tests.fixtures.marco_intermediario import (
    MARCO_1,
    MARCO_2,
    apurar,
    convocar,
    rascunho_do_900,
)
from tests.fixtures.mesa import concluir_como, distribuir_para
from tests.fixtures.ocupacao import MODALIDADE_PPI
from tests.fixtures.publicacao import publish_original
from tests.fixtures.snapshot import com_cadastro

GRUPO_1 = "00000000-0000-4000-8000-000000002041"
GRUPO_2 = "00000000-0000-4000-8000-000000002042"
GRUPO_3 = "00000000-0000-4000-8000-000000002043"

TITULOS = "00000000-0000-4000-8000-000000002049"

GRUPOS = [
    {
        "id": GRUPO_1,
        "position": 1,
        "name": "Grupo 1 — Campus",
        "definition": "Servidores efetivos do campus ofertante.",
    },
    {
        "id": GRUPO_2,
        "position": 2,
        "name": "Grupo 2 — Outros campi",
        "definition": "Servidores efetivos dos demais campi",
    },
    {
        "id": GRUPO_3,
        "position": 3,
        "name": "Grupo 3 — Externos",
        "definition": "Candidatos sem vínculo com o Ifes.",
    },
]


def declarar(edital, grupos=GRUPOS):
    """O gancho `antes_de_submeter`: os grupos não estão no rascunho que o `PUT` regrava."""
    gravar_grupos(edital, grupos_declarados(grupos))


def publicar_com_grupos(api_client, manager_headers, process_payload, *, draft=None, **kwargs):
    return publish_original(
        api_client,
        manager_headers,
        process_payload,
        draft=draft,
        antes_de_submeter=declarar,
        **kwargs,
    )


def publicar_selecao_com_grupos(api_client, manager_headers, process_payload, **kwargs):
    """A seleção da jornada do candidato (009) com grupos: dois Perfis, a cota e os documentos.

    Os marcos daquela seleção sorteiam, e ordem sorteada não conhece grupo: aqui cada Perfil ordena
    pela Prova de títulos, que também comprova o grupo.
    """
    from datetime import timedelta

    from django.utils import timezone

    from tests.fixtures.selecao import publicar_selecao, rascunho_aberto_com_documentos

    rascunho = rascunho_aberto_com_documentos(timezone.now() - timedelta(seconds=1))
    rascunho["stages"] = [
        {
            "id": TITULOS,
            "name": "Prova de títulos",
            "order": 1,
            "eliminatory": False,
            "classificatory": True,
            "weight": "1.0000",
            "maximumScore": "100.0000",
            "provesPriorityGroup": True,
        }
    ]
    for perfil in rascunho["profiles"]:
        for marco in perfil["classificationMilestones"]:
            marco.pop("drawMethod", None)
            marco |= {
                "name": "Resultado final",
                "orderProduction": "POR_PONTUACAO",
                "stages": [TITULOS],
                "groupPriority": True,
            }
    kwargs.setdefault("antes_de_submeter", declarar)
    return publicar_selecao(
        api_client, manager_headers, process_payload, rascunho=rascunho, **kwargs
    )


def rascunho_com_prioridade(
    *, alvo=2, comprova=True, geral=1, ppi=1, reversao=None, sequencia=None
):
    """`rascunho_do_900` com a prioridade nos dois marcos e a comprovação na prova.

    `sequencia` é a de convocação (184), já na forma publicada; ela pede cadastro de reserva
    ilimitado, e o marco da vaga passa a alcançar todo mundo, porque as vagas chegam depois.
    """
    base, pontuada = rascunho_do_900()
    perfil = base["profiles"][0]
    for marco in perfil["classificationMilestones"]:
        marco["groupPriority"] = True
    perfil["classificationMilestones"][0]["cutRule"]["targetCount"] = alvo
    pontuada["provesPriorityGroup"] = comprova
    linhas = {linha["modalityId"]: linha for linha in perfil["vacancyTable"]}
    linhas[None]["immediateVacancies"] = geral
    if ppi is None:
        perfil["vacancyTable"] = [linhas[None]]
        perfil["competitionModalities"] = [
            item for item in perfil["competitionModalities"] if item["id"] != MODALIDADE_PPI
        ]
    else:
        linhas[MODALIDADE_PPI]["immediateVacancies"] = ppi
    perfil["immediateVacancies"] = geral + (ppi or 0)
    if reversao is not None:
        perfil["vacancyReversion"] = {"kind": reversao}
    if sequencia is not None:
        perfil["classificationMilestones"][1]["cutRule"] |= {
            "targetKind": "FIXED",
            "targetCount": 6,
            "surplusCount": 0,
        }
        com_cadastro(perfil, "UNLIMITED")
        perfil["convocationSequence"] = sequencia
    return base, pontuada


def montar(
    gestor,
    api_client,
    manager_headers,
    process_payload,
    *,
    pontuacoes,
    grupos,
    modalidades=None,
    prefixo="g204",
    **opcoes,
):
    """O Edital publicado e a prova consolidada; nenhuma ordem ainda.

    `grupos` é `{posição: grupo}`. A última inscrição, sem nota, fica fora da ordem.
    """
    edital, pontuada, inscricoes = montar_cenario_do_corte(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        prefixo=prefixo,
        pontuacoes=pontuacoes,
        draft_factory=lambda cut: rascunho_com_prioridade(**opcoes),  # noqa: ARG005
        publicar=publicar_com_grupos,
        emitir_a_ordem=False,
        modalidades=modalidades,
        grupos=grupos,
    )
    return {
        "edital": edital,
        "gestor": gestor,
        "pontuada": pontuada,
        "inscricoes": inscricoes,
        "prefixo": prefixo,
    }


def proposta(cenario, marco=MARCO_1, lista=None):
    return calcular_ordem(
        edital=cenario["edital"], perfil_id=PROFILE_ID, marco_id=marco, lista_id=lista
    )


def ordenar(cenario, marco=MARCO_1, lista=None, *, chave="ordem", motivo=""):
    edital = cenario["edital"]
    vigente = ato_vigente(edital=edital, marco_id=marco, lista_id=lista)
    emitir_ordem(
        actor=cenario["gestor"],
        processo_id=edital.processo_id,
        edital_id=edital.id,
        perfil_id=PROFILE_ID,
        marco_id=marco,
        lista_id=lista,
        motivo=motivo,
        idempotency_key=f"{cenario['prefixo']}-{chave}-{marco[-4:]}-{lista}",
        correlation_id="teste-204",
        confirmacao_do_calculo=assinatura_da_proposta(
            proposta(cenario, marco, lista), ato_vigente=vigente
        ),
    )
    return ato_vigente(edital=edital, marco_id=marco, lista_id=lista)


def cortar(cenario, marco=MARCO_1, lista=None, *, chave="corte"):
    edital = cenario["edital"]
    emitir_corte(
        actor=cenario["gestor"],
        processo_id=edital.processo_id,
        edital_id=edital.id,
        perfil_id=PROFILE_ID,
        marco_id=marco,
        lista_id=lista,
        idempotency_key=f"{cenario['prefixo']}-{chave}-{marco[-4:]}-{lista}",
        correlation_id="teste-204",
        confirmacao_do_calculo=assinatura_do_corte(
            calcular_corte(edital=edital, perfil_id=PROFILE_ID, marco_id=marco, lista_id=lista)
        ),
    )


def ate_a_vaga(cenario, notas, *, listas=(None,)):
    """Ordem e corte do marco 1, Entrevista, ordem, corte e apuração do marco 2.

    `notas` é `{posição: nota da Entrevista}`, de quem o corte do marco 1 levou.
    """
    for lista in listas:
        ordenar(cenario, MARCO_1, lista)
        cortar(cenario, MARCO_1, lista)
    entrevistar(
        cenario["edital"],
        cenario["gestor"],
        [(cenario["inscricoes"][n], nota) for n, nota in notas.items()],
        chave=f"{cenario['prefixo']}-entrevista",
    )
    for lista in listas:
        ordenar(cenario, MARCO_2, lista)
        cortar(cenario, MARCO_2, lista)
    for lista in listas:
        apurar(cenario, MARCO_2, lista)
    return cenario


def avaliar_a_ultima(cenario, nota, *, chave="ultima"):
    """A inscrição que `montar` deixou sem nota, avaliada e pronta para consolidar."""
    from processo_seletivo.comissoes.models import MembroComissao

    edital, ultima = cenario["edital"], cenario["inscricoes"][-1]
    contexto = {
        "edital": edital,
        "processo": edital.processo,
        "membros": {
            "joao": MembroComissao.objects.get(processo=edital.processo, identity_subject="joao")
        },
        "etapa": cenario["pontuada"]["id"],
    }
    distribuir_para(
        contexto, cenario["gestor"], ["joao"], [ultima], chave=f"{cenario['prefixo']}-{chave}-lote"
    )
    concluir_como(contexto, "joao", ultima, pontuacao=nota)
    return ultima


def consolidar_a_ultima(cenario, nota, *, grupos=None, chave="ultima"):
    """Avalia e consolida a última — com o grupo comprovado, quando `grupos` o diz.

    `grupos` é o que a presidência diz na conferência: `{"grupo", "motivo"}`, ou nada.
    """
    edital, ultima = cenario["edital"], avaliar_a_ultima(cenario, nota, chave=chave)
    consolidar(
        actor=cenario["gestor"],
        processo_id=edital.processo_id,
        edital_id=edital.id,
        etapa_id=cenario["pontuada"]["id"],
        inscricao_ids=[ultima.id],
        grupos={str(ultima.id): grupos} if grupos else None,
        idempotency_key=f"{cenario['prefixo']}-{chave}",
        correlation_id="teste-204",
    )
    return ultima


__all__ = [
    "GRUPOS",
    "GRUPO_1",
    "GRUPO_2",
    "GRUPO_3",
    "MARCO_1",
    "MARCO_2",
    "MODALIDADE_PPI",
    "TITULOS",
    "apurar",
    "ate_a_vaga",
    "avaliar_a_ultima",
    "consolidar_a_ultima",
    "convocar",
    "cortar",
    "declarar",
    "montar",
    "ordenar",
    "proposta",
    "publicar_com_grupos",
    "publicar_selecao_com_grupos",
    "rascunho_com_prioridade",
]
