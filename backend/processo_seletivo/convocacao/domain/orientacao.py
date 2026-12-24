"""Como a pessoa atende à convocação, dito por quem convoca (214, FR-11870 a FR-11885).

**O que o sistema não sabe.** Os documentos e o Requerimento pedidos por aqui, ele escreve sozinho.
O que se faz por outro meio — ou que não há nada a fazer — só a comissão sabe, e ela o diz uma vez,
no ato: a página, a relação publicada, o documento e o e-mail leem o mesmo registro (FR-11876).

**Nada a fazer é resposta, e não silêncio** (FR-11881). Sem orientação, a página não sabe; com ela,
a página afirma. As duas precisam ser distinguíveis no registro, porque só a segunda recusa o não
atendimento (FR-11882).

Funções puras: o fuso e os instantes chegam de quem chama.
"""

from dataclasses import dataclass
from datetime import UTC, datetime

from processo_seletivo.convocacao.domain.prazo_apresentado import apresentar
from processo_seletivo.shared.api.problems import DomainError

PRESENCIAL = "PRESENCIAL"
OUTRO_CANAL = "OUTRO_CANAL"
NADA_A_FAZER = "NADA_A_FAZER"
TIPOS = (PRESENCIAL, OUTRO_CANAL, NADA_A_FAZER)
#: O tipo gravado quando a forma é a do Edital (217): a linha guarda só o acréscimo da comissão,
#: e quem a escolheu foi a norma. Não é opção de tela.
DO_EDITAL = "DO_EDITAL"
TIPOS_GRAVADOS = (*TIPOS, DO_EDITAL)
ROTULO_DO_TIPO = {
    PRESENCIAL: "Pessoalmente",
    OUTRO_CANAL: "Por outro meio",
    NADA_A_FAZER: "Nada a fazer",
    DO_EDITAL: "Como o Edital define",
}

#: Os textos e o tamanho de cada um. O local tem o do local do Evento, de onde pode vir.
LIMITES = {
    "o_que_fazer": 120,
    "local": 255,
    "horario": 255,
    "o_que_levar": 2000,
    "outras_instrucoes": 2000,
}
ROTULOS = {
    "o_que_fazer": "O que a pessoa precisa fazer",
    "local": "Onde",
    "inicio": "A partir de",
    "horario": "Horário de atendimento",
    "o_que_levar": "O que levar",
    "outras_instrucoes": "Outras instruções",
}

SEM_O_QUE_FAZER = "orientacao_sem_o_que_fazer"
SEM_TIPO = "orientacao_sem_tipo"
NADA_COM_PEDIDO = "nada_a_fazer_com_pedido"
INICIO_DEPOIS_DO_PRAZO = "orientacao_inicio_depois_do_prazo"
LONGA_DEMAIS = "orientacao_longa_demais"
#: As da forma que o Edital declara (217).
A_COMISSAO_NAO_DISSE = "atendimento_sem_o_que_fazer"
DEFINIDO_NO_EDITAL = "atendimento_definido_no_edital"
SEM_COMPLEMENTO = "atendimento_sem_complemento"
RECUSAS = (
    SEM_O_QUE_FAZER,
    SEM_TIPO,
    NADA_COM_PEDIDO,
    INICIO_DEPOIS_DO_PRAZO,
    LONGA_DEMAIS,
    A_COMISSAO_NAO_DISSE,
    DEFINIDO_NO_EDITAL,
    SEM_COMPLEMENTO,
)

# --- O que o candidato lê ------------------------------------------------------------------------
COMPARECER = "Comparecer pessoalmente"
POR_OUTRO_CANAL = "Atender por outro canal"
NAO_PRECISA_FAZER_NADA = "Você não precisa fazer nada"
POR_QUE_NADA = (
    "A comissão informou que esta convocação não pede nenhuma providência sua: nem documento, nem "
    "comparecimento, nem confirmação."
)


CONFIRA_O_HORARIO = "Confira o horário de atendimento antes de ir."
SEM_LOCAL = "Ainda não informado. Fale com a equipe de seleção antes de ir."
SEM_CANAL = "Ainda não informado. Fale com a equipe de seleção."


@dataclass(frozen=True)
class Orientacao:
    """O que a comissão disse. O modelo gravado tem os mesmos nomes, e serve no lugar desta."""

    tipo: str = ""
    o_que_fazer: str = ""
    local: str = ""
    inicio: datetime | None = None
    horario: str = ""
    o_que_levar: str = ""
    outras_instrucoes: str = ""
    evento_id: str = ""
    #: A forma veio do Edital (217): muda o que se diz do que levar, do local e do horário.
    do_edital: bool = False

    @property
    def tem_campo(self):
        return self.inicio is not None or any(getattr(self, campo) for campo in LIMITES)


def _limpa(orientacao):
    """Sem espaço nas pontas e com uma quebra de linha só: o navegador a manda em dois caracteres, e
    a página devolvida sem mudança nenhuma pareceria outra."""
    return Orientacao(
        tipo=orientacao.tipo,
        **{
            campo: (getattr(orientacao, campo) or "").replace("\r\n", "\n").strip()
            for campo in LIMITES
        },
        inicio=orientacao.inicio,
        evento_id=str(orientacao.evento_id or ""),
        do_edital=getattr(orientacao, "do_edital", False),
    )


def conferir_os_campos(orientacao, *, vencimento):
    """O tamanho dos textos e o início dentro do prazo, seja de quem for a forma."""
    for campo, limite in LIMITES.items():
        if len(getattr(orientacao, campo)) > limite:
            raise DomainError(
                LONGA_DEMAIS,
                f"«{ROTULOS[campo]}» tem mais de {limite} caracteres.",
                422,
                campo=f"orientacao_{campo}",
            )
    if orientacao.inicio and vencimento and orientacao.inicio > vencimento:
        raise DomainError(
            INICIO_DEPOIS_DO_PRAZO,
            "O início do atendimento é depois do prazo para atender.",
            422,
            campo="orientacao_inicio",
        )
    return orientacao


def limpa(orientacao):
    return _limpa(orientacao)


def conferir(orientacao, *, vencimento, pede_por_aqui, regulariza):
    """A orientação pronta para gravar, ou `None` sem nenhuma. Recusa antes de gravar.

    **Tudo em branco é sem orientação, e não erro** (FR-11871): convocar não a exige.
    """
    if orientacao is None:
        return None
    orientacao = _limpa(orientacao)
    if not orientacao.tipo and not orientacao.tem_campo:
        return None
    if orientacao.tipo not in TIPOS:
        raise DomainError(SEM_TIPO, "Marque como a pessoa atende.", 422, campo="orientacao_tipo")
    if orientacao.tipo == NADA_A_FAZER:
        if pede_por_aqui or regulariza:
            raise DomainError(
                NADA_COM_PEDIDO,
                "Esta convocação pede documento ou Requerimento à pessoa: não dá para dizer que "
                "não há nada a fazer."
                if pede_por_aqui
                else "Quem é chamado para regularizar tem o que fazer: diga o quê.",
                422,
                campo="orientacao_tipo",
            )
        # **Os campos do outro tipo não seguem**: ficaram na página, escondidos, de uma escolha que
        # a pessoa desfez.
        return Orientacao(tipo=NADA_A_FAZER)
    conferir_os_campos(orientacao, vencimento=vencimento)
    if orientacao.tipo == OUTRO_CANAL and not orientacao.o_que_fazer:
        raise DomainError(
            SEM_O_QUE_FAZER,
            "Diga o que a pessoa precisa fazer: é o que ela lê em destaque.",
            422,
            campo="orientacao_o_que_fazer",
        )
    return orientacao


def titulo(orientacao):
    """O título do próximo passo (FR-11871)."""
    if orientacao.tipo == NADA_A_FAZER:
        return NAO_PRECISA_FAZER_NADA
    return orientacao.o_que_fazer or COMPARECER


def quando(orientacao, *, vencimento, fuso):
    """*"De 28/12/2026, às 09h00, até 30/12/2026, às 17h00. Atendimento: das 9h às 12h."*

    O fim é sempre o vencimento da convocação, e nunca um campo a mais (FR-11872).
    """
    inicio = _instante(orientacao.inicio, fuso)
    fim = _instante(vencimento, fuso)
    if inicio and fim:
        texto = f"De {inicio}, até {fim}."
    elif fim:
        texto = f"Até {fim}."
    else:
        texto = f"A partir de {inicio}." if inicio else ""
    if orientacao.horario:
        texto = f"{texto} Atendimento: {orientacao.horario.rstrip('.')}.".strip()
    elif _presencial_do_edital(orientacao):
        # **O período não é horário** (217, FR-12075): "até as 23h59" no Cronograma não quer dizer
        # que o balcão atende à noite.
        texto = f"{texto} {CONFIRA_O_HORARIO}".strip()
    return texto


def _sem_onde(orientacao):
    """O que dizer quando o Edital manda atender fora daqui e ninguém disse onde (217, P-06, P-12).

    Por outro canal, o texto da comissão pode ser o próprio endereço: só cala quem não disse nada.
    """
    if _presencial_do_edital(orientacao):
        return SEM_LOCAL
    dito = orientacao.o_que_fazer != POR_OUTRO_CANAL or orientacao.outras_instrucoes
    do_edital = getattr(orientacao, "do_edital", False) and orientacao.tipo == OUTRO_CANAL
    return SEM_CANAL if do_edital and not dito else ""


def _presencial_do_edital(orientacao):
    return orientacao.tipo == PRESENCIAL and getattr(orientacao, "do_edital", False)


def linhas(orientacao, *, vencimento, fuso):
    """`((rótulo, texto), …)`: a mesma lista na página, na relação, no documento e no e-mail.

    Sem início nem horário, o prazo já está dito em outro lugar, e a linha *Quando* só o repetiria.
    """
    if orientacao.tipo == NADA_A_FAZER:
        return ()
    presencial_do_edital = _presencial_do_edital(orientacao)
    ha_quando = orientacao.inicio is not None or orientacao.horario or presencial_do_edital
    pares = (
        ("Quando", quando(orientacao, vencimento=vencimento, fuso=fuso) if ha_quando else ""),
        ("Onde", orientacao.local or _sem_onde(orientacao)),
        # A lista dos documentos é a do Edital, e o texto da comissão vem além dela.
        ("Leve também" if presencial_do_edital else "O que levar", orientacao.o_que_levar),
        ("Outras instruções", orientacao.outras_instrucoes),
    )
    return tuple((rotulo, texto) for rotulo, texto in pares if texto)


def _instante(valor, fuso):
    return apresentar(valor, valor, fuso).data_e_hora if valor else ""


# --- O registro público e a comparação -----------------------------------------------------------


def para_o_publico(orientacao):
    """O que a relação publicada congela (`149`, versão 2), ou `None` sem orientação."""
    if orientacao is None:
        return None
    return {
        # Só quando é: o que foi publicado sem a chave continua se lendo como era.
        **({"doEdital": True} if getattr(orientacao, "do_edital", False) else {}),
        "tipo": orientacao.tipo,
        "oQueFazer": orientacao.o_que_fazer,
        "local": orientacao.local,
        "inicio": orientacao.inicio.isoformat() if orientacao.inicio else None,
        "horario": orientacao.horario,
        "oQueLevar": orientacao.o_que_levar,
        "outrasInstrucoes": orientacao.outras_instrucoes,
    }


def do_publico(conteudo):
    if not conteudo:
        return None
    inicio = conteudo.get("inicio")
    return Orientacao(
        tipo=conteudo["tipo"],
        o_que_fazer=conteudo["oQueFazer"],
        local=conteudo["local"],
        inicio=datetime.fromisoformat(inicio) if inicio else None,
        horario=conteudo["horario"],
        o_que_levar=conteudo["oQueLevar"],
        outras_instrucoes=conteudo["outrasInstrucoes"],
        do_edital=conteudo.get("doEdital", False),
    )


def texto_assinado(orientacao):
    """O que o resumo da conferência assina: mudou o texto, a pessoa confere de novo (FR-11877)."""
    if orientacao is None:
        return ""
    publico = para_o_publico(_limpa(orientacao))
    if orientacao.inicio is not None:
        publico["inicio"] = orientacao.inicio.astimezone(UTC).isoformat()
    return repr(sorted(publico.items()))


def de_registro(orientacao):
    """O mesmo que o ato gravou, como valor: a base da correção, que grava outra linha."""
    return _limpa(orientacao) if orientacao is not None else None


def mudou(antes, depois):
    """Se a correção muda o que a pessoa lê. `depois` sem conteúdo é a orientação apagada."""
    apagada = depois is None or not (depois.tipo not in ("", DO_EDITAL) or depois.tem_campo)
    return texto_assinado(antes) != ("" if apagada else texto_assinado(depois))


def sem_as_datas(orientacao):
    """O ponto de partida do ato seguinte (FR-11873): o início era daquela chamada."""
    if orientacao is None:
        return None
    return Orientacao(
        tipo=orientacao.tipo,
        o_que_levar=orientacao.o_que_levar,
        o_que_fazer=orientacao.o_que_fazer,
        local=orientacao.local,
        outras_instrucoes=orientacao.outras_instrucoes,
    )


__all__ = [
    "COMPARECER",
    "DO_EDITAL",
    "LIMITES",
    "NADA_A_FAZER",
    "NAO_PRECISA_FAZER_NADA",
    "OUTRO_CANAL",
    "Orientacao",
    "POR_QUE_NADA",
    "PRESENCIAL",
    "RECUSAS",
    "ROTULOS",
    "ROTULO_DO_TIPO",
    "TIPOS",
    "TIPOS_GRAVADOS",
    "conferir",
    "conferir_os_campos",
    "de_registro",
    "do_publico",
    "limpa",
    "linhas",
    "mudou",
    "para_o_publico",
    "quando",
    "sem_as_datas",
    "texto_assinado",
    "titulo",
]
