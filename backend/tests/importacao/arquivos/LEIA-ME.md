# Arquivos de regressão da importação (183)

Cinco arquivos de configuração de Editais reais do Cefor/Ifes, produzidos na prova de conceito de
10/12/2026 (`doc/poc-importacao-estruturada-2026-12-10.md`) por uma skill experimental a partir do
PDF publicado de cada um. Os nomes seguem o número do Edital na amostra da prova: `e76`, `e77`,
`e28`, `e14` e `e173`.

**Os PDFs não estão no repositório**, e não entram: são a fonte que a skill leu, e a suíte não lê
PDF — o GPS não extrai nada nem depende de IA (FR-8556). O que se prende aqui é o arquivo, que é a entrada do GPS.

**A conversão para o contrato 1 mudou forma, e não conteúdo.** A prova usou uma versão anterior do
formato; para que os arquivos servissem de regressão do contrato publicado, cada mudança foi feita
por script e está listada em [`../conversao.json`](../conversao.json). São de dois tipos:

- a `identificacao.descricao`, que o contrato 1 não tem, foi retirada;
- o caráter da Etapa (`eliminatoria`, `classificatoria`) que a versão anterior preenchia com
  `false` quando o edital **não dizia** virou `ausente` — exatamente a confusão entre ausência e
  negativa que a `183` existe para não cometer (D-007). Esses viram decisão na conferência.

Nenhuma quantidade, data, hora, percentual, critério ou texto foi tocado. As contagens que os
testes esperam (`test_importacao.py`) são as do arquivo depois da conversão, e as divergências da
fonte — datas trocadas, remissões a itens inexistentes — continuam lá de propósito, como
pendências escritas por quem fez o arquivo.
