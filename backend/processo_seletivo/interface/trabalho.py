"""O trabalho de quem abre a Lista — os objetos em que a pessoa pode atuar agora (104).

**Por que este módulo existe.** O GPS respondia "o que se pode fazer com este Edital" em toda tela,
e nenhuma respondia "o que eu tenho a fazer". O trabalho que mora dentro do Edital — a Retificação,
o recurso, a avaliação — aparecia em quatro lugares, com quatro gramáticas, e o homologador lia
"Nenhuma ação disponível" ao lado da Retificação que esperava por ele (diagnóstico de 30/10/2026).

**Leitura, e não motor** (FR-2801, FR-2829). Nada aqui autoriza, pratica ou guarda coisa alguma:
cada objeto é a resposta de uma função que **já** decide o botão de uma tela de detalhe —
`atos.disponiveis` no Edital, `atos_retificacao.ofertas` na Retificação, `impede_por_segregacao`
nos dois, a contagem de recursos da coluna e a carga de Minhas Etapas. Uma segunda regra, aqui,
divergiria da do detalhe na primeira mudança; é a lição da 103, que fez a marca da Lista e o
detalhe lerem o mesmo resumo.

**Um objeto, uma linha** (FR-2802). A Retificação em revisão admite homologar e devolver; para quem
lê, é uma coisa esperando análise, e não duas. O ato que a linha nomeia é o principal da situação.

**O custo não cresce com o número de Editais** (FR-2806). Os Editais chegam carregados por quem
chama; o resto são leituras para a página inteira: as Retificações em curso, os participantes dos
Editais em revisão ou homologados, os recursos. A avaliação custa o que Minhas Etapas já custa, e
isso cresce com as alocações da própria pessoa, e não com o escopo.
"""

from dataclasses import dataclass
from datetime import datetime

from django.urls import reverse

from processo_seletivo.avaliacoes.application import selectors as avaliacao_selectors
from processo_seletivo.comissoes.application import selectors as comissao_selectors
from processo_seletivo.interface import acoes, atos, atos_retificacao
from processo_seletivo.processos.models import Edital
from processo_seletivo.publicacoes.application.selectors import (
    impede_por_segregacao,
    participantes_em_lote,
)
from processo_seletivo.recursos.application import admitir as recursos_admitir

#: Quantos objetos a faixa mostra antes de "Mostrar os outros" (104, D-009). Cinco cabem na
#: primeira tela a 375 px junto do título; mais do que isso transforma a faixa na lista inteira.
MOSTRADOS = 5

#: O que a faixa não cobre, e onde isso está (104, D-002; emendado pela 129, FR-4324). Eram três
#: famílias, ditas depois dos itens e em cinza, quando ficam de fora onze: quem conduz a convocação
#: lia a faixa como fila completa e concluía que não havia nada a fazer. A frase vazia lê a mesma
#: constante (FR-4325), para que as duas nunca nomeiem famílias diferentes.
#:
#: **Desde a `160` ela diz onde está cada coisa, numa frase** (FR-6881): as famílias ficam no
#: detalhe de cada Edital, e o que é da comissão da pessoa está também reunido em "Minhas
#: atividades". A frase termina em "reunido em" porque o link é do modelo — "Minhas atividades" é o
#: texto do link, e o ponto final vem depois dele —, e a constante continua texto puro, lido inteiro
#: pelas duas frases. O resultado não é prometido na página: publicar é papel da unidade (D-004 da
#: `160`). **Só o que fica fora**: o que a faixa reúne é dito antes, pela nota ou pela frase vazia,
#: e repeti-lo aqui fazia o leitor receber a mesma enumeração duas vezes (revisão de 12/11).
FORA_DA_FAIXA = (
    "Classificação, sorteio, resultado, convocação, documentos e formalização, Requerimento de "
    "Matrícula, avisos por e-mail aos candidatos e encerramento ficam em “O que fazer agora”, no "
    "detalhe de cada Edital; o que é da sua comissão está reunido em"
)

#: A nota da faixa com itens: o que ela reúne, e depois o que fica de fora (FR-4324), como antes da
#: `160`. A frase vazia já começa dizendo o que a faixa olhou, e acrescenta só `FORA_DA_FAIXA`.
COBERTURA = (
    "Esta faixa reúne atos de Edital e de Retificação, recursos e avaliações. " + FORA_DA_FAIXA
)


@dataclass(frozen=True)
class ObjetoDeTrabalho:
    natureza: str
    chave: tuple
    titulo: str
    ato: str
    situacao: str
    detalhe: str
    url: str
    edital: Edital
    desde: datetime | None = None
    #: Quantos itens o ato alcança, quando ele conta (as pendentes da avaliação). Lido pelo
    #: andamento da seleção (127), que não deve extrair o número do rótulo.
    quantidade: int | None = None
    #: O papel pelo qual o ato é da pessoa (196, FR-9812): "elaborador", "homologador",
    #: "publicador", "julgador" ou "avaliador". Minhas atividades o lê para a base da linha.
    papel: str = ""
    #: Quem iniciou o documento (196, Q-MA-3, FR-9822): a linha o diz, porque todo Elaborador da
    #: unidade a vê. Vem do próprio registro, sem consulta.
    iniciado_por: str = ""


def _nome(edital):
    return f"Edital {edital.number}/{edital.year}"


def _do_edital(editais, ator):
    """O ato principal de cada Edital em fluxo, quando é desta pessoa e o domínio o aceitaria.

    **Em elaboração, o ato é continuar a elaboração**, e não submeter (D-004). Submeter depende da
    validação do conteúdo inteiro, que custaria dezenas de consultas por Edital; elaborar nunca é
    recusado a quem tem a permissão. É também o que `acoes.PREFERENCIA_DA_PRINCIPAL` põe primeiro.

    **Homologado, a segregação é lida em lote** (D-005): quem submeteu e homologou não publica, e o
    objeto não entra como ação dele.
    """
    em_fluxo = [edital for edital in editais if edital.status in ("EM_REVISAO", "HOMOLOGADO")]
    participantes = participantes_em_lote(em_fluxo) if em_fluxo else {}
    for edital in editais:
        # Cada Edital com o que a pessoa pode no Processo dele (259).
        ator = ator.no(edital.processo_id)
        detalhe = reverse("interface:detalhe", args=[edital.id])
        if edital.status == Edital.Status.EM_ELABORACAO and ator.can("edital:elaborar"):
            yield ObjetoDeTrabalho(
                "edital",
                ("edital", edital.id),
                _nome(edital),
                "Continuar a elaboração",
                "Edital em elaboração",
                edital.title,
                reverse("interface:compor", args=[edital.id]),
                edital,
                papel="elaborador",
                iniciado_por=edital.created_by,
            )
            continue
        meus = {ato.chave for ato in atos.disponiveis(edital, ator)}
        if edital.status == Edital.Status.EM_REVISAO and "homologar" in meus:
            yield ObjetoDeTrabalho(
                "edital",
                ("edital", edital.id),
                _nome(edital),
                "Homologar o Edital",
                "Edital em revisão",
                edital.title,
                detalhe,
                edital,
                participantes[edital.id]["elaborou_em"],
                papel="homologador",
                iniciado_por=edital.created_by,
            )
        elif (
            edital.status == Edital.Status.HOMOLOGADO
            and "publicar" in meus
            and not impede_por_segregacao(participantes[edital.id], ator)
        ):
            yield ObjetoDeTrabalho(
                "edital",
                ("edital", edital.id),
                _nome(edital),
                # "Conferir e publicar", e não "Publicar" (D-004, revisão de 30/10): a
                # pendência que só a validação do conteúdo revela não foi conferida aqui, e o
                # rótulo não promete o que a Lista não sabe. É o mesmo verbo da coluna.
                "Conferir e publicar o Edital",
                "Edital homologado",
                edital.title,
                detalhe,
                edital,
                participantes[edital.id]["homologou_em"],
                papel="publicador",
                iniciado_por=edital.created_by,
            )


#: O papel de quem pratica o passo seguinte da Retificação (196): o mesmo de `ato_na_lista`.
_PAPEL_DA_RETIFICACAO = {
    "EM_ELABORACAO": "elaborador",
    "EM_REVISAO": "homologador",
    "HOMOLOGADA": "publicador",
}


def _da_retificacao(em_curso, editais):
    """Uma linha por Retificação cujo ato principal é desta pessoa — o resumo da 103, só ele."""
    por_id = {edital.id: edital for edital in editais}
    for edital_id, resumos in em_curso.items():
        for resumo in resumos:
            if not resumo["meu_ato"]:
                continue
            retificacao = resumo["retificacao"]
            yield ObjetoDeTrabalho(
                "retificacao",
                ("retificacao", retificacao.id),
                f"Retificação do {_nome(por_id[edital_id])}",
                atos_retificacao.ato_na_lista(resumo),
                f"Retificação {resumo['rotulo_situacao']}",
                (
                    f"Motivo da devolução: {retificacao.return_reason}"
                    if resumo["devolvida"]
                    else retificacao.justification
                ),
                resumo["url"],
                por_id[edital_id],
                resumo["desde"],
                papel=_PAPEL_DA_RETIFICACAO.get(
                    "EM_ELABORACAO" if resumo["devolvida"] else retificacao.status, ""
                ),
                iniciado_por=retificacao.created_by,
            )


def _dos_recursos(editais, ator):
    if not ator.em_algum(recursos_admitir.PERMISSAO):
        return
    # Só os dos Processos em que ela julga (259).
    editais = [e for e in editais if ator.no(e.processo_id).can(recursos_admitir.PERMISSAO)]
    ids = [edital.id for edital in editais if edital.status in acoes.ESTADOS_COM_INSCRICOES]
    por_edital = acoes.recursos_por_edital(ids) if ids else {}
    for edital in editais:
        quantos = por_edital.get(edital.id, 0)
        if quantos:
            yield ObjetoDeTrabalho(
                "recursos",
                ("recursos", edital.id),
                f"Recursos do {_nome(edital)}",
                f"Decidir recursos ({quantos})",
                f"{quantos} aguardando decisão",
                edital.title,
                reverse("interface:recursos", args=[edital.id]),
                edital,
                papel="julgador",
            )


def _das_avaliacoes(ator, processo=None):
    """As Etapas em que a pessoa tem inscrição a avaliar — a mesma conta de Minhas Etapas.

    **Com `processo`, só as atribuições dele, e na consulta** (147, FR-5309). Recortar depois da
    carga fazia a página do Processo pagar pelas Etapas de todos os Processos da avaliadora: 72
    consultas viravam 195 no Processo de 31 Editais. A Lista não passa o argumento.
    """
    atribuicoes = comissao_selectors.minhas_etapas(ator, processo=processo)
    if not atribuicoes:
        return
    carga = avaliacao_selectors.carga_nas_etapas(ator=ator, atribuicoes=atribuicoes)
    for item in atribuicoes:
        pendentes = (carga.get((item["edital"].id, str(item["etapa_id"]))) or {}).get(
            "pendentes", 0
        )
        if pendentes:
            yield ObjetoDeTrabalho(
                "avaliacao",
                ("avaliacao", item["edital"].id, str(item["etapa_id"])),
                f"{item['nome']} — {_nome(item['edital'])}",
                f"Avaliar ({pendentes} pendente{'s' if pendentes != 1 else ''})",
                "Etapa de avaliação",
                item["edital"].title,
                reverse("interface:minha-etapa", args=[item["edital"].id, item["etapa_id"]]),
                item["edital"],
                quantidade=pendentes,
                papel="avaliador",
            )


def _ordem(objeto):
    """Primeiro o que espera há mais tempo; depois o resto, pelo Edital (Clarifications, 30/10).

    Determinística, e sem sugerir urgência: o que não tem instante gravado não é posto na frente
    nem atrás por suposição.
    """
    edital = objeto.edital
    numero = (edital.number or "").strip()
    return (
        objeto.desde is None,
        objeto.desde.timestamp() if objeto.desde else 0,
        edital.year,
        (0, int(numero), "") if numero.isdigit() else (1, 0, numero),
        objeto.natureza,
    )


def do_ator(ator, editais, *, em_curso=None, processo=None, avaliacoes=True):
    """Os objetos de trabalho do ator, um por objeto, na ordem da faixa (FR-2801 a FR-2806).

    `editais` são os que a tela já carregou, no escopo do ator — na Lista, **todos** os da unidade,
    e não os da página (129, FR-4323): o recorte não pode esconder trabalho. `em_curso` chega de
    quem já o leu para os mesmos Editais — a Lista o lê para a marca — e é lido aqui quando não
    chega. `processo` recorta as avaliações ao Processo, na consulta (147, FR-5309); os demais
    objetos já vêm só dos `editais` passados.
    """
    editais = list(editais)
    if em_curso is None:
        em_curso = atos_retificacao.em_curso_por_edital((e.id for e in editais), ator)
    objetos = [
        *_do_edital(editais, ator),
        *_da_retificacao(em_curso, editais),
        *_dos_recursos(editais, ator),
        # Minhas atividades lê a avaliação pela carga (a decisão 003 da `160`), e não a pede aqui.
        *(_das_avaliacoes(ator, processo) if avaliacoes else ()),
    ]
    vistos, unicos = set(), []
    for objeto in sorted(objetos, key=_ordem):
        if objeto.chave not in vistos:
            vistos.add(objeto.chave)
            unicos.append(objeto)
    return unicos


@dataclass(frozen=True)
class Faixa:
    objetos: list

    @property
    def total(self):
        return len(self.objetos)

    @property
    def mostrados(self):
        return self.objetos[:MOSTRADOS]

    @property
    def demais(self):
        return self.objetos[MOSTRADOS:]

    def __bool__(self):
        return bool(self.objetos)

    cobertura = COBERTURA
    fora_da_faixa = FORA_DA_FAIXA
