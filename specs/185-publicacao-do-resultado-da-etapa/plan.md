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
| III. Segurança | Escopo da unidade, permissão do ato, signatário, acesso individual restrito e trilha. A lista pública traz o desfecho por protocolo, inclusive os negativos, por decisão (D-007); a avaliação de LGPD dessa publicação é da instituição. |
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

## Revisão de 11/12/2026 — regime da publicação própria

[Decisões D-001 a D-005](research.md). A revisão troca o campo JSON da Etapa pela marca no
Evento e mantém o resto do desenho.

| Princípio | Aplicação na revisão |
|---|---|
| I. Domínio | O vínculo Etapa–Evento passa a ser relação com integridade referencial e constraint de unicidade, e deixa de ser lista de identificadores num JSON. |
| II. Imutabilidade | Nenhum conteúdo publicado é reescrito. Mudar o regime depois de ato dependente é recusado, para que regra atual não substitua a que regeu o ato. |
| III. Segurança | Sem mudança de autorização: a composição exige `edital:elaborar`, a Retificação segue as permissões dela. |
| IV. Consistência | Uma regra de admissão (`etapas.admite_publicacao_propria`) usada pela tela, pela gravação e pela publicação. A recusa por ato dependente roda na gravação e na publicação da Retificação. |
| V. Rastreabilidade | Testes de domínio para admissão, marcas e atos dependentes; testes da tela para os eventos criados e preservados. |
| VI. Jornada | O elaborador compõe pela gestão sem escolher Evento à mão; a Retificação é demonstrável pela tela. |

Módulos tocados: `editais` (modelo, migração `0036`, domínio, rascunho, API), `publicacoes`
(snapshot, Retificação, documento), `interface` (cartão da Etapa, Cronograma, Retificação,
revisão) e `divulgacao` (leitura do período de recurso).

## Revisão de 16/12/2026 — quem escolhe o Evento

[Decisões D-009 a D-016](research.md). A revisão troca **quem escolhe** o Evento de cada papel e
mantém onde o vínculo mora (D-001). Zero migrações, zero degraus do conteúdo canônico: a marca
`stageResult`, as duas constraints e a forma publicada não mudam.

| Princípio | Aplicação na revisão |
|---|---|
| I. Domínio | A associação continua a marca da Etapa e do papel no Evento. Um Evento, uma função estrutural: período de inscrições, execução de Etapa ou papel de publicação própria, conferido no conteúdo. |
| II. Imutabilidade | Nada se exclui por consequência: desvincular mantém o Evento. Editais publicados não se reescrevem; na Retificação, a posição dos Eventos publicados não muda (o criado entra no fim, porque `schedule/order` não se retifica). |
| III. Segurança | Sem mudança de autorização: `edital:elaborar` na composição, as permissões da Retificação nela. A escolha da tela é conferida no servidor, e o POST forjado é recusado como o da tela. |
| IV. Consistência | Uma conferência, duas severidades (D-015): a gravação recusa a incoerência, a publicação recusa também a falta. A guarda da FR-8713 compara o mapa de papéis, e não só a declaração. Gravações simultâneas seguem a revisão do Edital. |
| V. Rastreabilidade | Testes de domínio para as exclusões e a severidade; testes da tela para adotar, criar, trocar, desligar, remover, recusar e reexibir; testes da Retificação para as mesmas escolhas; o caso das capturas como jornada (7 Eventos terminam 7). |
| VI. Jornada | O elaborador compõe pelo cartão sem redigitar data; a jornada inteira, da composição à definitiva, é validada pelo navegador. |

### Desenho

**Domínio** (`editais/domain/etapas.py`, `editais/domain/validation.py`)

- `problemas_da_publicacao_propria(stages, schedule, *, exigir_todos_os_papeis=True)`. A gravação
  do rascunho (`validate_stages`) chama com `False`; a publicação, com `True`. A conferência ganha
  duas recusas estruturais: Evento associado que é o período de inscrições, e Evento associado que é
  o Evento de execução de alguma Etapa. A mensagem do papel que falta passa a pedir a escolha, e não
  o início.
- `_cronograma_do_resultado_da_etapa` mantém a primeira frase e acrescenta o primeiro par fora de
  ordem, com as datas.

**Composição** (`interface/forms.py`, `interface/views.py`, `_etapa.html`, folhas)

- Cada papel envia `etapa-<i>-resultado-<PAPEL>-evento` — vazio, a identidade de um Evento ou
  `novo` — e, para `novo`, o início e o término, com os nomes de antes.
- `com_eventos_da_publicacao_propria` passa a: tirar todas as marcas, remarcar os Eventos escolhidos,
  criar os novos na posição da data (D-014) e devolver também os Eventos desvinculados. Recusa, com
  âncora no papel: Evento inexistente, Evento escolhido duas vezes, `novo` sem início — o término do
  recurso, novo ou adotado, é da conferência da ordem. A descrição composta só acompanha o nome da Etapa quando é exatamente a que o GPS
  compôs com o nome anterior.
- `opcoes_dos_papeis` monta, para cada papel, os Eventos oferecidos (D-016) em ordem cronológica,
  com o rótulo `tipo · início[ a fim] — descrição`; o mesmo para o cartão gravado, o reexibido e o
  acrescentado.
- O passo Cronograma recusa a remoção do Evento associado (D-010). A etapa Etapas guarda na sessão os
  Eventos desvinculados e os anuncia depois de gravar, com o caminho até o Cronograma.
- O cartão: **Publicações próprias da etapa** (Sim/Não); com Sim, uma grade de papel × Evento —
  convocação, resultado preliminar, o grupo **Recursos administrativos** com o prazo e a orientação
  (D-011), resultado definitivo —; a linha "Novo Evento" aparece por `:has()`; o aviso do papel que
  falta e o da ordem ao lado, lidos das pendências da conferência (que deixam o bloco do topo); o
  botão **Salvar e editar o cronograma** é um `destino=cronograma` do próprio formulário. Com Eventos
  associados, o Não mostra, antes de gravar, o que acontece com eles; a troca e a remoção da Etapa
  são anunciadas depois de gravar — o rascunho não é ato irreversível, e a marca se refaz no cartão.

**Retificação** (`interface/retificacao.py`, `publicacoes/domain/colecoes.py`,
`publicacoes/application/retificacoes.py`, `_retificacao_periodos_do_resultado.html`)

- A linha "Publicações próprias da etapa" escolhe a Etapa admitida (com ou sem Eventos) e, por papel,
  um Evento vigente ou `novo` com as datas. Vazio mantém o atual.
- Adotar: `REPLACE /schedule/id=…/stageResult`; criar: `ADD` do Evento inteiro, no fim; trocar ou
  desligar: `REPLACE … stageResult` para `null`. O caminho entra em `RECUSADOS_EM_OUTRO_LUGAR`, como
  o `scheduleEventId` da Etapa: o contrato continua "derivado", e a coerência é a da publicação.
- A guarda da FR-8713 compara também `{papel: Evento}` de cada Etapa.
- O papel de cada linha usa o mesmo parcial do cartão da composição.

**Ordem do Cronograma.** Composição: posição da data (D-014). Retificação: fim, como todo Evento
acrescentado. PDF, portal, revisão e compositor continuam lendo a posição.

### O que não muda

Convocação, avaliação, consolidação, recurso e divulgação; a leitura do prazo de recurso pelo Evento
`RECURSO`; reaproveitamento, biblioteca de modelos (188) e importação (183), que já levam a marca
remapeada (a importação não traz publicação própria, e não há exportação de configuração); forma
canônica; trilha (a gravação do passo continua um `replace_draft`).

### Riscos

| Risco | Tratamento |
|---|---|
| O rascunho com papel vazio chegar a um leitor que espera os quatro | Os leitores operacionais leem só o conteúdo publicado, que a conferência exige completo; os de rascunho (`vinculos_do_resultado`, a ordem) já toleravam a falta. |
| Escolher o Evento errado | O rótulo traz a data; a ordem errada é aviso no cartão e impeditivo na publicação. |
| Teste que dependia de "Não remove" e de "o GPS cria" | Os casos invertem conforme a D-010 e a D-009 (T040). |
