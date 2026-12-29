"""O quadro do setor da formalização: os grupos, as colunas, os sinais e os endereços (218).

**A situação de cada pessoa é da aplicação** (`formalizacao/application/situacao.py`), porque a
passagem e as atividades precisam da mesma resposta. O que mora aqui é como se consulta e se
desenha, no molde do quadro da `216`: a mesma marca quer dizer a mesma coisa para a comissão e para
o setor (UX-3722).

**Nenhum nome em endereço** (FR-3703 da `117`, D-004 da `218`): o grupo e o Perfil vão nele; o que
se digitou na busca vai no corpo do envio, e não sobrevive à recarga.
"""

from dataclasses import dataclass, field
from urllib.parse import urlencode

from django.urls import reverse

from processo_seletivo.formalizacao.application import situacao as s
from processo_seletivo.formalizacao.domain import nomes
from processo_seletivo.interface.quadro_da_convocacao import LIMITE_DE_COLUNAS, Sinal
from processo_seletivo.shared.texto import dobrar

# --- Os sinais (FR-12212) -------------------------------------------------------------------------

#: O código escolhe a forma e a cor na folha da `216`. **O ✓ é só do que a comissão conferiu**: o
#: documento da inscrição sai sem conferência, e um ✓ nele diria o que ninguém afirmou.
CONFORME = Sinal("conforme", "✓", "Conforme", "conferido pela comissão")
SEM_CONFERENCIA = Sinal(
    "enviado", "↑", "Sem conferência", "enviado na inscrição; a comissão não o conferiu"
)
#: O Requerimento de Matrícula (221, UX-3752): a forma do enviado, com a palavra que é dele.
DECLARADO = Sinal("enviado", "↑", "Declarado", "pela pessoa; a comissão não o confere")
NAO_APRESENTADO = Sinal("facultativo", "○", "Não apresentado", "não há arquivo")
NAO_CONFERIDO = Sinal("a_verificar", "?", "Não conferido", "a comissão ainda não o conferiu")
NAO_SE_APLICA = Sinal("nao_exigido", "—", "Não se aplica", "o Edital não o pede a esta pessoa")
NAO_SE_APLICA_APOS_ANALISE = Sinal(
    "nao_se_aplica", "—", "Não se aplica, após análise", "a comissão decidiu que não é devido"
)
FORA_DO_PORTAL = Sinal(
    "fora_do_portal", "↗", "Fora do portal", "apresentado em outro lugar, sem arquivo no sistema"
)
SINAIS = {
    nomes.NAO_APRESENTADO: NAO_APRESENTADO,
    nomes.NAO_CONFERIDO: NAO_CONFERIDO,
    nomes.NAO_SE_APLICA: NAO_SE_APLICA,
    nomes.NAO_SE_APLICA_APOS_ANALISE: NAO_SE_APLICA_APOS_ANALISE,
    nomes.FORA_DO_PORTAL: FORA_DO_PORTAL,
}
#: Na ordem da legenda: do que se leva ao que não há.
LEGENDA = (
    CONFORME,
    SEM_CONFERENCIA,
    DECLARADO,
    NAO_CONFERIDO,
    NAO_APRESENTADO,
    FORA_DO_PORTAL,
    NAO_SE_APLICA,
    NAO_SE_APLICA_APOS_ANALISE,
)


def sinal(documento):
    """O sinal de um documento da pessoa, ou *não se aplica* quando ela não o tem na lista."""
    if documento is None:
        return NAO_SE_APLICA
    if documento.incluivel:
        if documento.gerado:
            return DECLARADO
        return SEM_CONFERENCIA if documento.sem_conferencia else CONFORME
    return SINAIS[documento.situacao]


# --- Os grupos (FR-12210) -------------------------------------------------------------------------

TITULOS = {
    s.A_EXPORTAR: "A exportar",
    s.JA_EXPORTADAS: "Já exportadas",
    s.SEM_DOCUMENTO: "Sem documento a exportar",
    s.DEIXARAM: "Deixaram de ser aptas",
}
#: Os que têm o que exportar, e por isso o botão do grupo (FR-12216).
EXPORTAVEIS = (s.A_EXPORTAR, s.JA_EXPORTADAS)


def endereco(edital, *, grupo="", perfil="", ancora=""):
    """A página do Edital naquele grupo e Perfil. Só identificadores opacos."""
    base = reverse("interface:formalizacao-edital", args=[edital.id])
    pares = [(campo, valor) for campo, valor in (("grupo", grupo), ("perfil", perfil)) if valor]
    return (f"{base}?{urlencode(pares)}" if pares else base) + ancora


def endereco_da_pessoa(edital, inscricao_id, *, grupo="", perfil=""):
    base = reverse("interface:formalizacao-pessoa", args=[edital.id, inscricao_id])
    pares = [(campo, valor) for campo, valor in (("grupo", grupo), ("perfil", perfil)) if valor]
    return f"{base}?{urlencode(pares)}" if pares else base


def grupo_aberto(leitura, pedido=""):
    """O pedido, se existe; senão, o primeiro com gente. O que não se reconhece é ignorado."""
    if pedido in s.SITUACOES:
        return pedido
    return next((grupo for grupo in s.SITUACOES if leitura.quantas(grupo)), s.A_EXPORTAR)


def _frase(leitura, grupo):
    from processo_seletivo.interface.andamento import _data

    if grupo == s.A_EXPORTAR:
        if not leitura.quantas(grupo):
            return "tudo o que está disponível já saiu em pacote"
        voltaram = len(leitura.faltas)
        if not voltaram:
            return "com documento que ainda não saiu em pacote"
        return f"{voltaram} com documento novo desde o último pacote"
    if grupo == s.JA_EXPORTADAS:
        # A data do último pacote é a das pessoas daqui: a do Edital falaria do que está fora do
        # alcance de quem lê (FR-12206).
        ultimas = [p.ultima_exportacao["em"] for p in leitura.das(grupo) if p.ultima_exportacao]
        return (
            f"último pacote em {_data(max(ultimas))}"
            if ultimas
            else "nenhuma pessoa apta saiu em pacote ainda"
        )
    if grupo == s.SEM_DOCUMENTO:
        if leitura.definicao is None:
            return "a condução ainda não definiu os documentos"
        return "nenhum documento definido está disponível"
    return "depois de já exportadas"


# --- A relação ------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Coluna:
    requisito_id: str
    nome: str


@dataclass
class Linha:
    pessoa: object
    situacao: str
    url: str
    celulas: list
    #: Os documentos que não estão disponíveis, para a relação por nome (FR-12211).
    indisponiveis: list
    falta: list

    @property
    def disponiveis(self):
        return len(self.pessoa.incluiveis)

    @property
    def titulo_da_situacao(self):
        return TITULOS[self.situacao]


@dataclass
class DoPerfil:
    perfil_id: str
    nome: str
    localidade: str
    linhas: list = field(default_factory=list)


@dataclass
class Quadro:
    grupo: str
    perfil: str
    busca: str
    grupos: list
    colunas: list
    perfis: list
    quantas: int
    saidas: list
    legenda: list
    em_matriz: bool

    @property
    def titulo(self):
        return TITULOS[self.grupo]

    @property
    def exportavel(self):
        """Se há o que marcar: ninguém sem documento entra num pacote (FR-3678 da `117`)."""
        return any(linha.disponiveis for perfil in self.perfis for linha in perfil.linhas)

    @property
    def ha_vinculo_a_rever(self):
        return any(not saida.em_aberto for saida in self.saidas)

    @property
    def largura(self):
        """Quantas colunas a linha do Perfil atravessa: marca, pessoa, documentos e ação."""
        return (len(self.colunas) if self.em_matriz else 1) + 2 + (1 if self.exportavel else 0)


def _colunas(pessoas):
    """Os documentos que se aplicam a alguém da relação, na ordem em que a pessoa os traz."""
    vistos = {}
    for pessoa in pessoas:
        for documento in pessoa.documentos:
            if documento.situacao != nomes.NAO_SE_APLICA:
                vistos.setdefault(documento.requisito_id, documento)
    ordenados = sorted(
        vistos.values(),
        key=lambda d: (d.gerado, not d.da_inscricao, d.ordem, d.nome, d.requisito_id),
    )
    return [Coluna(d.requisito_id, d.nome) for d in ordenados]


def _procura(busca, *textos):
    return dobrar(busca) in dobrar(" ".join(textos))


def montar(leitura, *, grupo="", perfil="", busca=""):
    """O quadro do alcance. **A busca vale para todos os grupos** (FR-12214): quem procura uma
    pessoa não sabe em que situação ela está, e é isso que a linha responde."""
    edital = leitura.edital
    busca = busca.strip()
    aberto = grupo_aberto(leitura, grupo)
    if busca:
        pessoas = [
            p
            for p in leitura.pessoas
            # Pelos dois nomes: o setor vê os dois (243, FR-14507).
            if _procura(busca, p.nome, p.nome_civil, p.protocolo)
        ]
        saidas = [x for x in leitura.saidas if _procura(busca, x.nome, x.nome_civil, x.protocolo)]
    elif aberto == s.DEIXARAM:
        pessoas, saidas = [], leitura.saidas
    else:
        pessoas, saidas = leitura.das(aberto), []
    colunas = _colunas(pessoas)
    em_matriz = 0 < len(colunas) <= LIMITE_DE_COLUNAS
    presentes, perfis = set(), []
    for pessoa in pessoas:
        por_requisito = {d.requisito_id: d for d in pessoa.documentos}
        celulas = [
            {"coluna": coluna, "sinal": sinal(por_requisito.get(coluna.requisito_id))}
            for coluna in colunas
        ]
        presentes |= {celula["sinal"] for celula in celulas}
        if not perfis or perfis[-1].perfil_id != pessoa.perfil_id:
            perfis.append(DoPerfil(pessoa.perfil_id, pessoa.perfil_nome, pessoa.perfil_localidade))
        situacao = leitura.situacoes[pessoa.inscricao_id]
        perfis[-1].linhas.append(
            Linha(
                pessoa=pessoa,
                situacao=situacao,
                url=endereco_da_pessoa(
                    edital, pessoa.inscricao_id, grupo=situacao if busca else aberto, perfil=perfil
                ),
                celulas=celulas,
                indisponiveis=[
                    c for c in celulas if c["sinal"] not in (CONFORME, SEM_CONFERENCIA, DECLARADO)
                ],
                falta=leitura.faltas.get(pessoa.inscricao_id, []),
            )
        )
    return Quadro(
        grupo=aberto,
        perfil=perfil,
        busca=busca,
        grupos=[
            {
                "codigo": codigo,
                "titulo": TITULOS[codigo],
                "quantas": leitura.quantas(codigo),
                "frase": _frase(leitura, codigo),
                "aberto": codigo == aberto and not busca,
                "url": endereco(edital, grupo=codigo, perfil=perfil, ancora="#relacao"),
            }
            for codigo in s.SITUACOES
            if codigo != s.SEM_DOCUMENTO or leitura.quantas(codigo)
        ],
        colunas=colunas,
        perfis=perfis,
        quantas=len(pessoas) + len(saidas),
        saidas=saidas,
        legenda=[x for x in LEGENDA if x in presentes] if em_matriz else [],
        em_matriz=em_matriz,
    )


def vizinhas(leitura, inscricao_id, *, grupo="", perfil=""):
    """`{posicao, total, anterior, proxima, titulo}` na relação de onde se veio (FR-12233).

    **A próxima é a seguinte na ordem, mesmo que a pessoa tenha saído do grupo**, como na `216`:
    exportar alguém a tira de *a exportar*, e recomeçar do primeiro faria perder o lugar. Sem grupo
    das aptas no endereço, a relação é a de todas elas.
    """
    grupo = grupo if grupo in s.DAS_APTAS else ""
    lugar = {p.inscricao_id: n for n, p in enumerate(leitura.pessoas)}
    aqui = lugar[inscricao_id]
    pessoas = leitura.das(grupo) if grupo else leitura.pessoas
    antes = [p for p in pessoas if lugar[p.inscricao_id] < aqui]
    depois = [p for p in pessoas if lugar[p.inscricao_id] > aqui]

    def de(pessoa):
        return {
            "nome": pessoa.nome,
            "url": endereco_da_pessoa(
                leitura.edital, pessoa.inscricao_id, grupo=grupo, perfil=perfil
            ),
        }

    esta = len(antes) + len(depois) < len(pessoas)
    return {
        # Fora do grupo, não há posição a dizer: ela já saiu dele.
        "posicao": len(antes) + 1 if esta else None,
        "total": len(pessoas),
        "anterior": de(antes[-1]) if antes else None,
        "proxima": de(depois[0]) if depois else None,
        "titulo": TITULOS[grupo] if grupo else "Todas as pessoas aptas",
        "volta": endereco(leitura.edital, grupo=grupo, perfil=perfil, ancora="#relacao"),
    }
