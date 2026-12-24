# Análise cruzada: spec, plano e tarefas (218)

Feita em 24/12/2026, antes de implementar.

## O que se achou e se corrigiu

| # | Gravidade | Achado | Correção |
|---|---|---|---|
| 1 | Alta | A busca por nome da `216` vai no endereço, e a FR-3703 da `117` veda dado pessoal nos endereços do setor | D-004: a busca vai no corpo do envio |
| 2 | Alta | A FR-3682 da `117` admite três alcances e o banco os confere; *todas do grupo* seria um quarto | D-006: o servidor resolve o grupo e o envia como seleção |
| 3 | Média | Quem renunciou e nunca foi exportado sumiria: a primeira redação dizia *não aparece em lugar nenhum* | O cenário 5 da US1 mantém a nota da FR-11236 da `208` |
| 4 | Média | *A exportar* contaria quem não tem documento, e a atividade, não | D-001: a quarta situação |
| 5 | Média | A FR-6116 da `153` veda nome de Perfil em providência; o protótipo da atividade o mostrava | A FR-12240 diz só a contagem |
| 6 | Média | Com `X-Frame-Options: DENY` em produção, o arquivo não abriria ao lado | FR-12232 e T022 |
| 7 | Baixa | A FR-12258 não tinha tarefa: é vedação | Provada por `makemigrations --check`, pela matriz de permissões e pela T060 |

## Cobertura

Todo requisito tem tarefa ou é vedação com prova nomeada na [rastreabilidade](rastreabilidade.md). Nenhuma tarefa fica sem
requisito. Os critérios com pessoas (SC-5929) não se cumprem na implementação.

## Constituição

Nenhum conflito. O ponto que pediu atenção é o princípio III: o aviso de quem saiu e o histórico por Perfil passam a mostrar mais
do que hoje. Os dois são recortados pela designação, com teste próprio.
