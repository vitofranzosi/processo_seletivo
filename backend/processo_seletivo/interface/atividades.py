"""O que é da pessoa entre Editais — "Minhas atividades" (160; central de trabalho desde a 196).

**Desde a `196`**, a página é a central do wireframe aprovado: os grupos "Requerem sua ação" (com
"Se for preciso" à parte), "Impedidas" e "Aguardando prazo"; uma linha por ato sobre um objeto, com
as bases juntas (`fundir`); a ordem por vencida e prazo (`ordenar`), em que só a data que o Edital
vincula ao ato ordena e vence (`andamento.ORIGENS_QUE_VENCEM`); e o resumo que é filtro, com os
filtros por Edital, papel e situação (`filtrar`). Tudo é apresentação sobre o que a derivação
marcou.

**Leitura, e não regra** (D-005 da `160`). "Sua" é decidido por `_Leitor.e_sua`, a regra que o
Centro de Controle usa, e este módulo só **filtra** o que a derivação já marcou: pela base por que o
Edital foi lido (a presidência, a alocação à conferência), e pelas famílias que a página cobre.
Uma página que escrevesse frases próprias para os mesmos atos teria duas fontes, e divergiria na
primeira mudança.

**Quem não preside não paga a derivação** (D-003 da `160`). Fora da presidência, só três coisas
podem ser da pessoa: avaliar, conferir e a formalização (que fica fora: 7ª decisão do estudo).
Avaliar sai da carga que a página já calcula; conferir, só onde há alocação à conferência. Rodar a
derivação nos Editais de todas as comissões custava ao avaliador dos cenários ~1700 consultas para
achar um item.

**Os Editais vêm do vínculo, e não da base de autorização** (D-002 da `160`). `pode_gerir_comissao`
devolve a permissão sistêmica antes de olhar a presidência: escolher por ela daria ao Gestor a
unidade inteira como "sua", ou tiraria do Gestor que preside o que é dele.
"""

import re
from dataclasses import dataclass, field, replace
from functools import cached_property
from urllib.parse import urlencode

from django.urls import reverse
from django.utils import timezone

from processo_seletivo.interface import andamento as a
from processo_seletivo.interface import centro
from processo_seletivo.interface import conceitos as c
from processo_seletivo.interface import providencias as p


@dataclass(frozen=True)
class Base:
    """Por que um ato é da pessoa (196, FR-9800, FR-9812, data-model).

    `atribuida` separa o que é **só dela** — a presidência, a alocação, a designação — do que está
    **disponível a todo portador do papel** na unidade (D-006). A pílula diz `rotulo`; com uma base
    só na página, `no_titulo` vai para o título do grupo (a FR-6885 da `160`).
    """

    chave: str
    rotulo: str
    no_titulo: str
    atribuida: bool

    def __str__(self):
        return self.rotulo


PRESIDENCIA = Base("presidencia", "Presidência", "pela presidência", True)
ALOCACAO = Base("alocacao_etapa", "Alocação à Etapa", "pela alocação", True)
CONFERENCIA = Base("alocacao_conferencia", "Alocação à conferência", "pela alocação", True)
GESTAO = Base("gestao", "Gestão", "pela gestão", False)
#: O registro das bases (R-001): o filtro por papel lê a chave daqui.
BASES = {base.chave: base for base in (PRESIDENCIA, ALOCACAO, CONFERENCIA, GESTAO)}
#: A linha que espera por outro papel: não é ato da pessoa, e não diz por que seria dela.
SEM_BASE = ()

#: Os limiares da escala (196, R-010, FR-9850, FR-9852). Constantes, e não regra: a validação com
#: pessoas (SC-3609) pode trocá-los sem tocar nada mais.
LINHAS_POR_GRUPO = 8
AGRUPAR_POR_EDITAL_A_PARTIR_DE = 30
LIMIAR_DO_RESUMO = 5

#: Os grupos, na ordem da página (FR-9830, UX-1500). "Se for preciso" mora sob "Requerem sua ação".
REQUEREM, SE_PRECISO, IMPEDIDAS, AGUARDANDO = "requerem", "se_preciso", "impedidas", "aguardando"
SITUACOES_DO_FILTRO = (REQUEREM, IMPEDIDAS, AGUARDANDO)

#: As providências que a presidência pratica e esta página mostra (R-003 da `160`). Publicar e
#: julgar são papéis da unidade (D-004); a formalização fica fora (7ª decisão do estudo); a
#: avaliação sai da carga, para aparecer uma vez só, pelo mesmo caminho para quem preside e para
#: quem não (R-005).
RESPONSAVEIS_DA_PRESIDENCIA = frozenset({a.CONDUZ, a.CONFERE})
FORA_DA_PAGINA = frozenset({a.FORMALIZACAO, a.AVALIAR, a.RECURSO})

#: A nota de cobertura (FR-6871, FR-6872): uma frase sempre à vista, e o resto num `details`
#: (revisão de UX de 12/11). O conteúdo é o mesmo de antes; a forma deixou de ser um parágrafo de
#: seis linhas que ninguém lia. "Nada para fazer agora" não pode virar "nada no GPS".
COBERTURA = (
    "Aqui estão os atos da sua presidência e das suas alocações. Nenhuma linha aqui não quer dizer "
    "que o Edital não tenha outras pendências."
)
#: "Onde encontro as outras operações?": o quê, e onde — `(o quê, preposição, destino, complemento,
#: rota)`. Só Processos Seletivos tem link: a Formalização é do setor, e quem preside pode não a
#: abrir; o Centro de Controle é de cada Edital, e não tem rota única.
ONDE_ENCONTRAR = (
    ("A formalização", "em", "Formalização", ", na barra", ""),
    (
        "Os atos de Edital e de Retificação e os recursos a julgar",
        "em",
        "Processos Seletivos",
        "",
        "interface:lista",
    ),
    (
        "Publicar o resultado, a publicação das inscrições e das convocações, os avisos aos "
        "candidatos, o Requerimento de Matrícula e o encerramento",
        "no",
        "Centro de Controle",
        " de cada Edital",
        "",
    ),
)
#: Para o Gestor, que pode intervir em toda comissão e não vê a condução alheia como sua (D-002).
COBERTURA_DO_GESTOR = (
    "O que você pode fazer por permissão de gestão fica no Centro de Controle de cada Edital."
)
#: Sem linha em "Para fazer agora" (FR-6873): o que a página cobre, e não o GPS inteiro.
NADA_PARA_FAZER = "Nada depende de você agora no que esta página cobre."

_COM_NUMERO = re.compile(r"\d")
_PARTES_DO_NUMERO = re.compile(r"(\d+)")


def ordem_do_edital(edital):
    """O Edital mais antigo primeiro: ano, e o número em ordem natural (revisão do #511).

    O número é texto: em ordem de texto, o 10/2026 vinha antes do 9/2026. Cada parte numérica vale
    pelo número; as de texto ("SIM"), pelo texto.
    """
    partes = tuple(
        (0, int(parte), "") if parte.isdigit() else (1, 0, parte)
        for parte in _PARTES_DO_NUMERO.split(str(edital.number))
        if parte
    )
    return (edital.year, partes, str(edital.id))


#: As linhas de avaliação entram depois das providências do mesmo Edital (R-007).
_INDICE_DA_AVALIACAO = 10_000


@dataclass(frozen=True)
class Linha:
    """Um ato sobre um objeto, para a pessoa, com as bases que o fazem dela (196, data-model)."""

    providencia: object
    edital: object
    bases: tuple
    fase: str
    indice: int
    #: A data estrutural já passou (FR-9849): marcada por `marcar_vencidas`, com o `agora` lido.
    vencida: bool = False

    @property
    def base(self):
        return self.bases[0] if self.bases else None

    @property
    def chave_do_edital(self):
        return ordem_do_edital(self.edital)

    @property
    def prazo(self):
        """A data que ordena e vence: só a de origem estrutural (FR-9833, D-011)."""
        item = self.providencia
        return item.ate if item.ate and item.origem in a.ORIGENS_QUE_VENCEM else None

    @property
    def chave_de_fusao(self):
        return (self.edital.id, self.providencia.chave)


@dataclass
class Grupo:
    """Uma ou mais linhas do mesmo ato entre Editais (FR-6865, FR-6870)."""

    linhas: list

    @property
    def primeira(self):
        return self.linhas[0]

    @property
    def providencia(self):
        return self.primeira.providencia

    @property
    def ato(self):
        return self.providencia.ato

    @property
    def situacao(self):
        return self.providencia.situacao

    @property
    def rotulo(self):
        return self.providencia.rotulo

    @property
    def sinal(self):
        return self.providencia.sinal

    @property
    def base(self):
        return self.primeira.base

    @property
    def bases(self):
        return self.primeira.bases

    @property
    def fase(self):
        return self.primeira.fase

    @property
    def vencida(self):
        return any(linha.vencida for linha in self.linhas)

    @property
    def condicional(self):
        return self.providencia.condicional

    @cached_property
    def data(self):
        """A data que a coluna "quando" mostra: a mais cedo do grupo, com a origem dela."""
        com_data = [linha.providencia for linha in self.linhas if linha.providencia.ate]
        if not com_data:
            return None
        return min(com_data, key=lambda item: item.ate)

    @property
    def origem_da_data(self):
        item = self.data
        return a.FRASES_DA_ORIGEM.get(item.origem, "") if item else ""

    @property
    def verbo(self):
        """O verbo do botão: o da frase do ato, que é o da tela de destino (UX-1506)."""
        return verbo_do_ato(self.ato)

    # As três são lidas várias vezes por linha no modelo, e as linhas não mudam depois de agrupadas
    # (revisão do #511): calcula-se uma vez.
    @cached_property
    def editais(self):
        vistos = {}
        for linha in self.linhas:
            vistos.setdefault(linha.edital.id, linha.edital)
        return list(vistos.values())

    @cached_property
    def quantos_editais(self):
        return len(self.editais)

    @property
    def unico(self):
        return len(self.linhas) == 1

    @cached_property
    def lugar(self):
        """O lugar comum a todas as linhas, ou vazio quando cada Edital tem o seu."""
        lugares = {linha.providencia.onde_por_extenso for linha in self.linhas}
        return lugares.pop() if len(lugares) == 1 else ""


@dataclass
class Atividades:
    """O que a view entrega ao template (196, data-model): os grupos, já ordenados e agrupados."""

    requerem: list = field(default_factory=list)
    se_preciso: list = field(default_factory=list)
    impedidas: list = field(default_factory=list)
    aguardando_prazo: list = field(default_factory=list)
    nao_lidos: list = field(default_factory=list)
    preside: bool = False
    gestor: bool = False

    # Os nomes da `160`, que os testes de cenário e de coerência leem: o que a pessoa faz, e o que
    # espera. "Se for preciso" é do que ela faz — só não conta como obrigação (FR-9825).
    @property
    def para_fazer(self):
        return [*self.requerem, *self.se_preciso]

    @property
    def em_espera(self):
        return [*self.impedidas, *self.aguardando_prazo]

    @staticmethod
    def _linhas(grupos):
        return [linha for grupo in grupos for linha in grupo.linhas]

    @property
    def quantos_atos(self):
        return len(self._linhas(self.requerem))

    @property
    def quantos_editais(self):
        return len({linha.edital.id for linha in self._linhas(self.requerem)})

    @property
    def quantas_vencidas(self):
        return sum(1 for linha in self._linhas(self.requerem) if linha.vencida)

    @property
    def quantas_impedidas(self):
        return len(self._linhas(self.impedidas))

    @property
    def quantas_esperas(self):
        return len(self._linhas(self.aguardando_prazo))

    @property
    def quantas_se_preciso(self):
        return len(self._linhas(self.se_preciso))

    @property
    def bases(self):
        """As bases que a pessoa tem na página, na ordem do registro (FR-9851)."""
        vistas = {
            base.chave
            for grupo in [*self.para_fazer, *self.em_espera]
            for linha in grupo.linhas
            for base in linha.bases
        }
        return [base for chave, base in BASES.items() if chave in vistas]

    @property
    def base_unica(self):
        """A base de todas as linhas, quando é uma só; `None` quando a página mistura bases.

        **A marca só quando distingue** (FR-6885 da `160`, FR-9813): com uma base só, a pílula em
        toda linha repetia vinte vezes o que o título diz uma.
        """
        bases = self.bases
        return bases[0] if len(bases) == 1 else None

    @property
    def base_no_titulo(self):
        return self.base_unica.no_titulo if self.base_unica else ""

    @property
    def total(self):
        return (
            self.quantos_atos
            + self.quantas_se_preciso
            + self.quantas_impedidas
            + self.quantas_esperas
        )

    @property
    def mostra_resumo(self):
        """O resumo e os filtros só quando ajudam (FR-9850): mais de 5 linhas, ou de uma base."""
        return self.total > LIMIAR_DO_RESUMO or len(self.bases) > 1

    @property
    def vazia(self):
        """Sem nada a fazer, a esperar, a avisar: a página é só as comissões (FR-6888)."""
        return not (self.para_fazer or self.em_espera or self.nao_lidos)


@dataclass
class Opcao:
    """Uma opção de filtro (FR-6886, FR-9851): o valor, o texto e quantos atos ela tem."""

    valor: str
    texto: str
    atos: int


@dataclass
class Resumo:
    """Os números do alto da página, de **antes** do filtro (FR-9850): o filtro não esconde que há
    trabalho noutra situação."""

    requerem: int
    vencidas: int
    impedidas: int
    aguardando: int


@dataclass
class Filtro:
    """O que a pessoa escolheu, já validado (R-010). Vazio é "tudo"."""

    edital: str = ""
    papel: str = ""
    situacao: str = ""
    mostrar: str = ""
    agrupar: str = ""

    @property
    def ativo(self):
        return bool(self.edital or self.papel or self.situacao)

    def url(self, **mudancas):
        """O endereço da página com este filtro e as `mudancas` — vazio tira o parâmetro."""
        valores = {
            "edital": self.edital,
            "papel": self.papel,
            "situacao": self.situacao,
            "mostrar": self.mostrar,
            "agrupar": self.agrupar,
            **mudancas,
        }
        consulta = urlencode({chave: valor for chave, valor in valores.items() if valor})
        base = reverse("interface:minhas-etapas")
        return f"{base}?{consulta}" if consulta else base

    # Os endereços que o modelo lê: a linguagem de modelo não chama método com argumento.
    @property
    def url_requerem(self):
        return self.url(situacao=REQUEREM, mostrar="")

    @property
    def url_impedidas(self):
        return self.url(situacao=IMPEDIDAS, mostrar="")

    @property
    def url_aguardando(self):
        return self.url(situacao=AGUARDANDO, mostrar="")

    @property
    def url_sem_situacao(self):
        return self.url(situacao="", mostrar="")

    @property
    def url_agrupar(self):
        return self.url(agrupar="edital", mostrar="")

    @property
    def url_sem_agrupar(self):
        return self.url(agrupar="")


@dataclass
class Secao:
    """Um grupo da página com o recorte de "mais N" (FR-9852)."""

    nome: str
    grupos: list
    mais: int = 0
    url_do_mais: str = ""


def _recortar(grupos, condicao):
    saida = []
    for grupo in grupos:
        linhas = [linha for linha in grupo.linhas if condicao(linha)]
        if linhas:
            saida.append(Grupo(linhas))
    return saida


def _opcoes_de_edital(atividades):
    editais, atos = {}, {}
    for grupo in [*atividades.para_fazer, *atividades.em_espera]:
        for linha in grupo.linhas:
            editais.setdefault(str(linha.edital.id), linha.edital)
    for grupo in atividades.requerem:
        for linha in grupo.linhas:
            chave = str(linha.edital.id)
            atos[chave] = atos.get(chave, 0) + 1
    return [
        Opcao(chave, f"Edital {edital.number}/{edital.year}", atos.get(chave, 0))
        for chave, edital in sorted(editais.items(), key=lambda par: ordem_do_edital(par[1]))
    ]


def _opcoes_de_papel(atividades):
    atos = {}
    for grupo in atividades.requerem:
        for linha in grupo.linhas:
            for base in linha.bases:
                atos[base.chave] = atos.get(base.chave, 0) + 1
    return [Opcao(base.chave, base.rotulo, atos.get(base.chave, 0)) for base in atividades.bases]


def filtrar(atividades, edital_id=None, *, papel=None, situacao=None, mostrar=None, agrupar=None):
    """`(atividades filtradas, filtro, opções de Edital, opções de papel, resumo)` (R-010).

    **Só apresentação** (FR-6886 da `160`, FR-9841): a derivação e a regra de "sua" não mudam.
    **Valor inválido mostra tudo**, e não recusa: o filtro não é porta, e um 404 novo diria que o
    Edital existe (o inventário de negativas da `033`). O resumo é o de antes do filtro.
    """
    resumo = Resumo(
        atividades.quantos_atos,
        atividades.quantas_vencidas,
        atividades.quantas_impedidas,
        atividades.quantas_esperas,
    )
    opcoes_de_edital = _opcoes_de_edital(atividades)
    opcoes_de_papel = _opcoes_de_papel(atividades)
    escolhido = str(edital_id or "")
    filtro = Filtro(
        edital=escolhido if escolhido in {o.valor for o in opcoes_de_edital} else "",
        papel=papel if papel in {o.valor for o in opcoes_de_papel} else "",
        situacao=situacao if situacao in SITUACOES_DO_FILTRO else "",
        mostrar=mostrar if mostrar in (REQUEREM, SE_PRECISO, IMPEDIDAS, AGUARDANDO) else "",
        agrupar="edital" if agrupar == "edital" else "",
    )
    if not (filtro.edital or filtro.papel or filtro.situacao):
        return atividades, filtro, opcoes_de_edital, opcoes_de_papel, resumo

    def cabe(linha):
        if filtro.edital and str(linha.edital.id) != filtro.edital:
            return False
        if filtro.papel and filtro.papel not in {base.chave for base in linha.bases}:
            return False
        return True

    def grupo(nome, grupos):
        if filtro.situacao and filtro.situacao != nome:
            return []
        return _recortar(grupos, cabe)

    filtradas = Atividades(
        requerem=grupo(REQUEREM, atividades.requerem),
        # "Se for preciso" anda com "Requerem sua ação": é o mesmo trabalho, que só não obriga.
        se_preciso=grupo(REQUEREM, atividades.se_preciso),
        impedidas=grupo(IMPEDIDAS, atividades.impedidas),
        aguardando_prazo=grupo(AGUARDANDO, atividades.aguardando_prazo),
        nao_lidos=atividades.nao_lidos,
        preside=atividades.preside,
        gestor=atividades.gestor,
    )
    return filtradas, filtro, opcoes_de_edital, opcoes_de_papel, resumo


def secoes(atividades, filtro):
    """Os grupos da página, com o recorte de "mais N" (FR-9852): `{nome: Secao}`."""
    saida = {}
    for nome, grupos in (
        (REQUEREM, atividades.requerem),
        (SE_PRECISO, atividades.se_preciso),
        (IMPEDIDAS, atividades.impedidas),
        (AGUARDANDO, atividades.aguardando_prazo),
    ):
        if len(grupos) > LINHAS_POR_GRUPO and filtro.mostrar != nome:
            saida[nome] = Secao(
                nome,
                grupos[:LINHAS_POR_GRUPO],
                len(grupos) - LINHAS_POR_GRUPO,
                filtro.url(mostrar=nome) + f"#{nome}",
            )
        else:
            saida[nome] = Secao(nome, grupos)
    return saida


@dataclass
class DoEdital:
    """O agrupamento por Edital (FR-9852): o Edital e as suas linhas, em qualquer situação."""

    edital: object
    grupos: list


def por_edital(atividades):
    """As linhas desagrupadas sob o Edital, para quem acumula dezenas de atividades (FR-9852).

    É opção, e não padrão: desfaz o mesmo ato entre Editais (a decisão 011 da `160`). A situação de
    cada linha vai na coluna, e a ordem dentro do Edital é a de cada grupo, um depois do outro.
    """
    editais = {}
    for grupos in (
        atividades.requerem,
        atividades.se_preciso,
        atividades.impedidas,
        atividades.aguardando_prazo,
    ):
        for grupo in grupos:
            for linha in grupo.linhas:
                editais.setdefault(linha.edital.id, (linha.edital, []))[1].append(Grupo([linha]))
    return [
        DoEdital(edital, grupos)
        for edital, grupos in sorted(editais.values(), key=lambda par: ordem_do_edital(par[0]))
    ]


def pode_agrupar_por_edital(atividades):
    return atividades.total >= AGRUPAR_POR_EDITAL_A_PARTIR_DE


_VERBO = re.compile(r"^[A-ZÁÉÍÓÚ][a-zçãõáéíóú]+(ar|er|ir)$")


def verbo_do_ato(ato):
    """O verbo com que a frase do ato começa — "Publicar", "Emitir", "Conferir" —, ou "Abrir".

    A frase é a da derivação (D-003), e começa pelo verbo da tela de destino; quando não começa
    ("A validade termina em…"), o botão diz "Abrir", e não inventa um verbo.
    """
    primeira = (ato or "").split(" ", 1)[0]
    return primeira if _VERBO.match(primeira) else "Abrir"


# ---------------------------------------------------------------------------------------------
# As funções puras
# ---------------------------------------------------------------------------------------------


def da_presidencia(itens):
    """O que a presidência pratica, entre os itens do nível 1 de um Edital que ela preside."""
    return [
        item
        for item in itens
        if item.grupo == p.SUA
        and item.responsavel in RESPONSAVEIS_DA_PRESIDENCIA
        and item.natureza not in FORA_DA_PAGINA
    ]


def da_conferencia(itens, perfis):
    """A conferência, num Edital lido só pela alocação à conferência (FR-6857).

    `perfis` é `None` para a alocação a todos os Perfis. **Restringe mesmo quando a derivação diz
    "sua"**: ao Gestor ela diz "sua" toda conferência, porque `_pode_conferir` aceita quem conduz, e
    aqui o que vale é a alocação.
    """
    return [
        item
        for item in itens
        if item.grupo == p.SUA
        and item.responsavel == a.CONFERE
        and (perfis is None or str(item.perfil_id) in perfis)
    ]


def esperas(itens):
    """O que espera, num Edital presidido: *Aguarda* e *Impedido*, de quem quer que aja depois."""
    return [item for item in itens if item.grupo == p.EM_ESPERA and item.natureza != a.FORMALIZACAO]


def bases_da_espera(item):
    """A espera é da presidência quando o ato depois dela é de quem conduz (D-013); senão, de
    ninguém (a decisão de base da espera da `160`): o Publicador ou o candidato agem depois."""
    return (PRESIDENCIA,) if item.responsavel in RESPONSAVEIS_DA_PRESIDENCIA else SEM_BASE


def _proxima_entrevista(proxima):
    """`próxima entrevista 25/11 às 08:00, Banca 01` — o trecho da linha (179, FR-8214)."""
    from processo_seletivo.agendamento.domain.horarios import zona

    inicio, banca = proxima
    local = inicio.astimezone(zona())
    return f"próxima entrevista {local:%d/%m} às {local:%H:%M}" + (f", {banca}" if banca else "")


def linhas_de_avaliacao(atribuicoes, carga, proximas=None):
    """Uma linha por Etapa com inscrição pendente, pela carga — sem a derivação (R-005, D-010).

    O número é o da Mesa, o mesmo do cartão e da faixa da `104`. O Centro desconta o que ainda
    depende da distribuição, e pode dizer menos: reproduzir o desconto aqui exigiria o resumo de
    cada Etapa alocada, que é a derivação que a página evita para quem não preside.
    """
    linhas = []
    for n, item in enumerate(atribuicoes):
        edital = item["edital"]
        pendentes = (carga.get((edital.id, str(item["etapa_id"]))) or {}).get("pendentes") or 0
        if not pendentes:
            continue
        nome = item["nome"]
        # **A próxima entrevista**, quando a Etapa tem agenda publicada e há entrevista futura (179,
        # FR-8214). Vem de uma leitura só para todas as Etapas, feita por quem chama.
        proxima = (proximas or {}).get((edital.id, str(item["etapa_id"])))
        lugar = f"{nome} · {_proxima_entrevista(proxima)}" if proxima else nome
        providencia = p.Providencia(
            natureza=a.AVALIAR,
            chave=("etapa", str(item["etapa_id"]), a.AVALIAR),
            # O `onde` é o que a linha mostra (`onde_por_extenso`): com a próxima entrevista, ela
            # diz o lugar e o compromisso, e a chave continua a da Etapa.
            onde=lugar,
            ato=a.ato_de_avaliar(pendentes),
            situacao=a.PENDENTE,
            responsavel=a.AVALIA,
            sua=True,
            url=reverse("interface:minha-etapa", args=[edital.id, item["etapa_id"]]),
            contagem=pendentes,
            lugar=lugar,
            # O fim do período da Etapa (171, FR-7326): de toda Etapa com período, e não só da
            # restrita (D-006). É data que o Edital vincula ao ato, e por isso pode vencer (196,
            # FR-9849).
            ate=item.get("fim"),
            origem=a.ORIGEM_PERIODO_DA_ETAPA,
        )
        fase = c.NOMES[c.AVALIACAO]
        linhas.append(Linha(providencia, edital, (ALOCACAO,), fase, _INDICE_DA_AVALIACAO + n))
    return linhas


def linhas_de_coincidencia(resumos):
    """Uma providência por Edital com caso a analisar (182).

    Sem esperas desde a `193` (FR-9533): a decisão vale na confirmação, e o caso decidido não é
    trabalho de ninguém. O pedido de revisão registrado devolve o caso a esta lista.
    """
    fazer = []
    for n, resumo in enumerate(resumos):
        quantidade = resumo.quantidade
        providencia = p.Providencia(
            natureza="coincidencia_cpf",
            chave=("edital", str(resumo.edital.id), "coincidencia_cpf"),
            onde="Fila de coincidências de CPF",
            ato=(
                "Analisar 1 caso de CPF coincidente"
                if quantidade == 1
                else f"Analisar {quantidade} casos de CPF coincidente"
            ),
            situacao=a.PENDENTE,
            responsavel=a.CONDUZ,
            sua=True,
            url=reverse(
                "interface:coincidencias-fila",
                args=[resumo.edital.processo_id, resumo.edital.id],
            ),
            contagem=quantidade,
            ate=resumo.prazo,
            # O prazo da análise não é data que o Edital vincula ao ato: não vence (196, D-011).
            origem=a.ORIGEM_PRAZO_DA_ANALISE if resumo.prazo else "",
            razao="",
        )
        linha = Linha(
            providencia,
            resumo.edital,
            (GESTAO,) if resumo.por_gestao else (PRESIDENCIA,),
            c.NOMES[c.INSCRICOES],
            -1000 + n,
        )
        fazer.append(linha)
    return fazer


def linhas_do_edital(itens, edital, bases, governadas):
    """As linhas de um Edital, com a fase do Centro e a posição de emissão (R-007, R-008).

    `bases` é uma tupla, ou uma função da providência para a tupla (a espera, D-013).
    """
    return [
        Linha(
            item,
            edital,
            bases(item) if callable(bases) else bases,
            c.NOMES[centro.fase_da_providencia(item, governadas)],
            n,
        )
        for n, item in enumerate(itens)
    ]


def marcar_vencidas(linhas, agora):
    """A linha a praticar cuja data estrutural já passou é vencida (196, FR-9849, D-011)."""
    return [
        replace(linha, vencida=True)
        if linha.prazo and linha.prazo < agora and linha.providencia.situacao in a.A_PRATICAR
        else linha
        for linha in linhas
    ]


def _ordem_das_bases(bases):
    """As atribuídas antes das disponíveis; na mesma classe, a ordem do registro (FR-9813)."""
    ordem = list(BASES)
    unicas = list(dict.fromkeys(bases))
    return tuple(sorted(unicas, key=lambda base: (not base.atribuida, ordem.index(base.chave))))


def fundir(linhas):
    """Um ato sobre um objeto é uma linha, com as bases juntas (196, R-007, FR-9811, D-007).

    A primeira linha de cada chave fica, na posição dela; as outras só lhe dão as bases.
    """
    saida, por_chave = [], {}
    for linha in linhas:
        chave = linha.chave_de_fusao
        if chave in por_chave:
            indice = por_chave[chave]
            primeira = saida[indice]
            saida[indice] = replace(
                primeira, bases=_ordem_das_bases([*primeira.bases, *linha.bases])
            )
            continue
        por_chave[chave] = len(saida)
        saida.append(replace(linha, bases=_ordem_das_bases(linha.bases)))
    return saida


def _chave_do_grupo(linha, *, espera):
    item = linha.providencia
    if _COM_NUMERO.search(item.ato):
        # **Só junta o ato sem número**, como o Centro dentro de um Edital: "Convocar 3 titulares"
        # em dois Editais não é "Convocar 3 titulares" nos dois, e somar exigiria outra frase.
        return None
    if espera:
        # A razão inteira, **com a data**: esperas com datas diferentes são linhas diferentes, e a
        # mesma data não impede a junção (FR-6870).
        return (item.situacao, item.natureza, item.ato, item.razao)
    return (
        item.situacao,
        item.natureza,
        item.ato,
        tuple(base.chave for base in linha.bases),
        item.lista_vazia,
        linha.vencida,
    )


def agrupar_entre_editais(linhas, *, espera=False):
    """O mesmo ato em vários Editais vira um grupo, na posição do primeiro (D-006 da `160`)."""
    grupos, por_chave = [], {}
    for linha in linhas:
        chave = _chave_do_grupo(linha, espera=espera)
        if chave is not None and chave in por_chave:
            por_chave[chave].linhas.append(linha)
            continue
        grupo = Grupo([linha])
        grupos.append(grupo)
        if chave is not None:
            por_chave[chave] = grupo
    return grupos


def _ordem_da_situacao(situacao):
    return {a.OBSOLETO: 0, a.PENDENTE: 1, a.IMPEDIDO: 2, a.AGUARDA: 3}.get(situacao, 4)


def ordenar(linhas):
    """Vencidas; o prazo mais próximo; sem prazo, *Obsoleto* antes de *Pendente*; o Edital mais
    antigo; a ordem de emissão (196, FR-9833, D-012).

    **Só a data estrutural ordena** (`Linha.prazo`, D-011): o fim das inscrições, a extração, o
    prazo de recurso e o do candidato são fim de espera, e misturá-los à ordem confundiria quatro
    significados (a decisão 007 da `160`). A antiguidade do Edital fica como desempate.
    """

    def chave(linha):
        prazo = linha.prazo
        return (
            not linha.vencida,
            prazo is None,
            prazo.timestamp() if prazo else 0,
            _ordem_da_situacao(linha.providencia.situacao),
            linha.chave_do_edital,
            linha.indice,
        )

    return sorted(linhas, key=chave)


# ---------------------------------------------------------------------------------------------
# A leitura (a única parte que toca o banco)
# ---------------------------------------------------------------------------------------------


def editais_presididos(vinculos):
    """Os Editais com andamento dos Processos ativos que a pessoa preside (FR-6854, FR-6855)."""
    from processo_seletivo.comissoes.domain.funcoes import Funcao
    from processo_seletivo.processos.domain.finalizacao import PROCESSO_FINAL
    from processo_seletivo.processos.models import Edital

    processos = [v.processo_id for v in vinculos if v.funcao == Funcao.PRESIDENTE]
    if not processos:
        return []
    return list(
        Edital.objects.filter(processo_id__in=processos, status__in=a.ESTADOS_COM_ANDAMENTO)
        .exclude(processo__status__in=PROCESSO_FINAL)
        .select_related("processo")
        .order_by("year", "number", "id")
    )


def editais_da_conferencia(ator, presididos):
    """`{edital_id: (Edital, perfis)}` das alocações à conferência; `perfis` `None` é todos.

    Um Edital presidido não entra: lá, a presidência já confere (edge case da `160`).
    """
    from processo_seletivo.comissoes.models import AlocacaoAConferencia
    from processo_seletivo.processos.domain.finalizacao import PROCESSO_FINAL

    if ator is None or not getattr(ator, "subject", ""):
        return {}
    ja_lidos = {edital.id for edital in presididos}
    alocacoes = (
        AlocacaoAConferencia.objects.filter(
            ativo=True,
            membro__ativo=True,
            membro__identity_subject=ator.subject,
            membro__processo__institution_scope=ator.institution_scope,
            edital__status__in=a.ESTADOS_COM_ANDAMENTO,
        )
        .exclude(edital__processo__status__in=PROCESSO_FINAL)
        .exclude(edital_id__in=ja_lidos)
        .select_related("edital__processo")
    )
    por_edital = {}
    for alocacao in alocacoes:
        edital, perfis = por_edital.get(alocacao.edital_id, (alocacao.edital, set()))
        if perfis is not None:
            perfis = None if alocacao.perfil_id is None else {*perfis, str(alocacao.perfil_id)}
        por_edital[alocacao.edital_id] = (edital, perfis)
    return por_edital


def ler(ator, *, vinculos, atribuicoes, carga, agora=None):
    """As atividades da pessoa: o que fazer, o que espera e o que não pôde ser lido.

    `vinculos`, `atribuicoes` e `carga` são os que a página já lê para os cartões e as comissões:
    passá-los adiante mantém o custo de quem não preside igual ao de hoje (FR-6877).
    """
    from processo_seletivo.comissoes.domain.autorizacao import PERMISSAO_SISTEMICA
    from processo_seletivo.comissoes.domain.funcoes import Funcao

    presididos = editais_presididos(vinculos)
    conferencia = editais_da_conferencia(ator, presididos)
    fazer, espera, nao_lidos = [], [], []

    lidos = [(edital, PRESIDENCIA, None) for edital in presididos] + [
        (edital, CONFERENCIA, perfis) for edital, perfis in conferencia.values()
    ]
    # A `104` uma vez para todos os Editais lidos, e não uma por Edital (revisão do #511): cada
    # `do_edital` relia as alocações e a carga da pessoa.
    from processo_seletivo.interface import trabalho as da_104

    trabalho = (
        da_104.do_ator(
            ator, [edital for edital, _, _ in lidos], em_curso={e.id: [] for e, _, _ in lidos}
        )
        if lidos
        else []
    )
    for edital, base, perfis in sorted(lidos, key=lambda t: ordem_do_edital(t[0])):
        andamento = a.do_edital(edital, ator, agora=agora, trabalho=trabalho)
        if andamento is None:
            # O filtro de estado já deixou só Editais com andamento: `None` aqui é a leitura que
            # falhou, e uma lista pessoal que a calasse diria um falso "nada a fazer" (FR-6874).
            nao_lidos.append(edital)
            continue
        itens = p.agrupar(andamento.providencias)
        governadas = centro.etapas_governadas(andamento.perfis)
        if base == PRESIDENCIA:
            fazer += linhas_do_edital(da_presidencia(itens), edital, (base,), governadas)
            # **A espera é de quem age depois dela** (196, D-013): da presidência quando o ato
            # seguinte é de quem conduz; de ninguém quando é do Publicador ou do candidato — a marca
            # ali atribuía à pessoa o que não é dela (a decisão de base da espera da `160`).
            espera += linhas_do_edital(esperas(itens), edital, bases_da_espera, governadas)
        else:
            fazer += linhas_do_edital(da_conferencia(itens, perfis), edital, (base,), governadas)

    proximas = {}
    if any(
        (carga.get((item["edital"].id, str(item["etapa_id"]))) or {}).get("pendentes")
        for item in atribuicoes
    ):
        from processo_seletivo.avaliacoes.application.programacao import proximas as ler_proximas

        proximas = ler_proximas(ator.subject, agora=agora)
    fazer += linhas_de_avaliacao(atribuicoes, carga, proximas)
    from processo_seletivo.coincidencias.application.selectors import resumos_para_atividades

    fazer += linhas_de_coincidencia(
        resumos_para_atividades(ator=ator, editais_presididos=presididos, agora=agora)
    )
    agora = agora or timezone.now()
    fazer = ordenar(marcar_vencidas(fundir(fazer), agora))
    espera = ordenar(fundir(espera))
    return Atividades(
        requerem=agrupar_entre_editais([li for li in fazer if not li.providencia.condicional]),
        # **A decisão que o estado permite, e não exige** (196, FR-9825, D-012): à parte, e fora
        # do número de "Requerem sua ação", que é lido como obrigação.
        se_preciso=agrupar_entre_editais([li for li in fazer if li.providencia.condicional]),
        # **O impedido sai das esperas** (achado 3 da frente C, FR-9832): ali, "ninguém precisa
        # agir até a data" era falso para ele.
        impedidas=agrupar_entre_editais(
            [li for li in espera if li.providencia.situacao == a.IMPEDIDO], espera=True
        ),
        aguardando_prazo=agrupar_entre_editais(
            [li for li in espera if li.providencia.situacao != a.IMPEDIDO], espera=True
        ),
        nao_lidos=nao_lidos,
        # Quem preside um Processo ainda sem Edital publicado também preside: o estado vazio fala
        # com ele como com quem preside (FR-6876).
        preside=any(v.funcao == Funcao.PRESIDENTE for v in vinculos),
        gestor=bool(ator is not None and ator.can(PERMISSAO_SISTEMICA)),
    )
