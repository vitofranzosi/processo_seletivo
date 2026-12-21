"""O modelo de referência do GPS como dado: o deslocamento pela âncora e a forma do arquivo (201).

Funções puras, sem banco, sobre o conteúdo canônico **elevado** e o arquivo de uma versão
(`contracts/arquivo-do-modelo.md`). Duas famílias:

**O deslocamento** (D-007, research T-006). O modelo guarda instantes absolutos em torno de uma
âncora nominal — o início das inscrições do edital de referência —, e a aplicação os move pelo mesmo
número de dias corridos até a data que a pessoa informou. Em dias, e não em horas: preserva a hora
local que o edital de referência dava a cada Evento e os dias da semana relativos. Só o Cronograma
se move; a vigência de uma Regra Normativa é data da norma citada, e deslocá-la inventaria uma
vigência que a Resolução não tem (FR-10445). **A conferência das datas antes de aplicar é a mesma
função** (FR-10454): o detalhe mostra o que `deslocar` devolve, e a aplicação aplica exatamente
isso.

**A forma do arquivo** (FR-10403, FR-10406, FR-10452, FR-10457, FR-10459). O que a suíte confere
em todo modelo do catálogo. Confere a **forma**: se o texto diz o que deve, se a lista de trechos
está completa e se o efeito esperado da Classificação é o certo para o certame são da revisão de
domínio, e nenhuma destas funções as substitui (FR-10433).
"""

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from processo_seletivo.editais.domain import secoes as secoes_do_catalogo
from processo_seletivo.editais.domain.perfis import CAMPOS_DA_EXTRACAO
from processo_seletivo.editais.domain.validation import (
    _REMISSAO_A_ANEXO,
    _ROTULO_QUE_ABRE_PELO_IDENTIFICADOR,
)

FUSO = ZoneInfo("America/Sao_Paulo")

ESPECIES_DE_TRECHO = ("instituicao", "substituir")

# O que identifica um Edital, um Processo ou uma Unidade no conteúdo canônico. O modelo de
# referência não traz nada disso (FR-10407): número, ano, título e Processo são do Edital de
# destino, e o cabeçalho sai da Unidade dele no ato de publicar.
CHAVES_DE_IDENTIFICACAO = (
    "editalId",
    "processoId",
    "processoCode",
    "processoTitle",
    "number",
    "year",
    "title",
    "description",
)

# A etapa da composição onde se corrige o elemento que um trecho aponta (research T-008). Pelo
# primeiro segmento do caminho, salvo o marco, que mora dentro do Perfil e se compõe na
# Classificação.
ETAPA_DO_ELEMENTO = {
    "sections": "conteudo",
    "profiles": "perfis",
    "schedule": "cronograma",
    "stages": "etapas",
    "documentRequirements": "inscricao",
}
NOME_DA_ETAPA = {
    "conteudo": "Conteúdo",
    "perfis": "Perfis de Vaga",
    "cronograma": "Cronograma",
    "etapas": "Etapas de Avaliação",
    "classificacao": "Classificação",
    "inscricao": "Inscrição",
    "anexos": "Anexos",
}
DIAS_DA_SEMANA = ("segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo")


# ---- o deslocamento -----------------------------------------------------------------------------


# A janela em que a data-âncora se aceita. O Cronograma de um modelo se estende por meses em volta
# dela, e uma data no ano 9999 ou no ano 1 levaria um Evento para fora do que `datetime` representa:
# `OverflowError`, e a gestão respondia 500 em vez da recusa junto do campo. A janela é larga de
# propósito — a âncora no passado é aceita, porque é rascunho (spec, casos-limite) —, e só existe
# para que nenhuma data digitada derrube a página.
ANCORA_MINIMA = date(2000, 1, 1)
ANCORA_MAXIMA = date(2100, 12, 31)


def ancora_aceitavel(data: date) -> bool:
    return ANCORA_MINIMA <= data <= ANCORA_MAXIMA


def eventos(conteudo):
    return [evento for evento in conteudo.get("schedule") or [] if isinstance(evento, dict)]


def evento_da_ancora(conteudo, ancora_id):
    return next((evento for evento in eventos(conteudo) if evento.get("id") == ancora_id), None)


def _local(instante):
    return datetime.fromisoformat(instante).astimezone(FUSO)


def data_nominal(conteudo, ancora_id) -> date:
    """O dia em que a âncora caía no edital de referência, na hora de Brasília."""
    evento = evento_da_ancora(conteudo, ancora_id)
    if evento is None:
        raise KeyError(f"o Evento da âncora {ancora_id} não está no Cronograma do modelo")
    return _local(evento["startAt"]).date()


def _mover(instante, dias):
    """`dias` dias corridos sobre a **hora de parede**: mesma hora e minuto, no fuso de Brasília.

    Somar `timedelta` ao instante absoluto moveria 24 horas cravadas, e a hora local mudaria se um
    dia voltar a haver horário de verão; somar à data local e reconverter não muda.
    """
    if not instante:
        return instante
    parede = _local(instante).replace(tzinfo=None) + timedelta(days=dias)
    return parede.replace(tzinfo=FUSO).isoformat()


def deslocar(conteudo, *, ancora_id, data: date):
    """O conteúdo com todo Evento movido para que a âncora caia em `data` (FR-10444).

    Só `schedule` muda; o resto do conteúdo é o mesmo objeto. A ordem e os intervalos entre os
    Eventos se preservam por construção: todos andam o mesmo número de dias.
    """
    dias = (data - data_nominal(conteudo, ancora_id)).days
    if dias == 0:
        return conteudo
    return {
        **conteudo,
        "schedule": [
            {
                **evento,
                "startAt": _mover(evento.get("startAt"), dias),
                "endAt": _mover(evento.get("endAt"), dias),
            }
            if isinstance(evento, dict)
            else evento
            for evento in conteudo.get("schedule") or []
        ],
    }


@dataclass(frozen=True)
class DataCalculada:
    """Um Evento com as datas que a âncora informada lhe dá, e o que nelas pede atenção."""

    descricao: str
    inicio: datetime
    termino: datetime | None
    ancora: bool
    marcas: tuple = ()

    @property
    def dia_do_inicio(self):
        return DIAS_DA_SEMANA[self.inicio.weekday()]

    @property
    def dia_do_termino(self):
        return DIAS_DA_SEMANA[self.termino.weekday()] if self.termino else ""


def _fim_de_semana(instante):
    dia = instante.weekday()
    return DIAS_DA_SEMANA[dia] if dia >= 5 else ""


def _ordenados(lista):
    return sorted(lista, key=lambda evento: (evento.get("order") or 0, evento.get("startAt") or ""))


def datas_calculadas(conteudo, *, ancora_id, data: date, hoje: date):
    """O que a conferência mostra antes de aplicar (FR-10454, UX-2108).

    As marcas são palavras, e não cor: "antes de hoje" para o Evento que começa num dia já
    passado — a âncora é o início das inscrições, e Eventos como a publicação do Edital vêm antes
    dela —, e o sábado ou o domingo em que um início ou um término cai, porque o GPS não conhece
    feriados.
    """
    deslocado = deslocar(conteudo, ancora_id=ancora_id, data=data)
    calculadas = []
    for evento in _ordenados(eventos(deslocado)):
        inicio = _local(evento["startAt"])
        termino = _local(evento["endAt"]) if evento.get("endAt") else None
        marcas = []
        if inicio.date() < hoje:
            marcas.append("antes de hoje")
        if dia := _fim_de_semana(inicio):
            marcas.append(f"começa no {dia}")
        if termino is not None and (dia := _fim_de_semana(termino)):
            marcas.append(f"termina no {dia}")
        calculadas.append(
            DataCalculada(
                descricao=evento.get("description") or "Evento",
                inicio=inicio,
                termino=termino,
                ancora=evento.get("id") == ancora_id,
                marcas=tuple(marcas),
            )
        )
    return calculadas


def _distancia_em_palavras(dias, da_ancora):
    if dias == 0:
        return f"no dia {da_ancora}"
    quantos = abs(dias)
    unidade = "dia" if quantos == 1 else "dias"
    return f"{quantos} {unidade} {'depois' if dias > 0 else 'antes'} {da_ancora}"


@dataclass(frozen=True)
class Distancia:
    descricao: str
    inicio: str
    hora_do_inicio: str
    termino: str = ""
    hora_do_termino: str = ""
    ancora: bool = False


def distancias(conteudo, *, ancora_id, da_ancora):
    """O Cronograma do modelo antes de a pessoa dar a data: em distâncias da âncora (FR-10413).

    `da_ancora` vem com a contração que a frase pede — "do início das inscrições" —, porque "3 dias
    depois de o início" não se escreve, e derivar a contração do nome seria adivinhar o gênero.
    """
    nominal = data_nominal(conteudo, ancora_id)
    linhas = []
    for evento in _ordenados(eventos(conteudo)):
        inicio = _local(evento["startAt"])
        termino = _local(evento["endAt"]) if evento.get("endAt") else None
        linhas.append(
            Distancia(
                descricao=evento.get("description") or "Evento",
                inicio=_distancia_em_palavras((inicio.date() - nominal).days, da_ancora),
                hora_do_inicio=inicio.strftime("%H:%M"),
                termino=(
                    _distancia_em_palavras((termino.date() - nominal).days, da_ancora)
                    if termino is not None
                    else ""
                ),
                hora_do_termino=termino.strftime("%H:%M") if termino is not None else "",
                ancora=evento.get("id") == ancora_id,
            )
        )
    return linhas


# ---- os elementos que um trecho aponta ----------------------------------------------------------


def resolver(conteudo, caminho):
    """O valor no `caminho` do conteúdo, ou `KeyError`.

    Cada segmento é uma chave de objeto, ou `campo=valor` para escolher o item de uma lista —
    `profiles/code=MED/name`, `sections/key=informacoes-gerais/content`. As chaves são as do
    conteúdo canônico (`competitionModalities`, e não "modalidades"), para que o caminho se confira
    contra o arquivo sem tradução.
    """
    atual = conteudo
    for segmento in (caminho or "").split("/"):
        if not segmento:
            raise KeyError(caminho)
        if "=" in segmento:
            campo, valor = segmento.split("=", 1)
            if not isinstance(atual, list):
                raise KeyError(caminho)
            achados = [
                item for item in atual if isinstance(item, dict) and str(item.get(campo)) == valor
            ]
            if len(achados) != 1:
                raise KeyError(caminho)
            atual = achados[0]
        else:
            if not isinstance(atual, dict) or segmento not in atual:
                raise KeyError(caminho)
            atual = atual[segmento]
    return atual


def etapa_do_elemento(caminho):
    segmentos = (caminho or "").split("/")
    if "classificationMilestones" in segmentos:
        return "classificacao"
    return ETAPA_DO_ELEMENTO.get(segmentos[0], "revisao")


def lugar_do_elemento(conteudo, caminho):
    """Onde o trecho está, como a pessoa o procura: "no texto da seção Inscrições"."""
    segmentos = (caminho or "").split("/")
    campo = segmentos[-1] if segmentos else ""
    try:
        if segmentos[0] == "sections":
            secao = resolver(conteudo, "/".join(segmentos[:2]))
            return f"no texto da seção {secao.get('title') or secao.get('key')}"
        if segmentos[0] == "profiles":
            perfil = resolver(conteudo, "/".join(segmentos[:2]))
            nome = perfil.get("name") or perfil.get("code")
            if len(segmentos) == 3:
                return f"no {_campo(campo)} do Perfil {nome}"
            return f"no Perfil {nome}"
        if segmentos[0] == "schedule":
            return "no nome de um Evento" if campo == "description" else "num Evento"
        if segmentos[0] == "stages":
            etapa = resolver(conteudo, "/".join(segmentos[:2]))
            return f"na Etapa {etapa.get('name')}"
        if segmentos[0] == "documentRequirements":
            documento = resolver(conteudo, "/".join(segmentos[:2]))
            return f"no documento exigido {documento.get('name')}"
    except KeyError:
        return ""
    return ""


def _campo(chave):
    return {"name": "nome", "description": "descrição", "duties": "atribuições"}.get(chave, chave)


# ---- a forma do arquivo -------------------------------------------------------------------------


def secoes_redigidas(conteudo):
    """As seções que a cópia leva: textuais, com texto que alguém escreveu."""
    return [
        secao
        for secao in conteudo.get("sections") or []
        if isinstance(secao, dict)
        and secoes_do_catalogo.e_textual(secao.get("key") or "")
        and secoes_do_catalogo.texto_redigido(secao.get("content"))
    ]


def rotulos_de_anexo(texto):
    """Os identificadores de anexo que um texto cita — "III", "2" —, pela regra da composição."""
    return {achado["rotulo"] for achado in _REMISSAO_A_ANEXO.finditer(str(texto or ""))}


def _rotulos_esperados(anexos_esperados):
    rotulos = set()
    for anexo in anexos_esperados or []:
        rotulo = str(anexo.get("rotulo") or "")
        rotulos |= rotulos_de_anexo(rotulo)
        if abre := _ROTULO_QUE_ABRE_PELO_IDENTIFICADOR.match(rotulo):
            rotulos.add(abre["rotulo"])
    return rotulos


def textos_livres(conteudo):
    """`(onde, texto)` de todo texto livre do modelo que vai ao documento (FR-10448, FR-10457).

    As seções, e também os nomes e as descrições de Perfis, Modalidades, Eventos, Etapas e
    documentos exigidos — o "Requerimento de Matrícula – Anexo II" do 58/2026 cita o anexo no nome
    do documento, e não numa seção. **O fundamento da Regra Normativa fica de fora**: ele cita outro
    ato por natureza ("Anexo III da Resolução…"), e a regra não tem como distinguir a remissão.
    """
    for secao in secoes_redigidas(conteudo):
        yield f"a seção «{secao.get('key')}»", secao.get("content")
    for perfil in conteudo.get("profiles") or []:
        rotulo = f"o Perfil {perfil.get('code')}"
        for campo in ("name", "description", "duties"):
            yield rotulo, perfil.get(campo)
        for requisito in perfil.get("requirements") or []:
            yield rotulo, requisito
        for modalidade in perfil.get("competitionModalities") or []:
            for campo in ("name", "description"):
                yield f"a Modalidade {modalidade.get('code')} de {rotulo}", modalidade.get(campo)
    for evento in eventos(conteudo):
        yield f"o Evento «{evento.get('description')}»", evento.get("description")
    for etapa in conteudo.get("stages") or []:
        yield f"a Etapa «{etapa.get('name')}»", etapa.get("name")
    for documento in conteudo.get("documentRequirements") or []:
        rotulo = f"o documento exigido «{documento.get('name')}»"
        for campo in ("name", "instructions"):
            yield rotulo, documento.get(campo)


def _metodos(conteudo):
    if isinstance(conteudo.get("drawMethod"), dict):
        yield conteudo["drawMethod"]
    for perfil in conteudo.get("profiles") or []:
        for marco in perfil.get("classificationMilestones") or []:
            if isinstance(marco.get("drawMethod"), dict):
                yield marco["drawMethod"]


@dataclass
class Conferencia:
    """O que a forma do arquivo diz de si: cada problema numa frase que nomeia a regra."""

    problemas: list = field(default_factory=list)

    def __bool__(self):
        return not self.problemas


def conferir_arquivo(arquivo, *, ancora_id):
    """As regras 3, 4, 5, 8, 9 e 10 do contrato do arquivo, sobre o arquivo lido.

    As outras quatro — resumos, arquivo e registro, revisão de domínio — dependem do catálogo, e
    moram nele (`editais/referencia/catalogo.py`).
    """
    problemas = []
    conteudo = arquivo.get("conteudo")
    if not isinstance(conteudo, dict):
        return Conferencia(["o arquivo não tem o membro `conteudo`"])

    # 3 — sem arquivo anexo (FR-10406, D-004).
    if conteudo.get("attachments"):
        problemas.append("regra 3: o conteúdo declara anexo, e o modelo não traz arquivo")
    for documento in conteudo.get("documentRequirements") or []:
        if documento.get("attachmentId"):
            problemas.append(
                f"regra 3: o documento exigido «{documento.get('name')}» aponta um anexo"
            )

    # 4 — a âncora existe.
    if evento_da_ancora(conteudo, ancora_id) is None:
        problemas.append(f"regra 4: o Evento da âncora ({ancora_id}) não está no Cronograma")

    # 5 — a origem de cada seção, e os trechos onde dizem estar (FR-10449, FR-10450, FR-10452).
    origem = arquivo.get("origem_das_secoes")
    origem = origem if isinstance(origem, dict) else {}
    for secao in secoes_redigidas(conteudo):
        if not str(origem.get(secao.get("key")) or "").strip():
            problemas.append(f"regra 5: a seção «{secao.get('key')}» não declara a origem")
    trechos = arquivo.get("trechos")
    if not isinstance(trechos, list):
        problemas.append("regra 5: o arquivo não declara a lista de trechos (a vazia vale)")
        trechos = []
    for trecho in trechos:
        if trecho.get("especie") not in ESPECIES_DE_TRECHO:
            problemas.append(
                f"regra 5: o trecho «{trecho.get('texto')}» tem espécie fora de "
                f"{', '.join(ESPECIES_DE_TRECHO)}"
            )
        try:
            valor = resolver(conteudo, trecho.get("elemento"))
        except KeyError:
            problemas.append(
                f"regra 5: o trecho «{trecho.get('texto')}» aponta um elemento que o conteúdo não "
                f"tem: {trecho.get('elemento')}"
            )
            continue
        if not trecho.get("texto") or str(trecho["texto"]) not in str(valor):
            problemas.append(
                f"regra 5: o trecho «{trecho.get('texto')}» não está em {trecho.get('elemento')}"
            )

    # 8 — nada de certame nenhum (FR-10407).
    for chave in CHAVES_DE_IDENTIFICACAO:
        if conteudo.get(chave):
            problemas.append(f"regra 8: o conteúdo traz `{chave}`, que identifica um Edital")
    for metodo in _metodos(conteudo):
        if any(metodo.get(campo) for campo in CAMPOS_DA_EXTRACAO):
            problemas.append("regra 8: o conteúdo traz a extração de um sorteio")
            break

    # 9 — todo anexo citado é esperado (FR-10457).
    esperados = _rotulos_esperados(arquivo.get("anexos_esperados"))
    for onde, texto in textos_livres(conteudo):
        for rotulo in sorted(rotulos_de_anexo(texto) - esperados):
            problemas.append(f"regra 9: {onde} cita o ANEXO {rotulo}, que não é anexo esperado")

    # 10 — todo Perfil com marco tem efeito esperado, com a cláusula (FR-10459).
    verificacao = arquivo.get("verificacao")
    perfis_verificados = (verificacao or {}).get("perfis") if isinstance(verificacao, dict) else {}
    perfis_verificados = perfis_verificados if isinstance(perfis_verificados, dict) else {}
    for perfil in conteudo.get("profiles") or []:
        if not perfil.get("classificationMilestones"):
            continue
        esperado = perfis_verificados.get(perfil.get("code"))
        if not isinstance(esperado, dict) or not str(esperado.get("clausula") or "").strip():
            problemas.append(
                f"regra 10: o Perfil {perfil.get('code')} classifica e não declara o efeito "
                "esperado com a cláusula"
            )
    return Conferencia(problemas)


def textos_fora_do_documento(arquivo, limitacoes=()):
    """O que mora fora do conteúdo e nunca pode ir ao documento do Edital (FR-10451, FR-10458)."""
    textos = [str(valor) for valor in (arquivo.get("origem_das_secoes") or {}).values()]
    textos += [str(trecho.get("motivo") or "") for trecho in arquivo.get("trechos") or []]
    textos += [
        str(anexo.get("por_que_nao_vem") or "") for anexo in arquivo.get("anexos_esperados") or []
    ]
    textos += [str(limitacao) for limitacao in limitacoes]
    return [texto for texto in textos if texto.strip()]
