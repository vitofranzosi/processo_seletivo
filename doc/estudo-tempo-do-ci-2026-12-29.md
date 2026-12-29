# O tempo do CI e os conflitos que o repetem

**Data:** 2026-12-29
**Origem:** a queixa de 29/12 — o deploy demora, e o conflito no README prolonga o processo.
**Natureza:** medição, com as mudanças no mesmo PR. O ganho no run de PR foi medido **uma vez**; o
reaproveitamento na `main` só se comprova depois do merge.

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

## O que se mediu depois

O primeiro run completo com as oito fatias
([52548835652](https://github.com/vitofranzosi/processo_seletivo/actions/runs/52548835652), 29/12) passou
em **19min37s**, contra a mediana de 24 min. A projeção era de 10 a 12, e não se cumpriu.

| Fatia | Job | Só o pytest | Casos |
|---|---|---|---|
| 1 | 667 s | 589 s | 3923 |
| 2 | 881 s | 804 s | 4038 |
| 3 | 765 s | 689 s | 4056 |
| 4 | 655 s | 580 s | 3913 |
| 5 | 525 s | 460 s | 3926 |
| 6 | 1126 s | 805 s | 3945 |
| 7 | 591 s | 494 s | 3915 |
| 8 | 520 s | 444 s | 3860 |

`lint`, `pdfa` e `compose` levaram 66 s, 71 s e 159 s, ao lado das fatias.

- **A fatia 6 decidiu o run, e em parte por acaso.** O `playwright install --with-deps` levou 237 s, contra
  12 a 17 s nas outras: o espelho do `apt` entregou 22,2 MB a 99 kB/s. Sem isso, a fatia mais lenta seria
  de ~15 min, e o run também.
- **O pytest foi de 444 s a 805 s com quase o mesmo número de casos.** Esta medição não diz se é a
  velocidade do runner ou casos pesados reunidos numa fatia. Se as mesmas fatias forem as lentas nos
  próximos runs, é a repartição, e vale repartir por duração em vez de pelo hash; se mudarem, é o runner.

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
