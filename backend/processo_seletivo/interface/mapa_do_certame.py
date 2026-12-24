"""O mapa do certame na Revisão: como o Edital vai andar, por Perfil (199, FR-10126 a FR-10135).

**Fiel à configuração, e sem regra nova** (D-008). A sequência é a da `jornada()` da `094`, lida sem
marco selecionado, como o andamento da `127` já a lê — e com a mesma correção do sorteio que tem
Etapa de habilitação. As frases do marco são as do documento do Edital (`pdf.frases_da_ordem`,
`pdf.frases_do_corte`, `pdf.frase_do_recurso`): o mapa não redige a regra de novo, e por isso não
pode dizer coisa diferente do que o Edital publica. O resto de cada coluna é a configuração dita em
palavras — o caráter, o alcance, os efeitos da `164`, a nota mínima —, e nunca uma conta.

**Nenhum dado de candidato.** Lê o snapshot do rascunho, as pendências que a Revisão já montou e o
contexto dos modelos. Números de candidatos são da Simulação do processo seletivo.

**Quando, só o que a configuração diz** (FR-10132, R-011). A data vem do Evento, quando há Evento;
o recurso do marco tem prazo relativo; e o que o rascunho não data — a relação das inscrições, o
resultado do marco, a convocação para as vagas — se diz "no ato", e não se inventa.
"""

from dataclasses import dataclass, field

from processo_seletivo.editais.domain import etapas as etapas_do_edital
from processo_seletivo.editais.domain import marcos as marcos_do_edital
from processo_seletivo.editais.domain import modelos_de_etapa
from processo_seletivo.editais.domain.validation import CONFERENCIA_DO_RECURSO
from processo_seletivo.publicacoes.infrastructure import pdf
from processo_seletivo.resultados.domain import efeito as efeitos

#: Os seis tipos de publicação (FR-10132), na ordem da legenda: chave, nome e marca.
TIPOS_DE_PUBLICACAO = (
    ("inscricoes", "Relação das inscrições"),
    ("convocacao_etapa", "Convocação para a Etapa"),
    ("resultado_etapa", "Resultado da Etapa"),
    ("recurso", "Prazo de recurso"),
    ("resultado_classificatorio", "Resultado classificatório"),
    ("convocacao_vagas", "Convocação para as vagas"),
)
NOME_DO_TIPO = dict(TIPOS_DE_PUBLICACAO)

#: As passagens que a configuração declara (FR-10131).
ELIMINA, MOVE, CORTE = "elimina", "move entre listas", "corte"

NO_ATO = "no ato, depois da publicação do Edital"

#: Os papéis da publicação própria da `185`, no tipo do mapa.
TIPO_DO_PAPEL = {
    "CONVOCACAO": ("convocacao_etapa", "convocação para a Etapa"),
    "PRELIMINAR": ("resultado_etapa", "resultado preliminar"),
    "RECURSO": ("recurso", "contra o resultado preliminar"),
    "DEFINITIVA": ("resultado_etapa", "resultado definitivo"),
}


@dataclass
class Ponto:
    tipo: str  # "inscricao", "etapa", "marco", "conducao"
    categoria: str
    titulo: str
    quando: str = ""
    resumo: list = field(default_factory=list)
    participa: str = ""
    prossegue: list = field(default_factory=list)
    candidato_ve: str = ""
    passagem: str = ""
    publicacoes: list = field(default_factory=list)
    a_confirmar: list = field(default_factory=list)
    frases_do_documento: list = field(default_factory=list)
    avisos: list = field(default_factory=list)
    identidade: str = ""


def _instante(texto):
    from datetime import datetime

    from processo_seletivo.shared.tempo import ZONA

    if not texto:
        return ""
    try:
        valor = texto if isinstance(texto, datetime) else datetime.fromisoformat(str(texto))
    except ValueError:
        return ""
    return valor.astimezone(ZONA).strftime("%d/%m/%Y")


def _periodo(evento):
    if not evento:
        return ""
    inicio, fim = _instante(evento.get("startAt")), _instante(evento.get("endAt"))
    if inicio and fim and fim != inicio:
        return f"{inicio} a {fim}"
    return inicio


def _aspas(texto):
    return f"«{texto}»"


def _enumerar(itens):
    itens = [item for item in itens if item]
    if len(itens) <= 1:
        return "".join(itens)
    return ", ".join(itens[:-1]) + " e " + itens[-1]


def _publicacao(tipo, nome, quando):
    return {"tipo": tipo, "rotulo_do_tipo": NOME_DO_TIPO[tipo], "nome": nome, "quando": quando}


# --- a Etapa -----------------------------------------------------------------------------------


def _favoravel(etapa):
    return _aspas(etapa.get("rotuloFavoravel") or "favorável")


def _desfavoravel(etapa):
    return _aspas(etapa.get("rotuloDesfavoravel") or "desfavorável")


def _resumo_da_etapa(etapa):
    partes = []
    if etapa.get("forma") == modelos_de_etapa.DECISORIA:
        partes += ["com decisão", f"{_favoravel(etapa)} / {_desfavoravel(etapa)}"]
    else:
        maxima = etapa.get("maximumScore")
        partes.append(
            f"com pontuação, até {pdf.humano.decimal(maxima)}" if maxima else "com pontuação"
        )
        if etapa.get("criteria"):
            partes.append("barema")
    if etapa.get("eliminatory"):
        partes.append("eliminatória")
    if etapa.get("classificatory"):
        partes.append("classificatória")
    if etapa.get("weight") is not None:
        partes.append(f"peso {pdf.humano.decimal(etapa['weight'])}")
    codigos = etapa.get("modalityCodes")
    partes.append(
        "todas as inscrições"
        if codigos is None
        else f"só {_enumerar(list(codigos))}"
        if codigos
        else "Modalidades a completar"
    )
    if etapa.get("evaluationsPerRegistration"):
        partes.append(f"{etapa['evaluationsPerRegistration']} avaliações por inscrição")
    if etapa.get("ownResultPublication"):
        partes.append("publicações próprias")
    return [" · ".join(partes)]


def _efeito_em_palavras(efeito):
    """O efeito **lido pelo domínio** (`efeito_desfavoravel`, `efeito_da_ausencia`), em palavras.

    Nunca o valor cru do conteúdo: o nulo de uma Etapa restrita e eliminatória — a da API do
    rascunho, ou a do acervo reaproveitado — é *elimina* para o motor (a decisão da `164` de que o
    nulo não é o padrão), e lê-lo aqui como retirada faria o mapa dizer o contrário do que o GPS
    faz.
    """
    if efeito == efeitos.RETIRA_DA_RESERVA:
        return "deixa de concorrer pela reserva e passa a concorrer só na ampla concorrência"
    return "sai do processo seletivo"


def _destino_da_etapa(etapa, pendentes):
    """Quem prossegue e a passagem, ditos pela configuração (FR-10129, FR-10144)."""
    restrita = etapa.get("modalityCodes") is not None
    eliminatoria = bool(etapa.get("eliminatory"))
    decisoria = etapa.get("forma") == modelos_de_etapa.DECISORIA
    frases, passagem = [], ""
    if not decisoria and modelos_de_etapa.ELIMINATORIA in pendentes:
        return ["a confirmar: se a Etapa elimina quem ficar abaixo da nota mínima"], ""
    if not eliminatoria:
        return ["todos — a Etapa não elimina"], ""
    if decisoria:
        frases.append(f"{_favoravel(etapa)}: segue no processo.")
    else:
        minima = etapa.get("minimumScore")
        frases.append(
            f"quem tirar {pdf.humano.decimal(minima)} ou mais."
            if minima is not None
            else "a nota mínima ainda não foi informada."
        )
    if not restrita:
        frases.append(
            f"{_desfavoravel(etapa) if decisoria else 'Abaixo da nota mínima'}: sai do processo "
            "seletivo."
        )
        return frases, ELIMINA
    if modelos_de_etapa.EFEITO_DESFAVORAVEL in pendentes:
        frases.append(
            f"{_desfavoravel(etapa) if decisoria else 'Abaixo da nota mínima'}: a confirmar."
        )
    else:
        desfavoravel = efeitos.efeito_desfavoravel(etapa)
        frases.append(
            f"{_desfavoravel(etapa) if decisoria else 'Abaixo da nota mínima'}: "
            f"{_efeito_em_palavras(desfavoravel)}."
        )
        passagem = MOVE if desfavoravel == efeitos.RETIRA_DA_RESERVA else ELIMINA
    if modelos_de_etapa.EFEITO_DA_AUSENCIA in pendentes:
        frases.append("Quem não comparece: a confirmar.")
    else:
        ausencia = efeitos.efeito_da_ausencia(etapa)
        frases.append(f"Quem não comparece: {_efeito_em_palavras(ausencia)}.")
        if ausencia == efeitos.ELIMINA and not passagem:
            passagem = ELIMINA
    return frases, passagem


def _quem_participa_da_etapa(etapa, anterior, alimentada_por):
    if alimentada_por is not None:
        base = f"só quem está na faixa de {pdf.resultado_do_marco(alimentada_por) or 'o marco'}"
    elif anterior is not None:
        base = f"quem segue no processo depois de {_aspas(anterior.get('name') or '')}"
    else:
        base = "todas as inscrições enviadas"
    codigos = etapa.get("modalityCodes")
    if codigos is None:
        return base + "."
    if not codigos:
        return base + ", nas Modalidades que ainda faltam marcar."
    return f"{base}, só quem concorre por {_enumerar(list(codigos))}."


def _o_que_o_candidato_ve(etapa):
    if etapa.get("forma") == modelos_de_etapa.DECISORIA:
        frase = f"{_favoravel(etapa)} ou {_desfavoravel(etapa)}"
    elif etapa.get("criteria"):
        frase = "a pontuação de cada critério do barema"
    else:
        frase = "a nota"
    if etapa.get("ownResultPublication"):
        frase += ", na convocação e nos resultados publicados à parte; pode recorrer do preliminar"
    return frase + "."


def _publicacoes_da_etapa(snapshot, etapa):
    if not etapa.get("ownResultPublication"):
        return []
    eventos = etapas_do_edital.eventos_do_resultado(snapshot, etapa.get("id"))
    saida = []
    for papel in ("CONVOCACAO", "PRELIMINAR", "RECURSO", "DEFINITIVA"):
        tipo, nome = TIPO_DO_PAPEL[papel]
        evento = eventos.get(papel)
        saida.append(_publicacao(tipo, nome, _periodo(evento) if evento else "sem Evento"))
    return saida


# --- o marco -----------------------------------------------------------------------------------


def _resumo_do_marco(snapshot, perfil, marco, etapas):
    """A linha do marco (FR-10128): como ordena, se corta, a que Etapa leva.

    **Pela resolução, e não pela chave do marco** (030, FR-429). O marco que usa o método comum do
    Edital não tem `drawMethod` próprio, e ler só essa chave fazia o mapa dizer "ordem pela nota
    final" dos três modelos do GPS por sorteio (achado de 22/12/2026).
    """
    sorteia = marcos_do_edital.marco_ordena_por_sorteio(
        snapshot, perfil_id=perfil.get("id"), marco_id=marco.get("id")
    )
    partes = ["ordem por sorteio" if sorteia else "ordem pela nota final"]
    regra = marco.get("cutRule")
    if isinstance(regra, dict):
        partes.append("corta")
        governada = pdf.por_identificador(etapas).get(str(regra.get("governedStage") or ""))
        partes.append(
            f"alimenta {_aspas(governada.get('name') or '')}" if governada else "não alimenta Etapa"
        )
    return [" · ".join(partes)]


def _frases_do_marco(snapshot, perfil, marco, etapas):
    """O que o documento do Edital diz do marco, frase a frase — o mapa não redige de novo."""
    frases = list(pdf.frases_da_ordem(snapshot, perfil, marco))
    frases += pdf.frases_do_corte(
        marco, pdf.por_identificador(etapas), sem_cadastro=True, perfil=perfil
    )
    return [frase for frase in frases if frase]


def _destino_do_marco(marco, etapas):
    regra = marco.get("cutRule")
    if not isinstance(regra, dict):
        return ["todos, na ordem do marco."], ""
    governada = pdf.por_identificador(etapas).get(str(regra.get("governedStage") or ""))
    if governada:
        return [
            f"os que a regra de corte alcança seguem para {_aspas(governada.get('name') or '')}.",
            "Os demais param aqui.",
        ], CORTE
    return ["os que a regra de corte alcança, na ordem; os demais param aqui."], CORTE


def _publicacoes_do_marco(marco):
    saida = [_publicacao("resultado_classificatorio", pdf.resultado_do_marco(marco), NO_ATO)]
    janela = marco.get("appealWindow")
    if isinstance(janela, dict) and janela.get("admits") and pdf.prazo_do_recurso(marco):
        saida.append(
            _publicacao(
                "recurso",
                f"contra o resultado {pdf.resultado_do_marco(marco)}",
                f"{pdf.prazo_do_recurso(marco)}, contados da divulgação do resultado",
            )
        )
    return saida


def _publica_recurso(marco):
    janela = marco.get("appealWindow")
    return isinstance(janela, dict)


# --- a montagem --------------------------------------------------------------------------------


def _avisos_por_ponto(pendencias, url_da_etapa):
    """`{(tipo, identidade): [aviso]}` pelos caminhos das pendências (R-012, D-009)."""
    import re

    da_etapa = re.compile(r"^/stages/id=([^/]+)")
    do_marco = re.compile(r"/classificationMilestones/id=([^/]+)")
    saida, do_recurso = {}, []
    for item in pendencias or []:
        aviso = {
            "mensagem": item.get("mensagem") or "",
            "severidade": item.get("severidade") or "",
            "url": url_da_etapa(item) if item.get("corrigivel") else "",
            "rotulo": f"Corrigir em {item.get('rotulo_etapa')}" if item.get("rotulo_etapa") else "",
        }
        campo = item.get("campo") or ""
        if item.get("codigo") == modelos_de_etapa.DECISAO_A_CONFIRMAR:
            # A decisão pendente já está no ponto como *a confirmar* (FR-10144); repeti-la como
            # aviso diria a mesma coisa duas vezes no mesmo lugar.
            continue
        if item.get("codigo") == CONFERENCIA_DO_RECURSO:
            do_recurso.append(aviso)
        elif casou := do_marco.search(campo):
            saida.setdefault(("marco", casou.group(1)), []).append(aviso)
        elif casou := da_etapa.match(campo):
            saida.setdefault(("etapa", casou.group(1)), []).append(aviso)
    return saida, do_recurso


def _sequencia(etapas, marcos, expectativa):
    """Os pontos brutos da `jornada()`, como o andamento os lê (FR-10127, D-008)."""
    from processo_seletivo.avaliacoes.domain.previsao import forma_publicada
    from processo_seletivo.classificacao.domain.jornada import jornada
    from processo_seletivo.interface.andamento import _habilitacao_antes_do_sorteio

    publicadas = [
        {
            "id": str(e.get("id")),
            "name": e.get("name") or "",
            "order": e.get("order") or 0,
            "forma": forma_publicada(e),
        }
        for e in etapas
        if e.get("id")
    ]
    if not marcos:
        return [{"tipo": "fora", "etapa": e} for e in sorted(publicadas, key=lambda e: e["order"])]
    com_sub = [
        {**m, "sub": indice, "stages": [str(s) for s in m.get("stages") or []]}
        for indice, m in enumerate(marcos)
    ]
    return _habilitacao_antes_do_sorteio(jornada(publicadas, com_sub, 0))


def _ponto_da_inscricao(snapshot):
    periodo = next(
        (e for e in snapshot.get("schedule") or [] if e.get("isRegistrationPeriod")), None
    )
    fim = _instante((periodo or {}).get("endAt")) if periodo else ""
    return Ponto(
        tipo="inscricao",
        categoria="Inscrição",
        titulo=(periodo or {}).get("description") or "Inscrições",
        quando=_periodo(periodo) if periodo else "sem período de inscrições marcado",
        participa="quem se inscreve.",
        prossegue=["todas as inscrições enviadas."],
        candidato_ve="o comprovante da inscrição.",
        publicacoes=[
            _publicacao(
                "inscricoes",
                "relação das inscrições, por lista de concorrência",
                f"no ato, depois do período de inscrições{f' (até {fim})' if fim else ''}",
            )
        ],
    )


def _ponto_da_conducao(perfil, marcos):
    ultimo = marcos[-1] if marcos else None
    from processo_seletivo.publicacoes.domain.vocabulario_da_regra import (
        ATENDE_PESSOALMENTE,
        ATENDE_POR_OUTRO_CANAL,
        FORMA_DE_CONVOCACAO_POR_REDACAO,
        NADA_A_FAZER,
        REDACAO_2,
    )

    # A forma de comunicação como o documento a escreve (149): o veículo é do ato, e não do Edital.
    forma = FORMA_DE_CONVOCACAO_POR_REDACAO[REDACAO_2].get(perfil.get("callForm") or "", "")
    # E o que a pessoa faz ali, pelo que o Edital declara (217): sem declaração, os documentos vão
    # por aqui.
    na_area = {
        ATENDE_PESSOALMENTE: "vê onde e o que levar",
        ATENDE_POR_OUTRO_CANAL: "vê como atender",
        NADA_A_FAZER: "lê que não precisa fazer nada",
    }.get(perfil.get("callAttendance"), "envia os documentos")
    return Ponto(
        tipo="conducao",
        categoria="Condução",
        titulo="Convocação para as vagas",
        quando="depois do resultado final",
        participa=(
            f"a faixa de {pdf.resultado_do_marco(ultimo)}."
            if ultimo
            else "a classificação ainda não foi declarada."
        ),
        prossegue=["quem entrega os documentos e assume a vaga."],
        candidato_ve=(f"a convocação{(' ' + forma) if forma else ''}, e na área dele; {na_area}."),
        publicacoes=[_publicacao("convocacao_vagas", "relação de convocados", NO_ATO)],
    )


def mapa(snapshot, pendencias, registros, url_da_etapa):
    """Os Perfis do Edital, cada um com os pontos do mapa (FR-10126).

    `pendencias` é a lista de "O que falta para submeter"; `registros`, o contexto dos modelos;
    `url_da_etapa(item)`, o caminho de correção de uma pendência.
    """
    from processo_seletivo.interface.andamento import (
        ESPERADA,
        SEM_EFEITO,
        _citadas_pelos_marcos,
        expectativa_das_etapas,
    )

    etapas = [e for e in snapshot.get("stages") or [] if isinstance(e, dict)]
    por_id = {str(e.get("id")): e for e in etapas}
    avisos, do_recurso = _avisos_por_ponto(pendencias, url_da_etapa)
    expectativa_do_edital = expectativa_das_etapas(snapshot)
    perfis = []
    for perfil in snapshot.get("profiles") or []:
        if not isinstance(perfil, dict):
            continue
        marcos = [m for m in perfil.get("classificationMilestones") or [] if isinstance(m, dict)]
        expectativa = expectativa_das_etapas(snapshot, [perfil])
        citadas = _citadas_pelos_marcos(marcos)
        do_perfil = [
            e
            for e in etapas
            if expectativa.get(str(e.get("id"))) == ESPERADA
            or expectativa_do_edital.get(str(e.get("id"))) == SEM_EFEITO
            or str(e.get("id")) in citadas
            or not marcos
        ]
        pontos = [_ponto_da_inscricao(snapshot)]
        anterior = None
        numero_da_etapa = numero_do_marco = 0
        for bruto in _sequencia(do_perfil, marcos, expectativa):
            if bruto["tipo"] == "marco":
                numero_do_marco += 1
                marco = marcos[bruto["marco"]["sub"]]
                prossegue, passagem = _destino_do_marco(marco, etapas)
                listas = len(perfil.get("competitionModalities") or []) > 1
                ponto = Ponto(
                    tipo="marco",
                    categoria=f"Marco {numero_do_marco}",
                    titulo=marco.get("name") or marco.get("code") or "Marco",
                    quando="",
                    resumo=_resumo_do_marco(snapshot, perfil, marco, etapas),
                    frases_do_documento=_frases_do_marco(snapshot, perfil, marco, etapas),
                    participa=(
                        "quem chegou até aqui, cada um na lista em que ainda concorre."
                        if listas
                        else "quem chegou até aqui."
                    ),
                    prossegue=prossegue,
                    candidato_ve="a posição na lista em que concorre"
                    + (
                        "; pode recorrer."
                        if (marco.get("appealWindow") or {}).get("admits")
                        else "."
                    ),
                    passagem=passagem,
                    publicacoes=_publicacoes_do_marco(marco),
                    avisos=list(avisos.get(("marco", str(marco.get("id"))), []))
                    + (do_recurso if _publica_recurso(marco) else []),
                    identidade=str(marco.get("id") or ""),
                )
                pontos.append(ponto)
                continue
            alimentada_por = (
                marcos[bruto["por"]["sub"]] if bruto["tipo"] == "etapa_alimentada" else None
            )
            for publicada in bruto.get("etapas") or [bruto["etapa"]]:
                etapa = por_id.get(str(publicada["id"]))
                if etapa is None:
                    continue
                numero_da_etapa += 1
                eid = str(etapa.get("id"))
                pendentes = modelos_de_etapa.pendentes(etapa, (registros or {}).get(eid))
                prossegue, passagem = _destino_da_etapa(etapa, pendentes)
                evento = next(
                    (
                        e
                        for e in snapshot.get("schedule") or []
                        if str(e.get("id")) == str(etapa.get("scheduleEventId") or "")
                    ),
                    None,
                )
                pontos.append(
                    Ponto(
                        tipo="etapa",
                        categoria=f"Etapa {numero_da_etapa}"
                        + (" · restrita" if etapa.get("modalityCodes") is not None else ""),
                        titulo=etapa.get("name") or "Etapa sem nome",
                        quando=_periodo(evento) if evento else "sem Evento do Cronograma",
                        resumo=_resumo_da_etapa(etapa),
                        participa=_quem_participa_da_etapa(etapa, anterior, alimentada_por),
                        prossegue=prossegue,
                        candidato_ve=_o_que_o_candidato_ve(etapa),
                        passagem=passagem,
                        publicacoes=_publicacoes_da_etapa(snapshot, etapa),
                        a_confirmar=[
                            modelos_de_etapa.ROTULO_DA_DECISAO[campo] for campo in pendentes
                        ],
                        avisos=list(avisos.get(("etapa", eid), [])),
                        identidade=eid,
                    )
                )
                if etapa.get("eliminatory"):
                    anterior = etapa
        if not marcos:
            pontos.append(
                Ponto(
                    tipo="marco",
                    categoria="Classificação",
                    titulo="A classificação ainda não foi declarada",
                    participa="—",
                    prossegue=["declare os marcos no passo Classificação."],
                    candidato_ve="—",
                )
            )
        pontos.append(_ponto_da_conducao(perfil, marcos))
        perfis.append(
            {
                "id": str(perfil.get("id") or ""),
                "codigo": perfil.get("code") or "",
                "nome": perfil.get("name") or "",
                "pontos": pontos,
            }
        )
    return {"perfis": perfis, "tipos": TIPOS_DE_PUBLICACAO}
