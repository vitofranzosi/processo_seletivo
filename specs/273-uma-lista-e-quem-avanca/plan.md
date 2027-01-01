# Plan: Uma lista por vez, e quem avança

## PR 1 — a lista

| Peça | O que muda |
|---|---|
| `interface/views.py`, `ordenacao` e `emitir_ordenacao` | A página vira uma função, chamada pela leitura e pela recusa. A conferência separada sai. |
| `interface/conteudo_da_conferencia.py` | A parte que monta uma lista passa a servir também à página dela. |
| `_pessoas_da_lista.html` | O miolo de cada lista da conferência em lote, extraído para as duas. |
| `ordenacao.html` e a folha | A ordem da UX-6200. |
| `ordenacao_confirmar.html` e o que só ela usava | Saem. |

## PR 2 — quem avança

| Peça | O que muda |
|---|---|
| `interface/quem_avanca.py`, novo | A frase, o limite e as pessoas, lidos da proposta que o comando assina e da explicação da `228`. Não calcula quem avança. |
| `corte.html`, a conferência em lote, `corte_confirmar.html` | Usam essa leitura. A última fica só para chamar mais pessoas. |
| `porque_da_ordem.py`, `mudanca_do_calculo.py` | A palavra, na fonte comum às telas da classificação. |
| `conceitos.py` | O nome do ato sem Etapa seguinte. |
| Guia e treinamento | A palavra e os passos. |

## O que pode dar errado

| Risco | Como se evita |
|---|---|
| Gravar sem que a pessoa tenha lido o que mudou | A confirmação explícita, a assinatura e o retrato no formulário; a recusa volta à página (SC-10701) |
| Perder informação que só a conferência dava | Lista do que ela dizia, com o lugar novo de cada coisa (SC-10704) |
| A frase não fechar a conta | Teste por tipo de alvo e de empate (SC-10703) |
| A palavra mudar onde não devia | Teste que lê as telas da feature, e outro que confere o documento do Edital igual |
