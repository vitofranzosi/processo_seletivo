# Data Model: O que eu conduzo e está com outra pessoa

**Nenhuma tabela, nenhuma migration, nada gravado** (FR-10319). As estruturas abaixo são de leitura,
montadas a cada visita e descartadas.

## `atividades.Linha` (existente, com três campos a mais)

| Campo | Tipo | O que é |
|---|---|---|
| `providencia`, `edital`, `bases`, `fase`, `indice`, `vencida` | — | como na `196`. Na linha do grupo, `bases` é a base da condução (`PRESIDENCIA` ou `GESTAO`): o filtro por papel a lê (FR-10316), e a coluna "por que é seu" não a mostra |
| `quem` | `list[responsaveis.Quem] \| None` | quem tem a base para o ato, pelo resolvedor (FR-10309). `[]` é ninguém; `None` é "a linha não nomeia" — papel que o resolvedor não cobre, ou ato que já traz os nomes (R-004) |
| `falta` | `str` | a frase da ausência da `161`, quando `quem == []` (FR-10310) |
| `ver_no_centro` | `str` | o Centro do Edital na âncora da frente (`#qf-‹fase›`, R-005) |
| `passou` | `bool` | a data da linha já passou: a coluna diz "terminou em" (R-008). Só no grupo |

Os campos novos têm padrão vazio, e as linhas dos outros grupos não os usam.

## `atividades.Atividades` (existente)

- **`com_outros: list[Grupo]`** — o grupo, agrupado entre Editais como os outros (FR-10306).
- **`quantas_com_outros`** — o número do resumo: cada Edital de uma linha fundida conta, como nos
  outros números (R-007, D-008).
- `total`, `vazia` e `bases` passam a considerar o grupo (o limiar do resumo da FR-9850 da `196`, o
  estado vazio e o filtro por papel).
- `para_fazer` **não** o inclui: o grupo não é trabalho da pessoa (FR-10317).

## `atividades.Resumo` e `Filtro` (existentes)

- `Resumo.com_outros: int`.
- `Filtro.situacao` aceita `"com_outros"`; `Filtro.url_com_outros`.

## Leituras

- `responsaveis.ler(edital) → Bases` e `Bases.quem_pratica(...)` (a `161`), como estão.
- `quem_faz_o_que.frase_da_falta(responsavel, sem_presidencia)` e `etapa_da(item)` — as funções
  privadas de hoje, tornadas públicas sem mudança (R-004).
