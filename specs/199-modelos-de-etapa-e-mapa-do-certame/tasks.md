# Tasks: Modelos de etapa e mapa do certame (199)

**Input**: os documentos de `specs/199-modelos-de-etapa-e-mapa-do-certame/`
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/telas.md, quickstart.md

**Testes**: pedidos pela spec (cada FR com o teste previsto no plano) e pela governança do projeto.

**Caminhos**: relativos a `backend/` quando começam por `processo_seletivo/` ou `tests/`.

**Validação humana**: SC-3903, SC-3904 e SC-3908 e as `Q-VAL-1` a `Q-VAL-8` dependem da sessão
com os elaboradores, que **não aconteceu**. Nenhuma tarefa as dá por cumpridas.

**Estado em 21/12/2026**: T001 a T034, T036 e T037 feitas na branch `claude/199-implementacao-modelos-e-mapa`
(evidências em [revisao-da-implementacao.md](revisao-da-implementacao.md)); T035 espera o merge.

## Phase 1: Setup

- [x] T001 Criar a branch de implementação `claude/199-implementacao-modelos-e-mapa` sobre a branch da spec, conferir `uv sync --extra dev` e `manage.py migrate --check` (lendo o `echo $?`) na worktree

## Phase 2: Foundational (bloqueia as histórias)

- [x] T002 Escrever o catálogo dos seis modelos com os valores da Tabela dos modelos, `contexto`, `visiveis`, `pendentes` e `achados` em processo_seletivo/editais/domain/modelos_de_etapa.py (R-001, R-004, R-008; FR-10101, FR-10103, FR-10111, FR-10142)
- [x] T003 [P] Testes de domínio do catálogo e das transições de contexto (todas as combinações de forma, alcance, Modalidades e caráter a partir de cada modelo; "Sim" sem nota mínima) em tests/unit/editais/test_modelos_de_etapa.py (SC-3901)
- [x] T004 Criar `ContextoDosModelosDeEtapa` em processo_seletivo/editais/models/modelos_de_etapa.py, exportá-lo em processo_seletivo/editais/models/__init__.py e gerar processo_seletivo/editais/migrations/0038_contexto_dos_modelos_de_etapa.py (data-model)
- [x] T005 Subir `editais` para 38 com a justificativa escrita nas duas estruturas de tests/migrations/test_migrations.py
- [x] T006 Escrever `ler` e `regravar` (permissão `edital:elaborar`, Edital em elaboração, Processo aceitando mudança) em processo_seletivo/editais/application/modelos_de_etapa.py (FR-10141)

## Phase 3: User Story 1 — Etapa a partir de um modelo, com o cartão preenchido (P1) 🎯 MVP

**Goal**: o painel dos sete modelos e o cartão pré-preenchido, igual ao em branco depois de gravado.
**Independent Test**: compor por cada modelo, mudar um sugerido, gravar e comparar com a Etapa em branco.

- [x] T007 [US1] `fragmento_etapa` aceita `?modelo=<chave>` (404 para chave desconhecida), funde os valores do modelo e marca o modelo na Etapa nova em processo_seletivo/interface/views.py (R-001; FR-10103, FR-10105)
- [x] T008 [US1] Criar o painel "Acrescentar Etapa" com as sete opções em processo_seletivo/interface/templates/interface/_painel_dos_modelos.html e incluí-lo no lugar do botão em processo_seletivo/interface/templates/interface/compor_etapas.html (FR-10100, FR-10109; contrato §1)
- [x] T009 [US1] Marcas de estado (sugerido, a completar), campo oculto do modelo e o aviso "Confirme / Complete" em processo_seletivo/interface/templates/interface/_etapa.html e processo_seletivo/interface/templates/interface/_estado_do_modelo.html (FR-10108, FR-10110; UX-1800, UX-1801)
- [x] T010 [US1] `_cartoes_das_etapas` calcula, por Etapa de modelo, o estado de cada campo, o aviso e o contexto confirmado, lendo o contexto gravado, em processo_seletivo/interface/views.py (FR-10110)
- [x] T011 [US1] Folhas: o painel, o aviso e as marcas em processo_seletivo/interface/static/interface/telas/compor-etapas.css (toda classe com regra)
- [x] T012 [US1] Testes da interface: o painel, o fragmento de cada modelo com os valores da Tabela, o nome da verificação, "Em branco" igual ao de hoje, a troca de modelo, a igualdade com a Etapa em branco depois de gravar (snapshot e resumo canônico) em tests/interface/test_modelos_de_etapa.py (FR-10100 a FR-10109; SC-3900)

## Phase 4: User Story 2 — A confirmação que acompanha a configuração (P1)

**Goal**: as três decisões críticas sem resposta, renovadas quando o contexto muda, e a submissão recusada.
**Independent Test**: gravar com pendência passa; submeter recusa; mudar as Modalidades volta a pedir.

- [x] T013 [US2] `ler_etapas` lê `etapa-N-modelo`, `etapa-N-eliminaResposta`, os ocultos `etapa-N-contexto-<campo>` e a presença dos efeitos, e devolve os contextos a gravar, sem mudar a leitura da Etapa sem modelo, em processo_seletivo/interface/forms.py (R-005 a R-007)
- [x] T014 [US2] `_gravar_etapa` regrava o contexto depois do `replace_draft`, na mesma transação, no passo Etapas, em processo_seletivo/interface/views.py (FR-10141)
- [x] T015 [US2] O grupo "Elimina quem ficar abaixo da nota mínima?" no lugar da caixa, os efeitos sem opção marcada quando pendentes, os ocultos de contexto e a marca *a confirmar* em processo_seletivo/interface/templates/interface/_etapa.html (FR-10111, FR-10112, FR-10116)
- [x] T016 [US2] A regra que esconde `.so-eliminatoria` na pontuada de modelo sem "Sim" em processo_seletivo/interface/static/interface/gestao/telas.css (R-006)
- [x] T017 [US2] O script do estado vivo do cartão (contexto, desmarcar, oculto, aviso, marca de sugestão, segundo clique na troca de modelo) em processo_seletivo/interface/static/interface/modelos-de-etapa.js, incluído em compor_etapas.html (FR-10113, FR-10114; R-005)
- [x] T018 [P] [US2] Teste do script com o shim de DOM em tests/javascript/modelos-de-etapa.test.js
- [x] T019 [US2] `submit_edital` soma os achados de confirmação aos bloqueantes em processo_seletivo/publicacoes/application/publish_edital.py, e `_pendencias` os soma no Edital em elaboração em processo_seletivo/interface/views.py (FR-10143; R-008)
- [x] T020 [US2] Testes: gravar com pendência passa; a submissão recusa e depois passa; oculto antigo deixa pendente; recarregar e mudar nome ou peso não invalida; mudar Modalidades invalida; a decisória de modelo nasce eliminatória sem pendência; o snapshot, o resumo canônico e a `RevisaoEdital` iguais com e sem contexto; `validate_for_publication` igual em tests/interface/test_modelos_de_etapa.py e tests/integration/editais/test_submissao_com_confirmacao_pendente.py (FR-10113 a FR-10119, FR-10141 a FR-10144; SC-3901, SC-3902)

## Phase 5: User Story 3 — O Evento da Etapa sem sair do cartão (P2)

**Goal**: "Novo Evento neste Cronograma" no seletor do Evento da Etapa.
**Independent Test**: criar pelo cartão, gravar, conferir Cronograma, vínculo e documento.

- [x] T021 [US3] `ler_etapas` lê o "Novo Evento" da execução (início, término), e a criação de Eventos o cria na posição da data com tipo e descrição compostos, pondo a identidade em `scheduleEventId`, em processo_seletivo/interface/forms.py (R-009; FR-10120 a FR-10124)
- [x] T022 [US3] A opção e o bloco de datas no seletor do Evento em processo_seletivo/interface/templates/interface/_etapa.html, com a regra `.so-novo-evento` estendida em processo_seletivo/interface/static/interface/gestao/telas.css (FR-10120, FR-10125)
- [x] T023 [US3] Testes: criar; recusar sem início e com término antes; posição pela data; remover a Etapa deixa o Evento; renomear acompanha a descrição composta; gravar três vezes, voltar de uma recusa e gravar outro passo deixam um Evento e uma linha no documento em tests/interface/test_novo_evento_da_etapa.py (FR-10145; SC-3910)

## Phase 6: User Story 4 — O mapa do certame na Revisão (P2)

**Goal**: "Como este Edital vai andar", por Perfil, fiel à configuração.
**Independent Test**: os três cenários do protótipo montados por fixture.

- [x] T024 [US4] O módulo de leitura do mapa (sequência do andamento, pontos, resumos, três colunas, passagens, publicações das seis fontes com "quando", avisos pelo caminho, decisões a confirmar) em processo_seletivo/interface/mapa_do_certame.py (R-010 a R-012; FR-10126 a FR-10135, FR-10144, FR-10146)
- [x] T025 [US4] O parcial do mapa em processo_seletivo/interface/templates/interface/_mapa_do_certame.html, incluído acima de "O que falta para submeter" em processo_seletivo/interface/templates/interface/compor_revisao.html, e o contexto na view da Revisão em processo_seletivo/interface/views.py (contrato §5)
- [x] T026 [US4] A folha do mapa, com as colunas empilhadas a 375 px, em processo_seletivo/interface/static/interface/telas/compor-revisao.css (UX-1802 a UX-1804)
- [x] T027 [US4] Testes: três cenários (heteroidentificação com três listas, corte para a entrevista, sorteio com reserva); cada frase de "prossegue" com origem num campo; os avisos no ponto e as pendências iguais com e sem o mapa; Perfil sem marco; nenhuma consulta a inscrição; *a confirmar* no lugar do efeito padrão em tests/interface/test_mapa_do_certame.py (SC-3905 a SC-3907)

## Phase 7: User Story 5 — A ajuda no "Como preencher" (P3)

- [x] T028 [P] [US5] As entradas Modelos de etapa, Caráter, Peso, A quem a Etapa se aplica, Efeito na reserva, e o Documento que comprova revisto, em processo_seletivo/interface/templates/interface/compor_etapas.html (FR-10137)
- [x] T029 [P] [US5] O bloco "Como preencher estes campos" do Cronograma em processo_seletivo/interface/templates/interface/compor_cronograma.html (FR-10147)
- [x] T030 [US5] Testes das entradas e do guardião da FR-428 em tests/interface/test_modelos_de_etapa.py (FR-10136; SC-3909). A FR-10138 (tutoriais no Guia) não pede código: o PR a registra

## Phase 8: Polish & Cross-Cutting

- [x] T031 Lint (`ruff check` e `ruff format --check`), `make check` e as varreduras (citações, README, acessibilidade, folha estática, vocabulário, inventário de negativas para o 404 do modelo desconhecido)
- [x] T032 Suíte dos diretórios tocados contra PostgreSQL com `DB_NAME` próprio; a suíte inteira uma vez, sozinha no cluster
- [x] T033 Verificação no navegador pelo roteiro do quickstart, com capturas a 1280 px e a 375 px dos sete modelos, do aviso, da recusa da submissão e dos três mapas
- [x] T034 Revisão final contra a v3, os requisitos e os critérios de sucesso; registrar divergências como achado
- [ ] T035 [P] **Depois do merge** (a curadoria só aceita nota de PR já na `main`): a nota das Novidades pela curadoria em processo_seletivo/novidades/novidades.toml, e a Visão do Sistema na seção da composição
- [x] T037 **Depois da decisão do usuário de 21/12** (item 2 de oportunidades-de-ux.md): a advertência da Etapa classificatória que nenhum marco usa, em processo_seletivo/editais/domain/validation.py, com os testes em tests/unit/editais/test_etapa_classificatoria_fora_dos_marcos.py e o do mapa em tests/interface/test_mapa_do_certame.py (FR-10148)
- [x] T036 Atualizar o README (linha da `199`), o `tasks.md` (marcas) e abrir o PR da implementação, com as `Q-VAL-` e os SC humanos como pendências (FR-10139) e a seção "Operação e ajuda" do plano (FR-10140); o merge é do usuário, e depois do #655 e do #656

## Dependencies & Execution Order

- Phase 2 bloqueia tudo. US1 antes de US2 (o cartão de modelo é o que US2 completa). US3 independe
  de US1/US2 (mexe no seletor do Evento, mas no mesmo `_etapa.html` — fazer depois de US2 para não
  disputar o arquivo). US4 depende de T002 (pendentes) para a FR-10144, e do resto não. US5 é texto.
- Paralelos: T003 com T004–T006; T018 com T019; T028 com T029.

## Implementation Strategy

MVP = US1 + US2 (o que a v3 aprovou como essencial: pré-preenchimento e confirmação). Depois US3,
US4 e US5, cada uma verificável sozinha. A integração definitiva espera a sessão com os elaboradores.
