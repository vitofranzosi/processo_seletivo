"""O grupo de prioridade no fundamento da convocação (204, FR-10819, FR-10820, research T-011).

**A convocação não decide nada pelo grupo.** Quem ordenou foi o marco, e a fila sai da ordem; aqui
só se diz, ao lado da apuração e do recorte, por qual grupo a pessoa foi chamada e que os grupos
anteriores se esgotaram. O texto é o registro: não há coluna nova.

O grupo é o da **posição na ordem vigente**, e não o da inscrição: a posição é o ato que a chamada
executa, e já considerou o grupo comprovado.
"""

from processo_seletivo.classificacao.application.selectors import ato_vigente
from processo_seletivo.classificacao.models import PosicaoNaOrdem
from processo_seletivo.convocacao.domain import fundamento, nomes
from processo_seletivo.editais.domain import grupos
from processo_seletivo.ocupacao.application.sequencia import posicoes_do_recorte
from processo_seletivo.ocupacao.domain.apuracao import chave_da_inscricao


class GruposDoRecorte:
    """O grupo de cada pessoa da ordem vigente de um recorte, lido uma vez."""

    def __init__(self, conteudo, grupo_de, posicoes=()):
        self._conteudo = conteudo
        self._grupo_de = grupo_de
        self._posicoes = posicoes

    @property
    def tem_grupo(self) -> bool:
        """A ordem deste recorte observou grupos? Então todo fundamento dele leva a frase."""
        return bool(self._grupo_de)

    def razao(self, inscricao, *, especie, fila, regularizaveis) -> str:
        """A frase do grupo desta pessoa, vazia no recorte sem prioridade.

        `fila` são as inscrições que ainda aguardam chamada neste instante. Um grupo anterior com
        alguém nela não se esgotou — é a chamada que passa à frente, com fundamento próprio —, e a
        frase então diz a ordem sem afirmar o esgotamento.

        **Quem regulariza está em outra fila**, a dos indeferidos (`regularizaveis`), e medir o
        esgotamento só na de chamada diria que ninguém do grupo anterior espera quando há um
        indeferido dele à frente. As duas contam ali: o habilitado do grupo anterior também espera.
        A espécie e as duas filas são obrigatórias para que nenhum chamador esqueça a segunda.
        """
        dela = self._grupo_de.get(chave_da_inscricao(inscricao))
        ordem = grupos.precedencia(self._conteudo)
        if dela not in ordem:
            return ""
        a_chamar = [*fila, *regularizaveis] if especie == nomes.PARA_REGULARIZAR else fila
        aguardando = {self._grupo_de.get(chave_da_inscricao(i)) for i in a_chamar}
        declarados = grupos.do_edital(self._conteudo)
        anteriores = [g for g in declarados if ordem[str(g["id"])] < ordem[dela]]
        esgotados = not any(str(g["id"]) in aguardando for g in anteriores)
        return fundamento.do_grupo(
            grupo=grupos.nome(self._conteudo, dela),
            ordem=grupos.descrever_ordem(self._conteudo),
            esgotados=[g["name"] for g in anteriores] if esgotados else [],
            posicoes=self._posicoes,
        )


def do_recorte(*, edital, conteudo, perfil_id, marco_id, lista_id, ato=None) -> GruposDoRecorte:
    """Três consultas no máximo, e nenhuma no Edital sem grupos (FR-10823)."""
    if not grupos.tem_grupos(conteudo):
        return GruposDoRecorte(conteudo, {})
    ato = ato or ato_vigente(edital=edital, marco_id=marco_id, lista_id=lista_id)
    if ato is None:
        return GruposDoRecorte(conteudo, {})
    lidos = PosicaoNaOrdem.objects.filter(ato=ato, grupo_id__isnull=False).values_list(
        "inscricao_id", "grupo_id"
    )
    grupo_de = {chave_da_inscricao(inscricao): str(grupo) for inscricao, grupo in lidos}
    if not grupo_de:
        return GruposDoRecorte(conteudo, {})
    # A sequência decide a lista antes de o grupo ordenar dentro dela (FR-10820).
    posicoes = posicoes_do_recorte(
        edital=edital, perfil_id=perfil_id, marco_id=marco_id, lista_id=lista_id
    )
    return GruposDoRecorte(conteudo, grupo_de, posicoes)


__all__ = ["GruposDoRecorte", "do_recorte"]
