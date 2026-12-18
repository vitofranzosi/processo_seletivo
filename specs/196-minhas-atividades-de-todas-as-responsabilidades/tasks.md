# Tasks: Minhas atividades de todas as responsabilidades

**Input**: [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md),
[data-model.md](data-model.md), [contracts/telas.md](contracts/telas.md),
[quickstart.md](quickstart.md) e o [wireframe aprovado](wireframes.html).

Os caminhos são relativos à raiz do repositório. "M" é `backend/processo_seletivo/`, e "T" é
`backend/tests/`.

**Implementação autorizada pelo usuário em 17/12/2026** ("pode implementar"). A validação com
pessoas (SC-3609) continua por decidir; o T002 e o T059 ficam com ela.

**Os testes são pedidos pela spec**, do SC-3600 ao SC-3613. Em cada fase, o teste vem antes da
implementação e deve falhar primeiro.

**As fases seguem as histórias; os incrementos do plano as atravessam.** Cada tarefa diz o seu
incremento — **(A)**, **(B)**, **(C)** ou **(D)** —, e cada incremento vai num PR próprio, na ordem
A → B → C → D. Dentro de um PR, as tarefas de histórias diferentes do mesmo incremento podem andar
juntas. A US2 é P1 na spec, mas vem por último: a parte dela que é nova (retificar como saída) é o
incremento D, que depende da medição (FR-9848).

## Phase 1: Setup

- [X] T001 Cortar a branch da implementação a partir da `main` com `specs/196-minhas-atividades-de-todas-as-responsabilidades/` mergeada; exportar `SPECIFY_FEATURE_DIRECTORY=specs/196-minhas-atividades-de-todas-as-responsabilidades`; conferir `manage.py migrate --check` (lendo `echo $?`) e passar um `DB_NAME` próprio como variável do `make`
- [ ] T002 [P] Capturas "antes" de `/gestao/minhas-etapas` e da Lista para a presidência, a Publicadora, o Julgador e o Gestor dos cenários de treinamento, a 1280 px e a 375 px, em `specs/196-minhas-atividades-de-todas-as-responsabilidades/capturas/antes/`

## Phase 2: Foundational — a central sobre as bases de hoje (incremento A)

**Objetivo**: a página do wireframe aprovado, com as bases que ela já lê (presidência, alocação à
Etapa, alocação à conferência, CPF coincidente). Ninguém passa a ver o que não via; muda como vê.
**Bloqueia todas as histórias.**

- [X] T003 [P] (A) Teste em `T/unit/interface/test_andamento_origem_das_datas.py` (novo): pelas fixtures de `T/fixtures/andamento`, toda `Celula` e toda `Providencia` com `ate` têm `origem` não vazia, de um conjunto fechado (R-008, FR-9837)
- [X] T004 [P] (A) Teste unitário, sem banco, em `T/unit/interface/test_atividades.py`, com `Providencia` montadas à mão:
  - vencida só com `origem` `PERIODO_DA_ETAPA` ou `PUBLICACAO_PROPRIA`, data passada e situação a praticar; um `ate` de outra origem nunca vence (FR-9849, D-011);
  - a ordem vencida → prazo mais próximo → sem prazo (*Obsoleto* antes de *Pendente*) → Edital mais antigo → emissão; `desde` e datas de espera não ordenam (FR-9833, D-012);
  - a providência `condicional` vai para `se_preciso` e não entra em `Resumo.requerem` (FR-9825);
  - a fusão: a mesma `chave` em duas bases é uma `Linha` com as duas, atribuídas primeiro (R-007, FR-9811, FR-9813); e o grupo entre Editais junta bases iguais e diz a base de cada Edital quando elas diferem (FR-9834);
  - os grupos `requerem`, `impedidas`, `aguardando_prazo`; o *Impedido* nunca em `aguardando_prazo` (FR-9830 a FR-9832);
  - `filtrar` com `edital`, `papel`, `situacao`, `mostrar`, `agrupar`, inclusive valores inválidos, que mostram tudo (FR-9841, FR-9851, FR-9852)
- [X] T005 (A) Em `M/interface/andamento.py`: as constantes de origem e o dicionário `FRASES_DA_ORIGEM` (a frase única que a página e o Centro leem); o campo `origem` em `Celula`; e `origem=` em toda emissão com `ate=` (hoje treze ocorrências, em `situacoes_da_etapa`, `situacao_da_publicacao_propria`, `situacao_da_relacao`, `situacao_da_semente`, `situacao_do_corte`, `_situacao_do_resultado`, `situacoes_da_convocacao` e a validade). Até aqui o T003 passa (R-008)
- [X] T006 (A) Em `M/interface/providencias.py`: `origem` em `Providencia`, em `da_celula` e em `_juntar` (a junção só junta a mesma origem) (R-008)
- [X] T007 (A) Em `M/interface/atividades.py`: a estrutura `Base` (data-model) e o registro com as bases de hoje — `presidencia`, `alocacao_etapa`, `alocacao_conferencia`, e a do CPF coincidente; `Linha` passa a ter `bases`, `processo`, `vencida` e `prazo`; a função pura `fundir(linhas)` pela chave `(edital ou processo, providencia.chave)` (R-001, R-007); e `origem` nas duas linhas que a página monta fora da derivação — `PERIODO_DA_ETAPA` em `linhas_de_avaliacao` (o fim do período da Etapa, que pode vencer) e `PRAZO_DA_ANALISE` em `linhas_de_coincidencia` (que não vence) (R-008, FR-9849)
- [X] T008 (A) Em `M/interface/atividades.py`: `ordenar` com a chave da FR-9833; `Atividades` com `requerem`, `se_preciso`, `impedidas`, `aguardando_prazo`, `outros_responsaveis` (vazio), `nao_lidos`, `bases`; e `Resumo` (FR-9830, FR-9850). `esperas()` passa a separar *Aguarda* de *Impedido*
- [X] T009 (A) Em `M/interface/atividades.py`: `filtrar(atividades, *, edital, papel, situacao, mostrar, agrupar)` e as constantes `LINHAS_POR_GRUPO = 8`, `AGRUPAR_POR_EDITAL_A_PARTIR_DE = 30` e `LIMIAR_DO_RESUMO = 5` — resumo e filtros só com mais de 5 linhas ou mais de uma base (R-010, FR-9850, FR-9852). Até aqui o T004 passa
- [X] T010 (A) Em `M/interface/views.py`, `minhas_etapas`: ler `edital`, `papel`, `situacao`, `mostrar` e `agrupar` de `request.GET` e passá-los a `filtrar`; nenhum valor responde 404 ou 403 (contrato das telas)
- [X] T011 (A) Teste de jornada em `T/interface/test_minhas_atividades.py`, reescrevendo o que fixava "Para fazer agora" e "Em espera nos seus Editais":
  - os grupos e os títulos com contagem (UX-1500);
  - o resumo como links de filtro, que continua com os quatro números sob filtro, e não aparece com três atividades (FR-9850);
  - "Se for preciso" fora do número;
  - "Aguardando prazo" recolhido quando há o que fazer;
  - o vazio filtrado com "Mostrar tudo";
  - a avaliação conta uma vez, com o número da Mesa, e o cartão da Etapa não entra nas contagens (FR-9826);
  - nenhuma tela diz "atrasado" nem "seu prazo" (SC-3605, SC-3612)
- [X] T012 (A) Em `M/interface/templates/interface/minhas_etapas.html` e `M/interface/templates/interface/_atividade.html`: os blocos na ordem do contrato das telas, com o wireframe aprovado como referência (UX-1505); a linha de cinco colunas (UX-1506), com o ato na frase da derivação, sem frase própria (FR-9808), e a base com o nome do papel como a tela de acessos o escreve (UX-1501); o resumo; o bloco "Se for preciso" (UX-1504); "Impedidas" com "resolve ‹quem›" (UX-1502); `details` nativos; sem estilo nem script em linha (CSP)
- [X] T013 [P] (A) Em `M/interface/static/interface/telas/minhas-etapas.css`: os grupos, a linha, as pílulas (neutra e atribuída), os filetes da vencida e da impedida, e os três arranjos por `@container` (UX-1507, R-015). Toda classe do modelo com regra; nenhum `}}` no fim de bloco aninhado (feche com `;`)
- [X] T014 [P] (A) Teste de larguras em `T/navegador/test_larguras_de_minhas_atividades.py` (pula sem o grupo `navegador`): em 1440, 1366, 1280, 1024, 390 e 375 px, sem rolagem horizontal, sem texto transbordando além do contexto cortado, e a coluna da data alinhada nos arranjos de quatro e cinco colunas (SC-3613, UX-1503)
- [X] T015 (A) Rodar `T/interface/`, `T/unit/interface/` e os guardiões que a página acorda (vocabulário, acessibilidade, estáticos, citações, inventário de negativas) e corrigir o que reprovar (R-019)

**Checkpoint A**: a página nova com as bases de hoje; quickstart A1 a A5.

## Phase 3: User Story 1 — Quem publica vê o que espera publicação (P1) 🎯 MVP

**Objetivo**: a Publicadora lê, entre Editais, o resultado e as inscrições a publicar (FR-9814, FR-9815).

**Teste independente**: com o Publicador num banco em que um Edital tem a ordem emitida e o resultado
não publicado, a página lista "Publicar o resultado" com o link da tela; outra unidade não a vê.

- [X] T016 [P] [US1] (B) Teste de jornada em `T/interface/test_minhas_atividades.py`: o Publicador vê "Publicar o resultado" com a base "como Publicador" e o link com âncora da célula do Centro; o de outra unidade não; o definitivo à espera do prazo recursal está em "Aguardando prazo", "disponível em ‹data›", e não em "Requerem sua ação" (FR-9814, FR-9832, D-013)
- [X] T017 [P] [US1] (B) Teste de coerência **sem pré-filtro** em `T/interface/test_minhas_atividades_coerencia.py`: para o Publicador, a derivação roda em todos os Editais da unidade, e toda célula SUA de `PUBLICA` está na página (R-004, FR-9809, SC-3607)
- [X] T018 [US1] (B) Criar `M/interface/prefiltros.py` com `resultados_a_publicar(escopo)`: os Editais publicados não finais da unidade com `AtoDeOrdenacao` ou `ResultadoEtapa` de publicação própria mais recente que a última `PublicacaoResultado` ou `PublicacaoDaEtapa` daquele marco ou Etapa — em consultas de número fixo, com `ORDER BY` completo (R-003)
- [X] T019 [US1] (B) Em `M/interface/atividades.py`, `ler`: reunir os Editais de todas as bases num dicionário por id e chamar `andamento.do_edital` uma vez por Edital, dentro de `versao_vigente_da_requisicao()` (R-005, FR-9845); a base `publicador` filtra as providências de `responsavel == PUBLICA`
- [X] T020 [US1] (B) Em `M/interface/atividades.py`: a atividade da própria pessoa que espera uma data — *Aguarda* cujo `responsavel` é de uma base dela — entra em `aguardando_prazo` com "disponível em" (FR-9832, D-013)
- [X] T021 [US1] (C) Em `M/interface/andamento.py`: a natureza `publicar_inscricoes` (linhas 20, 21, 22), de `M/divulgacao/application/inscricoes.py` (`cadeia`, `vigente`, `recurso_ate_do_preliminar`), com `responsavel = PUBLICA`; a homologação antes do fim do recurso do preliminar é *Aguarda* com `origem = PRAZO_RECURSAL`; e `inscricoes_a_publicar(escopo)` em `M/interface/prefiltros.py` (FR-9815, R-011). Teste em `T/unit/interface/test_andamento_situacoes.py`
  - **Concluída (18/12), com a decisão do usuário sobre a regra:** `situacoes_da_publicacao_das_inscricoes` e `analise_das_inscricoes` em `M/interface/andamento.py`, pela decisão 007 da `148`, revista. Duas diferenças do que a tarefa previa, pelo orçamento (R-023): a natureza vigente vem dobrada na consulta das inscrições enviadas, e não de `cadeia`/`vigente` (que só se leem com o preliminar vigente); e o pré-filtro entrou em `resultados_a_publicar`, na mesma consulta, e não numa `inscricoes_a_publicar` à parte. Testes em `T/unit/interface/test_andamento_situacoes.py` e `T/interface/test_minhas_atividades_inscricoes.py`.
  - **Pendente, para decisão do usuário (17/12):** o conteúdo do Edital não declara se a relação, o preliminar e a homologação das inscrições são publicados naquele Edital; cobrar a publicação de todo Edital com inscrições encerradas seria inventar regra. Registrado em `interface/cobertura.py`, `PENDENTES`.
- [X] T022 [P] [US1] (B) Custo em `T/performance/test_minhas_atividades_em_escala.py`: o Publicador com 1 e com 30 Editais publicados sem resultado a publicar tem o mesmo número de consultas; com resultado a publicar, no máximo o teto por Edital da `160` (FR-9844, FR-9846, FR-9847, SC-3606)

**Checkpoint US1**: o achado da auditoria resolvido; quickstart B1, B2, C2.

## Phase 4: User Story 3 — Uma pessoa, vários papéis, cada ato uma vez (P1)

**Objetivo**: a fusão de bases e a segregação, com os papéis que a derivação já emite (FR-9811 a
FR-9813, FR-9802).

**Teste independente**: com presidência e papel de Publicador no mesmo Edital, "Publicar o resultado"
é uma linha com as duas bases.

- [X] T023 [P] [US3] (B) Teste de jornada em `T/interface/test_minhas_atividades.py`: presidência + Publicador, presidência + Julgador, presidência + alocação à conferência e presidência + acessos dão uma linha por ato, com as bases em texto, atribuídas primeiro; com uma base só, ela vai no título (FR-9811 a FR-9813, SC-3602)
- [X] T024 [P] [US3] (B) Teste de segregação em `T/interface/test_minhas_atividades.py`: quem submeteu ou homologou a versão não vê "Conferir e publicar o Edital" dela; o Julgador impedido num recurso continua vendo "Decidir recursos (N)" com o número do Centro, e a tela da peça nomeia o impedimento (FR-9802, R-020)
- [X] T025 [US3] (B) Em `M/interface/atividades.py`: a base `julgador`, a partir de `trabalho._dos_recursos` (já em lote), com a contagem que o Centro mostra, sem perguntar impedimento por recurso (FR-9802, FR-9819, R-020)
- [X] T026 [US3] (B) Em `M/interface/atividades.py`: as bases da unidade leem só os Processos do escopo da identidade, não finais, e só Editais não cancelados; e cada base conta só com papel vigente, vínculo ativo, designação sem revogação e pessoa não suspensa, lidos de onde as telas os leem (FR-9800, FR-9801, FR-9803, FR-9805)
- [X] T027 [P] [US3] (B) Custo em `T/performance/test_minhas_atividades_em_escala.py`, **parametrizado por base** da tabela de orçamento da spec — presidência, Gestor, alocação à conferência, designação, Elaborador, Homologador, Publicador do documento, Publicador de resultados e de inscrições, Julgador, acessos e comunicado: cada uma, com 1 e com 30 Editais publicados sem trabalho para ela, tem o mesmo número de consultas; e a pessoa com **todas** as bases também; e o mesmo Edital trazido por três bases é derivado uma vez (FR-9844, FR-9845, FR-9847, SC-3606)

**Checkpoint US3**: quickstart B11.

## Phase 5: User Story 6 — O Gestor vê a condução onde ninguém preside (P2)

**Objetivo**: a regra da `Q-MA-1`, a mesma no Centro e na página, sem tirar do Gestor o caminho para
agir (FR-9806, FR-9807, R-002).

**Teste independente**: dois Processos, um com presidência ativa e outro sem; o Gestor sem vínculo
vê a condução só do segundo, e o Centro do primeiro a mostra "com outro papel", com o link.

- [X] T028 [P] [US6] (B) Teste em `T/interface/test_andamento_coerencia.py`, **antes** da mudança: o Gestor sem vínculo num Processo com presidência ativa vê a condução em "Com outros papéis — Quem conduz a seleção", com o link; num Processo sem presidência ativa, como sua; a presidência continua vendo como sua (FR-9807)
- [X] T029 [US6] (B) Em `M/comissoes/application/selectors.py`: `processos_com_presidencia_ativa(processo_ids)`, uma consulta para todos (R-002)
- [X] T030 [US6] (B) Em `M/interface/andamento.py`: `Alcance.responde_pela_conducao`, lido em lote; `pratica(CONDUZ)` passa a usá-lo; `Alcance.conduz` continua a porta do domínio (R-002)
- [X] T031 [US6] (B) Em `M/interface/providencias.py` e `M/interface/andamento.py`: `pode` em `Providencia`, separado de `sua`; `url = celula.url if pode else ""`; e em `M/interface/templates/interface/centro_do_edital.html`, a providência de outro papel com `pode` ganha o link do ato (contrato das telas, Centro)
- [X] T032 [US6] (B) Em `M/interface/atividades.py`: a base `gestao` — os Editais publicados ou encerrados dos Processos não finais sem presidência ativa —, com a base "por gestão" (FR-9806, FR-9829)
- [X] T033 [US6] (C) Em `M/interface/atividades.py`, as providências de Processo, lidas em lote para os Processos da unidade, para o Gestor: "Constituir a comissão e designar a presidência" (linha 8, Processo ativo sem comissão ou sem presidência ativa), "Encerrar o Processo" (linha 86, todos os Editais finais, pela `Q-MA-4`); encerrar o Edital continua fora (FR-9821, FR-9822, FR-9827). Teste em `T/interface/test_minhas_atividades.py`
- [X] T034 [P] [US6] (B) Custo em `T/performance/test_minhas_atividades_em_escala.py`: o Gestor sem vínculo numa unidade com 1 e com 30 Processos **com** presidência ativa tem o mesmo número de consultas, e a derivação não roda (FR-9844, SC-3606)

**Checkpoint US6**: quickstart B7 a B10; a divergência do C14 não se repete.

## Phase 6: User Story 5 — O Edital antes da publicação e a Retificação (P2)

**Objetivo**: os atos do documento e os pré-requisitos da comissão na mesma lista (FR-9822, FR-9821).

**Teste independente**: no C01, depois do envio, o Homologador vê "Homologar o Edital"; depois da
homologação, a Publicadora que não homologou vê "Conferir e publicar o Edital".

- [X] T035 [P] [US5] (B) Teste de jornada em `T/interface/test_minhas_atividades.py`: a sequência do C01 por três identidades; "Corrigir a Retificação devolvida" com o motivo, para todo Elaborador da unidade, dizendo quem iniciou; "desde" com a origem (FR-9822, FR-9837)
- [X] T036 [US5] (B) Em `M/interface/trabalho.py`: `iniciado_por` em `ObjetoDeTrabalho`, a partir de `participantes_em_lote`, sem consulta por Edital; teste em `T/unit/interface/test_trabalho_do_ator.py` (Q-MA-3)
- [X] T037 [US5] (B) Em `M/interface/atividades.py`: as bases `elaborador`, `homologador` e `publicador` do documento, por `trabalho.do_ator` sobre os Editais da unidade em elaboração, em revisão e homologados e sobre as Retificações em curso, convertidos por `Providencia.do_objeto` (R-006)
- [X] T038 [US5] (C) Em `M/interface/andamento.py`: a natureza `alocar` ("Alocar membros à Etapa", linha 9) e a célula da agenda "incluir na agenda publicada quem passou a participar" (linha 37), as duas de `CONDUZ` (FR-9821, R-011). Teste em `T/unit/interface/test_andamento_situacoes.py`
  - **Feita em parte (17/12):** a inclusão na agenda publicada (linha 37) entrou, com os horários vigentes lidos por `estado_das_agendas`. "Alocar membros à Etapa" (linha 9) ficou pendente: pede uma leitura de alocações por Etapa dentro da derivação, que tem orçamento de consultas por Edital.
  - **Concluída (18/12), com autorização do usuário:** "Alocar membros à Etapa" entrou, de `CONDUZ`, no lugar de "Distribuir" quando a Etapa tem inscrição sem avaliador e ninguém alocado, com o link de `interface:alocacoes`. A pergunta mora na agregação de `resumo_da_etapa` (`sem_alocacao`), sem consulta nova: a leitura à parte custava 34 consultas por Edital presidido na pontuação, acima do teto de 33 (R-021). Testes em `T/unit/interface/test_andamento_situacoes.py` e `T/interface/test_minhas_atividades.py`.
- [X] T039 [US5] (C) Em `M/coincidencias/application/selectors.py`, `resumos_para_atividades`: o membro alocado à conferência de todos os Perfis também analisa, sem novo e-mail (FR-9823); teste em `T/interface/test_minhas_atividades.py`

**Checkpoint US5**: quickstart B4, C3, C4.

## Phase 7: User Story 4 — O recurso e a formalização ganham dono (P2)

**Objetivo**: instruir e decidir o recurso; definir, designar e exportar na formalização (FR-9819,
FR-9820).

**Teste independente**: no C08, quem conduz vê "Instruir o recurso" e o Julgador vê "Decidir
recursos"; no C17, a presidência vê "Designar quem recebe os documentos".

- [X] T040 [P] [US4] (B) Teste de jornada em `T/interface/test_minhas_atividades.py`: "Definir os documentos que vão ao setor" para quem conduz; "Designar quem recebe os documentos" para a presidência e para quem administra acessos, uma linha só para quem tem as duas; "Exportar os documentos de N pessoas aptas", "designada a você" (FR-9820)
- [X] T041 [US4] (B) Em `M/interface/andamento.py`: `Alcance` com `acessos` e `setor`, e `pratica` cobrindo `ACESSOS` e `SETOR`, pelos predicados que as telas da formalização leem (R-003, data-model)
- [X] T042 [US4] (B) Em `M/interface/prefiltros.py` e `M/interface/atividades.py`: a base `acessos` (Editais com pessoa apta sem designação vigente que a alcance) e a base `designacao` (as designações vigentes da pessoa), as duas lendo só a passagem ao setor, e não a derivação inteira (R-003)
- [X] T043 [US4] (C) Em `M/interface/andamento.py`: a natureza `instruir` (linha 67a) — `Recurso` com `JuizoDeAdmissibilidade` que o admitiu, sem `AtoDeInstrucao` nem `DecisaoRecurso` —, de `CONDUZ`, com o link da peça (FR-9819, R-011). Testes em `T/unit/interface/test_andamento_situacoes.py` e, de jornada, em `T/interface/test_minhas_atividades.py`

**Checkpoint US4**: quickstart B5, B6, C1.

## Phase 8: User Story 7 — Uma lista só (P3)

**Objetivo**: a faixa da Lista vira uma linha (FR-9842, FR-9843, `Q-MA-2`).

**Teste independente**: a Lista de qualquer identidade não tem itens de trabalho nem número, tem o
link, e não custa mais.

- [X] T044 [P] [US7] (B) Testes em `T/interface/test_organizacao_da_lista.py` (reescrito no que era da faixa) e em `T/performance/test_trabalho_em_escala.py`: a frase com o link, sem número; nenhuma frase "Nenhum ato… aguarda você"; o custo da Lista igual ou menor (FR-9843, SC-3608)
- [X] T045 [US7] (B) Em `M/interface/views.py` (`lista`) e `M/interface/templates/interface/lista.html`: tirar a faixa e pôr a frase, sem número (FR-9842); `trabalho.Faixa` continua para `M/interface/pagina_do_processo.py` (R-014)
- [X] T046 [P] [US7] (B) Em `doc/cenarios-de-treinamento/guia-da-equipe.md` e `doc/cenarios-de-treinamento/manual-de-operacao.md`: todos os papéis começam em "Minhas atividades"; o Julgador deixa de ser mandado à faixa (R-018)

**Checkpoint US7**: quickstart B3.

## Phase 9: User Story 2 — Um impedimento chega a quem o resolve (P1, depois da medição)

**Objetivo**: "Impedidas" com quem resolve e a saída; a Retificação como ação de quem elabora
(FR-9816 a FR-9818, FR-9848).

**Teste independente**: num Edital com a extração sem data, a presidência vê a linha em "Impedidas"
com quem resolve. (A parte do Elaborador saiu pela decisão de 18/12.)

- [X] T047 [P] [US2] (C) Teste em `T/interface/test_minhas_atividades.py`: toda linha de "Impedidas" diz quem resolve; o impedimento que a própria pessoa resolve por outra base leva à saída (linha 63); nenhuma impedida aparece em "Aguardando prazo" (FR-9817, FR-9818, FR-9831)
- [X] T048 [US2] (C) Em `M/interface/andamento.py`: `quem_resolve` nas células das linhas 19 e 50; onde a derivação não souber, a frase "o GPS não identifica quem resolve" (FR-9818). Teste em `T/unit/interface/test_andamento_situacoes.py`
- [X] T049 [US2] (D) Classificar as linhas 29, 41, 42, 45, 47, 58, 60 e 77 em **de conteúdo** e **de estado**, lendo cada emissão em `M/interface/andamento.py`, e registrar a tabela em `specs/196-minhas-atividades-de-todas-as-responsabilidades/research.md`, no R-012
- [ ] T050 [US2] (D) Para as de conteúdo: a condição vira função pura sobre o conteúdo da versão vigente, lida pela derivação e por `retificacoes_como_saida(escopo)` em `M/interface/prefiltros.py`; a constante `ATO_DA_SAIDA_POR_RETIFICACAO`; e a linha de "Requerem sua ação" para todo Elaborador da unidade, com o motivo e `url_da_saida` (FR-9816, R-012)
  - **Fora, por decisão do usuário (18/12):** a classificação do T049 achou só linhas que dependem de estado, e o usuário escolheu manter a saída no Centro e em "Impedidas" de quem conduz (R-012). Não se faz.
- [X] T051 [US2] (D) Medir, com 1 e com 30 Editais, o custo das de estado sem sinal barato; registrar em `specs/196-minhas-atividades-de-todas-as-responsabilidades/verificacao.md` e **levar ao usuário** as que não couberem, sem implementá-las (FR-9848)
- [ ] T052 [P] [US2] (D) Teste em `T/interface/test_minhas_atividades.py`: em todo estado com célula *Impedido* de saída por Retificação de conteúdo, um Elaborador da unidade tem "Retificar o Edital" e quem conduz tem a linha em "Impedidas" com "resolve quem elabora Retificações" (SC-3611)
  - **Fora (18/12):** a parte do Elaborador saiu com o T050; a de quem conduz já é coberta desde o incremento A.

**Checkpoint US2**: quickstart D1, D2.

## Phase 10: Polish & Cross-Cutting

- [X] T053 (C) Criar `M/interface/cobertura.py`, o registro natureza → linhas da matriz e decisão, e `T/interface/test_cobertura_operacional.py`: toda natureza emitida pela derivação nos testes do andamento e nos cenários de treinamento está no registro, e toda natureza do registro existe na derivação (FR-9810, R-013, SC-3610)
- [X] T054 (B) Em `M/interface/atividades.py`: a base `comunicado` — os `RascunhoDeComunicado` da unidade, só onde a chave `COMUNICADOS_DO_EDITAL` está ligada (FR-9824); teste com a chave desligada e ligada
  - **Pendente (17/12):** `tests/test_dependencia_do_comunicado.py` recusa a leitura do app de comunicados fora da lista de apresentação (FR-9402 da `192`); acrescentar Minhas atividades à lista é decisão do usuário.
  - **Concluída (18/12), com autorização do usuário:** `linhas_de_comunicado` em `M/interface/atividades.py` — "Continuar o comunicado em rascunho", para quem pode continuar o rascunho (a capacidade de elaborar comunicado na unidade, base Elaborador, ou a presidência do Processo, pelo vínculo), no escopo da unidade, uma consulta em lote, e nada com a chave desligada. `M/interface/atividades.py` entrou na lista de apresentação do guardião da FR-9402, com o porquê, e a nota foi registrada na `192` (R-022). Testes em `T/interface/test_minhas_atividades_comunicado.py`.
- [X] T055 (B) Em `M/interface/atividades.py` e no modelo: a nota de cobertura diz só o que fica fora — as ações por intenção, o que está com outra pessoa, a exportação para a matrícula (`Q-MA-5`) e o encerramento do Edital —; e "Nada depende de você agora" perde "no que esta página cobre" quando a nota não tiver mais pendência de responsável fora (FR-9828, FR-9835, FR-9836, FR-9838)
- [ ] T056 Testes de coerência finais em `T/interface/test_minhas_atividades_coerencia.py`, para cada identidade dos cenários (presidência, avaliação, conferência, Gestor, Elaborador, Homologador, Publicador, Julgador, acessos, formalização), sem pré-filtro: 100% das linhas da derivação são células SUA do Centro, e 100% das células SUA estão na página, salvo as da FR-9835; e o Edital que não pôde ser lido é nomeado, qualquer que seja a base; e a página não grava nada nem concede permissão — o número de escritas de uma requisição é zero (FR-9804, FR-9809, FR-9839, FR-9840, SC-3603, SC-3604, SC-3607)
- [ ] T057 [P] Nota das Novidades em `M/novidades/novidades.toml`, pela curadoria (`doc/curadoria-das-novidades.md`): título que promete o ganho, duas frases em "você", um exemplo concreto
- [ ] T058 `cd backend && make lint check test-pg`; o quickstart do incremento percorrido, que é a verificação do SC-3600 e do SC-3601 pela interface — com os cenários da CEN-1 onde estiverem marcados e, sem eles, o SC-3600 registrado como parcial (ver Dependencies); capturas "depois" em `specs/196-minhas-atividades-de-todas-as-responsabilidades/capturas/depois/`; `specs/196-minhas-atividades-de-todas-as-responsabilidades/verificacao.md` com o que foi conferido e o que não
- [ ] T059 *(humana, se o usuário decidir)* A validação com pessoas do SC-3609, com o wireframe e, depois do incremento A, com a página: os limiares de 8 linhas e de ~30 atividades, com o resultado em `specs/196-minhas-atividades-de-todas-as-responsabilidades/verificacao.md`

## Dependencies & Execution Order

- **Setup (Phase 1)** → **Foundational (Phase 2, incremento A)** → as histórias.
- **Incremento B** (US1, US3, US6, US5, US4, US7 nas tarefas marcadas **(B)**, T054, T055): depende de A. Dentro dele, T019 (uma derivação por Edital) vem antes das bases de papel; T028 vem antes de T030 e T031.
- **Incremento C** (tarefas **(C)**, T053): depende de B, porque as naturezas novas precisam das bases que as leem.
- **Incremento D** (T049 a T052): depende de C; T051 pode encerrar o incremento devolvendo a decisão ao usuário.
- **A CEN-1** (os cenários de treinamento que faltam, spec própria do plano de evolução) não bloqueia nenhuma tarefa de código: os testes montam os seus estados (R-017). Ela bloqueia **só a parte do T058 que verifica o SC-3600 e o SC-3601 pela interface**. Sem ela mergeada, o T058 registra o SC-3600 como **parcial**, com as linhas da matriz que ficaram sem cenário (a coluna "Falta (CEN-1)" da rastreabilidade), e não como cumprido.
- T056 a T058 fecham cada incremento, no que couber a ele.

### Paralelo

- Na Phase 2: T003 e T004 juntos; T013 e T014 enquanto T012 anda.
- No incremento B: os testes T016, T017, T023, T024, T028, T035, T040 e T044, em arquivos ou casos distintos, antes das implementações; T046 em qualquer momento.
- No incremento C: T021, T038, T043 e T048 tocam funções diferentes de `andamento.py`, mas o **mesmo arquivo** — em série, ou em PRs coordenados.

## Implementation Strategy

1. **Incremento A primeiro** (Phases 1–2): a página do wireframe, sem mudar quem vê o quê. É o que se
   valida com pessoas, se o usuário decidir pelo SC-3609.
2. **MVP de cobertura**: incremento B até o Checkpoint US1 — a Publicadora vê o que espera publicação.
   Depois US3, US6, US5, US4 e US7, no mesmo PR ou em PRs encadeados.
3. **Incremento C**: as naturezas novas e a matriz conferida.
4. **Incremento D**: a medição decide; o que não couber volta ao usuário.

Total: 59 tarefas — 2 de setup, 13 da base (A), 7 da US1, 5 da US3, 7 da US6, 5 da US5, 4 da US4, 3 da
US7, 6 da US2 e 7 de acabamento.
