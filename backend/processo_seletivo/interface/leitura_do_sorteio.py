"""O que o sorteio digitado vai declarar, dito enquanto se compõe (207).

**Uma leitura só, feita no servidor**, para a página e para o fragmento que a acompanha: a data que
vale e de onde ela veio, o estado, a frase das regras, o texto do documento e o caminho com a janela
para congelar. Em JavaScript, o fuso, a viabilidade e a redação do Edital teriam uma segunda versão,
e a tela passaria a prometer o que a publicação não faz (R-004).

**Nada é decidido aqui.** A precedência entre a data informada e a do Evento é a da gravação (051,
FR-929), "cedo demais" é a regra da `102` (`validation.limite_inviavel`), e o texto do Edital é o de
`pdf.dados_do_sorteio`. A Caixa não é consultada (116, FR-3644).

**O engano que isto mostra.** A lista oferecia o Evento "Realização do sorteio" como data da
extração. Na auditoria de 22/12/2026, um Edital com esse engano foi publicado com a extração num
domingo, e nada na tela dizia que data seria.
"""

import json
from datetime import datetime, timedelta

from django.utils import timezone
from django.utils.functional import cached_property

from processo_seletivo.classificacao.domain.universo import por_identidade
from processo_seletivo.editais.domain import nomes_do_sorteio, validation
from processo_seletivo.editais.domain.marcos import POR_SORTEIO
from processo_seletivo.editais.domain.regras_usuais_do_sorteio import REGRAS_USUAIS
from processo_seletivo.interface import forms
from processo_seletivo.interface.agenda import DIAS_DA_SEMANA
from processo_seletivo.publicacoes.application.publish_edital import edital_snapshot
from processo_seletivo.publicacoes.infrastructure import humano, pdf
from processo_seletivo.shared.tempo import ZONA
from processo_seletivo.sorteios.domain import conferencia
from processo_seletivo.sorteios.infrastructure import fontes

NAO_DECLARADO = "nao-declarado"
FALTA_A_EXTRACAO = "falta-a-extracao"
FALTAM_AS_REGRAS = "faltam-as-regras"
CEDO_DEMAIS = "cedo-demais"
DECLARADA = "declarada"

_DA_EXTRACAO = ("occurrenceAt", "occurrence")
_DAS_REGRAS = (
    "algorithm",
    "source",
    "derivation",
    "normalization/rule",
    "normalization/text",
    "substitutionRule/rule",
    "substitutionRule/text",
)


class Base:
    """O que a leitura precisa saber do Edital, lido uma vez e só quando algum sorteio pede.

    `comum` é o sorteio do Edital **como está na tela** quando quem chama o tem, e o gravado quando
    não: o cartão de um marco diz qual dos dois sorteios vale para ele.
    """

    def __init__(self, edital, *, eventos=(), comum=None, snapshot=None, agora=None):
        self.edital, self.eventos, self.comum = edital, eventos, comum or None
        self._snapshot, self._agora = snapshot, agora

    @cached_property
    def snapshot(self):
        return self._snapshot if self._snapshot is not None else edital_snapshot(self.edital)

    @cached_property
    def fim(self):
        if self.edital is None:
            return None
        return validation.fim_das_inscricoes(self.snapshot, self._agora or timezone.now())


def ler(metodo, *, base, escolhido=None, informado=None, marco=None):
    """As leituras de um sorteio.

    `escolhido` e `informado` são os dois caminhos da data como a tela os tem. Sem eles — a página
    que abre sobre o gravado —, a data que coincide com um Evento oferecido é a dele, que é como o
    campo a reabre (202, FR-10503).

    `marco` presente é o sorteio próprio: não tem caminho, e o documento o diz "próprio".
    """
    metodo = metodo or {}
    faltas = [campo for campo in (*_DA_EXTRACAO, *_DAS_REGRAS) if not _valor(metodo, campo)]
    estado = _estado(metodo, faltas, base)
    regras_em_falta = [campo for campo in _DAS_REGRAS if campo in faltas]
    nenhuma_regra = len(regras_em_falta) == len(_DAS_REGRAS)
    conhecidas = _regras_conhecidas(metodo)
    return {
        "declarado": bool(metodo),
        "estado": estado,
        "estado_texto": _texto_do_estado(estado, metodo),
        "data": _data(metodo, base, escolhido, informado),
        "regras": None if regras_em_falta else _regras(metodo),
        "regras_em_falta": [nomes_do_sorteio.nome(campo) for campo in regras_em_falta],
        # Sem regra nenhuma, o Edital recebe a sugestão no lugar dos sete campos vazios (FR-11150).
        # O sorteio próprio, não: ele existe para divergir, e no cartão não entra ajuda (FR-428).
        "usuais": _usuais() if nenhuma_regra and marco is None else None,
        # Regra faltando, ou que este sistema não executa, abre os campos (FR-11131, R-008).
        "abrir_as_regras": not conhecidas and (marco is not None or not nenhuma_regra),
        "documento": _documento(metodo, base, marco) if metodo else None,
        "faltas": [nomes_do_sorteio.nome(campo) for campo in faltas],
        "confere_na_caixa": bool(metodo.get("occurrence"))
        and fontes.sabe_conferir(metodo.get("source")) is True,
        # Com o número em branco, o mesmo botão diz de onde contar (FR-11154).
        "pergunta_o_ultimo": not metodo.get("occurrence")
        and fontes.sabe_conferir(metodo.get("source") or REGRAS_USUAIS["source"]) is True,
        "caminho": None if marco is not None else caminho(metodo, base.fim),
    }


def _valor(metodo, campo):
    chave, _, parte = campo.partition("/")
    valor = metodo.get(chave)
    return (valor or {}).get(parte) if parte else valor


def _instante(valor):
    try:
        lido = datetime.fromisoformat(str(valor or ""))
        return lido.astimezone(ZONA) if lido.utcoffset() is not None else None
    except (ValueError, OverflowError):
        # `OverflowError`: 31/12/9999 às 23h59 é data válida, e no outro fuso não existe.
        return None


def _dia_da_semana(instante):
    return DIAS_DA_SEMANA[instante.weekday()]


def _dia_e_hora(instante):
    return f"{_dia_da_semana(instante)}, {humano.instante(instante)}"


# --- A data que vale -------------------------------------------------------------------------


def _data(metodo, base, escolhido, informado):
    instante = _instante(metodo.get("occurrenceAt"))
    if instante is None:
        return {"texto": "", "evento": "", "da_lista": False, "ignorado": "", "cedo": False}
    if escolhido is None and informado is None:
        evento, ignorado, marcado = _evento(base, instante), "", None
        da_lista = bool(evento)
    else:
        marcado = _instante(escolhido)
        nome = _evento(base, marcado) if marcado else ""
        # Informada igual à do Evento escolhido: os dois dizem o mesmo, e nada está sendo ignorado.
        vale_o_evento = bool(nome) and (not informado or marcado == instante)
        evento, ignorado = (nome, "") if vale_o_evento else ("", nome)
        # O Evento mudou noutra aba, e a lista desta ainda o oferece: a data veio dela, sem nome.
        da_lista = vale_o_evento or not informado
    return {
        "texto": _dia_e_hora(instante),
        "evento": evento,
        "da_lista": da_lista,
        "ignorado": ignorado,
        "ignorado_em": _dia_e_hora(marcado) if ignorado else "",
        # Dito junto da data, que é onde se corrige, e antes de o resto estar preenchido (FR-11147).
        "cedo": bool(validation.limite_inviavel(metodo, base.fim)),
    }


def _evento(base, instante):
    return next(
        (e["descricao"] for e in base.eventos if _instante(e["instante"]) == instante),
        "",
    )


# --- O estado --------------------------------------------------------------------------------


def _estado(metodo, faltas, base):
    if not metodo:
        return NAO_DECLARADO
    if any(campo in faltas for campo in _DA_EXTRACAO):
        return FALTA_A_EXTRACAO
    # Antes de "cedo demais": o achado da `102` também se cala sobre método incompleto (FR-11111).
    if faltas:
        return FALTAM_AS_REGRAS
    if _instante(metodo.get("occurrenceAt")) and validation.limite_inviavel(metodo, base.fim):
        return CEDO_DEMAIS
    return DECLARADA


def _texto_do_estado(estado, metodo):
    if estado == NAO_DECLARADO:
        return "não declarado"
    if estado == FALTA_A_EXTRACAO:
        return "falta a extração"
    if estado == FALTAM_AS_REGRAS:
        return "faltam as regras do sorteio"
    instante = _instante(metodo.get("occurrenceAt"))
    dia = f"{instante:%d/%m/%Y}" if instante else "data ilegível"
    declarada = f"extração de {dia}, concurso {metodo.get('occurrence')}"
    return f"extração cedo demais: {dia}" if estado == CEDO_DEMAIS else declarada


# --- As regras e o documento -----------------------------------------------------------------


def _regras(metodo):
    return {
        "algoritmo": metodo.get("algorithm"),
        "fonte": metodo.get("source"),
        "escolha": metodo.get("derivation"),
        "semente": _valor(metodo, "normalization/text"),
        "se_faltar": _valor(metodo, "substitutionRule/text"),
    }


def _usuais():
    """A sugestão, com o que se lê e os valores que o clique leva para cada campo (FR-11150)."""
    campos = {
        "algorithm": REGRAS_USUAIS["algorithm"],
        "source": REGRAS_USUAIS["source"],
        "derivation": REGRAS_USUAIS["derivation"],
        "normalizationRule": REGRAS_USUAIS["normalization"]["rule"],
        "normalizationText": REGRAS_USUAIS["normalization"]["text"],
        "substitutionRule": REGRAS_USUAIS["substitutionRule"]["rule"],
        "substitutionText": REGRAS_USUAIS["substitutionRule"]["text"],
    }
    return {
        "regras": _regras(REGRAS_USUAIS),
        "valores": json.dumps(campos, ensure_ascii=False),
    }


def _regras_conhecidas(metodo):
    """Todas as regras presentes, e nas listas que este sistema executa? (R-008)"""
    vocabularios = forms.opcoes_do_metodo()
    return all(_valor(metodo, campo) for campo in _DAS_REGRAS) and all(
        _valor(metodo, campo.removeprefix("drawMethod/")) in {valor for valor, _ in opcoes}
        for campo, opcoes in vocabularios.items()
    )


def _documento(metodo, base, marco):
    """O texto do documento para o sorteio da tela, pela função do documento (R-005)."""
    # Os zeros à esquerda saem na gravação (116, FR-3623): a tela mostra o que o Edital dirá.
    metodo = {**metodo, "occurrence": conferencia.normalizar(metodo.get("occurrence") or "")}
    if _instante(metodo.get("occurrenceAt")) is None:
        # Data que não se lê não vai ao documento, e a função dele não a espera.
        metodo["occurrenceAt"] = ""
    do_marco = {"id": "marco", "orderProduction": POR_SORTEIO}
    snapshot = {"drawMethod": base.comum if marco is not None else metodo}
    if marco is not None:
        do_marco["drawMethod"] = metodo
    perfil = {"id": "perfil", "classificationMilestones": [do_marco]}
    dados = pdf.dados_do_sorteio({**snapshot, "profiles": [perfil]}, perfil, do_marco)
    if dados is None:
        return None
    abertura, pares = dados
    return {"abertura": abertura, "pares": pares}


def corte_no_documento(marco, *, base, perfil_id):
    """As frases do corte do marco digitado, como o documento as imprime (FR-11127)."""
    if not base or base.edital is None or not marco.get("cutRule"):
        return []
    perfil = por_identidade(base.snapshot.get("profiles"), perfil_id)
    if perfil is None:
        return []
    outros = [
        item
        for item in perfil.get("classificationMilestones") or []
        if str(item.get("id")) != str(marco.get("id"))
    ]
    perfil = {**perfil, "classificationMilestones": [*outros, marco]}
    etapas = {str(etapa.get("id")): etapa for etapa in base.snapshot.get("stages") or []}
    return pdf.frases_do_corte(
        marco,
        etapas,
        sem_cadastro=pdf.sem_cadastro_de_reserva(base.snapshot),
        com_reservadas=pdf.tem_lista_reservada(base.snapshot, perfil),
        perfil=perfil,
    )


# --- O caminho e a janela --------------------------------------------------------------------


def _limite(metodo):
    """Até quando a relação pode ser congelada: o limite da `102`, ou a hora que a fonte publica."""
    instante = _instante(metodo.get("occurrenceAt"))
    if instante is None or fontes.publica_so_a_data(metodo.get("source")) is False:
        return instante
    return validation.limite_da_extracao(metodo)


def janela(metodo, fim):
    """`(texto, "")` com a janela para congelar, ou `("", motivo)` quando não há uma (FR-11122)."""
    if fim is None:
        return "", "Declare, no Cronograma, um período de inscrições com término."
    limite = _limite(metodo or {})
    if limite is None:
        return "", (
            f"Informe «{nomes_do_sorteio.nome('occurrenceAt')}» e "
            f"«{nomes_do_sorteio.nome('source')}» para ver até quando."
        )
    fim, limite = fim.astimezone(ZONA), limite.astimezone(ZONA)
    if limite <= fim:
        return (
            "",
            "Não há janela: a extração precisa ser de um dia posterior ao fim das inscrições.",
        )
    meia_noite = limite.hour == limite.minute == limite.second == 0
    ultimo = limite - timedelta(microseconds=1)
    if ultimo.date() == fim.date():
        minutos = int((limite - fim).total_seconds() // 60)
        duracao = "menos de 1 minuto" if minutos < 1 else _duracao(minutos)
        ate = "a meia-noite" if meia_noite else f"as {_hora(limite)}"
        return f"em {fim:%d/%m/%Y}, das {_hora(fim)} até {ate}: {duracao}", ""
    ate = f"o fim de {ultimo:%d/%m/%Y}" if meia_noite else humano.instante(limite)
    return f"de {humano.instante(fim)}, até {ate}", ""


def _hora(instante):
    """A hora como o documento a escreve: "23h59", "19h"."""
    return humano.instante(instante).rpartition("às ")[2]


def _duracao(minutos):
    horas, resto = divmod(minutos, 60)
    partes = [f"{horas} hora{'s' if horas != 1 else ''}"] if horas else []
    if resto:
        partes.append(f"{resto} minuto{'s' if resto != 1 else ''}")
    return " e ".join(partes)


def caminho(metodo, fim):
    """Os quatro pontos, na ordem do tempo (FR-11121 a FR-11125).

    O sorteio pela comissão não leva data: nada no Edital diz qual Evento é o dele, e adivinhar pelo
    nome é o engano que esta tela combate (R-006).
    """
    metodo = metodo or {}
    texto, sem_janela = janela(metodo, fim)
    extracao = _instante(metodo.get("occurrenceAt"))
    return {
        "fim": f"{_dia_da_semana(fim.astimezone(ZONA))}, {humano.instante(fim.astimezone(ZONA))}"
        if fim
        else "",
        "janela": texto,
        "sem_janela": sem_janela,
        "extracao": f"{_dia_da_semana(extracao)}, {extracao:%d/%m/%Y}" if extracao else "",
        "concurso": conferencia.normalizar(metodo.get("occurrence") or ""),
        "fonte": metodo.get("source") or "",
    }


# --- Da tela para a norma --------------------------------------------------------------------


def do_formulario(dados, prefixo):
    """`(metodo, escolhido, informado)` do bloco, pelos leitores da gravação."""
    base = prefixo.removesuffix("-draw")
    return (
        forms.sorteio_do_formulario(dados, base),
        (dados.get(f"{prefixo}-occurrenceEvent") or "").strip(),
        (dados.get(f"{prefixo}-occurrenceAt") or "").strip(),
    )
