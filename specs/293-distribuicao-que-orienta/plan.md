# Implementation Plan: A distribuição que orienta

**Spec**: [spec.md](spec.md)

## PR 1

| O que a tela diz | De onde vem |
|---|---|
| A situação e as ações | `andamento.da_etapa`: o leitor do Centro restrito a uma Etapa, com o panorama e o resumo que a tela já leu |
| Inscrições, avaliadas, pendentes | `resumo_da_etapa` (`012`, `013`), com a parte concluída |
| Recebidas, concluídas, pendentes | `carga_por_avaliador`, com a conta da Mesa (`171`) |
| As inscrições de um avaliador | `inscricoes_da_etapa`, com a busca e "pendentes de" |

`interface/etapa_explicada.py` só escreve frases e escolhe a ordem. Os formulários de propor, distribuir, consolidar e retirar enviam os mesmos campos às mesmas rotas.

## PR 2

`interface/a_distribuir.py` lê de quem saíram as inscrições sem avaliador e prepara as conferências. A seleção entre páginas é um script próprio, que guarda os identificadores na aba e os acrescenta ao envio; "as primeiras N" vêm de uma rota de leitura, com a mesma porta e o mesmo filtro da lista. Nenhum comando muda.

## Verificação da Constituição

- **Nada se exclui**: retirar continua inativando a atribuição.
- **Negar por padrão**: a rota de leitura usa a porta da tela; os comandos conferem tudo de novo.
- **Simplicidade**: nenhuma tabela, permissão, aviso, parâmetro ou algoritmo novo.
