# Plano de implementação — Publicação do resultado da Etapa de Avaliação

**Branch** `185-publicacao-do-resultado-da-etapa` · **Data** 2026-11-26 · [Especificação](spec.md)

## Resumo

Publicar a convocação e os resultados da verificação por Etapa. Reaproveitar a agenda, a
consolidação e o julgamento existentes. Criar uma cadeia de divulgação por Edital e Etapa, com
a preliminar como origem do recurso e a definitiva como referência dos atos dependentes.

## Contexto técnico

Monólito Django 5.2, Python 3.13 e PostgreSQL. Interface de gestão e portal em templates Django,
com testes pytest e pytest-django. A projeção abrange somente os convocados da Etapa, consulta
resultados em lote e prepara o documento com a composição PDF/A do projeto. Os atos históricos
são lidos a partir do conteúdo congelado. [Decisões de pesquisa](research.md)

## Verificação constitucional

| Princípio | Aplicação no desenho |
|---|---|
| I. Domínio | Etapa, agenda da verificação, resultado consolidado, publicação e classificação conservam suas identidades. |
| II. Imutabilidade | Atos ancorados na versão do Edital, com documento imutável e sucessão explícita. Migrações aditivas. |
| III. Segurança | Escopo da unidade, permissão do ato, signatário, acesso individual restrito, trilha e lista pública minimizada. |
| IV. Consistência | Prévia validada sob trava, idempotência e bloqueio dos atos dependentes enquanto a definitiva estiver pendente. |
| V. Rastreabilidade | Verificar cenários de domínio, integração, autorização, concorrência e consulta histórica em PostgreSQL. |
| VI. Jornada | Demonstrar composição, convocação, preliminar, recurso, definitiva e consumo pela classificação ou convocação. |

O desenho das fases de pesquisa e contratos atende aos seis princípios. A aprovação do plano
antecede a implementação substancial, conforme o fluxo constitucional.

## Estrutura do projeto

- `editais`, `publicacoes` e `interface` compõem, validam e mostram a declaração normativa.
- `agendamento` fornece a convocação e sua relação congelada. `resultados` fornece os desfechos.
- `divulgacao` projeta, confirma e arquiva os resultados próprios da Etapa.
- `recursos` e `portal` usam a preliminar para admissibilidade, prazo e consulta individual.
- `classificacao` e `convocacao` usam a definitiva nos recortes dependentes.
- `seguranca` provisiona as tabelas append-only. `backend/tests` cobre o fluxo e as invariantes.

## Ordem de entrega proposta

1. Composição e leitura histórica da regra, Cronograma e convocação publicada.
2. Cadeia de publicação, prévia, resultado preliminar e página pública.
3. Vínculo recursal, decisão individual e definitiva.
4. Consumo da definitiva, sucessão, testes de concorrência e jornada integrada.

[Modelo de dados](data-model.md) · [Contrato da jornada](contracts/jornada.md) · [Roteiro de validação](quickstart.md)
