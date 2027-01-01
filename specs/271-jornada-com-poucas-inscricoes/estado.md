# Estado da 271

**Implementada em 01/01/2027, em PR próprio, sem merge.** Sem migration nem configuração.

## Os cenários extremos, lidos da página

Edital com 120 jornadas iniciadas e 70 formulários abertos. Em cada um, três pessoas depois se inscrevem e cancelam.

| Ativas | Canceladas | Iniciadas | Abriram | Última linha | Diz cancelamentos? | Diz tempos? | A página mudou com as canceladas? |
|---:|---:|---:|---:|---|---|---|---|
| 0 | 0 | 120 | 70 | 0 com inscrição ativa | não | não | |
| 0 | 3 | 120 | 70 | 0 com inscrição ativa | não | não | **não** |
| 1 | 0 | 120 | 70 | 1 com inscrição ativa | não | não | |
| 1 | 3 | 120 | 70 | 1 com inscrição ativa | não | não | **não** |
| 4 | 0 | 120 | 70 | 4 com inscrição ativa | não | não | |
| 4 | 3 | 120 | 70 | 4 com inscrição ativa | não | não | **não** |
| 5 | 0 | 120 | 70 | 5 enviaram | sim | sim | |
| 5 | 3 | 123 | 73 | 8 enviaram | sim, 3 | sim | sim, como se espera |

"Não mudou" é a comparação do texto inteiro da página, e não só da seção. Os testes repetem a comparação no PDF, com as inscrições encerradas, com o Edital cancelado, com as jornadas fechadas, e com cancelamento em vaga sem movimento ou sem o clique medido.

Uma revisão independente derrubou a primeira versão em três pontos, todos corrigidos ([research](research.md)).

## O que falta

1. O encarregado de dados opinar sobre a regra, junto com o [parecer da 266](../266-jornada-de-inscricao/dados-pessoais.md). A coleta em produção espera por ele.
2. Novidades e Visão do Sistema, depois do merge.
