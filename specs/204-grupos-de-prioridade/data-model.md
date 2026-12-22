# Data Model: Grupos de prioridade

*21/12/2026. Caminhos relativos a `backend/processo_seletivo/`. As razões estão em `research.md`.*

## Grupo de prioridade (`editais.GrupoDePrioridade`, novo; migration `editais/0039`)

Rascunho e conteúdo do Edital; **não** é append-only (é rascunho, como `PerfilVaga`).

| Campo | Tipo | Regra |
|---|---|---|
| `id` | UUID | identidade estável; é o que a inscrição e a posição guardam (T-004) |
| `edital` | FK `processos.Edital` | |
| `posicao` | inteiro positivo | 1 é a maior prioridade; única por Edital |
| `nome` | texto curto | obrigatório; único por Edital, comparado sem caixa nem acento |
| `definicao` | texto | obrigatório |

Invariantes: zero grupos ou dois ou mais (a composição recusa um só, FR-10802); posições contíguas a
partir de 1, reescritas pelo comando `atualizar_grupos` a cada gravação.

## O que muda em estruturas existentes

| Modelo | Campo novo | Tipo | Ausência | Migration | Requisitos |
|---|---|---|---|---|---|
| `editais.MarcoClassificatorio` | `prioridade_por_grupo` | booleano | `False` | `editais/0039` | FR-10811, FR-10831 |
| `editais.EtapaAvaliacao` | `comprova_o_grupo` | booleano | `False` | `editais/0039` | FR-10830 |
| `inscricoes.Inscricao` | `grupo_id` | UUID nulo | nulo | `inscricoes/0013` | FR-10807 a FR-10810 |
| `classificacao.PosicaoNaOrdem` | `grupo_id` | UUID nulo | nulo | `classificacao/0008` | FR-10812, FR-10822 |
| `resultados.ResultadoEtapa` | `grupo_comprovado_id` | UUID nulo | nulo = comprovou o declarado | `resultados/0009` | FR-10824 a FR-10826 |
| `resultados.ResultadoEtapa` | `motivo_do_grupo` | texto | vazio, e só vazio sem grupo comprovado (`ck_resultado_grupo_com_motivo`) | `resultados/0009` | FR-10824, FR-10825 |

`PosicaoNaOrdem` e `ResultadoEtapa` são append-only: o `ADD COLUMN` nulo não dispara os gatilhos, e as
linhas antigas ficam com nulo, que é a verdade sobre elas (Edital sem grupos).

`Inscricao.grupo_id` congela no envio, no mesmo `compare_and_swap` da Modalidade, e o gatilho
`inscricao_enviada_imutavel` passa a protegê-lo como protege as outras colunas da enviada.

## Grupo efetivo (derivado, não persistido)

```text
grupo_efetivo(inscrição) =
    ResultadoEtapa vigente da Etapa com comprova_o_grupo, se houver e grupo_comprovado_id não nulo
    senão Inscricao.grupo_id
```

Lido no cálculo da ordem e gravado no `universo` do `AtoDeOrdenacao` como `participantGroups`
(inscrição → grupo), que `comparar` confere (T-002).

## Ordem de um marco com prioridade por grupo

```text
chave de partição, de fora para dentro:
    posição do grupo efetivo (1, 2, 3…)      — só com prioridade_por_grupo
    pontuação combinada (maior primeiro)
    critérios de desempate publicados
posição = padrão 1,1,3, contínua entre grupos
```

## Conteúdo publicado — degrau 31

Ver [contracts/conteudo-publicado.md](contracts/conteudo-publicado.md).

## Estados

Nenhuma máquina de estados nova. O grupo da inscrição tem dois momentos — escolhido no rascunho,
congelado no envio — e o grupo efetivo muda só por Resultado (consolidação ou recurso), que já é ato
append-only com sucessão.
