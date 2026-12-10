# Tasks: Importação da configuração do Edital por arquivo

**Input**: [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md),
[data-model.md](data-model.md), [contracts/](contracts/), [ui.md](ui.md), [quickstart.md](quickstart.md)

**Tests**: pedidos pelo encaminhamento (§18). Em cada história, os testes vêm antes da implementação
e devem falhar antes dela.

**Organização**: por história de usuário. Os três incrementos do plano são agrupamentos de fases:
- **A**: Fases 1 a 4;
- **B**: Fases 5 e 6;
- **C**: Fase 7.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: pode correr em paralelo (arquivos diferentes, sem dependência pendente)
- **[Story]**: a história da spec (US1 a US5)

Caminhos relativos à raiz do repositório.

---

## Phase 1: Setup

- [x] T001 Mover `jsonschema>=4.23,<5` de `[project.optional-dependencies].dev` para `[project].dependencies` em `backend/pyproject.toml` e atualizar `backend/uv.lock` com `uv lock` (T-005; FR-8503)
- [x] T002 [P] Acrescentar `EDITAL_IMPORTACAO_LIMITE_BYTES` (1 MiB), `EDITAL_IMPORTACAO_PROFUNDIDADE` (32) e `EDITAL_IMPORTACAO_VALIDADE_S` (7200) em `backend/config/settings/base.py`, lidos do ambiente como `EDITAL_ANEXOS_LIMITE_BYTES` (FR-8511, FR-8538)
- [x] T003 [P] Criar o pacote `backend/processo_seletivo/editais/importacao/` com `__init__.py` e a docstring do módulo (o que é, o que não é, por que puro), mantendo `recursos/esquema.json` já escrito no plano

---

## Phase 2: Foundational (bloqueia todas as histórias)

**Propósito**: leitura e tradução puras, e o comando com conferência. Sem isso nenhuma história anda.

### Testes primeiro

- [x] T004 [P] Testes da leitura em `backend/tests/unit/editais/importacao/test_leitura.py`:
  - tamanho acima do limite, recusado antes de decodificar;
  - não UTF-8 e BOM;
  - não JSON;
  - chave repetida;
  - `NaN` e `Infinity`;
  - profundidade acima do limite, sem `RecursionError`, com 100 mil níveis;
  - versão de contrato diferente, com a mensagem da versão esperada;
  - propriedade desconhecida, fora e dentro de `extensoes`;
  - `ref` repetida;
  - referência inexistente e de tipo errado;
  - mais de uma ampla por Perfil;
  - ampla dentro de `reservadas`;
  - mensagem com caminho legível.

  (FR-8503, FR-8507, FR-8508, FR-8510, FR-8511, FR-8512, FR-8560)
- [x] T005 [P] Testes da tradução em `backend/tests/unit/editais/importacao/test_traducao.py`:
  - cada campo de Perfil, Modalidade, quadro, Evento, Etapa, critério, documento e seção chega ao *payload* com o tipo certo;
  - código e tipo derivados;
  - chave de documento única;
  - numeração retirada;
  - ampla aponta `generalCompetitionModalityId`;
  - sem reserva não manda linha geral;
  - percentual ausente ou incerto → Regra não importada; não aplicável → sem percentual;
  - quantidade incerta → bloqueio;
  - critério incerto → barema não importado;
  - documento com condição na inscrição, facultativo com condição, obrigatoriedade incerta e código de Modalidade inexistente → não importado;
  - documento obrigatório da convocação com condição → `requiredWhen`;
  - Evento com instante incerto → não importado;
  - decisões pedidas para hora, reserva, caráter, forma e data;
  - decisões aplicadas;
  - atalhos que não sobrescrevem;
  - "não importar Evento";
  - avisos de identificação, contagem e quadro;
  - página além do total;
  - extensões listadas;
  - limite incerto não importado e ausente vazio.

  (FR-8514 a FR-8533)
- [x] T006 [P] Converter os cinco arquivos da prova (e76, e77, e28 v0.2, e14 v0.2, e173 v0.2 corrigido) para o contrato 1, só nas mudanças de forma da T-007, em `backend/tests/importacao/arquivos/*.json`, com `LEIA-ME.md` dizendo a proveniência, o que mudou e que os PDFs não estão no repositório (T-010; SC-2960)
- [x] T007 Testes do comando em `backend/tests/importacao/test_importacao.py` (PostgreSQL):
  - os cinco arquivos importam com as decisões fixadas;
  - a contagem de objetos por coleção;
  - a revisão avança uma vez;
  - um `IMPORTAR_CONFIGURACAO` com o `detalhe` do contrato e sem valor normativo;
  - a recusa de domínio (início depois do fim; barema que não fecha) traduzida para `ref`;
  - idempotência e conflito de chave;
  - revisão obsoleta;
  - rascunho cheio;
  - outro escopo;
  - fora da elaboração;
  - Processo encerrado;
  - sem permissão;
  - falha injetada depois do `replace_draft` não deixa nada;
  - nenhum envio de aviso;
  - o teto.

  (FR-8500, FR-8502, FR-8513, FR-8536, FR-8541 a FR-8546, FR-8558, FR-8561; SC-2960)
- [x] T008 Testes da conferência em `backend/tests/importacao/test_conferencia.py`:
  - nenhuma linha nova em nenhuma das tabelas do rascunho, em `RegistroAuditoria` e em `IdempotencyRecord`;
  - revisão inalterada;
  - nenhuma trava do Edital depois;
  - as pendências do GPS presentes;
  - tempo abaixo de 5 s para um arquivo de ~1 MiB gerado.

  (FR-8534, FR-8535, FR-8537; SC-2962, SC-2963)

### Implementação

- [x] T009 Implementar `backend/processo_seletivo/editais/importacao/leitura.py`:
  - `ler(conteudo: bytes) -> Documento | Recusa`, com as seis etapas da T-004;
  - erros com caminho legível e texto do `contracts/contrato-do-arquivo.md`.
- [x] T010 Implementar `backend/processo_seletivo/editais/importacao/traducao.py`:
  - `decisoes_pedidas(documento)`;
  - `traduzir(documento, decisoes) -> Traducao`, com o *payload*, o teto, os não importados, os derivados, as decisões aplicadas, os avisos, as origens por identidade e os bloqueios;
  - os tipos `Decisao` e `Decisoes`, com a forma canônica e o resumo.

  Reusar `editais/domain/reaproveitamento.converter_valores` só se couber sem forçar. (T-007; FR-8514 a FR-8533)
- [x] T011 Implementar `backend/processo_seletivo/editais/application/importacao.py`:
  - `importar_configuracao(...)`, no molde de `reaproveitar_edital`;
  - `conferir_importacao(...)`, com o *savepoint* e `_pendencias` lido por injeção para não importar `interface` no domínio;
  - `ImportacaoRecusada(camada, problemas)`;
  - a tradução de `DomainError.identidade` para `ref`.

  (D-003, D-004; FR-8534, FR-8539, FR-8541 a FR-8546)
- [x] T012 Implementar a leitura da trilha em `backend/processo_seletivo/editais/application/importacao.py`:
  - `importacao_do_edital(edital)`, com o evento, o `detalhe`, as marcas e a origem vigente por identidade (removido depois);
  - `marcar_conferido(...)`, com o evento `CONFERIR_IMPORTACAO`.

  (FR-8546, FR-8548 a FR-8550; T-008)

**Checkpoint**: T004, T005, T007 e T008 verdes. A importação funciona por código, sem tela.

---

## Phase 3: User Story 2 — O arquivo errado é recusado (P1)

**Goal**: toda classe de recusa tem mensagem própria e não toca o rascunho.

**Independent Test**: os exemplos inválidos são recusados na camada e com a mensagem esperada.

- [x] T013 [P] [US2] Escrever os exemplos inválidos em `backend/processo_seletivo/editais/importacao/recursos/exemplos/invalidos/`, um por classe:
  - versão, propriedade desconhecida, chave repetida, `ref` repetida e inexistente;
  - ampla em reservadas;
  - vagas incertas;
  - Evento invertido;
  - barema que não fecha.

  Mais um `LEIA-ME.md` com a camada e a mensagem de cada um. (FR-8559; SC-2961)
- [x] T014 [US2] Teste `backend/tests/unit/editais/importacao/test_recursos.py`:
  - cada inválido é recusado na camada e com a mensagem do `LEIA-ME`, e os de domínio pela integração em `backend/tests/importacao/test_exemplos.py`;
  - cada válido passa pela leitura e pela tradução, e importa na integração.

  (FR-8559; SC-2961)

**Checkpoint**: US2 demonstrável pelo comando; a tela vem na Fase 5.

---

## Phase 4: User Story 3 — O que o edital não diz é decidido (P1, parte de domínio)

**Goal**: nenhuma decisão é presumida; a hora decidida é norma registrada como decisão.

- [x] T015 [US3] Teste de integração em `backend/tests/importacao/test_decisoes.py`:
  - sem as decisões, a importação recusa com `decisoes_pendentes`;
  - com elas, a hora gravada é a decidida (lida no `EventoCronograma` e no snapshot);
  - o `detalhe.decisoes` a registra;
  - "não importar Evento" o deixa fora e listado;
  - a data do fundamento em branco deixa a Regra fora;
  - o PDF da prévia imprime a hora decidida.

  (FR-8528 a FR-8533; SC-2964)
- [x] T016 [US3] Ajustar `traducao.py` e `application/importacao.py` até T015 passar, sem padrão escondido (D-006, D-007)

**Checkpoint**: Incremento A fechado — Fases 1 a 4 verdes.

---

## Phase 5: User Story 1 — Partir de um arquivo até o rascunho composto (P1, telas)

**Goal**: o Elaborador faz tudo pela interface, com conferência, decisões e confirmação assinada.

**Independent Test**: Roteiro 1 do quickstart no navegador.

### Testes primeiro

- [x] T017 [P] [US1] Testes de interface em `backend/tests/interface/test_importacao.py`:
  - o cartão de três opções só com rascunho vazio e permissão, e não com rascunho cheio, sem `edital:elaborar` ou fora da elaboração;
  - as rotas respondem 404 fora das condições, inclusive com outro escopo e todas as capacidades;
  - GET Importar;
  - POST sem arquivo;
  - arquivo grande → 413 ou recusa amigável;
  - arquivo inválido → estado "não pode ser importado";
  - arquivo com decisões → estado "faltam N decisões", sem botão de importar;
  - atalhos de hora;
  - pronto → botão;
  - confirmação ok → redireciona para Identificação `?salvo=importacao` com o aviso;
  - confirmação com conteúdo adulterado, assinatura forjada, expirada, revisão obsoleta e rascunho que deixou de estar vazio;
  - texto hostil (`<script>`, `{{ }}`) exibido escapado;
  - o grupo de horas avisa, em texto, que a hora decidida sai publicada no Edital, diferente do
    texto do botão de importar (UX-1053).

  (FR-8500, FR-8501, FR-8535 a FR-8540, FR-8557, FR-8560; UX-1050 a UX-1055, UX-1058)
- [x] T018 [P] [US1] Teste do fluxo completo em `backend/tests/importacao/test_fluxo_completo.py`: importar o e77 → completar a Classificação pelos comandos das telas → submeter → homologar → publicar (FR-8545; SC-2965)

### Implementação

- [x] T019 [US1] Criar `backend/processo_seletivo/interface/importacao.py`:
  - `importar` (GET formulário; POST conferir, com o arquivo ou com o conteúdo em base64 e as decisões);
  - `importar_confirmar` (POST);
  - o porteiro `_edital_da_importacao` (identidade, escopo, `edital:elaborar`, estado, Processo, rascunho vazio → 404);
  - a leitura das decisões do formulário;
  - a assinatura e a verificação (`django.core.signing`, sal e validade da T-002).

  (FR-8500, FR-8501, FR-8538 a FR-8540)
- [x] T020 [US1] Registrar as rotas em `backend/processo_seletivo/interface/urls.py`: `importar`, `importar-confirmar`, `importacao-conferir-item`, `arquivo-de-configuracao` e `arquivo-de-configuracao-baixar` (ui.md §Rotas)
- [x] T021 [US1] Templates `backend/processo_seletivo/interface/templates/interface/importar.html` e `importar_conferencia.html`, conforme ui.md §2 e §3:
  - a situação com `role=status`;
  - a ficha do arquivo;
  - os impedimentos abertos;
  - o resumo;
  - as decisões em `fieldset` com atalhos;
  - os grupos em `details`;
  - o rodapé que muda com o estado.

  (UX-1051 a UX-1054, UX-1058)
- [x] T022 [US1] Substituir o cartão "Este Edital está vazio" por "Como começar este Edital", com os três pontos de partida, em `backend/processo_seletivo/interface/templates/interface/compor_identificacao.html`; contexto `pode_importar` em `interface/views.py::compor_etapa` (UX-1050)
- [x] T023 [US1] Aviso de importação concluída na Identificação (`?salvo=importacao`), no mesmo lugar dos avisos de `salvo` existentes, em `interface/views.py` e `compor_base.html` (UX-1055)
- [x] T024 [P] [US1] Folha `backend/processo_seletivo/interface/static/interface/telas/importacao.css`: as regras de todas as classes novas, uma coluna, quebra de linha nas listas, nada de `nowrap` em botão dentro de `fieldset` (UX-1054, UX-1057)
- [x] T025 [US1] Acrescentar `interface/importacao.py` à varredura de `backend/tests/test_gramatica_das_portas.py`, e as linhas de cada `Http404` em `specs/033-navegacao-por-capacidade/inventario-das-negativas.md`, como "acrescentada pela `183`" (FR-8501)

**Checkpoint**: Roteiro 1 do quickstart até a Identificação preenchida.

---

## Phase 6: User Story 4 — Origem e pendências durante a elaboração (P2)

**Goal**: o painel "Da importação" em todas as etapas, enquanto não publicado, com a marca de conferência.

**Independent Test**: Roteiro 4 do quickstart.

- [x] T026 [P] [US4] Testes em `backend/tests/importacao/test_proveniencia.py`:
  - depois de gravar a etapa Perfis pelos leitores `forms.*_persistidos`, as origens resolvem;
  - o documento removido aparece como removido;
  - a marca cria `CONFERIR_IMPORTACAO` sem alterar o evento da importação;
  - a marca exige `edital:elaborar` e elaboração;
  - o painel lê só a importação mais recente.

  (FR-8546, FR-8548 a FR-8550; SC-2966)
- [x] T027 [P] [US4] Testes de interface do painel em `backend/tests/interface/test_importacao_painel.py`:
  - visível em todas as etapas para elaborar, submeter e homologar, e só leitura sem elaborar;
  - ausente no Edital publicado e no Edital não importado;
  - aberto só depois de importar;
  - o resumo com o número a conferir;
  - o botão de marcar.

  (FR-8547, FR-8551; UX-1056)
- [x] T028 [US4] Implementar `_painel_da_importacao.html` e a inclusão em `compor_base.html`, com o contexto em `interface/views.py::compor_etapa` (só a leitura de `importacao_do_edital`, uma consulta) (FR-8547, FR-8548, FR-8549; UX-1056)
- [x] T029 [US4] Implementar a view `importacao_conferir_item` em `interface/importacao.py` (POST, PRG de volta à etapa de origem) (FR-8550)
- [x] T030 [US4] Garantir que a folha do painel esteja em todas as etapas da composição: a regra entra na folha que `compor_base.html` já carrega, ou num `<link>` no bloco comum da composição (UX-1057)

**Checkpoint**: Incremento B fechado — Roteiros 1, 3 e 4 no navegador.

---

## Phase 7: User Story 5 — Orientação e skill oficial (P2)

**Goal**: quem não é técnico obtém a *skill* e entende o fluxo; o pacote sai dos mesmos recursos.

**Independent Test**: Roteiro 6 do quickstart.

- [x] T031 [P] [US5] Escrever `recursos/NUCLEO.md`, a partir do núcleo da prova:
  - os conceitos do contrato 1;
  - as regras que não se negociam;
  - ausente, incerto e não aplicável;
  - a hora nunca presumida;
  - a condição só além da Modalidade;
  - o barema de critérios exclusivos não estruturado;
  - a ampla concorrência;
  - os rótulos;
  - a origem obrigatória;
  - o procedimento e a validação;
  - o PDF digitalizado.

  (FR-8554)
- [x] T032 [P] [US5] Escrever `recursos/LEIA-ME.md` (como usar, com e sem plataforma de *skills*), `recursos/ambiguidades.md` e os exemplos válidos em `recursos/exemplos/validos/` (fictício pequeno; fictício com decisões) (FR-8552, FR-8554)
- [x] T033 [P] [US5] Escrever `recursos/embalagens/skill/SKILL.cabecalho.md` (o *frontmatter* da embalagem de referência). O corpo é o `NUCLEO.md`, unido na geração do pacote (D-012)
- [x] T034 [US5] Implementar `backend/processo_seletivo/editais/importacao/pacote.py`: zip em memória e determinístico (datas fixas), com lista literal de arquivos e `embalagens/skill/SKILL.md` gerado (FR-8552, FR-8553)
- [x] T035 [US5] Testes em `backend/tests/unit/editais/importacao/test_pacote.py` e `test_recursos.py`:
  - o zip contém a lista;
  - o esquema do zip é byte a byte o do GPS;
  - o `SKILL.md` é o cabeçalho + o núcleo;
  - o núcleo cita todas as chaves de seção do esquema e não cita chave que o esquema não tem (guardião de deriva);
  - os exemplos válidos validam.

  (FR-8553, FR-8559)
- [x] T036 [US5] Página `arquivo_de_configuracao.html` e views de orientação e download em `interface/importacao.py`, conforme ui.md §6, para toda identidade da gestão, com a lista literal de downloads (FR-8555; SC-2967)
- [x] T037 [US5] Testes de interface da orientação e dos downloads em `backend/tests/interface/test_importacao.py`: acesso sem capacidade; 404 para arquivo fora da lista; tipo e nome do zip; o link a partir da tela Importar (FR-8552, FR-8555)

**Checkpoint**: Incremento C fechado — Roteiro 6.

---

## Phase 8: Polish & Cross-Cutting

- [x] T038 [P] `specs/183-importacao-de-configuracao/rastreabilidade.md`: a matriz FR/SC/UX → tarefas → testes, uma linha por identificador em negrito da spec (guardião de `test_citacoes_de_requisito.py`)
- [x] T039 Rodar `make lint` (`ruff check` e `ruff format --check`) e corrigir
- [x] T040 Rodar os testes da feature e os guardiões afetados contra PostgreSQL:
  - `tests/unit/editais/importacao tests/importacao tests/interface/test_importacao*.py`;
  - `test_gramatica_das_portas.py`, `test_citacoes_de_requisito.py`, `test_sem_dado_pessoal_da_amostra.py`;
  - os guardiões de acessibilidade, estáticos e vocabulário da interface.
- [x] T041 Rodar a suíte inteira com `make test-pg DB_NAME=ps_183` (4 workers) e registrar o resultado em `evidencias.md`
- [x] T042 Validação no navegador: Roteiros 1, 3, 4, 5 e 6 do quickstart, a 1280 e 375 px, com capturas e o console sem violação de CSP, em `specs/183-importacao-de-configuracao/evidencias.md` (SC-2969; UX-1057)
- [x] T043 [P] Atualizar `README.md` (seção curta: o que é a importação e onde está a orientação) e o `CLAUDE.md`, se a feature criar armadilha nova
- [x] T044 [P] Registrar em `evidencias.md` o que não foi validado: a sessão cronometrada (SC-2968) e a validação operacional com pessoa da equipe (SC-2967), com o roteiro do quickstart

---

## Dependencies & Execution Order

- **Setup (1)** → **Foundational (2)** → US2 (3) e US3 (4), que dependem só da Fase 2.
- **US1 (5)** depende das Fases 2 a 4: a tela usa a recusa e as decisões.
- **US4 (6)** depende da Fase 2 (T012) e da 5 (a importação pela tela, para o painel abrir).
- **US5 (7)** depende só da Fase 1 e do esquema. Os testes de pacote (T035) usam os exemplos da US2 (T013).
- **Polish (8)** por último.

### Parallel Opportunities

- T002, T003; T004, T005, T006 (arquivos diferentes).
- Na Fase 5: T017, T018 e T024.
- Na Fase 6: T026 e T027.
- Na Fase 7: T031, T032 e T033.

## Implementation Strategy

1. **MVP técnico** = Incremento A (Fases 1 a 4): a importação certa e segura por código.
2. **MVP de produto** = + Incremento B (Fases 5 e 6): a jornada do Elaborador (Constituição VI).
3. **Completo** = + Incremento C (Fase 7) e polimento.

## Notas da execução (10/12/2026)

- **T018** importa um arquivo mínimo com Etapa decisória e documento, e não o e77: o caso prova o
  ciclo (completar marco e convocação → submeter → homologar → publicar) e confere os valores no
  conteúdo publicado; o e77 é coberto pela importação em `test_importacao.py`.
- **T035**: os testes do pacote ficaram em `test_recursos.py`, ao lado dos recursos que ele empacota;
  não há `test_pacote.py`.
- **T041**: o resultado das duas rodadas da suíte está em [evidencias.md](evidencias.md).
- **T044**: o que não foi validado está na última seção de [evidencias.md](evidencias.md).
