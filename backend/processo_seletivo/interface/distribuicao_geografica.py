"""De onde vêm os inscritos de um Edital, no todo e por curso ou oferta (205, US4).

**Uma leitura, duas saídas**, como o resto do relatório (099, D-001): a página e o PDF recebem as
linhas prontas, e nenhum dos dois conta nem decide o que se omite.

**A fonte segue o lugar da pergunta** (FR-10930). Perguntado na inscrição, o município está nas
colunas dela; com o Requerimento de Matrícula na inscrição, está no endereço dele — e vale o
**primeiro** requerimento enviado, o que acompanhou a inscrição. O sucessor é a correção que a
convocação autorizou, e trocar a fonte por ele mudaria a origem de quem foi convocado e só a dele.

**As linhas sempre somam as inscrições do recorte** (FR-10927). O que não se consegue ler da lista
de municípios conta em "Não identificado", e a localidade pequena, em "Outras localidades": nada
some da conta.

**Uma consulta**, e nenhuma quando o Edital não pergunta. O banco agrupa, e o número de consultas
não cresce com cursos nem com inscrições.
"""

from collections import Counter, defaultdict
from dataclasses import dataclass

from django.db.models import Count, FilteredRelation, Q

from processo_seletivo.editais.domain import residencia as pergunta
from processo_seletivo.inscricoes.domain import residencia
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.requerimentos.domain import nomes as nomes_do_requerimento
from processo_seletivo.shared import municipios

OUTRAS = "Outras localidades"
NAO_IDENTIFICADO = "Não identificado"
#: As respostas que não são município. "Fora do Brasil" é localidade, e entra na ordem delas.
SEM_MUNICIPIO = {
    residencia.EXTERIOR: residencia.FORA_DO_BRASIL,
    residencia.NAO_INFORMADA: residencia.PREFERE_NAO_INFORMAR,
}
#: Depois das localidades, nesta ordem: não são lugares, e a posição não depende do tamanho.
NO_FIM = (OUTRAS, residencia.PREFERE_NAO_INFORMAR, NAO_IDENTIFICADO)


@dataclass(frozen=True)
class Linha:
    localidade: str
    inscricoes: int
    percentual: str


@dataclass(frozen=True)
class Distribuicao:
    """A tabela de um recorte — ou, no lugar dela, o motivo de não haver tabela."""

    perfil_id: str
    nome: str
    local: str
    linhas: tuple
    motivo: str = ""

    def maiores(self, limite):
        """`(linhas, cortou)`: só as `limite` maiores localidades nomeadas (FR-10929).

        O PDF é documento de leitura corrida: um Edital com inscritos de oitenta municípios teria
        três páginas de tabela. As que saem entram em "Outras localidades", e a soma continua.
        """
        nomeadas = [linha for linha in self.linhas if linha.localidade not in NO_FIM]
        if len(nomeadas) <= limite:
            return self.linhas, False
        contagem = Counter({linha.localidade: linha.inscricoes for linha in self.linhas})
        for linha in nomeadas[limite:]:
            contagem[OUTRAS] += contagem.pop(linha.localidade)
        return _em_linhas(contagem), True


@dataclass(frozen=True)
class SecaoGeografica:
    geral: Distribuicao
    #: Só quando há mais de um curso ou oferta: com um, a tabela dele é a geral.
    por_oferta: tuple = ()


def _percentual(n, total):
    """Inteiro, com a metade para cima. O que existe e arredonda para zero não se diz "0%"."""
    inteiro = (200 * n + total) // (2 * total)
    return f"{inteiro}%" if inteiro else "menos de 1%"


def _em_linhas(contagem):
    """Da maior para a menor, em empate por nome, com o que não é localidade no fim."""
    total = sum(contagem.values())
    localidades = sorted(
        (nome for nome in contagem if nome not in NO_FIM),
        key=lambda nome: (-contagem[nome], municipios.normalizado(nome), nome),
    )
    return tuple(
        Linha(nome, contagem[nome], _percentual(contagem[nome], total))
        for nome in (*localidades, *(nome for nome in NO_FIM if contagem.get(nome)))
    )


def _agrupar(contagem, minimo):
    """Soma as localidades com menos de `minimo` inscrições, sem dizer quais (FR-10931)."""
    agrupada = Counter()
    for nome, n in contagem.items():
        agrupada[nome if nome in NO_FIM or n >= minimo else OUTRAS] += n
    return _em_linhas(agrupada)


def _da_inscricao(enviadas):
    linhas = enviadas.values_list(
        "profile_id", "residencia_especie", "residencia_municipio", "residencia_uf"
    ).annotate(n=Count("id"))
    for perfil_id, especie, municipio, uf, n in linhas.order_by():
        if especie == residencia.MUNICIPIO:
            yield perfil_id, f"{municipio}/{uf}", n
        else:
            yield perfil_id, SEM_MUNICIPIO.get(especie, NAO_IDENTIFICADO), n


def _do_requerimento(enviadas):
    """O endereço é texto do candidato, conferido contra a lista em que a inscrição escolhe."""
    linhas = (
        enviadas.annotate(
            primeiro=FilteredRelation(
                "requerimentos",
                condition=Q(
                    requerimentos__requerimento_anterior__isnull=True,
                    requerimentos__status=nomes_do_requerimento.ENVIADO,
                ),
            )
        )
        .values_list("profile_id", "primeiro__municipio", "primeiro__uf")
        .annotate(n=Count("id"))
    )
    for perfil_id, municipio, uf, n in linhas.order_by():
        lugar = municipios.encontrar(uf or "", municipio or "")
        yield perfil_id, lugar.rotulo if lugar else NAO_IDENTIFICADO, n


def ler(edital, conteudo, perfis, *, minimo, frase_do_edital, frase_do_perfil):
    """A `SecaoGeografica`, ou `None` quando o Edital não pergunta onde a pessoa mora.

    `perfis` são as linhas do relatório, com a omissão **já decidida** por ele (100, FR-2587): o
    curso que não tem detalhe lá não tem tabela aqui, pelo mesmo motivo e com a mesma frase.
    """
    onde = pergunta.onde_se_pergunta(conteudo)
    if onde == pergunta.EM_LUGAR_NENHUM:
        return None
    enviadas = Inscricao.objects.filter(edital=edital, status=Inscricao.Status.SUBMETIDA)
    fonte = _do_requerimento if onde == pergunta.NO_REQUERIMENTO else _da_inscricao
    por_perfil = defaultdict(Counter)
    geral = Counter()
    for perfil_id, localidade, n in fonte(enviadas):
        por_perfil[str(perfil_id)][localidade] += n
        geral[localidade] += n

    def distribuicao(contagem, motivo, frase, perfil_id="", nome="", local=""):
        if not motivo and sum(contagem.values()) < minimo:
            motivo = frase
        linhas = () if motivo else _agrupar(contagem, minimo)
        return Distribuicao(perfil_id, nome, local, linhas, motivo)

    return SecaoGeografica(
        geral=distribuicao(geral, "", frase_do_edital),
        por_oferta=tuple(
            distribuicao(
                por_perfil[perfil.id],
                perfil.motivo_da_omissao,
                frase_do_perfil,
                perfil.id,
                perfil.nome,
                perfil.local,
            )
            for perfil in perfis
        )
        if len(perfis) > 1
        else (),
    )
