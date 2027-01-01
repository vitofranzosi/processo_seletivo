# Plan: A conferência mostra o que se vai confirmar

## O caminho

A conferência já calcula tudo: `alcance` monta a proposta de cada lista para assiná-la e joga fora o resto. A feature passa a mostrar o que já foi calculado.

| Peça | O que muda |
|---|---|
| `interface/conducao_do_marco.py` | O item do alcance carrega a proposta, ou a projeção pública, que foi assinada. |
| `interface/conteudo_da_conferencia.py`, novo | Põe em linhas de tela o que o item carrega. Chamado só pela view da conferência. Não calcula ordem, não decide e não grava. |
| `interface/porque_da_ordem.py` | A parte comum à tela de uma lista e à conferência vira uma função. |
| `interface/_tabela_da_ordem.html` | A tabela da tela de uma lista, extraída para as duas. |
| `portal/_tabela_do_resultado.html` | A tabela da página pública, extraída para a página e para as duas prévias. É o que torna a prévia fiel por construção. |
| `marco_conferir.html`, `previa_de_publicacao.html` | A ordem nova. |

**Por que não um componente genérico de conferência.** São dois conteúdos, e cada um já tem o seu modelo. O que é comum é o formulário da confirmação, que já era um só.

## O que pode dar errado

| Risco | Como se evita |
|---|---|
| A tabela mostrar uma ordem, e o ato gravar outra | Sai da mesma proposta que foi assinada; teste compara com o ato (SC-10400) |
| A prévia divergir da página pública | Um modelo só, e teste célula a célula (SC-10401) |
| A tela da classificação ficar mais lenta | O conteúdo é composto fora do alcance (FR-17410); teste de consultas |
| Quem só publica ler o que não lia | Os sem posição aparecem como contagem por motivo (FR-17405) |
| Página enorme | Moldura, e listas recolhidas a partir de vinte pessoas |
