"""Se um Edital cabe inteiro num modelo, antes de perguntar (253, FR-15723 a FR-15727).

**Nenhuma chamada ao modelo.** Monta-se a pergunta como ela iria e conta-se com o contador dele: é a
mesma conta que a `perguntar` faz antes de cada chamada, e por isso o que se diz aqui é o que vai
acontecer lá.

**O histórico não entra no que o Edital pede.** Sem espaço, saem os turnos mais antigos (`FR-1481`
da `071`): o que sobra diz quanto a conversa lembra, e não se ela é possível.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from django.conf import settings
from django.utils import timezone

from processo_seletivo.duvidas.application.consultar import SemVersaoVigente, contexto
from processo_seletivo.duvidas.domain import fontes as derivacao
from processo_seletivo.duvidas.domain import mensagens as montagem
from processo_seletivo.duvidas.infrastructure import tokens

#: Um turno comum da conversa, pergunta e resposta: a unidade em que se diz quanto sobra.
TURNO = 400
#: Quantos Editais a visão consolidada mostra: os mais recentes. Cada um custa de 20 a 150 ms, sem
#: GPU (D-003), e a página inteira, poucos segundos.
MAXIMO_DE_EDITAIS = 30


@dataclass(frozen=True)
class Cabimento:
    """`pede` é o contexto que o Edital exige do modelo, com a margem e a resposta."""

    pede: int
    contexto: int
    sobra: int

    @property
    def cabe(self) -> bool:
        return self.sobra >= 0

    @property
    def turnos(self) -> int:
        """Quantas perguntas anteriores a conversa ainda consegue levar, mais ou menos."""
        return max(self.sobra, 0) // TURNO


def _pergunta_do_tamanho_maximo() -> str:
    maximo = settings.ASSISTENTE_PERGUNTA_MAXIMA
    return ("Quantas vagas há no polo e quem pode concorrer a elas? " * (maximo // 50 + 1))[:maximo]


def _mensagens(edital_id, instante):
    lido = contexto(edital_id=edital_id, instante=instante)
    fontes = derivacao.fontes_completas(lido)
    montadas = montagem.montar(lido, fontes, [], _pergunta_do_tamanho_maximo())
    return montadas.mensagens


def _cabimento(ocupa, contexto_do_modelo) -> Cabimento:
    saida = settings.ASSISTENTE_SAIDA_MAXIMA_TOKENS
    return Cabimento(
        pede=math.ceil((ocupa + saida) / (1 - montagem.MARGEM)),
        contexto=contexto_do_modelo,
        sobra=montagem.orcamento_de_entrada(contexto_do_modelo, saida) - ocupa,
    )


def de_um(edital_id, instante, servico) -> Cabimento | None:
    """O cabimento de um Edital num modelo, ou `None` sem versão vigente ou sem contador."""
    try:
        mensagens = _mensagens(edital_id, instante or timezone.now())
        return _cabimento(servico.contar(mensagens), servico.contexto)
    except (SemVersaoVigente, tokens.SemTokenizer):
        return None


def dos_editais(servicos):
    """`(linhas, há mais)`: os Editais publicados mais recentes contra cada serviço (FR-15727).

    Cada linha é `(edital, [Cabimento por serviço])`. As fontes de um Edital se derivam uma vez, e a
    contagem, uma por contador: dois modelos com o mesmo tokenizer dividem a conta.
    """
    from processo_seletivo.processos.models import Edital
    from processo_seletivo.publicacoes.application.leitura_do_nao_publicado import publicados

    agora = timezone.now()
    editais = list(
        publicados(Edital.objects.all()).order_by("-year", "-number", "id")[: MAXIMO_DE_EDITAIS + 1]
    )
    linhas = []
    for edital in editais[:MAXIMO_DE_EDITAIS]:
        contadas = {}
        try:
            mensagens = _mensagens(edital.id, agora)
            for servico in servicos:
                chave = getattr(servico, "contador", servico.nome)
                if chave not in contadas:
                    contadas[chave] = servico.contar(mensagens)
            cabimentos = [
                _cabimento(contadas[getattr(servico, "contador", servico.nome)], servico.contexto)
                for servico in servicos
            ]
        except (SemVersaoVigente, tokens.SemTokenizer):
            continue
        linhas.append((edital, cabimentos))
    return linhas, len(editais) > MAXIMO_DE_EDITAIS
