# O tempo do CI e os conflitos que o repetem

**Data:** 2026-12-29
**Origem:** a queixa de 29/12 — o deploy demora, e o conflito no README prolonga o processo.
**Natureza:** medição, com as mudanças no mesmo PR. O ganho no CI é **projeção** até o PR rodar.

## O que se mediu

Os 40 runs concluídos mais recentes, e os merges de duas semanas (até 29/12):

| O quê | Medida |
|---|---|
| Run de PR, mediana | 24 min |
| Run da `main`, mediana | 28 min; o pior, 64 |
| Fatias `1/3`, `2/3` e `3/3`, mediana | 26, 22 e 22 min |
| `lint`, `pdfa` e `compose`, mediana | 46 s, 63 s e 148 s |
| Fatia, antes do primeiro caso | ~2,5 min, dos quais 45 a 55 s de coleta |
| Merges da `main` com árvore idêntica à da branch | 96 de 168 |
| Runs da `main` cancelados por outro merge (uma semana) | 22 |
| Merges com conflito | 66 de 322 |
| Desses, com o `README.md` | 31, e em 20 ele era o único arquivo |
| Desses, com o changelog da Visão do Sistema | 19 |
| Desses, com o `index.html` da Visão do Sistema | 14 |

O ciclo que se via era a soma: o PR fica verde, a `main` anda, o README colide na tabela de
incrementos, o merge gera outro commit, e a suíte recomeça; depois do merge, ela roda mais uma vez.

## O que mudou

1. **A tabela de incrementos saiu do README** para `specs/<pasta>/estado.md`, com o texto preservado.
   Os 31 conflitos do README tinham a colisão nessa seção.
2. **A `main` reaproveita a run do PR** quando a árvore do git é a mesma (jobs `registrar` e `arvore`).
3. **Oito fatias**, e não três.
4. **O PostgreSQL do CI sem durabilidade** (`fsync` e os dois vizinhos). O estudo de 17/10 deixou a
   medição no Linux por fazer; no macOS não há diferença.
5. **Um run da `main` não espera nem cancela o outro.**
6. **A revisão da Visão do Sistema ganha arquivo próprio**, em vez de seção no arquivo do mês.

## O que não se excluiu, e por quê

**Nenhum teste saiu.** Numa amostra de 1/40 da suíte, sorteada pelo hash (785 casos), os 9 mil casos de
`tests/unit` somam ~3 s; os maiores arquivos em número de casos são varreduras de milissegundos. O custo
está nos casos com banco, espalhado por milhares deles: dos 162 s da amostra, ~68 são a criação dos
quatro bancos, e o resto se divide entre o preparo do cenário (~43 s), o caso em si (~41 s) e a limpeza
(~10 s). Apagar testes tiraria garantia quase sem encurtar o deploy.

## O que ficou de fora

- **O `index.html` da Visão do Sistema** ainda colide na tabela de Revisões e nas seções novas. Dividi-lo
  em páginas é mudança da documentação, e não do CI.
- **O preparo dos cenários**: é perto de metade do tempo dos casos, e pede estudo próprio.
