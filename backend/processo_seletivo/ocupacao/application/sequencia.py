"""A sequência de convocação transcrita pela comissão, e a história de fora do sistema (184).

**Transcrição, e não publicação** (FR-8600, D-008 item 1). O Edital já diz como as vagas futuras se
repartem; a comissão leva essa regra ao sistema citando o item, com trilha, e nada do que o Edital
diz muda. O sistema **não infere nem completa** a sequência (FR-8604): ela é o que alguém leu no
Edital e escreveu aqui, e a recusa diz o que falta quando o texto não fecha com o quadro.

**A autoridade é a de quem apura** (D-006): o mesmo `comando_de_comissao` do acréscimo da `097`.

**Os códigos são os deste Perfil** (T-011, conferência 3): a transcrição aceita os códigos das
Modalidades com linha no quadro vigente e o token da linha geral. A tabela de outro Edital — os
subgrupos de PPIQ do 140/2025, por exemplo — não se importa; se o quadro não tem a linha, a posição
não se transcreve, e o tratamento é normativo (Retificação do quadro) ou institucional.
"""

import re
from dataclasses import dataclass, field
from datetime import datetime

from processo_seletivo.avaliacoes.application.trilha import auditar
from processo_seletivo.classificacao.domain.universo import por_identidade
from processo_seletivo.comissoes.application import comando_de_comissao
from processo_seletivo.comissoes.application.comissao import identificador
from processo_seletivo.ocupacao.application.acrescimo import RESERVAS
from processo_seletivo.ocupacao.application.emissao import _edital_do_processo
from processo_seletivo.ocupacao.domain import nomes, reversao
from processo_seletivo.ocupacao.domain import sequencia as conta
from processo_seletivo.ocupacao.models import (
    AcrescimoDeVagas,
    HistoriaExternaRegistrada,
    SequenciaDeConvocacao,
)
from processo_seletivo.publicacoes.application.selectors import effective_version
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.canonical import canonical_sha256

TRANSCREVER = "OCUPACAO_TRANSCREVER_SEQUENCIA"
HISTORIA = "OCUPACAO_REGISTRAR_HISTORIA"
ATO_DE_TRANSCREVER = "ocupacao:transcrever_sequencia"
ATO_DA_HISTORIA = "ocupacao:registrar_historia"

TOKENS_DA_AMPLA = (nomes.TOKEN_DA_AMPLA, "AC")
# "1ª AC", "2) PcD", "3 - PPIQ": o número que a tabela do Edital escreve antes do código.
_ORDINAL = re.compile(r"^\s*\d+\s*[ªº°.)\-–]?\s*")


# --- O Perfil e os códigos -----------------------------------------------------------------------


def perfil_publicado(conteudo, perfil_id):
    return por_identidade((conteudo or {}).get("profiles"), perfil_id) or {}


def tem_modalidade_no_quadro(perfil):
    return any((linha or {}).get("modalityId") for linha in perfil.get("vacancyTable") or [])


def aceita_sequencia(perfil):
    """Se o Perfil é dos que a `184` alcança: reserva publicada e linha de Modalidade no quadro."""
    return perfil.get("reserveType") in RESERVAS and tem_modalidade_no_quadro(perfil)


def recortes_aceitos(perfil):
    """`{recorte: rótulo}` dos recortes que a sequência pode nomear, e `{código: recorte}`.

    O recorte é a identidade da Modalidade com linha no quadro, ou `""` para a linha geral.
    """
    linhas = perfil.get("vacancyTable") or []
    com_linha = {str(linha["modalityId"]) for linha in linhas if (linha or {}).get("modalityId")}
    tem_geral = any(not (linha or {}).get("modalityId") for linha in linhas)
    apontada = perfil.get("generalCompetitionModalityId")
    rotulos, codigos = {}, {}
    if tem_geral:
        rotulos[nomes.LINHA_GERAL] = "Ampla concorrência"
        for token in TOKENS_DA_AMPLA:
            codigos[token] = nomes.LINHA_GERAL
    for modalidade in perfil.get("competitionModalities") or []:
        if not isinstance(modalidade, dict) or not modalidade.get("id"):
            continue
        identidade = str(modalidade["id"])
        codigo = str(modalidade.get("code") or "").strip().upper()
        if apontada and identidade == str(apontada):
            if codigo and tem_geral:
                codigos[codigo] = nomes.LINHA_GERAL
            continue
        if identidade not in com_linha:
            continue
        rotulos[identidade] = modalidade.get("name") or codigo or identidade
        if codigo:
            # O código da Modalidade deste Perfil vence o token: um Edital que chame uma reserva de
            # "AC" seria estranho, mas o código que ele publicou é o que ele quer dizer.
            codigos[codigo] = identidade
    return rotulos, codigos


def ler_posicoes(texto, codigos):
    """`(posições, erros)`: uma linha por posição; linha vazia é ignorada."""
    posicoes, erros = [], []
    for numero, linha in enumerate((texto or "").splitlines(), start=1):
        token = _ORDINAL.sub("", linha).strip().upper()
        if not token:
            continue
        if token in codigos:
            posicoes.append(codigos[token])
        else:
            erros.append({"linha": numero, "codigo": linha.strip()})
    return posicoes, erros


# --- A sequência vigente e o que se consumiu -----------------------------------------------------


@dataclass(frozen=True)
class SequenciaPublicada:
    """A sequência que o próprio Edital publica (184, incremento B, FR-8630).

    Tem os atributos que a ocupação lê da transcrita, para que a destinação, a prévia e a tela não
    distingam as duas — a não ser onde a origem importa: a publicada não se substitui nem se
    transcreve, não declara convocação externa e não leva reversão própria (a do Perfil publicado
    é a que vale).
    """

    id: str
    posicoes: list
    regra_de_fim: str
    fundamento: str
    registrado_em: datetime
    registrado_por: str = ""
    reversao: str = ""
    convocacao_externa: bool = False
    substitui: None = None
    publicada: bool = True
    perfil_id: str = field(default="")


_FIM_PUBLICADO = {"RESTART": nomes.RECOMECA, "END": nomes.ENCERRA}


def sequencia_publicada(*, edital, perfil_id, at=None):
    """A sequência que a versão vigente do Edital publica para o Perfil, ou `None`."""
    versao = effective_version(edital_id=edital.id, at=at)
    declarada = perfil_publicado(versao.content, perfil_id).get("convocationSequence")
    if not isinstance(declarada, dict) or declarada.get("endRule") not in _FIM_PUBLICADO:
        return None
    return SequenciaPublicada(
        id=f"publicada:{versao.id}",
        posicoes=[
            nomes.LINHA_GERAL if p is None else str(p) for p in declarada.get("positions") or []
        ],
        regra_de_fim=_FIM_PUBLICADO[declarada["endRule"]],
        fundamento=f"Publicada no próprio Edital (versão de {versao.valid_from:%d/%m/%Y})",
        registrado_em=versao.valid_from,
        perfil_id=str(perfil_id),
    )


def sequencia_vigente(*, edital, perfil_id):
    """A sequência que vale para o Perfil: a publicada, se houver; senão a transcrita (FR-8630).

    **A publicada vence sempre** — a fonte é uma só (Princípio II). A transcrita é o que a comissão
    leva ao sistema quando o Edital publicado não a tem.
    """
    publicada = sequencia_publicada(edital=edital, perfil_id=perfil_id)
    if publicada is not None:
        return publicada
    return (
        SequenciaDeConvocacao.objects.filter(
            edital=edital, perfil_id=perfil_id, substituida_por__isnull=True
        )
        .order_by("-registrado_em")
        .first()
    )


def registros_do_perfil(*, edital, perfil_id, marco_id):
    """As linhas do acréscimo do Perfil — acréscimos e desfazimentos com lote —, na ordem."""
    return list(
        AcrescimoDeVagas.objects.filter(
            edital=edital, perfil_id=perfil_id, marco_id=marco_id, lote__isnull=False
        ).order_by("registrado_em", "id")
    )


def consumidas_do_perfil(registros):
    return conta.consumidas((r.especie, r.posicoes) for r in registros)


def avisos_da_retificacao(*, edital, antes, depois):
    """O que a Retificação da sequência publicada não alcança: `[(perfil_id, frase)]` (FR-8631).

    A vaga já destinada guarda a lista no próprio registro, e a sequência nova vale da próxima
    posição livre em diante, contada pelo índice. Por isso é aviso, e não recusa: nada do que já
    aconteceu muda, e quem retifica precisa saber disso antes de assinar.
    """
    avisos = []
    for perfil in antes.get("profiles") or []:
        anterior = perfil.get("convocationSequence")
        novo = perfil_publicado(depois, perfil.get("id"))
        nova = novo.get("convocationSequence")
        if not isinstance(anterior, dict) or not novo or nova == anterior:
            continue
        if not anterior.get("positions") or (isinstance(nova, dict) and not nova.get("positions")):
            # Vazia, a de antes é a que o rascunho em edição já retirou; a nova, a conferência do
            # ato a recusa dizendo por quê.
            continue
        consumidas = set()
        por_marco = {}
        for registro in AcrescimoDeVagas.objects.filter(
            edital=edital, perfil_id=perfil["id"], lote__isnull=False
        ).order_by("registrado_em", "id"):
            por_marco.setdefault(registro.marco_id, []).append(registro)
        for registros in por_marco.values():
            consumidas |= consumidas_do_perfil(registros)
        if not consumidas:
            continue
        if not isinstance(nova, dict):
            frase = (
                f"A sequência de convocação do Perfil {perfil.get('code')} sai do Edital, e "
                f"{len(consumidas)} posição(ões) dela já destinaram vaga. Essas vagas ficam nas "
                "listas em que estão; as próximas esperam a comissão transcrever uma sequência."
            )
        else:
            alteradas = conta.posicoes_alteradas(
                anterior.get("positions") or [],
                nova.get("positions") or [],
                consumidas,
                regra_nova=_FIM_PUBLICADO.get(nova.get("endRule")),
            )
            if not alteradas:
                continue
            frase = (
                f"A sequência de convocação do Perfil {perfil.get('code')} muda posição que já "
                f"destinou vaga ({', '.join(f'{p}ª' for p in alteradas)}). Essas vagas ficam nas "
                "listas em que estão; a sequência nova vale da próxima posição livre em diante."
            )
        avisos.append((str(perfil["id"]), frase))
    return avisos


def posicoes_do_recorte(*, edital, perfil_id, marco_id, lista_id):
    """As posições da sequência que destinaram vaga a este recorte, e que não foram devolvidas.

    É o que a convocação cita num Edital com grupos (204, FR-10820): quem decidiu de que lista era a
    vaga foi a sequência, e só depois, dentro da lista, veio o grupo. Uma consulta.
    """
    registros = registros_do_perfil(edital=edital, perfil_id=perfil_id, marco_id=marco_id)
    do_recorte = [r for r in registros if str(r.lista_id or "") == str(lista_id or "")]
    return sorted(consumidas_do_perfil(do_recorte))


def historia_registrada(sequencia):
    if sequencia is None or getattr(sequencia, "publicada", False):
        return None
    return HistoriaExternaRegistrada.objects.filter(sequencia__in=_cadeia(sequencia)).first()


def _cadeia(sequencia):
    """A sequência e as que ela substituiu: a história registrada vale para a linhagem inteira."""
    cadeia, atual = [], sequencia
    while atual is not None:
        cadeia.append(atual)
        atual = atual.substitui
    return cadeia


def declara_convocacao_externa(sequencia):
    return any(item.convocacao_externa for item in _cadeia(sequencia)) if sequencia else False


def reversao_transcrita(*, edital, perfil_id):
    """A volta à ampla transcrita, para a emissão (FR-8611, T-009) — ou `None`."""
    vigente = sequencia_vigente(edital=edital, perfil_id=perfil_id)
    if vigente is None or vigente.reversao not in nomes.ESPECIES_DE_REVERSAO:
        return None
    return vigente.reversao


# --- A leitura para a tela (UX-1080) -------------------------------------------------------------


def leitura_da_sequencia(*, edital, perfil_id, marco_id, at=None):
    """O que o bloco da ocupação mostra: a sequência, as posições, a próxima livre, a história."""
    versao = effective_version(edital_id=edital.id, at=at)
    perfil = perfil_publicado(versao.content, perfil_id)
    if not aceita_sequencia(perfil):
        return None
    rotulos, codigos = recortes_aceitos(perfil)
    vigente = sequencia_vigente(edital=edital, perfil_id=perfil_id)
    registros = registros_do_perfil(edital=edital, perfil_id=perfil_id, marco_id=marco_id)
    consumidas = consumidas_do_perfil(registros)
    quem_consumiu = {}
    for registro in registros:
        if registro.especie == nomes.ACRESCIMO:
            for posicao in registro.posicoes or ():
                quem_consumiu[int(posicao)] = registro
    posicoes = []
    proxima = None
    if vigente is not None:
        livres = conta.proximas(
            consumidas, 1, comprimento=len(vigente.posicoes), regra=vigente.regra_de_fim
        )
        proxima = livres[0] if livres else None
        for indice, recorte in enumerate(vigente.posicoes, start=1):
            if indice in consumidas:
                # A lista em que a vaga **está**: a Retificação da sequência não a move (FR-8631).
                recorte = str(quem_consumiu[indice].lista_id or "")
            posicoes.append(
                {
                    "numero": indice,
                    "recorte": recorte,
                    "rotulo": rotulos.get(recorte, "linha que o quadro vigente não tem"),
                    "foraDoQuadro": recorte not in rotulos,
                    "consumida": indice in consumidas,
                    "lote": quem_consumiu.get(indice) if indice in consumidas else None,
                    "proxima": indice == proxima,
                }
            )
    # As voltas além da primeira, consumidas pela regra que recomeça: a tela as conta sem listar
    # cinquenta linhas de novo.
    alem = sorted(p for p in consumidas if vigente is not None and p > len(vigente.posicoes))
    historia = historia_registrada(vigente)
    return {
        "vigente": vigente,
        "posicoes": posicoes,
        "consumidas": len(consumidas),
        "alemDaPrimeiraVolta": len(alem),
        "proxima": proxima,
        "restantes": (
            conta.restantes(
                consumidas, comprimento=len(vigente.posicoes), regra=vigente.regra_de_fim
            )
            if vigente is not None
            else None
        ),
        "codigos": sorted(codigos),
        # O código com que a tela reescreve a sequência vigente, para substituí-la: o da Modalidade
        # e, para a linha geral, o token.
        "codigoDoRecorte": {
            **{r: c for c, r in sorted(codigos.items(), reverse=True)},
            nomes.LINHA_GERAL: nomes.TOKEN_DA_AMPLA,
        },
        "rotulos": rotulos,
        "convocacaoExterna": declara_convocacao_externa(vigente),
        "historia": historia,
        "historiaPendente": declara_convocacao_externa(vigente) and historia is None,
        "reversaoPublicada": reversao.declarada(perfil),
        "lotes": lotes_do_perfil(registros, rotulos),
    }


def lotes_do_perfil(registros, rotulos):
    """Os acréscimos do Perfil, um por lote, com o que cada um ainda tem para desfazer."""
    por_lote, devolvidas_por_acrescimo, ordem = {}, {}, []
    for registro in registros:
        if registro.especie == nomes.DESFAZIMENTO:
            devolvidas_por_acrescimo.setdefault(registro.desfaz_id, []).extend(
                registro.posicoes or ()
            )
            continue
        if registro.lote not in por_lote:
            por_lote[registro.lote] = []
            ordem.append(registro.lote)
        por_lote[registro.lote].append(registro)
    lotes = []
    for lote in ordem:
        linhas = por_lote[lote]
        tomadas = [p for linha in linhas for p in linha.posicoes or ()]
        devolvidas = [p for linha in linhas for p in devolvidas_por_acrescimo.get(linha.id, [])]
        primeira = linhas[0]
        lotes.append(
            {
                "lote": lote,
                "registro": primeira,
                "quantidade": len(tomadas),
                "restante": len(tomadas) - len(devolvidas),
                "posicoes": sorted(int(p) for p in tomadas),
                "devolvidas": sorted(int(p) for p in devolvidas),
                "porRecorte": [
                    {
                        "rotulo": rotulos.get(str(linha.lista_id or ""), str(linha.lista_id)),
                        "quantidade": linha.quantidade,
                    }
                    for linha in linhas
                ],
            }
        )
    return lotes


# --- A transcrição -------------------------------------------------------------------------------


def previa_da_transcricao(*, edital, perfil_id, texto, regra_de_fim, at=None):
    """A sequência lida, posição a posição, e as recusas que o ato daria — sem gravar nada."""
    versao = effective_version(edital_id=edital.id, at=at)
    perfil = perfil_publicado(versao.content, perfil_id)
    rotulos, codigos = recortes_aceitos(perfil)
    posicoes, erros = ler_posicoes(texto, codigos)
    vigente = sequencia_vigente(edital=edital, perfil_id=perfil_id)
    return {
        "versao": versao,
        "perfil": perfil,
        "posicoes": [
            {"numero": i, "recorte": r, "rotulo": rotulos[r]}
            for i, r in enumerate(posicoes, start=1)
        ],
        "erros": erros,
        "codigosAceitos": sorted(codigos),
        "vigente": vigente,
        "regraDeFim": regra_de_fim,
        "assinatura": canonical_sha256(
            {
                "posicoes": posicoes,
                "regra": regra_de_fim or "",
                "vigente": str(vigente.id) if vigente is not None else None,
            }
        ),
        "_lidas": posicoes,
    }


def transcrever_sequencia(
    *,
    actor,
    processo_id,
    edital_id,
    perfil_id,
    marco_id,
    texto,
    regra_de_fim,
    fundamento,
    leitura_confirmada,
    idempotency_key,
    correlation_id,
    convocacao_externa=False,
    reversao_transcrita_="",
    substitui_id=None,
    motivo="",
):
    """Registra a sequência, ou a substitui preservando as posições consumidas (FR-8605)."""
    payload = {
        "edital": str(edital_id),
        "perfil": str(perfil_id),
        "texto": texto or "",
        "regra": regra_de_fim or "",
        "fundamento": (fundamento or "").strip(),
        "externa": bool(convocacao_externa),
        "reversao": reversao_transcrita_ or "",
        "substitui": str(substitui_id or ""),
        "motivo": (motivo or "").strip(),
        "leitura": leitura_confirmada or "",
    }
    with comando_de_comissao(
        actor=actor,
        processo_id=processo_id,
        operation=ATO_DE_TRANSCREVER,
        payload=payload,
        idempotency_key=idempotency_key,
    ) as ctx:
        if ctx.repetido:
            return ctx.desfecho_anterior
        edital = _edital_do_processo(ctx.processo, edital_id)
        perfil_id = identificador(perfil_id)
        previa = previa_da_transcricao(
            edital=edital, perfil_id=perfil_id, texto=texto, regra_de_fim=regra_de_fim, at=ctx.now
        )
        conferir_transcricao(
            previa,
            fundamento=payload["fundamento"],
            reversao_transcrita_=payload["reversao"],
            substitui_id=substitui_id,
            motivo=payload["motivo"],
            edital=edital,
            marco_id=identificador(marco_id),
        )
        if (leitura_confirmada or "") != previa["assinatura"]:
            raise DomainError(
                nomes.LEITURA_DO_RECORTE_MUDOU,
                "A sequência vigente mudou desde que a conferência foi aberta: confira de novo.",
                409,
            )
        registro = SequenciaDeConvocacao.objects.create(
            edital=edital,
            perfil_id=perfil_id,
            posicoes=previa["_lidas"],
            regra_de_fim=regra_de_fim,
            reversao=payload["reversao"],
            fundamento=payload["fundamento"],
            convocacao_externa=bool(convocacao_externa),
            substitui=previa["vigente"] if substitui_id else None,
            motivo_da_substituicao=payload["motivo"] if substitui_id else "",
            versao=previa["versao"],
            registrado_por=str(getattr(actor, "subject", actor)),
            registrado_em=ctx.now,
        )
        auditar(
            actor=actor,
            permissao=ctx.base.permissao,
            operation=TRANSCREVER,
            aggregate=registro,
            now=ctx.now,
            correlation_id=correlation_id,
            reason=(
                f"Sequência de {len(registro.posicoes)} posições do Perfil {perfil_id}, "
                f"regra de fim {registro.regra_de_fim}. Fundamento: {registro.fundamento}. "
                + (f"Reversão transcrita: {registro.reversao}. " if registro.reversao else "")
                + (
                    f"Substitui {registro.substitui_id}: {registro.motivo_da_substituicao}. "
                    if registro.substitui_id
                    else ""
                )
                + ("Declara convocação fora do sistema." if registro.convocacao_externa else "")
            ),
            idempotency_key=idempotency_key,
        )
        declarado = {"sequencia": str(registro.id), "posicoes": len(registro.posicoes)}
        ctx.concluir_sem_resultado(201, declarado)
        return declarado


def recusa_da_publicada():
    """A recusa de transcrever onde o Edital publica a sequência (FR-8630).

    Aponta a Retificação como saída desde a `225`, que deu o campo à tela (FR-8631). A porta da
    tela a usa também no GET, que abria o formulário de substituir.
    """
    return DomainError(
        nomes.SEQUENCIA_PUBLICADA,
        "O próprio Edital publica a sequência de convocação deste Perfil: ela é a que vale, e "
        "não se transcreve nem se substitui outra. Para corrigi-la, retifique o Edital.",
        409,
    )


def conferir_transcricao(
    previa, *, fundamento, reversao_transcrita_, substitui_id, motivo, edital, marco_id
):
    """As recusas da transcrição, na ordem do contrato (`contracts/atos.md`)."""
    perfil = previa["perfil"]
    if perfil.get("reserveType") not in RESERVAS:
        raise DomainError(
            nomes.ACRESCIMO_SEM_CADASTRO_DE_RESERVA,
            "Este Perfil não publicou cadastro de reserva: não há vaga futura a repartir.",
            409,
        )
    if not tem_modalidade_no_quadro(perfil):
        raise DomainError(
            nomes.SEQUENCIA_SEM_MODALIDADE,
            "Este Perfil não reparte vagas entre modalidades: a vaga acrescida vai à ampla "
            "concorrência, sem sequência.",
            409,
        )
    if previa["erros"]:
        primeiro = previa["erros"][0]
        raise DomainError(
            nomes.POSICAO_FORA_DO_QUADRO,
            f"A linha {primeiro['linha']} («{primeiro['codigo']}») não nomeia nenhuma linha do "
            "quadro de vagas deste Perfil. Os códigos aceitos são: "
            + ", ".join(previa["codigosAceitos"])
            + ". Se o Edital nomeia um subgrupo que o quadro não tem, a sequência não se "
            "transcreve: o quadro precisa da linha, por Retificação, ou a instituição decide como "
            "ler a tabela.",
            422,
            campo="texto",
        )
    if not previa["posicoes"]:
        raise DomainError(
            nomes.SEQUENCIA_VAZIA, "Escreva ao menos uma posição.", 422, campo="texto"
        )
    if previa["regraDeFim"] not in nomes.REGRAS_DE_FIM:
        raise DomainError(
            nomes.REGRA_DE_FIM_OBRIGATORIA,
            "Diga o que o Edital manda quando as posições acabam: recomeçar do início, ou "
            "encerrar.",
            422,
            campo="regra_de_fim",
        )
    if not fundamento:
        raise DomainError(
            nomes.FUNDAMENTO_OBRIGATORIO,
            "Cite o item do Edital de onde a sequência foi transcrita.",
            422,
            campo="fundamento",
        )
    if reversao_transcrita_:
        if reversao_transcrita_ not in nomes.ESPECIES_DE_REVERSAO:
            raise DomainError(
                nomes.REVERSAO_INVALIDA, "Espécie de reversão desconhecida.", 422, campo="reversao"
            )
        if reversao.declarada(perfil) is not None:
            raise DomainError(
                nomes.REVERSAO_JA_PUBLICADA,
                "O Perfil publicado já declara a reversão: ela vale como publicada, e não se "
                "transcreve.",
                409,
                campo="reversao",
            )
    vigente = previa["vigente"]
    if getattr(vigente, "publicada", False):
        raise recusa_da_publicada()
    if vigente is not None and str(substitui_id or "") != str(vigente.id):
        raise DomainError(
            nomes.SEQUENCIA_VIGENTE_EXISTENTE,
            "Este Perfil já tem sequência registrada: substitua-a, dizendo por quê.",
            409,
        )
    if vigente is None and substitui_id:
        raise DomainError(nomes.SEQUENCIA_SUBSTITUIDA, "A sequência citada não é a vigente.", 409)
    if vigente is not None:
        if not motivo:
            raise DomainError(
                nomes.MOTIVO_OBRIGATORIO,
                "Diga por que a sequência está sendo substituída.",
                422,
                campo="motivo",
            )
        consumidas = consumidas_do_perfil(
            registros_do_perfil(edital=edital, perfil_id=vigente.perfil_id, marco_id=marco_id)
        )
        alteradas = conta.posicoes_alteradas(
            vigente.posicoes, previa["_lidas"], consumidas, regra_nova=previa["regraDeFim"]
        )
        if alteradas:
            raise DomainError(
                nomes.SUBSTITUICAO_ALTERA_CONSUMIDAS,
                "A sequência nova mudaria o recorte de posição já consumida ("
                + ", ".join(f"{p}ª" for p in alteradas)
                + "): a vaga já destinada não muda de recorte por transcrição.",
                409,
            )


# --- A história de fora do sistema (FR-8626) ------------------------------------------------------


def registrar_historia(
    *, actor, processo_id, edital_id, perfil_id, fundamento, idempotency_key, correlation_id
):
    """Que a comissão terminou de levar ao sistema o que aconteceu fora dele."""
    payload = {
        "edital": str(edital_id),
        "perfil": str(perfil_id),
        "fundamento": (fundamento or "").strip(),
    }
    with comando_de_comissao(
        actor=actor,
        processo_id=processo_id,
        operation=ATO_DA_HISTORIA,
        payload=payload,
        idempotency_key=idempotency_key,
    ) as ctx:
        if ctx.repetido:
            return ctx.desfecho_anterior
        edital = _edital_do_processo(ctx.processo, edital_id)
        vigente = sequencia_vigente(edital=edital, perfil_id=identificador(perfil_id))
        if vigente is None or not declara_convocacao_externa(vigente):
            raise DomainError(
                nomes.HISTORIA_SEM_DECLARACAO,
                "A sequência deste Perfil não declarou convocação fora do sistema.",
                409,
            )
        if historia_registrada(vigente) is not None:
            raise DomainError(
                nomes.HISTORIA_JA_REGISTRADA, "A história deste Perfil já foi registrada.", 409
            )
        if not payload["fundamento"]:
            raise DomainError(
                nomes.FUNDAMENTO_OBRIGATORIO,
                "Diga o que foi conferido para dar a história por completa.",
                422,
                campo="fundamento",
            )
        registro = HistoriaExternaRegistrada.objects.create(
            sequencia=vigente,
            fundamento=payload["fundamento"],
            registrado_por=str(getattr(actor, "subject", actor)),
            registrado_em=ctx.now,
        )
        auditar(
            actor=actor,
            permissao=ctx.base.permissao,
            operation=HISTORIA,
            aggregate=registro,
            now=ctx.now,
            correlation_id=correlation_id,
            reason=f"História de fora do sistema registrada. Fundamento: {registro.fundamento}.",
            idempotency_key=idempotency_key,
        )
        declarado = {"historia": str(registro.id)}
        ctx.concluir_sem_resultado(201, declarado)
        return declarado


__all__ = [
    "aceita_sequencia",
    "avisos_da_retificacao",
    "leitura_da_sequencia",
    "previa_da_transcricao",
    "registrar_historia",
    "reversao_transcrita",
    "sequencia_vigente",
    "transcrever_sequencia",
]
