"""O uso do assistente na página pública: os números, e a limpeza que os preserva (258).

**Somar e apagar são uma instrução só** (FR-16205, D-001). Não há instante em que a interação saiu e
a contagem não entrou; repetir não encontra o que já saiu; e o que cai no meio não muda nada. Em
Python, o conteúdo das fontes citadas, que é grande, viria todo à memória, e cada passo abriria uma
janela.

**A conversa se conta pela primeira pergunta** (FR-16207), que é uma só: assim ela não se repete
entre dias, nem quando atravessa o corte.

**Ler soma as duas metades numa consulta só** (FR-16210): o que ainda está guardado e o que virou
contagem. Em duas consultas, uma limpeza no meio mudaria os números.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from django.db import connection, transaction
from django.utils import timezone

from processo_seletivo.duvidas.domain.estruturas import DADO, ROTULO_DA_NATUREZA, TEXTO
from processo_seletivo.duvidas.domain.estruturas_do_piloto import (
    ESTADOS_MOSTRADOS,
    PAGINA,
    RESPOSTA_DA_SUGESTAO,
)
from processo_seletivo.duvidas.domain.retencao import CORTE
from processo_seletivo.duvidas.models import ParteConsultada, TrocaDoPiloto, UsoDoAssistente
from processo_seletivo.shared.tempo import ZONA

#: A resposta pronta grava o código da natureza, e a do modelo, o rótulo dela. Fora daqui ficam a
#: explicação do sistema e o que ele calcula, que não são parte do Edital (FR-16204).
_NATUREZAS_DO_EDITAL = [TEXTO, DADO, ROTULO_DA_NATUREZA[TEXTO], ROTULO_DA_NATUREZA[DADO]]
#: Serializa duas limpezas: sem ela, as duas somariam em ordens diferentes e se travariam
#: (FR-16206).
_TRAVA = 0x258_0001
PARTES_NA_PAGINA = 10


def _tabelas():
    nome = connection.ops.quote_name
    return {
        "troca": nome(TrocaDoPiloto._meta.db_table),
        "uso": nome(UsoDoAssistente._meta.db_table),
        "parte": nome(ParteConsultada._meta.db_table),
    }


def _partes_de(origem):
    """As partes do Edital que cada resposta mostrada citou, uma vez por resposta (D-006).

    A mesma expressão para somar e para ler. Dois parâmetros: os estados e as naturezas.
    """
    lugar = "left(COALESCE(fonte->>'lugar', fonte->>'localizacao'), 300)"
    return f"""
        SELECT DISTINCT t.id, t.edital_id, t.criada_em, {lugar} AS parte
          FROM {origem} t
         CROSS JOIN LATERAL jsonb_array_elements(
               CASE WHEN jsonb_typeof(t.fontes_citadas) = 'array'
                    THEN t.fontes_citadas ELSE '[]'::jsonb END) AS fonte
         WHERE t.estado = ANY(%s) AND fonte->>'natureza' = ANY(%s)
           AND NOT COALESCE((fonte->>'aviso_da_aplicacao')::boolean, false)
           AND COALESCE(fonte->>'lugar', fonte->>'localizacao', '') <> ''
    """  # noqa: S608 — só nomes de tabela do modelo são interpolados


def apagar_vencidas(agora=None) -> int:
    """A limpeza diária da página pública: soma no Edital e apaga o que passou do corte (FR-16200).

    Fora do PostgreSQL não faz nada: é o ambiente da suíte em SQLite, onde a rotina inteira roda e
    não há o que apagar.
    """
    if connection.vendor != "postgresql":
        return 0
    corte = (agora or timezone.now()) - CORTE
    mes = f"date_trunc('month', criada_em AT TIME ZONE '{ZONA.key}')::date"
    nomes = _tabelas()
    instrucao = f"""
        WITH fora AS (
            DELETE FROM {nomes["troca"]} WHERE origem = %s AND criada_em < %s
            RETURNING id, edital_id, criada_em, ordem, estado, tipo, esclareceu, fontes_citadas
        ), somadas AS (
            INSERT INTO {nomes["uso"]} AS u (edital_id, mes, estado, tipo, perguntas, conversas,
                                            esclareceu, nao_esclareceu)
            SELECT edital_id, {mes}, estado, tipo, count(*), count(*) FILTER (WHERE ordem = 1),
                   count(*) FILTER (WHERE esclareceu), count(*) FILTER (WHERE NOT esclareceu)
              FROM fora GROUP BY 1, 2, 3, 4
            ON CONFLICT (edital_id, mes, estado, tipo) DO UPDATE SET
                perguntas = u.perguntas + EXCLUDED.perguntas,
                conversas = u.conversas + EXCLUDED.conversas,
                esclareceu = u.esclareceu + EXCLUDED.esclareceu,
                nao_esclareceu = u.nao_esclareceu + EXCLUDED.nao_esclareceu
        ), citadas AS (
            INSERT INTO {nomes["parte"]} AS p (edital_id, mes, parte, respostas)
            SELECT edital_id, {mes}, parte, count(*) FROM ({_partes_de("fora")}) c GROUP BY 1, 2, 3
            ON CONFLICT (edital_id, mes, parte) DO UPDATE SET
                respostas = p.respostas + EXCLUDED.respostas
        )
        SELECT count(*) FROM fora
    """  # noqa: S608 — só nomes de tabela do modelo são interpolados
    with transaction.atomic(), connection.cursor() as cursor:
        cursor.execute("SELECT pg_advisory_xact_lock(%s)", [_TRAVA])
        cursor.execute(instrucao, [PAGINA, corte, list(ESTADOS_MOSTRADOS), _NATUREZAS_DO_EDITAL])
        return cursor.fetchone()[0]


@dataclass(frozen=True)
class Linha:
    """As trocas de um estado e um tipo."""

    estado: str
    tipo: str
    perguntas: int
    conversas: int
    esclareceu: int
    nao_esclareceu: int

    @property
    def mostrada(self):
        return self.estado in ESTADOS_MOSTRADOS


@dataclass(frozen=True)
class Numeros:
    """Todo o uso da página pública num Edital, guardado ou já somado."""

    linhas: tuple[Linha, ...] = field(default=())

    def _soma(self, campo, *, se=lambda linha: True):
        return sum(getattr(linha, campo) for linha in self.linhas if se(linha))

    @property
    def conversas(self):
        return self._soma("conversas")

    @property
    def perguntas(self):
        return self._soma("perguntas")

    @property
    def sugeridas(self):
        return self._soma("perguntas", se=lambda linha: linha.estado == RESPOSTA_DA_SUGESTAO)

    @property
    def escritas(self):
        return self.perguntas - self.sugeridas

    @property
    def mostradas(self):
        return self._soma("perguntas", se=lambda linha: linha.mostrada)

    @property
    def sem_resposta(self):
        return self.perguntas - self.mostradas

    @property
    def esclareceu(self):
        return self._soma("esclareceu")

    @property
    def nao_esclareceu(self):
        return self._soma("nao_esclareceu")

    @property
    def avaliadas(self):
        return self.esclareceu + self.nao_esclareceu

    @property
    def percentual_que_esclareceu(self):
        """Entre quem avaliou, e não entre quem perguntou."""
        return percentual(self.esclareceu, self.avaliadas)

    @property
    def percentual_avaliado(self):
        return percentual(self.avaliadas, self.mostradas)


def percentual(parte, todo) -> str:
    """Em palavras, inteiro. **As pontas não se arredondam** (FR-16232): 999 de 1.000 não é 100%,
    e 1 de 1.000 não é 0%. Vazio sem o todo."""
    if not todo:
        return ""
    inteiro = round(100 * parte / todo)
    if parte < todo and inteiro == 100:
        return "mais de 99%"
    if parte and not inteiro:
        return "menos de 1%"
    return f"{inteiro}%"


def numeros(edital_id) -> Numeros:
    nomes = _tabelas()
    with connection.cursor() as cursor:
        cursor.execute(
            f"""
            SELECT estado, tipo, sum(p)::bigint, sum(c)::bigint, sum(s)::bigint, sum(n)::bigint
              FROM (
                SELECT estado, tipo, count(*) AS p, count(*) FILTER (WHERE ordem = 1) AS c,
                       count(*) FILTER (WHERE esclareceu) AS s,
                       count(*) FILTER (WHERE NOT esclareceu) AS n
                  FROM {nomes["troca"]} WHERE origem = %s AND edital_id = %s GROUP BY 1, 2
                UNION ALL
                SELECT estado, tipo, perguntas, conversas, esclareceu, nao_esclareceu
                  FROM {nomes["uso"]} WHERE edital_id = %s
              ) metades GROUP BY 1, 2 ORDER BY 1, 2
            """,  # noqa: S608 — só nomes de tabela do modelo são interpolados
            [PAGINA, edital_id, edital_id],
        )
        return Numeros(tuple(Linha(*linha) for linha in cursor.fetchall()))


def partes_mais_citadas(edital_id, limite=PARTES_NA_PAGINA) -> list[tuple[str, int]]:
    nomes = _tabelas()
    guardadas = f"(SELECT * FROM {nomes['troca']} WHERE origem = %s AND edital_id = %s)"  # noqa: S608
    with connection.cursor() as cursor:
        cursor.execute(
            f"""
            SELECT parte, sum(n)::bigint AS total
              FROM (
                SELECT parte, count(*) AS n FROM ({_partes_de(guardadas)}) c GROUP BY 1
                UNION ALL
                SELECT parte, respostas FROM {nomes["parte"]} WHERE edital_id = %s
              ) metades GROUP BY 1 ORDER BY total DESC, parte LIMIT %s
            """,  # noqa: S608 — só nomes de tabela do modelo são interpolados
            [
                PAGINA,
                edital_id,
                list(ESTADOS_MOSTRADOS),
                _NATUREZAS_DO_EDITAL,
                edital_id,
                limite,
            ],
        )
        return [(parte, total) for parte, total in cursor.fetchall()]
