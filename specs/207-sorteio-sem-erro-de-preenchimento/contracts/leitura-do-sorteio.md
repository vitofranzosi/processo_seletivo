# Contrato: a leitura do sorteio na composição

## O fragmento

`GET /gestao/fragmentos/leitura-do-sorteio?edital=<uuid>&prefixo=<prefixo>` com os campos do bloco.

- `prefixo` é `edital-draw` ou `marco-<perfil>-<n>-draw`, a mesma forma do fragmento da conferência. Outra forma: 404.
- Edital inexistente ou fora do escopo: 404. Sem permissão de compor: 403.
- Não grava, não registra na trilha e **não consulta a Caixa**.
- Resposta 200 só com trechos trocados pelo `id`; o alvo do pedido não muda.

## Os lugares

`<p>` é o prefixo. Cada um existe na página desde a abertura, com o conteúdo do que está gravado.

| `id` | Conteúdo | Onde |
|---|---|---|
| `estado-<p>` | o estado, em texto | resumo do bloco |
| `data-<p>` | a data que vale e a origem; região viva | abaixo dos campos da extração |
| `regras-<p>` | as regras em lista, as usuais quando não há nenhuma, ou as que faltam | acima dos campos das regras |
| `documento-<p>` | "Como sairá no Edital", recolhido | depois das regras |
| `caminho-<p>` | os quatro pontos | só no bloco do Edital |

## Nomes dos campos

Inalterados: `<p>-algorithm`, `-source`, `-occurrence`, `-occurrenceEvent`, `-occurrenceAt`, `-occurrenceAtGravado`,
`-derivation`, `-normalizationRule`, `-normalizationText`, `-substitutionRule`, `-substitutionText` e, só no marco,
`-qualifyingStageId`.

## Precedência da data

A de hoje: informada; vazia, a do Evento. Informada igual à do Evento **escolhido** é apresentada como a dele: os dois
dizem o mesmo, e nada está sendo ignorado.
