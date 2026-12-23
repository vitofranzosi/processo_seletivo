"""O cenário julgável da US4: uma peça interposta e admitida, com o Resultado ainda vigente.

Ela existe porque quatro módulos de teste precisam do mesmo ponto de partida — julgar, piorar,
concorrer e a cadeia a jusante —, e montá-lo em cada um faria os quatro divergirem no primeiro
ajuste da fixture.

**O caminho é o real**: interpor pelo comando do candidato e admitir pelo comando da instituição.
Gravar por atalho provaria o julgamento contra um estado que o produto não produz.
"""

from processo_seletivo.publicacoes.application.selectors import selecao_publica
from processo_seletivo.recursos.application.admitir import admitir
from processo_seletivo.recursos.application.interpor import interpor
from processo_seletivo.resultados.models import ResultadoEtapa
from tests.conftest import ator_institucional
from tests.fixtures.divulgacao import (
    emitir,
    envelhecer_a_publicacao,
    montar_marco,
    pontuar,
    publicar_o_ato,
    recuar_o_recurso,
)
from tests.fixtures.edital import cabe_recurso

JULGADORA = "helena.julgadora"


def assinatura_de(recurso):
    """A assinatura do estado da peça, lida agora — como a tela a lê antes de oferecer o botão.

    Ela deixou de ser opcional na revisão do code review: omiti-la contornava a revisão otimista
    inteira, e por isso as fixtures passam a calculá-la em vez de mandar vazio.
    """
    from processo_seletivo.recursos.application.selectors import assinatura_do_estado_da_peca

    recurso.refresh_from_db()
    return assinatura_do_estado_da_peca(recurso)


def julgador(subject=JULGADORA):
    return ator_institucional(subject, "recurso:julgar")


def cenario_julgavel(
    gestor,
    api_client,
    manager_headers,
    process_payload,
    *,
    seed,
    codigo,
    pontuacoes=("55.0000", "90.0000"),
    admitir_a_peca=True,
    publicar=True,
    na_primeira_etapa=False,
    parecer=None,
    documentos=(),
    janela_recursal=None,
    prazo_aberto=None,
):
    """Edital publicado, marco divulgado, recurso interposto pela primeira inscrição e admitido.

    **O prazo de recurso já venceu quando o cenário é entregue**, salvo `prazo_aberto=True` ou
    janela pedida pelo teste: a divulgação e a peça são recuadas dez dias, depois da interposição.
    É o estado em que a comissão costuma julgar — e o que deixa o definitivo e o encerramento
    pendentes só do recurso, que é o que quase todo teste daqui quer exercitar. Quem declara a
    janela quer o prazo correndo, e quem faz uma segunda interposição também. Até a `209` o marco
    calava, não havia prazo a vencer, e a peça nascia sem ele.

    A primeira nota é **abaixo da mínima de 60** de propósito: é a inscrição eliminada, que é quem
    de fato recorre — e é contra a eliminação dela que a *non reformatio* será medida.
    """
    from processo_seletivo.portal.identidade import IdentidadeDoCandidato

    cenario = montar_marco(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        seed=seed,
        codigo=codigo,
        # O marco intermediário existe quando a eliminação é na primeira Etapa: é ele que divulga
        # o resultado dela, e sem divulgação não há objeto recorrível — a interposição seria
        # recusada por `appeal_not_visible`, com razão.
        com_intermediario=na_primeira_etapa,
        # A Etapa do marco é eliminatória com mínima 60: é o que faz existir uma **eliminação** a
        # contestar. Sem regra publicada, toda nota habilita, e a US4 inteira ficaria provando o
        # deferimento de quem nunca foi prejudicado.
        regra_da_etapa={"minimumScore": "60.0000", "eliminatory": True},
        # **Este cenário recorre, e por isso o marco responde que cabe** (209, FR-11321). Até a
        # `209` o padrão era o marco calado, em que recorrer era sempre possível; hoje só se
        # interpõe com prazo aberto, e o de cinco dias cobre o caso que não pede outro.
        janela_recursal=janela_recursal or cabe_recurso(),
    )
    # `na_primeira_etapa` existe para a US8: a progressão retroativa só se enxerga quando a
    # eliminação está numa Etapa **anterior** à seguinte, e a Etapa do marco é a última. Sem isso,
    # "reaparece na Etapa seguinte" não teria Etapa seguinte para reaparecer.
    alvo = cenario["primeira"] if na_primeira_etapa else cenario["etapa"]
    # `parecer` e `documentos` são passagem para `pontuar`, e entraram com a `036`: ela precisa do
    # **texto** que o avaliador escreveu — é ele que a feature entrega — e de um documento
    # apresentado, que é a segunda espécie que a instrução anexa.
    cenario["inscricoes"] = pontuar(
        cenario,
        gestor,
        list(pontuacoes),
        primeiro=seed * 10 + 1,
        sufixo=str(seed),
        etapa=alvo,
        parecer=parecer,
        documentos=documentos,
    )
    cenario["etapa_do_recurso"] = alvo
    marco = cenario["marco_intermediario"] if na_primeira_etapa else cenario["marco"]
    cenario["marco_do_recurso"] = marco
    cenario["ato"] = emitir(cenario, gestor, marco=marco, chave=f"emitir-018-{seed}")
    publicacao = (
        publicar_o_ato(cenario, chave=f"publicar-018-{seed}", ato=cenario["ato"])
        if publicar
        else None
    )

    inscricao = cenario["inscricoes"][0]
    superado = ResultadoEtapa.vigentes.get(inscricao=inscricao, etapa_id=alvo)
    recurso = interpor(
        identidade=IdentidadeDoCandidato(
            inscricao.identity_subject, inscricao.nome, inscricao.cpf_normalizado, "c@ex.br"
        ),
        inscricao=inscricao,
        resultado=superado,
        fundamentacao="A prova didática entregue não foi considerada no parecer.",
        assinatura_do_objeto=str(superado.pk),
        idempotency_key=f"interpor-{seed}",
    )
    if prazo_aberto is None:
        prazo_aberto = janela_recursal is not None
    if publicacao is not None and not prazo_aberto and recurso.janela_fecha_em is not None:
        envelhecer_a_publicacao(publicacao, dias=10)
        recuar_o_recurso(recurso, dias=10)
    chave_da_admissao = f"admitir-{seed}"
    if admitir_a_peca:
        admitir(
            actor=julgador(),
            recurso_id=recurso.id,
            admitido=True,
            motivo="Tempestivo e regularmente instruído.",
            assinatura_do_estado=assinatura_de(recurso),
            idempotency_key=chave_da_admissao,
        )
        recurso.refresh_from_db()
    return {
        "cenario": cenario,
        "recurso": recurso,
        "superado": superado,
        "inscricao": inscricao,
        "publicacao": publicacao,
        "versao": selecao_publica(edital_id=inscricao.edital_id),
        "chave_da_admissao": chave_da_admissao,
    }
