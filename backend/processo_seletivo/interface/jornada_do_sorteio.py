"""Os quatro passos da tela do sorteio, na língua de quem o conduz (142).

**Apresentação, e não motor** (D-001 da `142`). A situação de cada passo é a célula que a derivação
da `127` já calcula para o Centro de Controle — por lista na relação, no sorteio e na ordem; do
marco na semente. Este módulo só agrupa: conta as listas, escolhe o sinal do passo pela lista que
mais pede atenção (D-003) e diz qual passo é a tarefa de agora. Nada aqui autoriza, recusa ou grava;
os formulários da tela continuam sob as condições de antes (FR-4903).

**Os nomes não são copiados.** Os três primeiros passos leem `conceitos.CONCEITOS`, o mesmo módulo
do Centro (FR-4900). O quarto passo é leitura, e não ato: o Centro não o tem, e o texto dele mora
aqui. As frases daqui não usam «recorte», «faixa» nem «geração», pela razão que `conceitos.py`
registra: texto que chega por variável escapa da varredura de vocabulário.

Desde a `264` os passos são uma linha no alto, e o que cada um pede fica em "Entenda os passos".
"""

from dataclasses import dataclass, field

from processo_seletivo.interface import andamento as a
from processo_seletivo.interface import conceitos

#: Se o ato de cada passo volta atrás (FR-4901, revista pela 264): lido em "Entenda os passos".
IRREVERSIVEL = {
    a.RELACAO: "Não muda mais. Corrigir é publicar uma relação nova, que sucede a anterior, com "
    "motivo.",
    a.SEMENTE: "Uma só, para todas as listas. Ninguém a escolhe nem a digita.",
    a.SORTEIO: "Não se refaz: a mesma relação e a mesma semente dão sempre a mesma ordem. Corrigir "
    "é anular, com relação e extração novas.",
    a.RESULTADO: "A ordem sorteada só vira resultado com esta publicação, de quem publica "
    "resultado.",
}

#: A ordem em que um passo de várias listas toma o sinal de uma delas (D-003): o que alguém
#: pratica, o que está impedido, o que espera o mundo, o que vem depois, o feito, o que não se
#: aplica. Ordem de leitura, e não estado: a situação de cada lista está ao lado, sempre.
URGENCIA = (a.OBSOLETO, a.PENDENTE, a.IMPEDIDO, a.AGUARDA, a.DEPOIS, a.FEITO, a.NAO_SE_APLICA)


@dataclass
class Passo:
    numero: int
    chave: str
    simples: str
    termo: str
    curta: str
    porque: str
    irreversivel: str
    #: `[(rótulo da lista, Celula)]` nos passos por lista; vazio no da semente.
    listas: list = field(default_factory=list)
    #: A célula do marco, no passo da semente.
    celula: a.Celula | None = None
    agora: bool = False

    @property
    def do_marco(self):
        """O passo da semente é do marco: uma célula só, e nunca uma por lista (FR-4906)."""
        return self.chave == a.SEMENTE

    @property
    def jargao(self):
        """O nome no GPS só aparece quando é jargão (FR-4729 da `136`): "Realizar o sorteio — no
        GPS: sorteio" não ensinaria nada; "Congelar a relação — no GPS: congelar a relação", desde a
        U2, também não."""
        return self.chave in conceitos.JARGAO and not conceitos.repete_o_termo(self.chave)

    @property
    def celulas(self):
        if self.do_marco:
            return [self.celula] if self.celula is not None else []
        return [c for _, c in self.listas]

    @property
    def situacao(self):
        """A célula que dá o sinal ao passo: a da lista mais urgente (D-003)."""
        celulas = self.celulas
        if not celulas:
            return None
        return min(celulas, key=lambda c: URGENCIA.index(c.situacao))

    @property
    def a_praticar(self):
        # A que só uma Retificação destrava não é a vez de quem conduz, e não segura as outras.
        return any(c.situacao in a.A_PRATICAR and not c.quem_resolve for c in self.celulas)

    @property
    def _aplicaveis(self):
        return [c for c in self.celulas if c.situacao != a.NAO_SE_APLICA]

    @property
    def contagem(self):
        """ "1 de 2" — sobre as listas em que o passo se aplica. A semente é do marco: não conta."""
        if self.do_marco or not self._aplicaveis or self.divulgado:
            return ""
        feitas = sum(
            1
            for c in self._aplicaveis
            if (_divulgada(c) if self.chave == a.RESULTADO else c.situacao == a.FEITO)
        )
        return f"{feitas} de {len(self._aplicaveis)}"

    @property
    def divulgado(self):
        """O que o público já lê em **todas** as listas, ou `""` (264, FR-16802).

        A célula do resultado só é *Feita* com o definitivo, e é ela que cobra o que falta. O passo
        diz outra coisa: o preliminar divulgado aparecia como "0 de 3" ao lado de "o resultado
        preliminar está divulgado".
        """
        if self.chave != a.RESULTADO or not self._aplicaveis:
            return ""
        tipos = {_divulgada(c) for c in self._aplicaveis}
        if None in tipos:
            return ""
        if len(tipos) > 1:
            return "Resultado divulgado"
        return {
            AFIRMADA_PRELIMINAR: "Resultado preliminar divulgado",
            AFIRMADA_DEFINITIVA: "Resultado definitivo divulgado",
        }[tipos.pop()]

    @property
    def nome(self):
        return self.divulgado or self.simples

    @property
    def visto(self):
        """A célula que dá o sinal ao passo na linha: *Feito* quando o público já lê o resultado."""
        return a.Celula(a.FEITO) if self.divulgado else self.situacao


def _passo(numero, chave, conceito, **campos):
    return Passo(
        numero=numero,
        chave=chave,
        simples=conceito["simples"],
        termo=conceito["termo"],
        curta=conceito["curta"],
        porque=conceito["porque"],
        irreversivel=IRREVERSIVEL[chave],
        **campos,
    )


def pontos_do_marco(atual, marco_id):
    """`{tipo: Ponto}` do marco, no Perfil que o tem — ou `{}` sem derivação."""
    if atual is None:
        return {}
    marco_id = str(marco_id)
    for perfil in atual.perfis:
        pontos = {
            p.tipo: p for p in perfil.pontos if p.marco and str(p.marco.get("id")) == marco_id
        }
        if pontos:
            return pontos
    return {}


def celulas_da_lista(pontos, lista_id):
    """As células de uma lista no marco: `{tipo: Celula}`, só das que existem."""
    return {
        tipo: celula
        for tipo, ponto in pontos.items()
        if (celula := ponto.celula(lista_id or None)) is not None
    }


def da_tela(pontos, recortes, *, conduz):
    """Os quatro passos. Sem derivação, eles existem do mesmo jeito, sem situação (FR-4918).

    `recortes` são os da tela, na ordem dela. `conduz`: quem pratica os três primeiros. Para quem só
    lê, nenhum passo é "a tarefa de agora" (FR-4917). O quarto é a divulgação, que é o que falta
    depois do sorteio; a ordem sorteada se consulta no cartão da lista (264).
    """
    if a.RELACAO not in pontos or a.SORTEIO not in pontos:
        pontos = {}

    def por_lista(tipo):
        if tipo not in pontos:
            return []
        celulas = ((r["nome"], pontos[tipo].celula(r["lista_id"] or None)) for r in recortes)
        return [(nome, celula) for nome, celula in celulas if celula is not None]

    semente = next((c for _, c in por_lista(a.SEMENTE)), None)
    passos = [
        _passo(
            numero,
            chave,
            conceitos.CONCEITOS[chave],
            **({"celula": semente} if chave == a.SEMENTE else {"listas": por_lista(chave)}),
        )
        for numero, chave in enumerate((a.RELACAO, a.SEMENTE, a.SORTEIO, a.RESULTADO), start=1)
    ]
    if conduz and pontos:
        # **O primeiro, na ordem, com algo a praticar** (FR-4910). A divulgação é de outro papel.
        vez = next((p for p in passos[:3] if p.a_praticar), None)
        if vez is not None:
            vez.agora = True
    return passos


#: O que o passo 4 diz da divulgação de uma lista: `(tipo, célula)`.
AFIRMADA_PRELIMINAR, AFIRMADA_DEFINITIVA, NAO_DIVULGADA, EM_ESPERA = (
    "preliminar",
    "definitivo",
    "nada",
    "espera",
)


def divulgacao(celula):
    """O que a tela pode afirmar da divulgação de uma lista (FR-4913; a revisão do PR #452).

    `divulgado` diz o que o público lê **hoje**, e numa célula *Obsoleta* ou *Depois* ele descreve o
    ato anterior — o resultado que saiu antes de a ordem ser sucedida. Afirmar "divulgada" ali seria
    falar do sucessor como se ele tivesse sido divulgado. Nesses casos a tela mostra a razão da
    derivação; sem célula, não diz nada.
    """
    if celula is None:
        return None
    if celula.situacao in (a.OBSOLETO, a.DEPOIS):
        return {"tipo": EM_ESPERA, "celula": celula}
    tipo = {
        a.PRELIMINAR: AFIRMADA_PRELIMINAR,
        a.DEFINITIVO: AFIRMADA_DEFINITIVA,
        a.NADA: NAO_DIVULGADA,
    }.get(celula.divulgado)
    return {"tipo": tipo, "celula": celula} if tipo else None


def _divulgada(celula):
    """O tipo do que o público lê desta lista, ou `None` se nada vigente foi divulgado."""
    tipo = (divulgacao(celula) or {}).get("tipo")
    return tipo if tipo in (AFIRMADA_PRELIMINAR, AFIRMADA_DEFINITIVA) else None


def ordem_gravada(sorteio):
    """A ordem que o ato do sorteio gravou (D-006 da `142`), com o número de cada pessoa na
    relação que ele consumiu. Leitura do ato constituído — o mesmo que a verificação pública
    reproduz —, e nunca prévia: sem sorteio, não há o que ler.

    Quem ficou sem posição (motivo no lugar do número) vem depois, com o motivo.
    """
    from django.db.models import F

    from processo_seletivo.classificacao.models import PosicaoNaOrdem

    if sorteio is None:
        return []
    numeros = dict(sorteio.relacao.participantes.values_list("inscricao_id", "numero_publico"))
    posicoes = (
        PosicaoNaOrdem.objects.filter(ato_id=sorteio.ato_id)
        .select_related("inscricao")
        .order_by(F("posicao").asc(nulls_last=True), "inscricao__protocolo")
    )
    return [
        {
            "posicao": p.posicao,
            "numero": numeros.get(p.inscricao_id),
            "nome": p.inscricao.nome or "",
            "protocolo": p.inscricao.protocolo or "",
            "motivo": p.motivo,
        }
        for p in posicoes
    ]
