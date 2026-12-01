# Tasks: Tratamento institucional de CPF coincidente

**Input**: Design documents from `/specs/182-cpf-coincidente-comissao/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/`,
`quickstart.md`

**Tests**: obrigatórios pela spec. Cada fase escreve os testes antes do código e usa PostgreSQL para
concorrência, imutabilidade e privilégios.

**Organization**: tarefas agrupadas por história para manter jornadas verificáveis. Nenhum
incremento habilita a regra em produção; a validação final termina no ambiente local.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: pode avançar em paralelo por não compartilhar arquivos nem depender de tarefa incompleta
- **[Story]**: história da spec atendida

## Phase 1: Setup e estrutura compartilhada

**Purpose**: registrar o novo módulo sem mudar comportamento de Editais existentes.

- [X] T001 Criar o app Django `coincidencias` e registrá-lo em `backend/processo_seletivo/coincidencias/apps.py`, `backend/processo_seletivo/coincidencias/__init__.py` e `backend/config/settings/base.py`
- [X] T002 [P] Criar builders e fixtures sintéticas da feature em `backend/tests/builders/coincidencias.py` e `backend/tests/conftest.py`
- [X] T003 [P] Criar o catálogo de URLs vazio e namespaces da feature em `backend/processo_seletivo/coincidencias/urls.py`, `backend/processo_seletivo/portal/urls.py` e `backend/processo_seletivo/interface/urls.py`
- [X] T004 Verificar `.gitignore` e `.dockerignore` existentes para Python, arquivos privados, `.env` e evidências locais, alterando-os somente se faltar padrão crítico

---

## Phase 2: Fundação normativa, dados e segurança

**Purpose**: criar a regra publicada, os atos e a porta de domínio que bloqueiam todas as histórias.

**CRITICAL**: nenhuma jornada começa antes desta fase.

### Testes da fundação

- [X] T005 [P] Escrever testes do schema canônico 26, elevação e mutabilidade em `backend/tests/contract/test_elevacao_degrau_26.py` e `backend/tests/unit/editais/test_regra_de_cpf_coincidente.py`
- [X] T006 [P] Escrever testes das entidades, constraints e guardas append-only em `backend/tests/unit/coincidencias/test_modelos.py` e `backend/tests/unit/coincidencias/test_append_only.py`
- [X] T007 [P] Escrever testes PostgreSQL de triggers e privilégios das tabelas append-only em `backend/tests/integration/coincidencias/test_imutabilidade_e_privilegios.py`
- [X] T008 [P] Escrever testes da função pura de grupos, ordem por Perfil e teto total em `backend/tests/unit/coincidencias/test_efeitos.py`
- [X] T009 [P] Escrever testes da matriz de autorização por papel, Processo, Edital e Perfis em `backend/tests/authorization/test_coincidencias.py`

### Implementação da fundação

- [X] T010 Reutilizar o CPF normalizado e a data de nascimento já congelados pela feature 180 e adicionar somente a finalidade estruturada do documento em `backend/processo_seletivo/editais/models/documentos.py` e migration `0033`
- [X] T011 Implementar `RegraDeCpfCoincidente`, `CasoDeCpfCoincidente` e os nove atos do agregado em `backend/processo_seletivo/coincidencias/models.py` e `backend/processo_seletivo/coincidencias/migrations/0001_initial.py`
- [X] T012 Registrar as nove tabelas em `backend/processo_seletivo/seguranca/papeis.py` e proteger update/delete por trigger e privilégio na migration `backend/processo_seletivo/coincidencias/migrations/0001_initial.py`
- [X] T013 Implementar estados derivados, agrupamento e cálculo determinístico dos efeitos em `backend/processo_seletivo/coincidencias/domain/estados.py` e `backend/processo_seletivo/coincidencias/domain/efeitos.py`
- [X] T014 Implementar capacidades de análise, decisão e revisão com escopo integral de Perfis em `backend/processo_seletivo/coincidencias/domain/autorizacao.py` e `backend/processo_seletivo/comissoes/domain/autorizacao.py`
- [X] T015 Elevar o schema para 26 e publicar `coincidentCpfRule` e `identityEvidenceKind` em `backend/processo_seletivo/shared/canonical.py`, `backend/processo_seletivo/publicacoes/domain/elevacao.py` e `backend/processo_seletivo/publicacoes/application/publish_edital.py`
- [X] T016 Implementar validações, matriz de Retificação, apresentação em PDF e reaproveitamento da regra em `backend/processo_seletivo/editais/domain/validation.py`, `backend/processo_seletivo/editais/domain/mutabilidade.py`, `backend/processo_seletivo/publicacoes/infrastructure/pdf.py` e `backend/processo_seletivo/editais/application/reaproveitamento.py`
- [X] T017 Implementar `aferir`, `exigir_estavel`, assinatura e filtro de inscrições efetivas em `backend/processo_seletivo/coincidencias/application/participacao.py`

**Checkpoint**: Edital sem regra permanece idêntico; Edital novo consegue publicar regra coerente e o
domínio calcula efeitos sem ainda expor jornadas.

---

## Phase 3: User Story 1 — Envio aceito e evidência do candidato (Priority: P1) — MVP

**Goal**: aceitar todo envio, abrir caso concorrente e permitir evidência privada sem revelar outra
identidade.

**Independent Test**: duas identidades enviam simultaneamente o mesmo CPF; ambas recebem protocolo,
há um caso e uma solicitação por identidade sem evidência, com acesso isolado no portal.

### Testes da US1

- [X] T018 [P] [US1] Executar como regressão os testes existentes da coleta e do congelamento de `data_nascimento` em `backend/tests/integration/identidade/test_nascimento_no_nucleo.py`, `backend/tests/unit/identidade/test_data_de_nascimento.py` e `backend/tests/integration/inscricoes/test_envio_sem_data.py`, sem recriar campo ou jornada
- [X] T019 [P] [US1] Escrever testes PostgreSQL da submissão simultânea, caso único e não bloqueio por CPF em `backend/tests/integration/coincidencias/test_deteccao_concorrente.py`
- [X] T020 [P] [US1] Escrever testes de reaproveitamento de documento e solicitação condicional em `backend/tests/integration/coincidencias/test_solicitacao_de_evidencia.py`
- [X] T021 [P] [US1] Escrever testes de upload, idempotência, sucessão, hash e conteúdo inválido em `backend/tests/portal/test_evidencia_de_identificacao.py`
- [X] T022 [P] [US1] Escrever testes IDOR do portal e da entrega privada em `backend/tests/authorization/test_evidencia_do_candidato.py`

### Implementação da US1

- [X] T023 [US1] Preservar a coleta obrigatória de `data_nascimento` já existente após o código e seu congelamento na submissão, integrando a coincidência em `backend/processo_seletivo/inscricoes/application/submissao.py` sem criar coleta condicional ou campo alternativo
- [X] T024 [US1] Implementar bloqueio compartilhado do Processo, advisory lock por Edital+CPF, abertura idempotente do caso e solicitações na submissão em `backend/processo_seletivo/inscricoes/application/submissao.py` e `backend/processo_seletivo/coincidencias/application/casos.py`
- [X] T025 [US1] Classificar e localizar documento submetido reaproveitável sem duplicar bytes em `backend/processo_seletivo/coincidencias/application/evidencias.py` e `backend/processo_seletivo/editais/domain/documentos.py`
- [X] T026 [US1] Implementar armazenamento, validação PDF, sucessão e entrega privada da evidência em `backend/processo_seletivo/coincidencias/storage.py`, `backend/processo_seletivo/coincidencias/application/evidencias.py` e `backend/processo_seletivo/coincidencias/interface/arquivos.py`
- [X] T027 [US1] Implementar confirmação de envio e ação em “Minhas inscrições” sem enumeração em `backend/processo_seletivo/portal/views.py`, `backend/processo_seletivo/portal/templates/portal/` e `backend/processo_seletivo/portal/urls.py`
- [X] T028 [US1] Implementar formulário acessível de evidência e estilos CSP-safe em `backend/processo_seletivo/portal/forms.py`, `backend/processo_seletivo/portal/templates/portal/identificacao.html` e `backend/processo_seletivo/portal/static/portal/portal.css`

**Checkpoint**: US1 testável localmente, sem depender de decisão da comissão.

---

## Phase 4: User Story 2 — Comissão instrui e decide cedo (Priority: P1)

**Goal**: oferecer fila, evidências, consulta manual, manifestação, prévia e decisão completa.

**Independent Test**: caso com três identidades, origens distintas de evidência e uma sem resposta é
decidido sob escopo correto; a prévia e a trilha permanecem reproduzíveis.

### Testes da US2

- [X] T029 [P] [US2] Escrever testes da fila paginada, filtros e orçamento fixo de consultas em `backend/tests/interface/coincidencias/test_fila.py`
- [X] T030 [P] [US2] Escrever testes de detalhe, consulta manual e registro de manifestação em `backend/tests/interface/coincidencias/test_instrucao.py`
- [X] T031 [P] [US2] Escrever testes da decisão com três identidades, grupos e situações de CPF em `backend/tests/integration/coincidencias/test_decisao.py`
- [X] T032 [P] [US2] Escrever testes PostgreSQL de prévia obsoleta, repetição e confirmação concorrente em `backend/tests/integration/coincidencias/test_concorrencia_da_decisao.py`
- [X] T033 [P] [US2] Escrever testes negativos por capacidade, escopo e arquivo em `backend/tests/authorization/test_gestao_de_coincidencias.py`

### Implementação da US2

- [X] T034 [US2] Implementar selectors paginados sem N+1 e prioridade operacional em `backend/processo_seletivo/coincidencias/application/selectors.py`
- [X] T035 [US2] Implementar consulta cadastral manual, manifestação e complementação de evidência em `backend/processo_seletivo/coincidencias/application/instrucao.py`
- [X] T036 [US2] Implementar prévia e confirmação da decisão sob bloqueio, assinatura e versão normativa em `backend/processo_seletivo/coincidencias/application/decisao.py`
- [X] T037 [US2] Implementar fila e detalhe protegidos em `backend/processo_seletivo/coincidencias/interface/views.py`, `backend/processo_seletivo/coincidencias/urls.py` e templates `backend/processo_seletivo/interface/templates/interface/coincidencias/`
- [X] T038 [US2] Implementar formulários de consulta, manifestação, agrupamento e decisão em `backend/processo_seletivo/coincidencias/interface/forms.py`
- [X] T039 [US2] Implementar navegação, indicadores e folha CSP-safe carregada pelo bloco `estilo_da_pagina` em `backend/processo_seletivo/interface/templates/interface/coincidencias/` e `backend/processo_seletivo/interface/static/interface/telas/coincidencias.css`

**Checkpoint**: a comissão decide com ou sem documento novo; o sistema nunca conclui fraude ou
identidade automaticamente.

---

## Phase 5: User Story 3 — Gate único em todos os fluxos de vantagem (Priority: P1)

**Goal**: impedir participação duplicada em sorteio e em seleções sem sorteio, inclusive quando a
publicação de inscrições é omitida.

**Independent Test**: todos os consumidores recusam o mesmo caso pendente e, após decisão definitiva,
usam exatamente a mesma assinatura e conjunto efetivo.

### Testes da US3

- [X] T040 [P] [US3] Escrever teste contratual parametrizado da porta para todos os consumidores em `backend/tests/contract/test_participacao_efetiva.py`
- [X] T041 [P] [US3] Escrever testes de recebidas completas e situação substituída no preliminar/homologação em `backend/tests/integration/coincidencias/test_publicacao_das_inscricoes.py`
- [X] T042 [P] [US3] Escrever testes de habilitação e sorteio com gate, Perfil e teto em `backend/tests/integration/coincidencias/test_gate_do_sorteio.py`
- [X] T043 [P] [US3] Escrever testes de distribuição, avaliação e resultado em `backend/tests/integration/coincidencias/test_gate_da_avaliacao.py`
- [X] T044 [P] [US3] Escrever testes de classificação e recurso dependente do resultado em `backend/tests/integration/coincidencias/test_gate_da_classificacao.py`
- [X] T045 [P] [US3] Escrever testes de ocupação e convocação em `backend/tests/integration/coincidencias/test_gate_da_convocacao.py`
- [X] T046 [P] [US3] Escrever teste de corrida entre nova submissão e confirmação de ato em `backend/tests/integration/coincidencias/test_concorrencia_do_gate.py`

### Implementação da US3

- [X] T047 [US3] Adicionar situação substituída, assinatura e decisão à publicação das inscrições em `backend/processo_seletivo/divulgacao/models.py`, migration `backend/processo_seletivo/divulgacao/migrations/0006_cpf_coincidente.py` e `backend/processo_seletivo/divulgacao/application/inscricoes.py`
- [X] T048 [US3] Aplicar gate e participação efetiva na relação de habilitados e sorteio em `backend/processo_seletivo/sorteios/application/previa.py` e `backend/processo_seletivo/sorteios/application/relacao.py`
- [X] T049 [US3] Aplicar gate na distribuição e gravação de avaliação em `backend/processo_seletivo/avaliacoes/application/distribuicao.py` e `backend/processo_seletivo/avaliacoes/application/avaliacao.py`
- [X] T050 [US3] Aplicar gate em prontidão, ocorrência e consolidação de resultados em `backend/processo_seletivo/resultados/application/prontidao.py`, `backend/processo_seletivo/resultados/application/ocorrencia.py` e `backend/processo_seletivo/resultados/application/consolidacao.py`
- [X] T051 [US3] Aplicar gate ao cálculo/emissão da classificação e à interposição dependente em `backend/processo_seletivo/classificacao/application/calculo.py`, `backend/processo_seletivo/classificacao/application/emissao.py` e `backend/processo_seletivo/recursos/application/interpor.py`
- [X] T052 [US3] Aplicar gate à ocupação e convocação em `backend/processo_seletivo/ocupacao/application/emissao.py`, `backend/processo_seletivo/ocupacao/application/efeitos.py` e `backend/processo_seletivo/convocacao/application/convocar.py`
- [X] T053 [US3] Expor erro neutro, contagem autorizada e caminho da fila em `backend/processo_seletivo/coincidencias/application/participacao.py`, `backend/processo_seletivo/interface/erros.py` e `backend/processo_seletivo/coincidencias/interface/views.py`

**Checkpoint**: nenhuma cadeia especificada forma vantagem sem passar pela porta central.

---

## Phase 6: User Story 4 — Aviso, manifestação e revisão (Priority: P2)

**Goal**: comunicar sem PII, registrar falha e admitir revisão sem tornar e-mail credencial ou trava
indefinida.

**Independent Test**: um aviso falha, outro chega, há revisão tempestiva e decisão sucessora; o
portal continua sendo a fonte e a decisão anterior permanece íntegra.

### Testes da US4

- [X] T054 [P] [US4] Escrever testes dos textos neutros, redaction e ausência de anexo/token em `backend/tests/unit/avisos/test_coincidencia.py`
- [X] T055 [P] [US4] Escrever testes de despacho, falha, reenvio, vencimento e idempotência em `backend/tests/integration/coincidencias/test_avisos.py`
- [X] T056 [P] [US4] Escrever testes de manifestação e revisão tempestiva/ausente em `backend/tests/integration/coincidencias/test_revisao.py`
- [X] T057 [P] [US4] Escrever testes do efeito individual no portal sem dados alheios em `backend/tests/portal/test_decisao_de_cpf_coincidente.py`

### Implementação da US4

- [X] T058 [US4] Adicionar origem, evento e vínculo do caso ao aviso em `backend/processo_seletivo/avisos/models.py` e migration `backend/processo_seletivo/avisos/migrations/0005_origem_coincidencia.py`
- [X] T059 [US4] Preparar destinatários e mensagens neutras para solicitação, decisão e revisão em `backend/processo_seletivo/coincidencias/application/avisos.py`, usando o contrato existente de `Aviso`
- [X] T060 [US4] Reutilizar e testar a validade tardia e o despacho idempotente já centralizados em `backend/processo_seletivo/avisos/application/despacho.py` e no comando `despachar_avisos`, sem criar segundo despachante
- [X] T061 [US4] Implementar decisão sucessora, tempestividade e definitividade derivada em `backend/processo_seletivo/coincidencias/application/revisao.py` e `backend/processo_seletivo/coincidencias/domain/estados.py`
- [X] T062 [US4] Expor entrega dos avisos, registro de revisão e efeito próprio nas interfaces em `backend/processo_seletivo/coincidencias/interface/views.py` e templates da gestão/portal

**Checkpoint**: falha de correio é visível e recuperável, mas não impede decisão nem altera prazo
automaticamente.

---

## Phase 7: User Story 5 — História reproduzível e correções sucessoras (Priority: P2)

**Goal**: preservar atos antigos e impedir que revisão tardia deixe cadeias divergentes.

**Independent Test**: decisão, publicação e atos de vantagem são sucedidos após revisão tardia; bytes,
universos e decisões anteriores continuam reproduzíveis.

### Testes da US5

- [X] T063 [P] [US5] Escrever matriz de divergência e sucessores por cadeia em `backend/tests/integration/coincidencias/test_revisao_tardia.py`
- [X] T064 [P] [US5] Escrever testes de reprodução da publicação e decisões sucedidas em `backend/tests/integration/coincidencias/test_reproducao_historica.py`
- [X] T065 [P] [US5] Escrever testes do comando de retenção, dry-run, repetição e falha de storage em `backend/tests/integration/coincidencias/test_eliminacao_de_evidencias.py`

### Implementação da US5

- [X] T066 [US5] Implementar detecção de assinaturas divergentes e exigência de sucessor por cadeia em `backend/processo_seletivo/coincidencias/application/divergencias.py`
- [X] T067 [US5] Integrar divergência aos sucessores existentes em `backend/processo_seletivo/divulgacao/application/publicar.py`, `backend/processo_seletivo/sorteios/application/relacao.py`, `backend/processo_seletivo/resultados/application/consolidacao.py`, `backend/processo_seletivo/classificacao/application/calculo.py`, `backend/processo_seletivo/ocupacao/application/emissao.py` e `backend/processo_seletivo/convocacao/application/publicar.py`
- [X] T068 [US5] Implementar eliminação idempotente de bytes com dry-run e banco explícito em `backend/processo_seletivo/coincidencias/management/commands/eliminar_evidencias_de_cpf_coincidente.py`
- [X] T069 [US5] Preservar referência, hash e decisão depois da eliminação em `backend/processo_seletivo/coincidencias/application/evidencias.py` e `backend/processo_seletivo/coincidencias/models.py`

**Checkpoint**: correções nunca mutam inscrição, publicação ou decisão anterior.

---

## Phase 8: Segurança, desempenho e validação local

**Purpose**: fechar os riscos transversais antes do QA guiado com o usuário.

- [X] T070 [P] Criar testes de sentinelas de PII em logs, auditoria, erros e e-mails em `backend/tests/security/test_redacao_de_coincidencias.py`
- [X] T071 [P] Criar testes de CSRF, replay, sessão e cabeçalhos dos arquivos em `backend/tests/security/test_operacoes_de_coincidencia.py`
- [X] T072 [P] Criar teste de carga para 10.000 inscrições, 500 casos e fila de 50 sem N+1 em `backend/tests/performance/test_coincidencias.py`
- [X] T073 [P] Criar jornada Playwright candidato/comissão com evidência sintética em `backend/tests/navegador/test_jornada_de_cpf_coincidente.py`
- [X] T074 Atualizar documentação operacional e total de tabelas protegidas em `AGENTS.md` e `specs/182-cpf-coincidente-comissao/quickstart.md`
- [X] T075 Executar `make lint check` e os diretórios afetados com `make test-pg`, corrigindo toda regressão em arquivos da feature
- [X] T076 Executar a suíte PostgreSQL completa uma única vez, registrar resultado em `specs/182-cpf-coincidente-comissao/evidencias.md` e distinguir oscilações conhecidas de falhas de produto
- [X] T077 Executar revisão de segurança do diff, configurações, dependências, migrations e CI e registrar decisão P0–P3 em `specs/182-cpf-coincidente-comissao/seguranca.md`
- [ ] T078 Executar o roteiro local sem produção e preparar os checkpoints guiados em `specs/182-cpf-coincidente-comissao/validacao-guiada.md`
- [X] T079 [US2] Expor casos não definitivos em “Minhas atividades” da presidência e, sem presidência ativa, do Gestor em `backend/processo_seletivo/interface/atividades.py` e `backend/processo_seletivo/coincidencias/application/selectors.py`
- [X] T080 [US2] Acrescentar caminho autorizado da página do Edital para a fila em `backend/processo_seletivo/interface/centro_do_edital.py` e `backend/processo_seletivo/interface/templates/interface/centro_do_edital.html`
- [X] T081 [US2] Enviar aviso operacional neutro à presidência ou ao Gestor de contingência depois do commit em `backend/processo_seletivo/coincidencias/application/notificacoes.py`
- [X] T082 [P] [US2] Testar atribuição, navegação, autorização do Gestor e ausência de trava de publicação sem comissão em `backend/tests/interface/coincidencias/` e `backend/tests/integration/coincidencias/`
- [X] T083 [P] [US2] Testar destinatários, não duplicação, falha tolerada e ausência de PII do aviso operacional em `backend/tests/unit/coincidencias/`
- [X] T084 Atualizar a governança das situações de mensagem e o roteiro guiado, executar lint e testes PostgreSQL direcionados
- [X] T085 [US2] Corrigir achados do teste guiado na ficha: apresentar Perfil por código e nome, distinguir identidades homônimas pelo protocolo, usar vocabulário institucional no fallback do Gestor e expor os documentos de identificação reaproveitados para consulta e seleção na decisão
- [X] T086 [US2] Corrigir a entrega dos PDFs privados encontrada no teste guiado: oferecer download seguro em vez de abertura inline incompatível com a política `sandbox`, preservando integridade, `no-store` e auditoria
- [X] T087 [US2] Corrigir a prévia encontrada no teste guiado: preservar e assinar a seleção de evidências, apresentar efeitos e razões em linguagem de domínio e identificar o protocolo substituto
- [X] T088 [US2] Corrigir o estado pós-decisão do caso com documentos integralmente reaproveitados, derivando a janela de revisão da versão da decisão mesmo sem solicitação adicional
- [X] T089 [US2] Corrigir a recuperação da prévia obsoleta encontrada no teste guiado, oferecendo retorno direto ao caso atual e explicando que nenhuma decisão foi gravada
- [X] T090 [US2] Corrigir a confirmação encontrada no teste guiado, vinculando os campos ocultos da assinatura ao formulário enviado e cobrindo a jornada prévia válida até o ato gravado
- [X] T091 [US2] Corrigir o prazo do caso decidido sem solicitação adicional, mostrando a janela de revisão na fila e em “Minhas atividades”
- [X] T092 [US2] Separar caso decidido que apenas aguarda revisão das ações imediatas em “Minhas atividades”, devolvendo-o a “Para fazer agora” somente quando houver revisão pendente
- [X] T093 [US4] Expor no acompanhamento somente o efeito da própria Inscrição, a razão individual e os dados publicados de revisão, sem entregar a fundamentação integral nem dados de outra identidade
- [X] T094 [US4] Ligar a confirmação da ficha em `EM_REVISAO` ao serviço de decisão sucessora, pré-selecionar o pedido tempestivo e preservar a decisão originária e as evidências escolhidas
- [X] T095 [US4] Corrigir a divergência de data no prazo de revisão em “Minhas atividades”, formatando a razão na zona institucional e cobrindo a virada UTC/local
- [X] T096 [US1] Distinguir o aviso universal de abertura da solicitação documental condicional, apresentando vocabulário e mensagem neutros a quem já entregou evidência aproveitável
- [X] T097 [US1] Não apresentar no comprovante uma ação de identificação quando a coincidência já reaproveitou documento adequado da própria Inscrição
- [X] T098 Preparar, por comando recusado em produção e idempotente no ambiente local, os Editais A e B do aceite guiado, com sorteio/teto 2 e pontuação/documento universal respectivamente
- [X] T099 Atualizar especificação, plano, modelo, contrato, pesquisa, segurança e roteiro guiado com a compatibilidade explícita da identificação
- [X] T100 [P] [US2] Cobrir validações contraditórias, grupo compatível único e o efeito sem identificação compatível em testes de domínio e integração
- [X] T101 [US2] Acrescentar compatibilidade à conclusão e o efeito sem identificação compatível por migration append-only em `backend/processo_seletivo/coincidencias/`
- [X] T102 [US2] Exigir compatibilidade explícita no formulário, na prévia assinada e na decisão/revisão, derivando efeitos somente do grupo compatível
- [X] T103 [US3] Propagar o terceiro efeito pela porta de participação, publicações e consumidores, preservando recebidas e excluindo vantagem
- [X] T104 [US4] Expor ao candidato somente o próprio efeito incompatível com comunicação neutra e revisão preservada
- [X] T105 Executar revisão de segurança, lint, check, migrations e testes PostgreSQL direcionados; repetir S3, S4 e S5 sem produção
- [X] T106 [US2] Estabilizar a ordem das identidades entre formulário e prévia da decisão e cobrir a regressão com consulta invertida em `backend/processo_seletivo/coincidencias/interface/views.py` e `backend/tests/interface/coincidencias/test_instrucao.py`
- [X] T107 Preparar nova rodada local append-only com duração configurável das inscrições em `backend/processo_seletivo/coincidencias/management/commands/preparar_validacao_cpf_coincidente.py` e cobrir numeração, cronograma e parâmetros em `backend/tests/unit/coincidencias/test_preparar_validacao.py`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1** inicia imediatamente.
- **Phase 2** depende da estrutura e bloqueia todas as histórias.
- **US1** depende da fundação e entrega o primeiro incremento demonstrável.
- **US2** depende do caso e das evidências da US1.
- **US3** depende de decisão e participação estável da US2.
- **US4** depende do caso/decisão, mas seus testes de texto podem avançar junto à US3.
- **US5** depende dos atos e assinaturas das US3/US4.
- **Phase 8** depende de todas as histórias.

### User Story Dependencies

```text
Fundação → US1 → US2 → US3 ─┐
                    └→ US4 ─┼→ US5 → validação local
                             ┘
```

### Parallel Opportunities

- Testes `[P]` de uma fase podem ser escritos em arquivos distintos antes da implementação.
- Schema/imutabilidade, efeitos e autorização da fundação são testáveis em paralelo.
- Depois da US2, integração dos consumidores da US3 pode ser separada por módulo, mantendo a porta
  central estável.
- Avisos da US4 podem avançar enquanto os consumidores da US3 são integrados.
- Segurança, desempenho e navegador têm arquivos independentes, mas só passam após a convergência.

## Implementation Strategy

### MVP local

1. Setup e fundação.
2. US1 completa.
3. Parar para validar que dois envios são aceitos e isolados.
4. Não publicar/deployar: a feature ainda não evita vantagem sem US2/US3.

### Entrega funcional local

1. Completar comissão (US2).
2. Completar todos os gates (US3) antes de considerar ativação.
3. Completar comunicação/revisão (US4) e história/retensão (US5).
4. Convergir artefatos, executar segurança e suíte PostgreSQL.
5. Fazer testes guiados com o usuário; publicação em produção fica explicitamente fora deste fluxo.

## Notes

- Marcar `[X]` somente após código e teste da tarefa passarem.
- Testes de concorrência, gatilho e privilégio exigem PostgreSQL.
- Não criar caso retroativo, não preencher nascimento histórico e não executar migration em produção.
- Não adicionar integração Gov.br/Receita, associação de contas, nova captura de nascimento ou acesso por CPF.
- Não ligar a regra por padrão enquanto qualquer consumidor puder ignorar `participacao`.
