"""O cenário do corte e os atalhos que três arquivos de teste usam (014).

**Funções ficam aqui, e a fixture fica no `conftest.py`.** Importar uma fixture de outro módulo de
teste a redefine no importador, que é o que o `F811` acusa; importar uma função comum não tem esse
problema, e é o que este módulo existe para permitir.

O cenário é o do 14/2026 reduzido ao que a feature precisa provar: uma Etapa pontuada que produz a
ordem, uma Entrevista que o corte alimenta, e um alvo que não alcança todo mundo.
"""

from processo_seletivo.classificacao.application.calculo import calcular_ordem
from processo_seletivo.classificacao.application.corte import calcular_corte
from processo_seletivo.classificacao.application.emissao import assinatura_da_proposta, emitir_ordem
from processo_seletivo.classificacao.application.emissao_do_corte import (
    assinatura_da_proposta as assinatura_do_corte,
)
from processo_seletivo.classificacao.application.emissao_do_corte import emitir_corte
from processo_seletivo.comissoes.domain.funcoes import Funcao
from processo_seletivo.resultados.application.consolidacao import consolidar
from tests.fixtures.comissao import alocar_em, constituir, inscrever, rascunho_com_etapas
from tests.fixtures.edital import NAO_CABE_RECURSO, PROFILE_ID
from tests.fixtures.mesa import concluir_como, distribuir_para
from tests.fixtures.publicacao import publish_original

MARCO = "00000000-0000-4000-8000-000000000461"
ENTREVISTA = "00000000-0000-4000-8000-000000000462"


def regra(**overrides):
    base = {
        "targetKind": "FIXED",
        "targetCount": 2,
        "surplusCount": 0,
        "tieOutcome": "STRICT",
        "governedStage": ENTREVISTA,
        "continuation": "NONE",
    }
    base.update(overrides)
    return base


def rascunho(cut=None):
    base = rascunho_com_etapas(avaliacoes=1, maxima="100.0000", minima="60.0000")
    pontuada = base["stages"][1]
    pontuada["weight"] = "1.0000"
    base["stages"].append(
        {
            "id": ENTREVISTA,
            "name": "Entrevista",
            "order": 3,
            "eliminatory": True,
            "classificatory": True,
            "minimumScore": "60.0000",
            "maximumScore": "100.0000",
            "evaluationsPerRegistration": 1,
            "weight": "1.0000",
            "scheduleEventId": None,
        }
    )
    base["profiles"][0]["classificationMilestones"] = [
        {
            "id": MARCO,
            "code": "FINAL",
            "name": "Classificação por títulos",
            # A forma da ordem, declarada e não inferida (030, FR-413).
            "orderProduction": "POR_PONTUACAO",
            "stages": [pontuada["id"]],
            "operation": "SOMA_PONDERADA",
            "normalization": "NENHUMA",
            "rounding": {"scale": 2, "mode": "MEIO_PARA_CIMA"},
            "tiebreakers": [],
            "cutRule": cut if cut is not None else regra(),
            # Todo marco responde se cabe recurso (209, FR-11310); este responde que não.
            "appealWindow": dict(NAO_CABE_RECURSO),
        }
    ]
    return base, pontuada


def montar_cenario_do_corte(
    gestor,
    api_client,
    manager_headers,
    process_payload,
    *,
    cut=None,
    prefixo="corte-014",
    pontuacoes=("90.0000", "80.0000", "70.0000"),
    draft_factory=None,
    publicar=None,
    emitir_a_ordem=True,
    modalidades=None,
    documentos_da_inscricao=None,
    grupos=None,
):
    """Quatro inscritos, três pontuados, ordem emitida — e um alvo de dois.

    `cut` permite ao chamador declarar outra regra: quem exercita a continuação precisa de um Edital
    que a publique, e a do cenário base é a do 14/2026, que não a admite.

    `pontuacoes` permite ao chamador arranjar a ordem: o empate que atravessa a fronteira só existe
    se duas pontuações forem iguais, e um cenário de pontuações fixas não o alcança. Um inscrito a
    mais que as pontuações fica sem avaliação, como no cenário base.

    `modalidades` e `grupos` vão para `inscrever`: a autodeclaração e a escolha do grupo de
    prioridade são gravadas no envio (A-03; 204).
    """
    # `draft_factory` permite a outra feature montar o rascunho com o que **ela** precisa
    # publicar, sem duplicar as cinco etapas deste cenário. A `016` usa isso para acrescentar o
    # quadro de vagas: sem linha publicada não há quantidade a apurar, e a emissão dela recusa.
    # O padrão continua sendo o rascunho do 14/2026, e nenhum teste da `014` muda.
    monta = draft_factory or rascunho
    draft, pontuada = monta(cut=cut if cut is not None else regra())
    # `publicar` permite pedir o Edital **do acervo** — publicado em versão canônica anterior ao
    # degrau que criou o quadro (027). Desde que a linha geral é materializada na gravação, um
    # Edital composto hoje sempre a tem; "sem quadro publicado" deixou de ser um estado que a
    # composição produz, e passou a existir só onde sempre existiu: no que foi publicado antes.
    # Quem guarda a FR-330 — nenhuma leitura infere linha ausente — precisa desse Edital.
    edital = (publicar or publish_original)(
        api_client, manager_headers, process_payload, draft=draft
    )
    membros = constituir(
        gestor,
        edital.processo,
        [("maria", Funcao.PRESIDENTE), ("joao", Funcao.MEMBRO)],
        prefixo=prefixo,
    )
    alocar_em(gestor, edital.processo, membros["joao"], edital, pontuada["id"])
    contexto = {
        "edital": edital,
        "processo": edital.processo,
        "membros": membros,
        "etapa": pontuada["id"],
    }
    inscricoes = inscrever(
        edital,
        len(pontuacoes) + 1,
        primeiro=601,
        modalidades=modalidades,
        documentos=documentos_da_inscricao or (),
        grupos=grupos,
    )
    avaliados = inscricoes[: len(pontuacoes)]
    # **`pontuacoes=()` é o Edital em que ninguém foi avaliado** (128): o inscrito fica sem
    # Resultado, e a ordem dele é a que a regra da `128` recusa. Distribuir e consolidar uma lista
    # vazia seria recusado, e não é o que o cenário diz.
    if avaliados:
        distribuir_para(contexto, gestor, ["joao"], avaliados, chave=f"{prefixo}-lote")
        for indice, pontuacao in enumerate(pontuacoes):
            concluir_como(contexto, "joao", inscricoes[indice], pontuacao=pontuacao)
        consolidar(
            actor=gestor,
            processo_id=edital.processo_id,
            edital_id=edital.id,
            etapa_id=pontuada["id"],
            inscricao_ids=[item.id for item in avaliados],
            idempotency_key=f"{prefixo}-consolidar",
            correlation_id="teste-corte-014",
        )
    # `emitir_a_ordem` existe para quem precisa do marco **inteiro** sem ordem — a condução por
    # marco da `049` emite a da ampla junto com as reservadas, num gesto, e um cenário que já a
    # trouxesse emitida deixaria de fora o recorte que todo marco tem.
    if not emitir_a_ordem:
        return edital, pontuada, inscricoes
    emitir_ordem(
        actor=gestor,
        processo_id=edital.processo_id,
        edital_id=edital.id,
        perfil_id=PROFILE_ID,
        marco_id=MARCO,
        idempotency_key=f"{prefixo}-ordem",
        correlation_id="teste-corte-014",
        confirmacao_do_calculo=assinatura_da_proposta(
            calcular_ordem(edital=edital, perfil_id=PROFILE_ID, marco_id=MARCO)
        ),
    )
    return edital, pontuada, inscricoes


def confirmacao(edital, *, geracao=()):
    proposta = calcular_corte(edital=edital, perfil_id=PROFILE_ID, marco_id=MARCO)
    return assinatura_do_corte(proposta, geracao=geracao)


def emitir(edital, gestor, *, chave="corte-014-emitir", motivo="", geracao=()):
    return emitir_corte(
        actor=gestor,
        processo_id=edital.processo_id,
        edital_id=edital.id,
        perfil_id=PROFILE_ID,
        marco_id=MARCO,
        idempotency_key=chave,
        correlation_id="teste-corte-014",
        confirmacao_do_calculo=confirmacao(edital, geracao=geracao),
        motivo=motivo,
    )


#: O critério da `114`: a maior nota na Entrevista, que o marco do cenário não enumera.
CRITERIO_DA_ENTREVISTA = "00000000-0000-4000-8000-000000001101"


def rascunho_com_desempate(cut=None, *, quando_falta="ULTIMO_NO_CRITERIO"):
    """O marco soma só a Etapa pontuada e desempata pela nota da Entrevista (114).

    A Entrevista é também a Etapa que o corte do cenário governa, salvo quando `cut` declara outra
    coisa: é o caso em que a Etapa do desempate depende do corte da própria ordem.
    """
    base, pontuada = rascunho(cut=cut)
    base["profiles"][0]["classificationMilestones"][0]["tiebreakers"] = [
        {
            "id": CRITERIO_DA_ENTREVISTA,
            "order": 1,
            "type": "MAIOR_PONTUACAO_NA_ETAPA",
            "parameters": {"stageId": ENTREVISTA},
            "whenMissing": quando_falta,
        }
    ]
    return base, pontuada


def entrevistar(edital, gestor, notas, *, chave):
    """Avalia e consolida a Entrevista: `notas` é `[(inscricao, "90.0000"), ...]`.

    O avaliador é o `joao` que o cenário constituiu; alocá-lo de novo é idempotente pela chave.
    """
    from processo_seletivo.comissoes.models import MembroComissao

    joao = MembroComissao.objects.get(processo=edital.processo, identity_subject="joao")
    alocar_em(gestor, edital.processo, joao, edital, ENTREVISTA)
    contexto = {
        "edital": edital,
        "processo": edital.processo,
        "membros": {"joao": joao},
        "etapa": ENTREVISTA,
    }
    avaliados = [inscricao for inscricao, _ in notas]
    distribuir_para(contexto, gestor, ["joao"], avaliados, chave=f"{chave}-lote")
    for inscricao, nota in notas:
        concluir_como(contexto, "joao", inscricao, pontuacao=nota)
    consolidar(
        actor=gestor,
        processo_id=edital.processo_id,
        edital_id=edital.id,
        etapa_id=ENTREVISTA,
        inscricao_ids=[item.id for item in avaliados],
        idempotency_key=f"{chave}-consolidar",
        correlation_id="teste-114",
    )
