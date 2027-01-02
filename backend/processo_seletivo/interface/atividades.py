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

from django.db.models import Q
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.interface import andamento as a
from processo_seletivo.interface import centro, responsaveis
from processo_seletivo.interface import conceitos as c
from processo_seletivo.interface import providencias as p
from processo_seletivo.interface import quem_faz_o_que as qf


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
DESIGNACAO = Base("designacao", "Designação", "pela designação", True)
GESTAO = Base("gestao", "Gestão", "por gestão", False)
# Os papéis da unidade (196, FR-9800): o nome como a tela de acessos o escreve (UX-1501).
ELABORADOR = Base("elaborador", "Elaborador", "como Elaborador", False)
HOMOLOGADOR = Base("homologador", "Homologador", "como Homologador", False)
PUBLICADOR = Base("publicador", "Publicador", "como Publicador", False)
JULGADOR = Base("julgador", "Julgador de recursos", "como Julgador de recursos", False)
ACESSOS = Base("acessos", "Administração de acessos", "pela administração de acessos", False)
#: O registro das bases (R-001), na ordem da linha: o filtro por papel lê a chave daqui.
BASES = {
    base.chave: base
    for base in (
        PRESIDENCIA,
        ALOCACAO,
        CONFERENCIA,
        DESIGNACAO,
        GESTAO,
        ELABORADOR,
        HOMOLOGADOR,
        PUBLICADOR,
        JULGADOR,
        ACESSOS,
    )
}
#: O papel do objeto da `104` e a base dele (R-006).
_BASE_DO_PAPEL = {
    "elaborador": ELABORADOR,
    "homologador": HOMOLOGADOR,
    "publicador": PUBLICADOR,
    "julgador": JULGADOR,
}
#: A linha que espera por outro papel: não é ato da pessoa, e não diz por que seria dela.
SEM_BASE = ()

#: Os limiares da escala (196, R-010, FR-9850, FR-9852). Constantes, e não regra: a validação com
#: pessoas (SC-3609) pode trocá-los sem tocar nada mais.
LINHAS_POR_GRUPO = 8
AGRUPAR_POR_EDITAL_A_PARTIR_DE = 30
LIMIAR_DO_RESUMO = 5

#: Os grupos, na ordem da página (FR-9830, UX-1500). "Se for preciso" mora sob "Requerem sua ação".
#: "Aguardando outros responsáveis" é o quarto, o da MA-2 (200, FR-10300), por último.
REQUEREM, SE_PRECISO, IMPEDIDAS, AGUARDANDO = "requerem", "se_preciso", "impedidas", "aguardando"
COM_OUTROS = "com_outros"
SITUACOES_DO_FILTRO = (REQUEREM, IMPEDIDAS, AGUARDANDO, COM_OUTROS)

#: Na Etapa restrita, o ato já diz de quem faltam os pareceres (171, FR-7321), e a linha do grupo
#: não repete os nomes (200, FR-10309). O trecho é a constante da derivação, e não uma cópia dele.
NOMES_JA_NO_ATO = a.FALTAM_PARECERES

#: As providências que a presidência pratica e esta página mostra (R-003 da `160`). Publicar e
#: julgar são papéis da unidade (D-004); a formalização fica fora (7ª decisão do estudo); a
#: avaliação sai da carga, para aparecer uma vez só, pelo mesmo caminho para quem preside e para
#: quem não (R-005).
RESPONSAVEIS_DA_PRESIDENCIA = frozenset({a.CONDUZ, a.CONFERE, a.ACESSOS})
#: A avaliação sai da carga, e o recurso da `104` (R-006); a formalização entrou na `196` (FR-9820).
FORA_DA_PAGINA = frozenset({a.AVALIAR, a.RECURSO})

#: A nota de cobertura (FR-6871 da `160`; FR-9836 da `196`): diz só o que fica de fora depois da
#: `196` — as ações por intenção e o que está com outra pessoa —, e não o que a página passou a
#: cobrir. Uma frase sempre à vista, e o resto num `details`. Desde a `198` (FR-10024), ela nomeia
#: o cartão do Centro onde essas ações moram.
COBERTURA = (
    "Aqui estão os atos que dependem de você — pela presidência, pelas alocações, pela designação "
    "ou pelo seu papel. As ações que você decide fazer, sem que o certame as exija, ficam em "
    "«Precisa fazer outra coisa?», no Centro de Controle de cada Edital."
)
#: "Onde encontro as outras operações?": `(o quê, preposição, destino, complemento, rota)`.
ONDE_ENCONTRAR = (
    (
        "Retificar por iniciativa, avisar os candidatos, encerrar o Edital e as outras ações que "
        "o certame permite sem exigir",
        "em",
        "«Precisa fazer outra coisa?»",
        ", no Centro de Controle de cada Edital",
        "",
    ),
    # O que está com outra pessoa, nos Editais publicados que você conduz, está agora na página, em
    # "Aguardando outros responsáveis" (200, FR-10318). Ficam fora os atos de antes da publicação
    # (`Q-MA2-3`) e a carga de cada pessoa, que só o bloco da `161` mostra, Edital a Edital.
    (
        "Os atos de antes da publicação que estão com outra pessoa — homologar, conferir e "
        "publicar o Edital",
        "na",
        "Lista de Processos",
        "",
        "interface:lista",
    ),
    # O bloco da `161` só é desenhado a quem vê a matriz do Centro (a FR-6901 da `161`): a dica diz
    # a restrição, em vez de prometer um bloco que a pessoa não vê (code review do #664).
    (
        "Quanto cada pessoa tem pendente, nos Editais que você conduz",
        "no",
        "Centro de Controle",
        " de cada Edital, em “Quem faz o quê neste Edital”",
        "",
    ),
)
#: A exportação para a matrícula fica fora nesta entrega (Q-MA-5, FR-9828): dita só a quem exporta.
FORA_DO_EXPORTADOR = (
    "A exportação para a matrícula",
    "no",
    "detalhe",
    " de cada Edital",
    "",
)
#: Para o Gestor, onde há presidência ativa (Q-MA-1; 227, FR-12900).
COBERTURA_DO_GESTOR = (
    "Onde há presidência ativa, a condução é dela, e passa a você se o acesso dela for suspenso. "
    "Você pode agir pelo Centro de Controle de cada Edital."
)
#: Sem linha em "Requerem sua ação" (FR-9838). A ressalva só a quem tem uma base cujo trabalho a
#: página deixa de fora — nesta entrega, o Exportador de matrículas.
NADA_PARA_FAZER = "Nada depende de você agora."
NADA_PARA_FAZER_NO_QUE_COBRE = "Nada depende de você agora no que esta página cobre."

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
    # **Só no grupo "Aguardando outros responsáveis"** (200, data-model): quem tem a base para o
    # ato, pelo resolvedor da `161` — `[]` é ninguém, e `None`, a linha que não nomeia —; a frase da
    # ausência; o Centro do Edital na frente do bloco "Quem faz o quê"; e se a data já passou, que
    # o grupo diz no passado, e nunca como "Vencida" (`Q-MA2-2`).
    quem: list | None = None
    falta: str = ""
    ver_no_centro: str = ""
    passou: bool = False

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

    @property
    def contexto(self):
        """Onde a atividade mora: "Edital 01/2026", ou "Processo PS-…" para a do Processo."""
        rotulo = getattr(self.edital, "rotulo_na_atividade", "")
        return rotulo or f"Edital {self.edital.number}/{self.edital.year}"


@dataclass(frozen=True)
class NoProcesso:
    """O lugar de uma atividade do Processo inteiro, no lugar do Edital (196, FR-9821, FR-9827).

    Constituir a comissão e encerrar o Processo não são de Edital nenhum. Ter a forma de um Edital
    — id, número, ano — deixa a linha passar pela fusão, pela ordem e pelo filtro sem regra nova.
    """

    processo: object

    @property
    def id(self):
        return self.processo.id

    @property
    def number(self):
        return self.processo.institutional_code

    @property
    def year(self):
        return self.processo.created_at.year if self.processo.created_at else 0

    @property
    def rotulo_na_atividade(self):
        return f"Processo {self.processo.institutional_code}"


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
        """O nome do ato, o mesmo do Centro (U2, B7): o botão lê o verbo dele."""
        return self.providencia.nome

    @property
    def situacao(self):
        return self.providencia.situacao

    @property
    def advertencia(self):
        return self.providencia.advertencia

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
    def data_passou(self):
        """A data mostrada já passou (200, R-008): "terminou em", no grupo da MA-2."""
        return any(linha.passou for linha in self.linhas if linha.providencia is self.data)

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

    @property
    def quantos_com_aviso(self):
        """Os Editais com o aviso do resultado preliminar, inteiro na linha de cada um (291)."""
        return len({linha.edital.id for linha in self.linhas if linha.providencia.avisos})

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
    #: "Aguardando outros responsáveis" (200): o que a pessoa conduz e está com outro papel. Não é
    #: trabalho dela, e por isso não entra em `para_fazer` (FR-10317).
    com_outros: list = field(default_factory=list)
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
    def quantas_com_atencao(self):
        """Das `impedidas`, as que o sistema aceitaria, e dariam errado agora (`advertencia`)."""
        return sum(1 for li in self._linhas(self.impedidas) if li.providencia.advertencia)

    @property
    def titulo_das_impedidas(self):
        if not self.quantas_com_atencao:
            return "Impedidas"
        if self.quantas_com_atencao == self.quantas_impedidas:
            return "Pedem atenção"
        return "Impedidas ou que pedem atenção"

    @property
    def quantas_esperas(self):
        return len(self._linhas(self.aguardando_prazo))

    @property
    def quantas_se_preciso(self):
        return len(self._linhas(self.se_preciso))

    @property
    def quantas_com_outros(self):
        """Cada Edital de uma linha fundida conta, como nos outros números (200, D-008)."""
        return len(self._linhas(self.com_outros))

    @staticmethod
    def _bases_de(grupos):
        vistas = {base.chave for grupo in grupos for linha in grupo.linhas for base in linha.bases}
        return [base for chave, base in BASES.items() if chave in vistas]

    @property
    def bases(self):
        """As bases do trabalho da pessoa, na ordem do registro (FR-9851).

        **Sem "Aguardando outros responsáveis"** (code review do #664): o grupo não é trabalho dela
        (FR-10317), e contá-lo aqui mudava a MA-1 — a base única do título, a pílula de cada linha e
        a condição "mais de uma base" do resumo passavam a depender do que está com outra pessoa. O
        **número** de linhas do resumo (`total`) continua somando o grupo: a FR-9850 da `196` diz
        "somados todos os grupos" e já prevê ali o número da MA-2.
        """
        return self._bases_de([*self.para_fazer, *self.em_espera])

    @property
    def bases_com_outros(self):
        """A base da condução pela qual entrou o grupo da MA-2 (200), para o filtro por papel."""
        return self._bases_de(self.com_outros)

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
            + self.quantas_com_outros
        )

    @property
    def mostra_resumo(self):
        """O resumo e os filtros só quando ajudam (FR-9850): mais de 5 linhas, ou de uma base."""
        return self.total > LIMIAR_DO_RESUMO or len(self.bases) > 1

    @property
    def vazia(self):
        """Sem nada a fazer, a esperar, a avisar: a página é só as comissões (FR-6888)."""
        return not (self.para_fazer or self.em_espera or self.com_outros or self.nao_lidos)


@dataclass
class Opcao:
    """Uma opção de filtro (FR-6886, FR-9851): o valor, o texto e quantos atos ela tem.

    `so_com_outros`: a opção só tem linhas em "Aguardando outros responsáveis" (200), e o rótulo o
    diz — "só em espera", ou "0 atos", seria falso (code review do #664). `com_outros`: quantas
    linhas do grupo o Edital tem, que o rótulo diz depois dos atos ou da espera.
    """

    valor: str
    texto: str
    atos: int
    so_com_outros: bool = False
    com_outros: int = 0


@dataclass
class Resumo:
    """Os números do alto da página, de **antes** do filtro (FR-9850): o filtro não esconde que há
    trabalho noutra situação."""

    requerem: int
    vencidas: int
    impedidas: int
    aguardando: int
    com_outros: int = 0
    com_atencao: int = 0

    @property
    def palavra_das_impedidas(self):
        """O que vem depois do número, no plural certo, e sem chamar de impedido o que é aceito."""
        varias = self.impedidas != 1
        if not self.com_atencao:
            return "impedidas" if varias else "impedida"
        if self.com_atencao == self.impedidas:
            return "pedem atenção" if varias else "pede atenção"
        return "impedidas ou que pedem atenção"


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
    def url_com_outros(self):
        return self.url(situacao=COM_OUTROS, mostrar="")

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
    editais, atos, com_outros, proprios = {}, {}, {}, set()
    for grupo in [*atividades.para_fazer, *atividades.em_espera]:
        for linha in grupo.linhas:
            editais.setdefault(str(linha.edital.id), linha.edital)
            proprios.add(str(linha.edital.id))
    for grupo in atividades.com_outros:
        for linha in grupo.linhas:
            chave = str(linha.edital.id)
            editais.setdefault(chave, linha.edital)
            com_outros[chave] = com_outros.get(chave, 0) + 1
    for grupo in atividades.requerem:
        for linha in grupo.linhas:
            chave = str(linha.edital.id)
            atos[chave] = atos.get(chave, 0) + 1
    return [
        Opcao(
            chave,
            getattr(edital, "rotulo_na_atividade", "") or f"Edital {edital.number}/{edital.year}",
            atos.get(chave, 0),
            so_com_outros=chave not in proprios,
            com_outros=com_outros.get(chave, 0),
        )
        for chave, edital in sorted(editais.items(), key=lambda par: ordem_do_edital(par[1]))
    ]


def _opcoes_de_papel(atividades):
    atos = {}
    for grupo in atividades.requerem:
        for linha in grupo.linhas:
            for base in linha.bases:
                atos[base.chave] = atos.get(base.chave, 0) + 1
    proprias = {base.chave for base in atividades.bases}
    # A base da condução entra também pelo grupo da MA-2 (FR-10316): nele o filtro por papel a lê.
    todas = {base.chave for base in [*atividades.bases, *atividades.bases_com_outros]}
    return [
        Opcao(
            base.chave,
            base.rotulo,
            atos.get(base.chave, 0),
            so_com_outros=base.chave not in proprias,
        )
        for chave, base in BASES.items()
        if chave in todas
    ]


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
        atividades.quantas_com_outros,
        atividades.quantas_com_atencao,
    )
    opcoes_de_edital = _opcoes_de_edital(atividades)
    opcoes_de_papel = _opcoes_de_papel(atividades)
    escolhido = str(edital_id or "")
    filtro = Filtro(
        edital=escolhido if escolhido in {o.valor for o in opcoes_de_edital} else "",
        papel=papel if papel in {o.valor for o in opcoes_de_papel} else "",
        situacao=situacao if situacao in SITUACOES_DO_FILTRO else "",
        mostrar=mostrar
        if mostrar in (REQUEREM, SE_PRECISO, IMPEDIDAS, AGUARDANDO, COM_OUTROS)
        else "",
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
        com_outros=grupo(COM_OUTROS, atividades.com_outros),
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
        (COM_OUTROS, atividades.com_outros),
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

    @property
    def titulo(self):
        return self.grupos[0].primeira.contexto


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
    """O limiar conta só o trabalho da pessoa: "Aguardando outros responsáveis" fica fora do
    agrupamento (`por_edital`), e não pode ser o que o oferece (code review do #664)."""
    return atividades.total - atividades.quantas_com_outros >= AGRUPAR_POR_EDITAL_A_PARTIR_DE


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


def de_outros(itens):
    """O que, num Edital conduzido, está com outro papel (200, FR-10303, FR-10305, R-002).

    `DE_OUTRO` é a marca da derivação para "a pessoa não pratica isto agora" — a mesma regra de
    "sua" do Centro (`_Leitor.e_sua`, e o predicado da tela na passagem ao setor) —, e nenhuma
    linha da MA-1 sai de uma providência `DE_OUTRO`: todas exigem `SUA` ou `EM_ESPERA`. Por isso o
    grupo é o complemento da MA-1 sem segunda regra (D-001). A espera e o impedimento já são
    `EM_ESPERA`; o condicional fica fora, porque o estado o permite e não o exige (a FR-9825 da
    `196`).
    """
    return [item for item in itens if item.grupo == p.DE_OUTRO and not item.condicional]


def com_quem(providencia, bases):
    """`(quem, falta)` para uma linha do grupo, pelo resolvedor da `161` (FR-10309 a FR-10311).

    `bases` é o que `responsaveis.ler` leu do Edital. `quem` é `None` quando a linha não nomeia: o
    papel sem base no resolvedor (quem age na Retificação), ou o ato que já traz os nomes.
    """
    if bases is None or NOMES_JA_NO_ATO in providencia.ato:
        return None, ""
    quem = bases.quem_pratica(
        providencia.responsavel,
        etapa_id=qf.etapa_da(providencia),
        perfil_id=providencia.perfil_id,
    )
    if quem is None or quem:
        return quem, ""
    return [], qf.frase_da_falta(providencia.responsavel, bases)


def linhas_com_outros(itens, edital, base, governadas, *, bases, agora):
    """As linhas do grupo num Edital conduzido, com quem tem a mão e o caminho ao bloco (200).

    **Puro**: recebe as providências agrupadas e as `Bases` já lidas. A fase é a do Centro
    (`fase_da_providencia`), a mesma com que o bloco "Quem faz o quê" reparte as frentes: a âncora
    `#qf-‹fase›` cai na frente em que a providência está, e `?quem=1` faz o Centro desenhar o bloco
    aberto (FR-10312, R-005).
    """
    no_centro = reverse("interface:detalhe", args=[edital.id])
    linhas = []
    for n, item in enumerate(de_outros(itens)):
        fase = centro.fase_da_providencia(item, governadas)
        quem, falta = com_quem(item, bases)
        linhas.append(
            Linha(
                item,
                edital,
                (base,),
                c.NOMES[fase],
                n,
                quem=quem,
                falta=falta,
                ver_no_centro=f"{no_centro}?quem=1#qf-{fase}",
                passou=bool(item.ate and item.ate < agora),
            )
        )
    return linhas


def bases_da_espera(item, base=None):
    """A espera é de quem conduz quando o ato depois dela é de quem conduz (D-013); senão, de
    ninguém (a decisão de base da espera da `160`): o Publicador ou o candidato agem depois, e a
    base dele vem pela própria leitura dele."""
    if item.responsavel in RESPONSAVEIS_DA_PRESIDENCIA:
        return (base or PRESIDENCIA,)
    return SEM_BASE


def da_base(itens, responsavel):
    """O que é da pessoa, num Edital, pelo papel `responsavel`: a célula SUA dele (196)."""
    return [
        item
        for item in itens
        if item.grupo == p.SUA
        and item.responsavel == responsavel
        and item.natureza not in FORA_DA_PAGINA
    ]


def esperas_da_base(itens, responsavel):
    """A espera e o impedimento do ato da própria pessoa (D-013, FR-9817): o definitivo que espera
    o prazo recursal, para o Publicador; a publicação impedida, com quem resolve."""
    return [item for item in itens if item.grupo == p.EM_ESPERA and item.responsavel == responsavel]


def providencia_do_objeto(objeto):
    """Um objeto da `104` como providência da página (R-006): o ato e o link são os da `104`."""
    lugar = objeto.situacao
    if objeto.detalhe.startswith("Motivo da devolução"):
        lugar = f"{lugar} · {objeto.detalhe}"
    if objeto.iniciado_por:
        lugar = f"{lugar} · iniciado por {objeto.iniciado_por}"
    return p.Providencia(
        natureza=objeto.natureza,
        chave=objeto.chave,
        onde=lugar,
        lugar=lugar,
        ato=objeto.ato,
        situacao=a.PENDENTE,
        responsavel=a.JULGA if objeto.papel == "julgador" else "",
        sua=True,
        url=objeto.url,
        desde=objeto.desde,
    )


def linhas_do_processo(ator, escopo):
    """As atividades do Processo inteiro, para o Gestor (196, FR-9821, FR-9822, FR-9827).

    Duas leituras em lote para a unidade, cada uma pelo estado gravado:
    - **constituir a comissão** (linha 8): Processo ativo sem presidência ativa, pelo vínculo — a
      suspensão não desfaz a comissão, e não pede que se constitua outra (227, FR-12901);
    - **encerrar o Processo** (linha 86, `Q-MA-4`): Processo ativo cujos Editais são todos finais.
    **Ativar o Processo (linha 6) não entra**: a publicação do primeiro Edital já o ativa
    (`publish_edital`, a ativação derivada), e o Processo em elaboração não tem Edital publicado. A
    versão anterior cobrava justamente esse estado, que não acontece (code review de 18/12).
    O encerramento do **Edital** continua fora: a validade mantém a convocação possível depois das
    listas concluídas, e "pode encerrar" seria convite errado (D-002).
    """
    from django.db.models import Exists, OuterRef

    from processo_seletivo.comissoes.domain.autorizacao import PERMISSAO_SISTEMICA
    from processo_seletivo.comissoes.domain.funcoes import Funcao
    from processo_seletivo.comissoes.models import MembroComissao
    from processo_seletivo.processos.domain.finalizacao import EDITAL_FINAL
    from processo_seletivo.processos.models import Edital, ProcessoSeletivo

    if not escopo:
        return []
    processos = ProcessoSeletivo.objects.filter(institution_scope=escopo).order_by(
        "created_at", "id"
    )
    presidencia = MembroComissao.objects.filter(
        processo=OuterRef("pk"), ativo=True, funcao=Funcao.PRESIDENTE
    )
    editais = Edital.objects.filter(processo=OuterRef("pk"))
    pedidos = []
    if ator.can(PERMISSAO_SISTEMICA):
        for processo in processos.filter(status=ProcessoSeletivo.Status.ATIVO).exclude(
            Exists(presidencia)
        ):
            pedidos.append(
                (
                    processo,
                    "comissao",
                    "Constituir a comissão e designar a presidência",
                    reverse("interface:comissao", args=[processo.id]),
                )
            )
    if ator.can("processo:encerrar"):
        for processo in (
            processos.filter(status=ProcessoSeletivo.Status.ATIVO)
            .filter(Exists(editais))
            .exclude(Exists(editais.exclude(status__in=EDITAL_FINAL)))
        ):
            pedidos.append(
                (
                    processo,
                    "encerrar",
                    "Encerrar o Processo",
                    reverse("interface:processo-ato", args=[processo.id, "encerrar"]),
                )
            )
    linhas = []
    for n, (processo, ato_chave, ato, url) in enumerate(pedidos):
        providencia = p.Providencia(
            natureza=f"processo_{ato_chave}",
            chave=("processo", str(processo.id), ato_chave),
            onde=processo.title,
            lugar=processo.title,
            ato=ato,
            situacao=a.PENDENTE,
            sua=True,
            url=url,
        )
        linhas.append(Linha(providencia, NoProcesso(processo), (GESTAO,), "Processo", -900 + n))
    return linhas


#: A fase do objeto da `104`, para a linha: o Edital antes da publicação não tem fase do Centro.
_FASE_DO_OBJETO = {"edital": "Edital", "retificacao": "Retificação", "recursos": "Recursos"}


def linhas_da_104(objetos):
    """As linhas dos atos do documento e dos recursos (R-006, FR-9822, FR-9819)."""
    linhas = []
    for n, objeto in enumerate(objetos):
        base = _BASE_DO_PAPEL.get(objeto.papel)
        if base is None:
            continue
        linhas.append(
            Linha(
                providencia_do_objeto(objeto),
                objeto.edital,
                (base,),
                _FASE_DO_OBJETO.get(objeto.natureza, ""),
                -500 + n,
            )
        )
    return linhas


def linhas_de_comunicado(ator, escopo, presididos):
    """Os comunicados em rascunho que a pessoa pode continuar (196, FR-9824, linha 87).

    **Quem continua o rascunho é quem o pode gravar** (decisão do usuário de 18/12): o rascunho é
    do Edital, e não de quem o criou (FR-9412 da `192`), e o continua quem tem a capacidade de
    elaborar comunicado na unidade, ou a presidência da comissão daquele Processo, pelo vínculo — a
    mesma porta de `base_do_comunicado`, com o mesmo escopo. Publicar sem escrever não é continuar:
    o Publicador vê o rascunho na página dos comunicados, e não aqui.

    **Leitura de apresentação, e não regra** (FR-9402 da `192`, revista em 18/12): a linha mostra o
    rascunho e leva à tela dele; nada do certame lê esta função, e nenhuma regra do processo muda
    por haver rascunho. Desligada a chave `COMUNICADOS_DO_EDITAL`, não há linha — as rotas da gestão
    também não existem, e a linha levaria a um 404.

    Uma consulta para a unidade inteira, e só para quem pode continuar algum: o termo constante do
    orçamento ("os rascunhos da unidade, em lote"), que não cresce com os Editais. A presidência sem
    o papel paga a consulta só quando um Edital presidido tem rascunho (`com_rascunho`, lido junto
    com os Editais presididos); e, como no resto da página, não lê o Processo encerrado — quem
    elabora comunicado lê, e é a base que o encerramento não fecha (G-1 da `192`).
    """
    from processo_seletivo.comunicados.application.comando import habilitado
    from processo_seletivo.comunicados.domain import estado, nomes
    from processo_seletivo.comunicados.models import RascunhoDeComunicado

    if not escopo or not habilitado():
        return []
    elabora = ator.na_unidade(nomes.ELABORAR)
    so_nestes = ator.processos_em_que(nomes.ELABORAR)
    presidida = {edital.id for edital in presididos}
    com_rascunho = [e.id for e in presididos if getattr(e, "com_rascunho", True)]
    if not (elabora or so_nestes or com_rascunho):
        return []
    rascunhos = RascunhoDeComunicado.objects.filter(
        edital__processo__institution_scope=escopo,
        situacao=RascunhoDeComunicado.Situacao.RASCUNHO,
        publicado_como__isnull=True,
    )
    if not elabora:
        rascunhos = rascunhos.filter(
            Q(edital_id__in=com_rascunho) | Q(edital__processo__in=so_nestes)
        )
    linhas = []
    for n, rascunho in enumerate(
        rascunhos.select_related("edital__processo", "alvo").order_by("alterado_em", "id")
    ):
        edital = rascunho.edital
        # O rascunho do Edital cancelado só se descarta (FR-9457 da `192`): não há o que continuar.
        if estado.recusa(edital.processo, edital) is not None:
            continue
        bases = (PRESIDENCIA,) if edital.id in presidida else ()
        if ator.no(edital.processo_id).can(nomes.ELABORAR):
            bases += (ELABORADOR,)
        titulo = rascunho.titulo.strip()
        lugar = f"“{titulo}”" if titulo else "sem título"
        if rascunho.alvo_id:
            lugar = f"{lugar} · torna sem efeito o {nomes.titulo(rascunho.alvo.numero)}"
        lugar = f"{lugar} · alterado por {rascunho.alterado_por}"
        providencia = p.Providencia(
            natureza="comunicado",
            chave=("comunicado", str(rascunho.id)),
            onde=lugar,
            lugar=lugar,
            ato="Continuar o comunicado em rascunho",
            situacao=a.PENDENTE,
            sua=True,
            url=reverse("interface:comunicado-rascunho", args=[edital.id, rascunho.id]),
            desde=rascunho.alterado_em,
        )
        linhas.append(Linha(providencia, edital, bases, "Comunicados", -400 + n))
    return linhas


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
            (GESTAO,)
            if resumo.por_gestao
            else (CONFERENCIA,)
            if getattr(resumo, "por_conferencia", False)
            else (PRESIDENCIA,),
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
        # **Entre Editais, e não dentro de um**: dois objetos do mesmo Edital com o mesmo ato — duas
        # Retificações em curso — são duas linhas, cada uma com o seu link (196).
        if (
            chave is not None
            and chave in por_chave
            and linha.edital.id not in {li.edital.id for li in por_chave[chave].linhas}
        ):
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
    editais = (
        Edital.objects.filter(processo_id__in=processos, status__in=a.ESTADOS_COM_ANDAMENTO)
        .exclude(processo__status__in=PROCESSO_FINAL)
        .select_related("processo")
        .order_by("year", "number", "id")
    )
    return list(_com_rascunho_de_comunicado(editais))


def _com_rascunho_de_comunicado(editais):
    """Cada Edital presidido diz se tem comunicado em rascunho (196, FR-9824, linha 87).

    **Na mesma consulta, e não à parte**: a presidência já paga o teto da `160` por Edital, e o do
    sorteio está no limite (24). Uma leitura dos rascunhos para toda presidência custaria uma
    consulta a mais em toda página, com rascunho ou sem; aqui, só quem tem rascunho paga a leitura
    dele, em `linhas_de_comunicado`. Desligada a chave, nada se pergunta.
    """
    from django.db.models import Exists, OuterRef

    from processo_seletivo.comunicados.application.comando import habilitado
    from processo_seletivo.comunicados.models import RascunhoDeComunicado

    if not habilitado():
        return editais
    return editais.annotate(
        com_rascunho=Exists(
            RascunhoDeComunicado.objects.filter(
                edital=OuterRef("pk"),
                situacao=RascunhoDeComunicado.Situacao.RASCUNHO,
                publicado_como__isnull=True,
            )
        )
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
    """As atividades da pessoa, por todas as bases: o que fazer, o que espera e o que não foi lido.

    `vinculos`, `atribuicoes` e `carga` são os que a página já lê para os cartões e as comissões:
    passá-los adiante mantém o custo de quem não preside igual ao de hoje (FR-6877).

    **Cada base traz os seus Editais por uma leitura em lote** (196, R-003), e a derivação roda
    **uma vez por Edital**, qualquer que seja o número de bases que o trouxeram (R-005, FR-9845).
    Cada base filtra o mesmo andamento pela célula SUA do seu papel: nenhuma regra de "sua" mora
    aqui (D-003).
    """
    from processo_seletivo.comissoes.domain.autorizacao import PERMISSAO_SISTEMICA
    from processo_seletivo.comissoes.domain.funcoes import Funcao
    from processo_seletivo.formalizacao.domain import nomes as nomes_da_formalizacao
    from processo_seletivo.interface import prefiltros
    from processo_seletivo.interface import trabalho as da_104
    from processo_seletivo.seguranca.acessos import GERIR

    escopo = getattr(ator, "institution_scope", None)
    presididos = editais_presididos(vinculos)
    conferencia = editais_da_conferencia(ator, presididos)
    fazer, espera, com_outros, nao_lidos = [], [], [], []
    momento = agora or timezone.now()
    # O que o resolvedor lê e não depende do Edital — a comissão, os vínculos da unidade —, uma vez
    # por requisição (200, R-003; code review do #664).
    memoria_do_resolvedor = {}

    # **Os Editais a derivar, com as bases que os trouxeram** (R-005).
    a_derivar = {}

    def incluir(edital, base, perfis=None):
        a_derivar.setdefault(edital.id, (edital, []))[1].append((base, perfis))

    for edital in presididos:
        incluir(edital, PRESIDENCIA)
    for edital, perfis in conferencia.values():
        incluir(edital, CONFERENCIA, perfis)
    if escopo and ator.can(PERMISSAO_SISTEMICA):
        # O Gestor conduz onde ninguém preside, ou onde a presidência está suspensa (Q-MA-1,
        # FR-9806; 227, FR-12900).
        for edital in prefiltros.editais_sem_presidencia(escopo):
            incluir(edital, GESTAO)
    if escopo and ator.em_algum("resultado:publicar"):
        for edital in prefiltros.resultados_a_publicar(escopo):
            if ator.no(edital.processo_id).can("resultado:publicar"):
                incluir(edital, PUBLICADOR)
    if escopo and ator.can(GERIR):
        for edital in prefiltros.editais_com_definicao(escopo):
            incluir(edital, ACESSOS)
    if ator is not None and ator.can(nomes_da_formalizacao.CAPACIDADE):
        for edital in prefiltros.editais_designados(ator):
            incluir(edital, DESIGNACAO)

    # A `104` uma vez para todos os Editais derivados, e não uma por Edital (revisão do #511):
    # cada `do_edital` relia as alocações e a carga da pessoa.
    derivados = [edital for edital, _ in a_derivar.values()]
    trabalho = (
        da_104.do_ator(ator, derivados, em_curso={e.id: [] for e in derivados}) if derivados else []
    )
    for edital, bases in sorted(a_derivar.values(), key=lambda par: ordem_do_edital(par[0])):
        andamento = a.do_edital(edital, ator, agora=agora, trabalho=trabalho)
        if andamento is None:
            # O filtro de estado já deixou só Editais com andamento: `None` aqui é a leitura que
            # falhou, e uma lista pessoal que a calasse diria um falso "nada a fazer" (FR-6874).
            nao_lidos.append(edital)
            continue
        itens = p.agrupar(andamento.providencias)
        governadas = centro.etapas_governadas(andamento.perfis)
        for base, perfis in bases:
            if base in (PRESIDENCIA, GESTAO):
                fazer += linhas_do_edital(da_presidencia(itens), edital, (base,), governadas)
                # **A espera é de quem age depois dela** (D-013): de quem conduz quando o ato
                # seguinte é dele; de ninguém quando é do Publicador ou do candidato.
                espera += linhas_do_edital(
                    esperas(itens),
                    edital,
                    lambda item, base=base: bases_da_espera(item, base),
                    governadas,
                )
                # **O que está com outro papel** (200, MA-2). O resolvedor da `161` roda só no
                # Edital com linha no grupo, uma vez (R-003): quem conduz sem nada noutra mão paga
                # o mesmo de antes.
                if de_outros(itens):
                    com_outros += linhas_com_outros(
                        itens,
                        edital,
                        base,
                        governadas,
                        bases=responsaveis.ler(edital, memoria=memoria_do_resolvedor),
                        agora=momento,
                    )
            elif base == CONFERENCIA:
                fazer += linhas_do_edital(
                    da_conferencia(itens, perfis), edital, (base,), governadas
                )
            elif base == PUBLICADOR:
                fazer += linhas_do_edital(da_base(itens, a.PUBLICA), edital, (base,), governadas)
                espera += linhas_do_edital(
                    esperas_da_base(itens, a.PUBLICA), edital, (base,), governadas
                )
            elif base == ACESSOS:
                fazer += linhas_do_edital(da_base(itens, a.ACESSOS), edital, (base,), governadas)
            elif base == DESIGNACAO:
                fazer += linhas_do_edital(da_base(itens, a.SETOR), edital, (base,), governadas)

    # **As atividades do Processo inteiro** (FR-9821, FR-9827): em lote, só para quem as pratica.
    if escopo:
        fazer += linhas_do_processo(ator, escopo)

    # **Os comunicados em rascunho** (FR-9824, linha 87): leitura de apresentação, em lote.
    fazer += linhas_de_comunicado(ator, escopo, presididos)

    # **Os atos do documento e os recursos**, pela leitura da `104` (R-006): constante no número de
    # Editais, como na Lista. A avaliação não vem daqui: sai da carga, logo abaixo.
    if escopo and any(
        ator.em_algum(permissao)
        for permissao in (
            "edital:elaborar",
            "edital:homologar",
            "edital:publicar",
            "retificacao:elaborar",
            "retificacao:homologar",
            "retificacao:publicar",
            "recurso:julgar",
        )
    ):
        fazer += linhas_da_104(
            da_104.do_ator(ator, prefiltros.editais_do_documento(escopo), avaliacoes=False)
        )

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
        resumos_para_atividades(
            ator=ator,
            editais_presididos=presididos,
            agora=agora,
            editais_da_conferencia={
                edital_id: perfis for edital_id, (_, perfis) in conferencia.items()
            },
        )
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
        # A mesma ordem e a mesma junção entre Editais dos outros grupos (FR-10306, FR-10307):
        # nenhuma linha daqui é vencida (`Q-MA2-2`), e a data só ordena, sem acusar.
        com_outros=agrupar_entre_editais(ordenar(com_outros)),
        nao_lidos=nao_lidos,
        # Quem preside um Processo ainda sem Edital publicado também preside: o estado vazio fala
        # com ele como com quem preside (FR-6876).
        preside=any(v.funcao == Funcao.PRESIDENTE for v in vinculos),
        gestor=bool(ator is not None and ator.can(PERMISSAO_SISTEMICA)),
    )
