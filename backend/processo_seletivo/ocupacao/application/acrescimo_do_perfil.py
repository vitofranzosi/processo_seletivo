"""O acréscimo de vagas num Perfil com modalidades, pela sequência de convocação (184).

**Um passo novo, e só um** (FR-8612, D-004). O ato destina cada vaga a um recorte pela posição livre
de menor número da sequência, e grava, por recorte destinado, a vaga acrescida da `097` — com o
mesmo lote e as posições que consumiu. Daí em diante tudo é o que já existe: a apuração do recorte
soma o acréscimo, a concorrência concomitante decide quem ocupa pela ampla, a reversão declarada
cede a vaga sem candidato, e a convocação chama o titular.

**A D-007 continua pendente, e este módulo não a decide** (FR-8632, T-008). Quando o ato faria
titular de um recorte quem já tem chamada pendente ou ocupação confirmada noutro, a prévia diz quem
e onde, e a confirmação é recusada. Não há migração entre listas nem critério da primeira chamada: o
que prevalece é regra do Edital, e ela não foi declarada. O ato sem relação com o caso segue.

**A D-009 também** (FR-8611, T-009). A vaga destinada a recorte sem ninguém na ordem fica nele,
faltando, e só sai pela reversão expressamente declarada — a publicada ou a transcrita. A passagem à
posição seguinte, que a resposta institucional descreve, não é executada.

**Este módulo não conhece a chamada de ninguém** (`UX-034`, `T-005` da `097`): as perguntas
`pessoas_chamadas` e `chamadas_do_perfil` chegam como argumento, respondidas pela convocação.
"""

from uuid import uuid4

from django.db import transaction
from django.utils import timezone

import processo_seletivo.classificacao.application.marco_intermediario as marco_intermediario
from processo_seletivo.avaliacoes.application.trilha import auditar
from processo_seletivo.classificacao.application.corte import linha_do_quadro
from processo_seletivo.classificacao.application.selectors import ato_vigente
from processo_seletivo.comissoes.application import comando_de_comissao
from processo_seletivo.comissoes.application.comissao import identificador
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.ocupacao.application import acrescimo as acrescimo_da_097
from processo_seletivo.ocupacao.application import selectors
from processo_seletivo.ocupacao.application import sequencia as transcricao
from processo_seletivo.ocupacao.application.emissao import (
    _edital_do_processo,
    emitir_sucessora_por_efeito,
)
from processo_seletivo.ocupacao.domain import acrescimo as conta_do_acrescimo
from processo_seletivo.ocupacao.domain import apuracao as calculo
from processo_seletivo.ocupacao.domain import nomes, reversao
from processo_seletivo.ocupacao.domain import sequencia as conta
from processo_seletivo.ocupacao.models import AcrescimoDeVagas
from processo_seletivo.publicacoes.application.selectors import effective_version
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.canonical import canonical_sha256

ATO_DE_ACRESCENTAR = "ocupacao:acrescentar_vagas_no_perfil"
ATO_DE_DESFAZER = "ocupacao:desfazer_lote"


def _lista(recorte):
    """O `lista_id` do recorte em texto: `""` é a ampla, o nulo da ocupação."""
    return identificador(recorte) if recorte else None


def _recorte(lista_id):
    return str(lista_id) if lista_id else nomes.LINHA_GERAL


# --- Quem a ordem alcança, antes e depois --------------------------------------------------------


def _efetivas_base(*, edital, perfil_id, marco_id, lista_id, linha):
    """As efetivas de hoje: as da apuração vigente, ou as publicadas mais o saldo acrescido."""
    vigente = selectors.apuracao_vigente(
        edital=edital, perfil_id=perfil_id, marco_id=marco_id, lista_id=lista_id
    )
    if vigente is not None:
        return vigente.efetivas, vigente
    acrescimos = selectors.acrescimos_do_recorte(
        edital=edital, perfil_id=perfil_id, marco_id=marco_id, lista_id=lista_id
    )
    publicadas = (linha or {}).get("immediateVacancies") or 0
    return int(publicadas) + conta_do_acrescimo.saldo(
        (a.especie, a.quantidade) for a in acrescimos
    ), None


def _titulares(*, edital, perfil_id, marco_id, versao, recortes, variacao):
    """`(antes, depois, estado)`: os titulares de cada recorte sem e com a variação do ato.

    **A mesma conta da apuração** (`titulares_iniciais`, com a concorrência concomitante), feita
    duas vezes — e nenhuma regra nova. O empate na fronteira não é julgado aqui: quem o recusa é a
    emissão, e a prévia não deve decidir por ela.
    """
    antes, depois, estado = {}, {}, {}
    delta_da_ampla = int(variacao.get(nomes.LINHA_GERAL, 0))
    for recorte in recortes:
        lista_id = _lista(recorte)
        linha = linha_do_quadro(versao.content, perfil_id=perfil_id, lista_id=lista_id)
        ato = ato_vigente(edital=edital, marco_id=marco_id, lista_id=lista_id)
        base, vigente = _efetivas_base(
            edital=edital, perfil_id=perfil_id, marco_id=marco_id, lista_id=lista_id, linha=linha
        )
        estado[recorte] = {
            "lista_id": lista_id,
            "linha": linha,
            "ato": ato,
            "apuracao": vigente,
            "efetivasAntes": base,
            "efetivasDepois": base + int(variacao.get(recorte, 0)),
        }
        # A vaga destinada pelo ato não encolhe a janela dos titulares (155).
        destinadas = vigente.janela - vigente.efetivas if vigente is not None else 0
        if ato is None:
            antes[recorte], depois[recorte] = [], []
            continue
        progrediram, _, _ = selectors.progrediram_em_ordem(
            edital=edital, perfil_id=perfil_id, marco_id=marco_id, lista_id=lista_id
        )
        if lista_id is None:
            pela_ampla_antes = pela_ampla_depois = ()
        else:
            daqui = {
                "disputam": progrediram,
                "edital": edital,
                "perfil_id": perfil_id,
                "marco_id": marco_id,
                "versao": versao,
            }
            pela_ampla_antes, empate = selectors.quem_ocupa_a_ampla(**daqui)
            pela_ampla_depois = pela_ampla_antes
            if delta_da_ampla:
                pela_ampla_depois, depois_dela = selectors.quem_ocupa_a_ampla(
                    **daqui, acrescidas_a_mais=delta_da_ampla
                )
                empate = empate or depois_dela
            if empate:
                raise DomainError(nomes.EMPATE_NA_FRONTEIRA_DO_ALVO, empate, 409)
        antes[recorte] = [
            calculo.chave_da_inscricao(i)
            for i in calculo.titulares_iniciais(
                progrediram_em_ordem=progrediram,
                efetivas=max(base, 0) + destinadas,
                ocupantes_da_ampla=pela_ampla_antes,
            )
        ]
        depois[recorte] = [
            calculo.chave_da_inscricao(i)
            for i in calculo.titulares_iniciais(
                progrediram_em_ordem=progrediram,
                efetivas=max(estado[recorte]["efetivasDepois"], 0) + destinadas,
                ocupantes_da_ampla=pela_ampla_depois,
            )
        ]
    return antes, depois, estado


def _recortes_afetados(perfil, variacao):
    """Os recortes que o ato muda: os destinados e, se a ampla muda, toda reservada do quadro."""
    rotulos, _ = transcricao.recortes_aceitos(perfil)
    afetados = [r for r in rotulos if variacao.get(r)]
    if variacao.get(nomes.LINHA_GERAL):
        afetados += [r for r in rotulos if r and r not in afetados]
    # A ampla primeiro (T-007): a reservada computa quem ocupa por ela.
    return sorted(afetados, key=lambda r: (r != nomes.LINHA_GERAL,))


def _nomes(chaves):
    if not chaves:
        return {}
    return {
        str(i): n
        for i, n in Inscricao.objects.filter(id__in=list(chaves)).values_list("id", "nome")
    }


def _conflitos_nomeados(conflitos_, rotulos):
    nomes_ = _nomes({c["inscricao"] for c in conflitos_})
    return [
        {
            **c,
            "nome": nomes_.get(c["inscricao"], ""),
            "rotuloDoRecorte": rotulos.get(c["recorte"], c["recorte"]),
            "rotuloDaChamada": rotulos.get(c["chamadaEm"], c["chamadaEm"]),
        }
        for c in conflitos_
    ]


def _pendencias_de_emissao(estado, afetados, at):
    pendencias = []
    for recorte in afetados:
        vigente = estado[recorte]["apuracao"]
        if vigente is None:
            continue
        outras = [
            c
            for c in selectors.causas_de_obsolescencia(vigente, at=at)
            if c["causa"] != nomes.CAUSA_ACRESCIMO_POSTERIOR
        ]
        if outras:
            pendencias.append({"recorte": recorte, "causas": outras})
    return pendencias


# --- A prévia do acréscimo -----------------------------------------------------------------------


def previa_do_acrescimo_no_perfil(
    *, edital, perfil_id, marco_id, quantidade, chamadas_do_perfil, fato_em=None, at=None
):
    """O que o ato faria agora, vaga a vaga, e a recusa que daria — sem gravar nada (FR-8616)."""
    versao = effective_version(edital_id=edital.id, at=at)
    perfil = transcricao.perfil_publicado(versao.content, perfil_id)
    rotulos, _ = transcricao.recortes_aceitos(perfil)
    vigente = transcricao.sequencia_vigente(edital=edital, perfil_id=perfil_id)
    registros = transcricao.registros_do_perfil(
        edital=edital, perfil_id=perfil_id, marco_id=marco_id
    )
    consumidas = transcricao.consumidas_do_perfil(registros)
    quantidade = acrescimo_da_097._inteiro(quantidade) or 0
    base = {
        "versao": versao,
        "perfil": perfil,
        "rotulos": rotulos,
        "sequencia": vigente,
        "consumidas": consumidas,
        "quantidade": quantidade,
        "fatoEm": fato_em,
        "vagas": [],
        "porRecorte": [],
        "conflitos": [],
        "emissao": [],
        "recusa": None,
        "assinatura": "",
    }
    if not transcricao.aceita_sequencia(perfil):
        return {**base, "recusa": (nomes.SEQUENCIA_SEM_MODALIDADE, "")}
    if vigente is None:
        return {**base, "recusa": (nomes.SEQUENCIA_AUSENTE, "")}
    historia = _recusa_da_historia(vigente, fato_em)
    if historia:
        return {**base, "recusa": historia}
    posicoes = conta.proximas(
        consumidas, quantidade, comprimento=len(vigente.posicoes), regra=vigente.regra_de_fim
    )
    if len(posicoes) < quantidade:
        restam = conta.restantes(
            consumidas, comprimento=len(vigente.posicoes), regra=vigente.regra_de_fim
        )
        return {**base, "recusa": (nomes.SEQUENCIA_ESGOTADA, str(restam))}
    destino = conta.destinacao(vigente.posicoes, posicoes)
    fora = [r for r in destino if r not in rotulos]
    if fora:
        return {**base, "recusa": (nomes.POSICAO_FORA_DO_QUADRO, ", ".join(fora))}
    variacao = {recorte: len(ks) for recorte, ks in destino.items()}
    afetados = _recortes_afetados(perfil, variacao)
    antes, depois, estado = _titulares(
        edital=edital,
        perfil_id=perfil_id,
        marco_id=marco_id,
        versao=versao,
        recortes=afetados,
        variacao=variacao,
    )
    for recorte in destino:
        if estado[recorte]["ato"] is None:
            return {**base, "recusa": (nomes.ORDEM_NAO_VIGENTE, rotulos[recorte])}
        if estado[recorte]["linha"] is None:
            return {**base, "recusa": (nomes.SEM_QUADRO_PUBLICADO, rotulos[recorte])}
    chamadas = chamadas_do_perfil(edital=edital, perfil_id=perfil_id, marco_id=marco_id)
    conflitos_ = _conflitos_nomeados(conta.conflitos(antes, depois, chamadas), rotulos)
    vagas = _vagas(
        destino=destino,
        antes=antes,
        depois=depois,
        rotulos=rotulos,
        perfil=perfil,
        vigente=vigente,
    )
    assinatura = canonical_sha256(
        {
            "gesto": "acrescimo_no_perfil",
            "sequencia": str(vigente.id),
            "consumidas": sorted(consumidas),
            "quantidade": quantidade,
            "fatoEm": fato_em.isoformat() if fato_em else None,
            "apuracoes": {
                r: str(e["apuracao"].id) if e["apuracao"] is not None else None
                for r, e in sorted(estado.items())
            },
        }
    )
    return {
        **base,
        "posicoes": posicoes,
        "destino": destino,
        "vagas": vagas,
        "porRecorte": [
            {
                "recorte": r,
                "rotulo": rotulos[r],
                "quantidade": variacao.get(r, 0),
                "efetivasDepois": estado[r]["efetivasDepois"],
                "soPelaConcomitancia": not variacao.get(r),
            }
            for r in afetados
        ],
        "conflitos": conflitos_,
        "emissao": _pendencias_de_emissao(estado, afetados, at),
        "recusa": (nomes.PREVALENCIA_PENDENTE, "") if conflitos_ else None,
        "assinatura": assinatura,
        "_variacao": variacao,
        "_afetados": afetados,
        "_estado": estado,
    }


def _recusa_da_historia(vigente, fato_em):
    """FR-8626: com convocação externa declarada, a história entra antes, e só antes."""
    if fato_em and fato_em > timezone.localdate():
        return (nomes.FATO_NO_FUTURO, "")
    externa = transcricao.declara_convocacao_externa(vigente)
    registrada = transcricao.historia_registrada(vigente) is not None
    if externa and not registrada and not fato_em:
        return (nomes.HISTORIA_EXTERNA_PENDENTE, "")
    if fato_em and (registrada or not externa):
        return (nomes.HISTORIA_JA_REGISTRADA, "")
    return None


def _vagas(*, destino, antes, depois, rotulos, perfil, vigente):
    """Uma linha por vaga: a posição, o recorte e quem a ordem alcança para ela (UX-1081)."""
    publicada = reversao.declarada(perfil)
    transcrita = vigente.reversao if vigente.reversao in nomes.ESPECIES_DE_REVERSAO else None
    nomes_ = _nomes({c for lista in depois.values() for c in lista})
    linhas = []
    for recorte, posicoes in destino.items():
        novos = [c for c in depois.get(recorte, []) if c not in set(antes.get(recorte, []))]
        for indice, posicao in enumerate(posicoes):
            pessoa = novos[indice] if indice < len(novos) else None
            linhas.append(
                {
                    "posicao": posicao,
                    "recorte": recorte,
                    "rotulo": rotulos[recorte],
                    "pessoa": nomes_.get(pessoa, "") if pessoa else None,
                    "falta": pessoa is None,
                    "reversao": publicada or transcrita if recorte else None,
                    "reversaoTranscrita": bool(recorte) and not publicada and bool(transcrita),
                }
            )
    return sorted(linhas, key=lambda linha: linha["posicao"])


def conferir_previa(previa):
    """As recusas da prévia, ditas antes do clique e repetidas sob a trava (`contracts/atos.md`)."""
    if previa["recusa"] is None:
        return
    codigo, detalhe = previa["recusa"]
    frases = {
        nomes.SEQUENCIA_SEM_MODALIDADE: (
            "Este Perfil não reparte vagas entre modalidades: a vaga acrescida é registrada na "
            "ampla concorrência, pelo acréscimo do recorte."
        ),
        nomes.SEQUENCIA_AUSENTE: (
            "Este Perfil reparte vagas entre modalidades, e não tem sequência de convocação "
            "registrada: sem ela, o sistema não escolhe para qual recorte vai a vaga. Transcreva a "
            "sequência que o Edital estabelece."
        ),
        nomes.HISTORIA_EXTERNA_PENDENTE: (
            "Este Perfil declarou convocação feita fora do sistema: registre primeiro as vagas e "
            "as chamadas daquele período, com a data de cada uma, e dê a história por registrada."
        ),
        nomes.HISTORIA_JA_REGISTRADA: (
            "A história de fora do sistema já foi dada por registrada, ou não foi declarada: este "
            "acréscimo é novo, e não leva data de fato anterior."
        ),
        nomes.FATO_NO_FUTURO: "A data em que a vaga surgiu não pode ser depois de hoje.",
        nomes.SEQUENCIA_ESGOTADA: (
            f"A sequência deste Perfil encerra, e restam {detalhe} posição(ões) para consumir."
        ),
        nomes.POSICAO_FORA_DO_QUADRO: (
            "A sequência nomeia lista que o quadro de vagas vigente não tem mais "
            f"({detalhe}). A transcrita se substitui, com motivo; a publicada no Edital não se "
            "corrige por Retificação nesta entrega, e a vaga não é destinada a essa posição."
        ),
        nomes.ORDEM_NAO_VIGENTE: (
            f"O recorte {detalhe} não tem ordem vigente: não há a quem a vaga destinada a ele "
            "alcançar."
        ),
        nomes.SEM_QUADRO_PUBLICADO: (
            f"O recorte {detalhe} não tem linha no quadro de vagas publicado."
        ),
        nomes.PREVALENCIA_PENDENTE: (
            "Este acréscimo faria titular de um recorte quem já tem chamada noutro. O que "
            "prevalece — manter a vinculação da primeira chamada ou reenquadrar na ampla — é "
            "regra do Edital que não foi declarada (decisão institucional pendente). O ato não é "
            "confirmado; as pessoas e os recortes estão na conferência."
        ),
    }
    status = 422 if codigo == nomes.FATO_NO_FUTURO else 409
    raise DomainError(codigo, frases.get(codigo, codigo), status)


# --- O ato ---------------------------------------------------------------------------------------


def acrescentar_vagas_no_perfil(
    *,
    actor,
    processo_id,
    edital_id,
    perfil_id,
    marco_id,
    quantidade,
    origem,
    fundamento,
    chamadas_do_perfil,
    leitura_confirmada,
    idempotency_key,
    correlation_id,
    referencia="",
    fato_em=None,
):
    """Grava o lote — uma vaga acrescida por recorte destinado — e as apurações seguintes."""
    payload = {
        "edital": str(edital_id),
        "perfil": str(perfil_id),
        "marco": str(marco_id),
        "quantidade": str(quantidade),
        "origem": (origem or "").strip(),
        "fundamento": (fundamento or "").strip(),
        "referencia": (referencia or "").strip(),
        "fatoEm": fato_em.isoformat() if fato_em else "",
        "leitura": leitura_confirmada or "",
    }
    with comando_de_comissao(
        actor=actor,
        processo_id=processo_id,
        operation=ATO_DE_ACRESCENTAR,
        payload=payload,
        idempotency_key=idempotency_key,
    ) as ctx:
        if ctx.repetido:
            return ctx.desfecho_anterior
        quantidade = acrescimo_da_097.conferir_campos(
            quantidade=quantidade, origem=payload["origem"], fundamento=payload["fundamento"]
        )
        edital = _edital_do_processo(ctx.processo, edital_id)
        perfil, marco = identificador(perfil_id), identificador(marco_id)
        marco_intermediario.recusar(
            effective_version(edital_id=edital.id, at=ctx.now).content, perfil, marco
        )
        # A validade do processo seletivo (187, FR-8921, D-004): o recorte é o Perfil, porque o
        # acréscimo dele reparte vagas entre as listas. **O acréscimo que registra um fato passado é
        # julgado pela data do fato** (FR-8922, pela razão da chamada externa): o que aconteceu
        # durante a validade é história, e entra mesmo registrado depois. A data vira o primeiro
        # instante do dia na zona institucional.
        from processo_seletivo.divulgacao.application.validade import (
            exigir_validade_para_provimento,
        )
        from processo_seletivo.divulgacao.domain.validade import inicio_do_dia

        exigir_validade_para_provimento(
            edital,
            instante=inicio_do_dia(fato_em) if fato_em else ctx.now,
            perfil_id=perfil,
        )
        previa = previa_do_acrescimo_no_perfil(
            edital=edital,
            perfil_id=perfil,
            marco_id=marco,
            quantidade=quantidade,
            chamadas_do_perfil=chamadas_do_perfil,
            fato_em=fato_em,
            at=ctx.now,
        )
        conferir_previa(previa)
        _conferir_leitura(previa, leitura_confirmada)
        lote = uuid4()
        registros = []
        for recorte, posicoes in previa["destino"].items():
            registros.append(
                AcrescimoDeVagas.objects.create(
                    edital=edital,
                    perfil_id=perfil,
                    marco_id=marco,
                    lista_id=_lista(recorte),
                    especie=nomes.ACRESCIMO,
                    quantidade=len(posicoes),
                    origem=payload["origem"],
                    fundamento=payload["fundamento"],
                    referencia=payload["referencia"],
                    versao=previa["versao"],
                    registrado_por=str(getattr(actor, "subject", actor)),
                    registrado_em=ctx.now,
                    lote=lote,
                    posicoes=list(posicoes),
                    fato_em=fato_em,
                    # A publicada não é linha desta tabela: o lote a cita pela versão que leu.
                    sequencia=(
                        None
                        if getattr(previa["sequencia"], "publicada", False)
                        else previa["sequencia"]
                    ),
                )
            )
        motivo = (
            f"Vagas acrescidas depois da publicação: {quantidade}, de {payload['origem']}, pela "
            "sequência de convocação."
        )
        recortes = _emitir_afetados(
            ctx, actor, edital, perfil, marco, previa, motivo=motivo, correlation_id=correlation_id
        )
        for registro in registros:
            auditar(
                actor=actor,
                permissao=ctx.base.permissao,
                operation=acrescimo_da_097.ACRESCENTAR,
                aggregate=registro,
                now=ctx.now,
                correlation_id=correlation_id,
                reason=_razao(registro, recortes),
                idempotency_key=idempotency_key,
            )
        declarado = {
            "lote": str(lote),
            "quantidade": quantidade,
            "posicoes": list(previa["posicoes"]),
            "recortes": recortes,
        }
        ctx.concluir_sem_resultado(201, declarado)
        return declarado


def _conferir_leitura(previa, leitura_confirmada):
    if (leitura_confirmada or "") != previa["assinatura"]:
        raise DomainError(
            nomes.LEITURA_DO_RECORTE_MUDOU,
            "A sequência ou as vagas deste Perfil mudaram desde que a conferência foi aberta: "
            "confira de novo antes de confirmar.",
            409,
        )


def _emitir_afetados(ctx, actor, edital, perfil, marco, previa, *, motivo, correlation_id):
    """A apuração seguinte de cada recorte que o ato muda, a ampla primeiro (FR-8614, T-007).

    Cada uma em *savepoint*, pela emissão de sempre: a que tem outra causa de obsolescência, ou que
    moveria vaga pela reversão, fica pendente, dita recorte a recorte. A reservada alcançada só
    pela concorrência concomitante e ainda sem apuração não tem o que suceder, e é pulada.
    """
    resultado = []
    for recorte in previa["_afetados"]:
        estado = previa["_estado"][recorte]
        lista_id = estado["lista_id"]
        so_pela_ampla = not previa["_variacao"].get(recorte)
        if estado["ato"] is None or (so_pela_ampla and estado["apuracao"] is None):
            continue
        vigente = selectors.apuracao_vigente(
            edital=edital, perfil_id=perfil, marco_id=marco, lista_id=lista_id
        )
        causas = {c["causa"] for c in selectors.causas_de_obsolescencia(vigente, at=ctx.now)}
        item = {
            "listaId": str(lista_id) if lista_id else None,
            "rotulo": previa["rotulos"][recorte],
        }
        if vigente is not None and causas - {nomes.CAUSA_ACRESCIMO_POSTERIOR}:
            resultado.append({**item, **_pendente(nomes.OUTRA_CAUSA_DE_OBSOLESCENCIA)})
            continue
        try:
            with transaction.atomic():
                declarado = emitir_sucessora_por_efeito(
                    actor=actor,
                    permissao=ctx.base.permissao,
                    edital=edital,
                    perfil_id=perfil,
                    marco_id=marco,
                    lista_id=lista_id,
                    motivo=motivo,
                    now=ctx.now,
                    correlation_id=correlation_id,
                )
        except DomainError as recusa:
            resultado.append({**item, **_pendente(recusa.code)})
            continue
        if declarado is None:
            # A reversão declarada cederia vaga: mover quantidade é ato da tela da ocupação.
            resultado.append({**item, **_pendente("reversao_pela_apuracao")})
            continue
        resultado.append({**item, "apuracaoSeguinte": declarado, "apuracaoPendente": None})
    return resultado


def _pendente(codigo):
    return {"apuracaoSeguinte": None, "apuracaoPendente": {"codigo": codigo}}


def _razao(registro, recortes):
    """O que a trilha guarda para reconstruir o destino sem abrir o banco (FR-8622)."""
    seguintes = "; ".join(
        f"{r['rotulo']}: "
        + (
            f"apuração {r['apuracaoSeguinte']['id']}"
            if r.get("apuracaoSeguinte")
            else f"pendente ({r['apuracaoPendente']['codigo']})"
        )
        for r in recortes
    )
    return (
        f"{registro.get_especie_display()} de {registro.quantidade} vaga(s) "
        f"no lote {registro.lote}, "
        f"Perfil {registro.perfil_id}, marco {registro.marco_id}, "
        f"lista {registro.lista_id or 'ampla concorrência'}, posições "
        + ", ".join(str(p) for p in registro.posicoes)
        + f" da sequência {registro.sequencia_id}. "
        + (f"Origem: {registro.origem}. " if registro.origem else "")
        + f"Fundamento: {registro.fundamento}. "
        + (
            f"Fato anterior ao registro, de {registro.fato_em:%d/%m/%Y}. "
            if registro.fato_em
            else ""
        )
        + f"Apurações: {seguintes or 'nenhuma'}."
    )


# --- O desfazimento do lote (US4) ----------------------------------------------------------------


def _linhas_do_lote(edital, lote):
    linhas = list(
        AcrescimoDeVagas.objects.filter(edital=edital, lote=lote, especie=nomes.ACRESCIMO).order_by(
            "registrado_em", "id"
        )
    )
    if not linhas:
        raise DomainError(nomes.LOTE_INEXISTENTE, "Não há este acréscimo neste Edital.", 404)
    return linhas


def previa_do_desfazimento_do_lote(
    *, edital, lote, quantidade, pessoas_chamadas, chamadas_do_perfil, at=None
):
    """O que o desfazimento faria: as posições que voltam, os recortes que perdem, as travas."""
    linhas = _linhas_do_lote(edital, identificador(lote))
    primeira = linhas[0]
    perfil_id, marco_id = primeira.perfil_id, primeira.marco_id
    versao = effective_version(edital_id=edital.id, at=at)
    perfil = transcricao.perfil_publicado(versao.content, perfil_id)
    rotulos, _ = transcricao.recortes_aceitos(perfil)
    # **Uma consulta para o lote**, e não uma por linha (SC-3005): os desfazimentos citam as
    # linhas pela FK, e o agrupamento é em Python.
    desfeitas = {linha.id: [] for linha in linhas}
    for desfazimento in AcrescimoDeVagas.objects.filter(
        desfaz__in=linhas, especie=nomes.DESFAZIMENTO
    ):
        desfeitas[desfazimento.desfaz_id].extend(desfazimento.posicoes or ())
    tomadas = [int(p) for linha in linhas for p in linha.posicoes or ()]
    ja = [int(p) for ps in desfeitas.values() for p in ps]
    quantidade = acrescimo_da_097._inteiro(quantidade)
    volta = conta.devolvidas(tomadas, ja, quantidade or 0)
    da_linha = {int(p): linha for linha in linhas for p in linha.posicoes or ()}
    por_linha = {}
    for posicao in volta:
        por_linha.setdefault(da_linha[posicao].id, []).append(posicao)
    variacao = {}
    for linha in linhas:
        if linha.id in por_linha:
            variacao[_recorte(linha.lista_id)] = -len(por_linha[linha.id])
    afetados = _recortes_afetados(perfil, variacao)
    antes, depois, estado = _titulares(
        edital=edital,
        perfil_id=perfil_id,
        marco_id=marco_id,
        versao=versao,
        recortes=afetados,
        variacao=variacao,
    )
    recusa = None
    restante = len(tomadas) - len(ja)
    if quantidade is None or quantidade < 1:
        recusa = (nomes.QUANTIDADE_INVALIDA, "")
    elif quantidade > restante:
        recusa = (nomes.DESFAZIMENTO_ALEM_DO_ACRESCIMO, str(restante))
    travas = []
    for recorte, delta in variacao.items():
        chamadas = pessoas_chamadas(
            edital=edital,
            perfil_id=perfil_id,
            marco_id=marco_id,
            lista_id=_lista(recorte),
            at=at,
        )
        if conta_do_acrescimo.recusa_do_desfazimento(
            efetivas=estado[recorte]["efetivasAntes"], quantidade=-delta, chamadas=chamadas
        ):
            travas.append(
                {
                    "recorte": recorte,
                    "rotulo": rotulos.get(recorte),
                    "chamadas": chamadas,
                    # A vaga que já não está na lista não espera desfecho de ninguém (155).
                    "destinada": estado[recorte]["efetivasAntes"] < -delta
                    and _tem_destinacao_de_pe(edital, perfil_id, marco_id, _lista(recorte)),
                }
            )
    if recusa is None and travas:
        recusa = (nomes.DESFAZIMENTO_COM_PESSOAS_CHAMADAS, "")
    conflitos_ = _conflitos_nomeados(
        conta.conflitos(
            antes,
            depois,
            chamadas_do_perfil(edital=edital, perfil_id=perfil_id, marco_id=marco_id),
        ),
        rotulos,
    )
    if recusa is None and conflitos_:
        recusa = (nomes.PREVALENCIA_PENDENTE, "")
    return {
        "lote": primeira.lote,
        "linhas": linhas,
        "perfilId": perfil_id,
        "marcoId": marco_id,
        "versao": versao,
        "rotulos": rotulos,
        "volta": volta,
        "porLinha": por_linha,
        "restante": restante,
        "quantidade": quantidade,
        "porRecorte": [
            {"recorte": r, "rotulo": rotulos.get(r), "quantidade": -variacao.get(r, 0)}
            for r in afetados
            if variacao.get(r)
        ],
        "travas": travas,
        "conflitos": conflitos_,
        "recusa": recusa,
        "assinatura": canonical_sha256(
            {
                "gesto": "desfazimento_do_lote",
                "lote": str(primeira.lote),
                "devolvidas": sorted(ja),
                "quantidade": quantidade,
                "apuracoes": {
                    r: str(e["apuracao"].id) if e["apuracao"] is not None else None
                    for r, e in sorted(estado.items())
                },
            }
        ),
        "_variacao": variacao,
        "_afetados": afetados,
        "_estado": estado,
    }


def _tem_destinacao_de_pe(edital, perfil_id, marco_id, lista_id):
    from processo_seletivo.ocupacao.application.destinacao import destinacoes_de_pe

    return lista_id is not None and bool(
        destinacoes_de_pe(edital=edital, perfil_id=perfil_id, marco_id=marco_id, lista_id=lista_id)
    )


def conferir_desfazimento(previa):
    if previa["recusa"] is None:
        return
    codigo, detalhe = previa["recusa"]
    if codigo == nomes.QUANTIDADE_INVALIDA:
        acrescimo_da_097._quantidade_do_ato(None)
    if codigo == nomes.DESFAZIMENTO_ALEM_DO_ACRESCIMO:
        raise DomainError(
            codigo, f"Este acréscimo tem só {detalhe} vaga(s) a desfazer.", 409, campo="quantidade"
        )
    if codigo == nomes.DESFAZIMENTO_COM_PESSOAS_CHAMADAS:
        destinadas = [t["rotulo"] for t in previa["travas"] if t["destinada"]]
        if destinadas:
            raise DomainError(
                codigo,
                f"{'; '.join(destinadas)}: a vaga acrescida já foi destinada à ampla concorrência. "
                "Desfaça antes a destinação, com motivo, na ocupação.",
                409,
            )
        recortes = "; ".join(
            f"{t['rotulo']}: {t['chamadas']} pessoa(s) chamada(s)" for t in previa["travas"]
        )
        raise DomainError(
            codigo,
            "O desfazimento deixaria sem vaga quem já foi chamado ("
            + recortes
            + "). Registre antes o desfecho de quem não vai ocupá-la.",
            409,
        )
    conferir_previa({"recusa": previa["recusa"]})


def desfazer_lote(
    *,
    actor,
    processo_id,
    edital_id,
    lote,
    quantidade,
    motivo,
    pessoas_chamadas,
    chamadas_do_perfil,
    leitura_confirmada,
    idempotency_key,
    correlation_id,
):
    """Desfaz parte do lote: devolve as posições dele, das últimas para as primeiras (D-005)."""
    payload = {
        "edital": str(edital_id),
        "lote": str(lote),
        "quantidade": str(quantidade),
        "motivo": (motivo or "").strip(),
        "leitura": leitura_confirmada or "",
    }
    with comando_de_comissao(
        actor=actor,
        processo_id=processo_id,
        operation=ATO_DE_DESFAZER,
        payload=payload,
        idempotency_key=idempotency_key,
    ) as ctx:
        if ctx.repetido:
            return ctx.desfecho_anterior
        acrescimo_da_097._quantidade_do_ato(quantidade)
        if not payload["motivo"]:
            raise DomainError(
                nomes.MOTIVO_OBRIGATORIO,
                "Diga por que as vagas acrescidas estão sendo desfeitas.",
                422,
                campo="motivo",
            )
        edital = _edital_do_processo(ctx.processo, edital_id)
        previa = previa_do_desfazimento_do_lote(
            edital=edital,
            lote=lote,
            quantidade=quantidade,
            pessoas_chamadas=pessoas_chamadas,
            chamadas_do_perfil=chamadas_do_perfil,
            at=ctx.now,
        )
        conferir_desfazimento(previa)
        _conferir_leitura(previa, leitura_confirmada)
        novo_lote = uuid4()
        registros = []
        for linha in previa["linhas"]:
            devolvidas = previa["porLinha"].get(linha.id)
            if not devolvidas:
                continue
            registros.append(
                AcrescimoDeVagas.objects.create(
                    edital=edital,
                    perfil_id=linha.perfil_id,
                    marco_id=linha.marco_id,
                    lista_id=linha.lista_id,
                    especie=nomes.DESFAZIMENTO,
                    quantidade=len(devolvidas),
                    fundamento=payload["motivo"],
                    desfaz=linha,
                    versao=previa["versao"],
                    registrado_por=str(getattr(actor, "subject", actor)),
                    registrado_em=ctx.now,
                    lote=novo_lote,
                    posicoes=sorted(devolvidas),
                    sequencia=linha.sequencia,
                )
            )
        recortes = _emitir_afetados(
            ctx,
            actor,
            edital,
            previa["perfilId"],
            previa["marcoId"],
            previa,
            motivo=(
                f"Vagas acrescidas desfeitas: {previa['quantidade']}. Motivo: {payload['motivo']}"
            ),
            correlation_id=correlation_id,
        )
        for registro in registros:
            auditar(
                actor=actor,
                permissao=ctx.base.permissao,
                operation=acrescimo_da_097.DESFAZER,
                aggregate=registro,
                now=ctx.now,
                correlation_id=correlation_id,
                reason=_razao(registro, recortes),
                idempotency_key=idempotency_key,
            )
        declarado = {
            "lote": str(novo_lote),
            "desfaz": str(previa["lote"]),
            "posicoesDevolvidas": sorted(previa["volta"]),
            "recortes": recortes,
        }
        ctx.concluir_sem_resultado(201, declarado)
        return declarado


__all__ = [
    "acrescentar_vagas_no_perfil",
    "conferir_desfazimento",
    "conferir_previa",
    "desfazer_lote",
    "previa_do_acrescimo_no_perfil",
    "previa_do_desfazimento_do_lote",
]
