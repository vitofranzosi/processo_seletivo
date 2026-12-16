# Tarefas — Publicação do resultado da Etapa de Avaliação

## Preparação e fundação

- [x] T001 Implementar a declaração normativa e migração aditiva em `backend/processo_seletivo/editais/models/etapas.py`, `editais/application/draft.py` e `publicacoes/application/publish_edital.py`, com validação e compatibilidade histórica (FR-8700, FR-8701).
- [x] T002 Criar cadeia, linhas e documento da divulgação própria em `backend/processo_seletivo/divulgacao/models.py`, com migração, gatilhos e provisionamento em `backend/processo_seletivo/seguranca/papeis.py` (FR-8709).

## História 1 — Compor e convocar

- [x] T003 [US1] Oferecer Sim e Não na composição, expor a previsão na revisão e no Edital e validar Cronograma e Retificação em `backend/processo_seletivo/interface/forms.py` e `backend/processo_seletivo/editais/domain/validation.py` (FR-8700, FR-8701).
- [x] T004 [US1] Expor a relação congelada dos convocados na página pública com a orientação e projeção mínima, integrando `backend/processo_seletivo/agendamento/application/publicar.py` ao portal (FR-8702, FR-8710).

## História 2 — Publicar a preliminar e abrir o recurso

- [x] T005 [US2] Projetar e confirmar a preliminar com recorte de convocados, validação da prévia, PDF/A e trilha em `backend/processo_seletivo/divulgacao/application/` (FR-8703, FR-8704, FR-8709, FR-8710).
- [x] T006 [US2] Expor a confirmação na gestão, o ato público e seu histórico em `backend/processo_seletivo/interface/` e `backend/processo_seletivo/portal/` (FR-8703, FR-8709).
- [x] T007 [US2] Ancorar a janela, visibilidade e protocolo da contestação na linha publicada em `backend/processo_seletivo/recursos/application/interpor.py` e `backend/processo_seletivo/portal/views.py` (FR-8705).

## História 3 — Comunicar e publicar a definitiva

- [x] T008 [US3] Expor a decisão individual no portal e aferir julgamentos e reavaliações pendentes em `backend/processo_seletivo/recursos/application/selectors.py` e `backend/processo_seletivo/portal/` (FR-8706, FR-8707).
- [x] T009 [US3] Publicar a definitiva completa e sucessão motivada com histórico pela gestão em `backend/processo_seletivo/divulgacao/application/` e `backend/processo_seletivo/interface/` (FR-8707, FR-8709).
- [x] T010 [US3] Usar a definitiva nos atos dependentes em `backend/processo_seletivo/classificacao/application/calculo.py`, `backend/processo_seletivo/divulgacao/domain/publicabilidade.py` e `backend/processo_seletivo/convocacao/application/convocar.py`, incluindo convocação em lote (FR-8708).

## Verificação e convergência

- [x] T011 Cobrir configuração, publicação, proteção do histórico, autorização, concorrência e regressão nos recortes legados em `backend/tests/` (SC-3020, SC-3021, SC-3022, SC-3025).
- [x] T012 Demonstrar o fluxo completo de duas Etapas, retorno à reserva e consumo da definitiva conforme `specs/185-publicacao-do-resultado-da-etapa/quickstart.md` (SC-3023, SC-3024).
- [ ] T013 Executar lint, checks e suíte PostgreSQL pelo `backend/Makefile` e confrontar a entrega com todos os requisitos.

Os fundamentos precedem as três histórias. A convocação publicada é a referência da preliminar,
e a preliminar abre o prazo da fase que precede a definitiva. A verificação final depende da
integração das três histórias.

## Convergência

- [x] T014 Mostrar os vínculos do Cronograma na revisão e no documento do Edital e identificar a convocação de origem e o prazo na prévia em `backend/processo_seletivo/interface/revisao.py`, `backend/processo_seletivo/publicacoes/infrastructure/` e `backend/processo_seletivo/interface/templates/interface/resultados_da_etapa.html` (FR-8701, FR-8709).
- [x] T015 Conferir a definitiva quando o marco usa sorteio cuja Etapa de habilitação lê o desfecho da verificação, preservando a referência da ordem em `backend/processo_seletivo/sorteios/application/relacao.py` e `backend/processo_seletivo/sorteios/application/sorteio.py` (FR-8708).

## Verificação local de 26/11/2026

*Superada.* O registro abaixo é o estado da primeira versão do PR; a suíte inteira passou depois
das correções de 11/12/2026, como dizem a T024 e as tarefas seguintes.

- PostgreSQL isolado, quatro workers: 780 testes passaram nos componentes afetados, incluindo
  a jornada da verificação e as regressões de divulgação, classificação, sorteio e recursos.
- PostgreSQL isolado, verificação de privilégios: quatro testes passaram para as duas novas
  tabelas append-only.
- O Ruff passou nos arquivos alterados e o check do Django passou. A verificação global
  continua aberta. O lint e a conferência de migrações sinalizaram pendências que abrangem
  modelos de Processo, Comissão e Perfil fora das alterações da Spec 185. A suíte global
  apresentou falhas e foi interrompida antes do fim. A reprodução em série parou na
  distribuição de avaliações de uma agenda datada em 23/11, com 707 testes aprovados
  e 15 pulados até a primeira falha.

## Revisão de 11/12/2026 — regime da publicação própria

- [x] T016 Atualizar spec, pesquisa, modelo de dados, plano, contrato e roteiro com a FR-8711 a FR-8714, o SC-3026, o SC-3027 e as decisões D-001 a D-005.
- [x] T017 Marcar o Evento com a Etapa e o papel, retirar `cronograma_do_resultado` da Etapa e criar a migração `editais/0036` (FR-8711, FR-8714).
- [x] T018 Ler o mapa de papéis dos Eventos em um só lugar e trocar os leitores do campo antigo: conferência da publicação, revisão, documento e prazo de recurso (FR-8701, FR-8711).
- [x] T019 Recusar na gravação marca órfã, papel repetido e Etapa com Sim sem os quatro Eventos; publicar `stageResult` no Evento marcado (FR-8711, FR-8712).
- [x] T020 Mostrar a opção só na Etapa admitida, descartar a declaração fora do recorte e criar, atualizar e remover os Eventos vinculados ao gravar as Etapas em `interface/forms.py` e `interface/views.py` (FR-8700, FR-8711, FR-8712).
- [x] T021 Preservar a marca no passo do Cronograma e não oferecer a remoção isolada do Evento vinculado (FR-8712).
- [x] T022 Recusar a Retificação que muda o regime com ato dependente, na gravação e na publicação, e criar ou remover os Eventos vinculados quando a mudança é admitida (FR-8713).
- [x] T023 Cobrir admissão, marcas, Eventos criados e preservados, atos dependentes e Editais existentes em `backend/tests/` (SC-3026, SC-3027, FR-8714).
- [x] T024 Executar lint, check, a suíte afetada em PostgreSQL e o guardião das citações. Em 11/12/2026, a suíte inteira contra PostgreSQL, 4 workers: 22628 passando, 32 pulados, sem falha.
- [x] T025 Corrigir as 61 falhas que o CI do PR #598 acusou em 11/12/2026: a Retificação emitia alteração da declaração em toda Etapa do acervo (resolvido pelo degrau 28, que eleva a ausência a `false`), os quatro vínculos retificáveis sem tela nem forma publicada, as contagens de migrações e de tabelas append-only, o inventário dos leitores da consequência, o peso dos botões da prévia e o orçamento de consultas do resultado da Etapa (FR-8714).
- [x] T026 Levar o vínculo para a Etapa do destino no reaproveitamento de Edital e elevar o Evento inteiro acrescentado por Retificação, para que o cliente que não conhece `stageResult` continue publicando (FR-8714).
- [x] T027 Corrigir os achados da revisão de código de 11/12/2026: a `0036` converte os vínculos antes de retirar o JSON (D-005); a ocupação lê a definitiva pendente ou desatualizada como causa de obsolescência, e não como erro (FR-8708); o prazo de recurso gravado na peça e mostrado no portal abre no início do período publicado, ou na publicação atrasada (FR-8705); a sucessora relê a agenda vigente e alcança quem foi convocado depois da preliminar (FR-8707); a recusa do Cronograma reexibe o vínculo sem lixeira e a descrição composta acompanha o nome da Etapa (FR-8712).
- [x] T028 Levar a publicação própria ao mapa do Edital: a Etapa esperada pela declaração e as providências de publicar a preliminar e a definitiva para quem publica, pela mesma recusa da tela (FR-8715, SC-3028, D-006).
- [x] T029 Corrigir os ajustes menores do teste pela tela de 11/12/2026: a Retificação só oferece a publicação própria na Etapa admitida ou que já a declara, e a conferência já recusa a mudança de regime com ato dependente (FR-8700, FR-8713); o documento oficial da preliminar diz o período inteiro do recurso, a recusa da definitiva diz até quando esperar e a peça chegada antes da abertura deixa de se dizer "dentro do prazo" (FR-8705); o titular vê, antes da definitiva, a correção que o recurso deferiu, e o resultado corrigido diz que quem fixou o sentido foi a decisão (FR-8706); a página pública da convocação tem o nome do link, e a tela de publicação mantém o nome da Etapa na recusa e flexiona "inscrição". O "Nada por enquanto" antes do recurso fica como está: é decisão registrada no modelo do acompanhamento (auditoria de 13/09).
- [x] T030 Fechar o que a análise do PR #598 deixou sem teste: a publicação sem o papel e por outra unidade, a correção da preliminar com motivo obrigatório, duas confirmações simultâneas e a relação do sorteio que espera a definitiva (FR-8707, FR-8708, FR-8709), em `backend/tests/integration/divulgacao/test_garantias_da_publicacao_da_etapa.py`; e os restos da integração: as sementes `183` dos testes, a T010 que citava `emissao.py` e a página pública que respondia 500 a conteúdo inesperado.
- [x] T031 Cobrir de ponta a ponta os dois comandos que a T030 deixou só pela função comum (FR-8708): a emissão da ordem PPI, recusada com a preliminar publicada e sem a definitiva; e a convocação em lote, recusada quando a definitiva que a ordem citou foi corrigida — em `backend/tests/integration/divulgacao/test_garantias_da_publicacao_da_etapa.py`.
- [x] T032 Registrar a decisão de 11/12/2026 sobre a lista pública da Etapa (D-007): o desfecho de cada protocolo, inclusive os negativos, continua publicado, e a avaliação de LGPD fica com a instituição.
- [x] T033 Ler o prazo de recurso da Etapa pela primeira preliminar que publicou o resultado da inscrição (FR-8716, D-008).
- [x] T034 Dizer no documento, na página pública e na prévia da preliminar corrigida a quem o prazo de recurso se aplica (FR-8716, D-008).
- [x] T035 Ajustes da revisão pela tela de 11/12/2026, no desktop e a 375 px (FR-8712): o Evento da Etapa não oferece os Eventos da publicação própria; na Retificação, o Evento vinculado nomeia a Etapa e não se remove sozinho; o protocolo não se parte nas listas da Etapa; o término do recurso é "obrigatório".

## Revisão de 16/12/2026 — quem escolhe o Evento

Clarificação dispensada: as seis perguntas da auditoria (P-1 a P-6) foram respondidas pelo usuário
antes da revisão, e a investigação do P-2 não encontrou caso que pedisse ampliar o domínio (D-012).

### Artefatos

- [x] T036 Registrar a revisão (e corrigir os achados F1, F2, F3 e C1 do `/speckit-analyze`) na spec (FR-8700, FR-8711 a FR-8713, FR-8717 a FR-8721, SC-3026, SC-3029 a SC-3031), na pesquisa (D-009 a D-016), no plano, no modelo de dados, no contrato e no roteiro, e trazer a auditoria para `doc/`.

### Domínio

- [x] T037 Dividir a conferência da publicação própria em gravação e publicação, e recusar a marca no período de inscrições e no Evento de execução de uma Etapa, em `editais/domain/etapas.py` (FR-8711, FR-8717, D-015, D-016).
- [x] T038 Nomear o par fora de ordem na conferência da ordem, em `editais/domain/validation.py` (FR-8717).

### Composição

- [x] T039 Ler a escolha de cada papel e gravar adotando, criando na posição da data e desvinculando, com as recusas ao lado do seletor, em `interface/forms.py` e `interface/views.py` (FR-8711, FR-8712, FR-8719, FR-8721, D-009, D-010, D-014).
- [x] T040 Montar as opções de cada papel (ordem cronológica, exclusões) para o cartão gravado, reexibido e acrescentado, e anunciar os Eventos desvinculados depois de gravar (FR-8711, FR-8712, FR-8720, D-016).
- [x] T041 Recusar no passo Cronograma a remoção do Evento associado e ajustar a frase do cartão do Evento (FR-8712, D-010).
- [x] T042 Redesenhar o bloco do cartão: rótulo, seletores compactos, grupo "Recursos administrativos" com a orientação, "Novo Evento" por `:has()`, avisos ao lado, "Salvar e editar o cronograma", aviso do Não com Eventos associados, folhas e acessibilidade, em `_etapa.html`, `_papel_da_publicacao_propria.html` e nas folhas (FR-8700, FR-8717, FR-8718, D-011).

### Retificação

- [x] T043 Oferecer adotar, criar, trocar e desligar na linha "Publicações próprias da etapa", com o mesmo parcial, e desvincular em vez de remover, em `interface/retificacao.py`, nas views e nos templates (FR-8713, D-013).
- [x] T044 Tornar a marca endereçável e conferida em outro lugar, e estender a guarda da FR-8713 ao mapa de papéis, em `publicacoes/domain/colecoes.py` e `publicacoes/application/retificacoes.py` (FR-8713, SC-3031, D-013).

### Verificação

- [x] T045 Atualizar e acrescentar os testes de domínio, da tela, da Retificação, da regularização de um rascunho duplicado e da jornada das capturas (7 Eventos terminam 7), em `backend/tests/` (FR-8720, SC-3026, SC-3029, SC-3031).
- [x] T046 Executar lint, check, o diretório tocado e, no fim, a suíte inteira contra PostgreSQL. Em 16/12/2026, 4 workers: 23412 passando, 25 pulados e 5 falhas, todas da mesma causa — a constante `NOVO_EVENTO` da Retificação sobrescrita pela escolha de "Novo Evento" —, corrigida e reverificada nos diretórios `tests/interface`, `tests/unit/interface`, `tests/integration/interface` e `tests/unit/editais` (8592 passando).
- [x] T047 Validar no navegador a jornada principal e as complementares, com capturas antes e depois a 1280 px e a 375 px (SC-3030). O bloco da publicação própria foi de 661 px a 358 px a 1280 px; o caso de referência termina com 7 Eventos. Achados corrigidos na validação: o aviso da ordem espremido na coluna do Sim/Não e o artigo do resumo da Retificação.
