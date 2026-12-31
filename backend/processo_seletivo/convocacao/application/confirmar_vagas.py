"""O registro em lote do aceite de quem já teve tudo conferido (251).

**A análise vem antes, documento a documento** (115), e aqui a autoridade confirma o que ela apurou.
Cada aceite passa pelo `registrar` do individual: um segundo caminho de registro divergiria na
primeira regra nova.

**A assinatura é por pessoa, e não do conjunto**. Quem confirma escolhe, e a pessoa
que ficou pronta depois de a página abrir não pode entrar sozinha nem derrubar a escolha feita. O
comando compara cada escolhida com o que a página mostrou dela, sob a trava.
"""

from django.utils import timezone

from processo_seletivo.avisos.application import desfechos as avisos_do_desfecho
from processo_seletivo.comissoes.application import comando_de_comissao
from processo_seletivo.comissoes.application.comissao import identificador
from processo_seletivo.convocacao.application import resposta, selectors
from processo_seletivo.convocacao.application.convocar import _edital_do_processo
from processo_seletivo.convocacao.application.desfechar import (
    apuracao_seguinte,
    auditar_desfecho,
    declarado_do_desfecho,
    pedir_avisos,
    registrar,
)
from processo_seletivo.convocacao.application.fluxo import (
    _travar_as_inscricoes,
    correlacao_do_gesto,
    nomes_do_fundamento,
)
from processo_seletivo.convocacao.domain import atendimento, fundamento, nomes
from processo_seletivo.publicacoes.application.selectors import effective_version
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.canonical import canonical_sha256

GESTO = "convocacao:confirmar_vagas"
#: Quantos nomes a recusa cita antes de contar os demais.
NOMES_NA_RECUSA = 3


def previa(*, edital, perfil_id, marco_id, lista_id=None, at=None, leitura=None):
    """`{"linhas", "leitura"}`: quem o ato alcança, na ordem em que foi chamado, com o que se vê.

    Cada linha ganha `no_prazo`, `fundamento_do_aceite` e `resumo_do_aceite`, a assinatura do que a
    página mostrou dela.
    """
    agora = at or timezone.now()
    leitura = leitura or selectors.leitura_do_recorte(
        edital=edital, perfil_id=perfil_id, marco_id=marco_id, lista_id=lista_id, at=agora
    )
    resposta.anotar(leitura["linhas"])
    linhas = [x for x in leitura["linhas"] if atendimento.o_aceite_em_lote_alcanca(x)]
    versao = effective_version(edital_id=edital.id, at=agora)
    citados = nomes_do_fundamento(edital, versao, perfil_id=perfil_id, lista_id=lista_id)
    for linha in linhas:
        # Sem vencimento, a pessoa ainda pode enviar: está no prazo.
        linha["no_prazo"] = linha["estado"] == nomes.CONVOCADO_PRAZO_EM_CURSO
        linha["fundamento_do_aceite"] = _fundamento(linha, citados)
        linha["resumo_do_aceite"] = _resumo(linha)
    return {"linhas": linhas, "leitura": leitura}


def _fundamento(linha, citados):
    documentos = linha["resposta"].documentos
    conformes = [x for x in documentos.pedidos if x.estado == nomes.ITEM_CONFORME]
    return fundamento.do_aceite(
        **citados,
        # Quem só apresentou facultativo não tinha documento exigido.
        conferidos="exigidos"
        if any(x.obrigatorio for x in conformes)
        else "apresentados"
        if conformes
        else "",
        entrega_pessoal=documentos.recebimento is not None,
        nao_se_aplicam=[lido.nome for lido in documentos.inaplicabilidades],
        requerimento=linha["resposta"].requerimento.exigido,
    )


def _resumo(linha):
    """O que a página mostrou desta pessoa: os itens como estavam, o formulário e o texto."""
    lida = linha["resposta"]
    return canonical_sha256(
        {
            "gesto": "confirmar_vagas",
            "convocacao": str(linha["convocacao"].id),
            "itens": sorted(
                [
                    str(lido.item.id),
                    lido.estado,
                    str(getattr(lido.vigente, "id", "")),
                    str(getattr(lido.conferencia, "id", "")),
                ]
                for lido in lida.documentos.pedidos
            ),
            "requerimento": str(lida.requerimento.id or ""),
            "fundamento": linha["fundamento_do_aceite"],
        }
    )[:32]


def confirmar(
    *,
    actor,
    processo_id,
    edital_id,
    perfil_id,
    marco_id,
    escolhidas,
    idempotency_key,
    lista_id=None,
    incluir_no_prazo=False,
    ciencia_das_inaplicabilidades=False,
    complemento="",
    avisar=False,
    endereco_do_portal="",
):
    """Um aceite por pessoa escolhida, num ato só, ou nenhum (FR-15520 a FR-15525).

    `escolhidas` são pares `(convocação, resumo)`, o que a página mostrou de cada uma.
    """
    avisos_do_desfecho.recusar_se_desabilitado(avisar)
    pedidas = {str(convocacao): resumo for convocacao, resumo in escolhidas}
    payload = {
        "edital": str(edital_id),
        "perfil": str(perfil_id),
        "marco": str(marco_id),
        "lista": str(lista_id) if lista_id else "",
        "escolhidas": sorted(f"{c}:{resumo}" for c, resumo in pedidas.items()),
        "noPrazo": bool(incluir_no_prazo),
        "complemento": (complemento or "").strip(),
    }
    correlacao = correlacao_do_gesto(idempotency_key)
    with comando_de_comissao(
        actor=actor,
        processo_id=processo_id,
        operation=GESTO,
        payload=payload,
        idempotency_key=idempotency_key,
    ) as ctx:
        if ctx.repetido:
            return ctx.desfecho_anterior
        if not pedidas:
            raise DomainError(
                nomes.NENHUMA_VAGA_ESCOLHIDA,
                "Nenhuma pessoa foi escolhida. Quem ainda está no prazo só entra com a opção que a "
                "inclui.",
                422,
            )
        edital = _edital_do_processo(ctx.processo, edital_id)
        _travar_as_inscricoes(edital, perfil_id=perfil_id, marco_id=marco_id, lista_id=lista_id)
        lida = previa(
            edital=edital,
            perfil_id=identificador(perfil_id),
            marco_id=identificador(marco_id),
            lista_id=identificador(lista_id) if lista_id else None,
            at=ctx.now,
        )
        linhas = [x for x in lida["linhas"] if str(x["convocacao"].id) in pedidas]
        _recusar_o_que_mudou(pedidas, linhas, lida["leitura"]["linhas"])
        _exigir_as_ciencias(linhas, incluir_no_prazo, ciencia_das_inaplicabilidades)
        desfechos = []
        for linha in linhas:
            desfecho = _registrar_uma(ctx, linha, actor=actor, complemento=complemento)
            auditar_desfecho(ctx, desfecho, actor, correlacao)
            desfechos.append(desfecho)
        seguinte = apuracao_seguinte(
            ctx,
            linhas[0]["convocacao"],
            actor=actor,
            quantos=len(desfechos),
            correlation_id=correlacao,
        )
        declarado = {"desfechos": [declarado_do_desfecho(d) for d in desfechos], **seguinte}
        if avisar:
            declarado["avisos"] = pedir_avisos(
                ctx,
                desfechos,
                actor=actor,
                endereco_do_portal=endereco_do_portal,
                idempotency_key=idempotency_key,
                correlation_id=correlacao,
            )
        ctx.concluir_sem_resultado(201, declarado)
        return declarado


def _registrar_uma(ctx, linha, *, actor, complemento):
    """O aceite de uma, pelo registro do individual. A recusa diz de quem é (FR-15520)."""
    leitura = linha["resposta"].documentos
    try:
        return registrar(
            ctx,
            linha["convocacao"],
            actor=actor,
            especie=nomes.ACEITE,
            fundamento=fundamento.com_complemento(linha["fundamento_do_aceite"], complemento),
            ciencia={"marcada": True, "assinatura": leitura.assinatura_das_inaplicabilidades},
            resposta=linha["resposta"],
        )
    except DomainError as recusa:
        raise DomainError(
            recusa.code, f"{linha['inscricao']['nome']}: {recusa.detail}", recusa.status
        ) from recusa


def _recusar_o_que_mudou(pedidas, linhas, do_recorte):
    iguais = {
        str(x["convocacao"].id)
        for x in linhas
        if pedidas[str(x["convocacao"].id)] == x["resumo_do_aceite"]
    }
    mudaram = [convocacao for convocacao in pedidas if convocacao not in iguais]
    if not mudaram:
        return
    de_quem = {str(x["convocacao"].id): x["inscricao"]["nome"] for x in do_recorte}
    # Sem linha no recorte: a convocação foi corrigida, e a que vale é outra.
    citadas = [de_quem.get(c) or "uma convocação corrigida" for c in mudaram]
    ditas = ", ".join(citadas[:NOMES_NA_RECUSA])
    if len(citadas) > NOMES_NA_RECUSA:
        ditas += f" e mais {len(citadas) - NOMES_NA_RECUSA}"
    raise DomainError(
        nomes.ALCANCE_MUDOU,
        f"Mudou desde que você abriu esta página: {ditas}. Confira de novo antes de confirmar.",
        409,
    )


def _exigir_as_ciencias(linhas, incluir_no_prazo, ciencia_das_inaplicabilidades):
    """A tela já as pede; isto é para o formulário sem elas (FR-15521)."""
    if not incluir_no_prazo and any(x["no_prazo"] for x in linhas):
        raise DomainError(
            nomes.INCLUSAO_DE_QUEM_ESTA_NO_PRAZO,
            "Há quem ainda esteja no prazo de entrega. Marque a opção que inclui essas pessoas.",
            422,
            campo="incluir_no_prazo",
        )
    if not ciencia_das_inaplicabilidades and any(
        x["resposta"].documentos.inaplicabilidades for x in linhas
    ):
        raise DomainError(
            nomes.CIENCIA_DAS_INAPLICABILIDADES,
            "Confirme que viu os documentos obrigatórios considerados não aplicáveis.",
            409,
            campo="ciencia_das_inaplicabilidades",
        )


__all__ = ["GESTO", "confirmar", "previa"]
