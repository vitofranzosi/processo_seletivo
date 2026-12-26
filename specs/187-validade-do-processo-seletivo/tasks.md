# Tasks: Validade do processo seletivo

**Input**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/`, `quickstart.md`

**Tests**: exigidos. A Constituição (princípio V) pede cobertura específica de publicação,
retificação, temporalidade e concorrência. Rodar contra PostgreSQL, com o banco `ps_187` (`make
test-pg DB_NAME=ps_187`).

**Escopo**: incremento A (US1 e US6) e incremento B (US2 a US5). Caminhos relativos a `backend/`.

## Phase 1: Setup

- [X] T001 Ambiente isolado. `uv sync --extra dev`; `.env` da worktree com `DB_NAME=ps_187` e `POSTGRES_DB=ps_187`; `make preparar DB_NAME=ps_187`.

## Phase 2: Foundational

- [X] T002 Contas puras em `processo_seletivo/divulgacao/domain/validade.py`:
  - `somar_meses`;
  - `meses_da_regra`;
  - `termino(inicio, regra, n)`;
  - `fim_do_dia`;
  - `condicao(...)`, que devolve `Situacao`;
  - `prorrogacao_admissivel(regra, n)`;
  - `restantes`;
  - `limite_potencial`;
  - `concede(antes, depois)`.

  Referências: T-013, data-model.
- [X] T003 [P] Testes de unidade das contas em `tests/unit/divulgacao/test_validade_calendario.py`: fim de mês, 29/02, prorrogação sobre o início, fuso, condição nos cinco casos e `concede`. SC-3104.
- [X] T004 Forma e normalização da regra em `processo_seletivo/editais/domain/validade.py`: constantes, `normalizar(regra)` e `problemas(regra)`. Referência: T-002.
- [X] T005 Coluna `Edital.validade` em `processo_seletivo/processos/models.py`, com a migration `processo_seletivo/processos/migrations/0006_validade.py`.
- [X] T006 Degrau 29. Em `processo_seletivo/shared/canonical.py`: `SCHEMA_VERSION` e o comentário. Em `processo_seletivo/publicacoes/domain/elevacao.py`: `DEGRAUS_DA_RAIZ[29]`. Em `processo_seletivo/publicacoes/application/publish_edital.py`: a chave `validity` no snapshot.
- [X] T007 [P] Contrato da elevação em `tests/contract/test_elevacao_degrau_29.py`: o acervo vira `null`, e um snapshot com regra a preserva. Ajustar o censo em `tests/integration/publicacoes/test_elevacao_de_versao.py`.

## Phase 3: User Story 1 — declarar e publicar a regra (P1) · incremento A

**Independent Test**: compor, publicar e ler a cláusula no PDF, na Revisão e no portal.

- [X] T008 [US1] Função de redação `clausula_da_validade(regra)` em `processo_seletivo/publicacoes/infrastructure/pdf.py`, e o encaixe na apresentação plana (`_norma_da_secao`, `norma_acrescentada`). Referência: T-003.
- [X] T009 [US1] Lugar `VALIDADE`: em `processo_seletivo/editais/domain/secoes.py`, a constante e a `SecaoApresentada`; em `processo_seletivo/publicacoes/infrastructure/apresentacao.py`, `_lugar_presente`, `COMPOSICAO_DO_LUGAR` e `_SUBSECAO_DO_LUGAR`. Ajustar `tests/unit/editais/test_catalogo_apresentado.py`. Referência: T-004.
- [X] T010 [US1] Comando `atualizar_validade` (compare_and_swap e trilha) em `processo_seletivo/editais/application/validade.py`.
- [X] T011 [US1] Composição: leitura dos rádios e campos em `processo_seletivo/interface/forms.py`; gravação na etapa Conteúdo em `processo_seletivo/interface/views.py` (`_gravar_etapa`, contexto da etapa); o grupo em `processo_seletivo/interface/templates/interface/compor_conteudo.html`; a divulgação progressiva no JavaScript e na folha da etapa. UX-1100, UX-1101.
- [X] T012 [US1] Validação na publicação, em `processo_seletivo/editais/domain/validation.py`: o impeditivo de forma e a advertência `COMPLEMENTO_DA_VALIDADE_REPETE_PRAZO` (T-005). A pendência aponta para a etapa em `DESTINO_DA_PENDENCIA`.
- [X] T013 [US1] Revisão: o bloco "Validade do processo seletivo", a partição `_LIDOS_POR_COLECAO[RAIZ]` e `NAO_MOSTRADOS`, em `processo_seletivo/interface/revisao.py`.
- [X] T014 [US1] Mutabilidade dos quatro campos e `PODE_PASSAR_A_EXISTIR` em `processo_seletivo/editais/domain/mutabilidade.py`; os campos na tela da Retificação (`CAMPOS_RAIZ`, opções dos `REFERENCIA`) em `processo_seletivo/interface/retificacao.py`; os rótulos em `processo_seletivo/publicacoes/domain/alteracoes.py`. Ajustar a contagem em `tests/interface/test_campos_vem_do_contrato.py` e o Edital máximo em `tests/contract/test_mutabilidade.py`.
- [X] T015 [P] [US1] Reaproveitamento (a coluna, sem registros) em `processo_seletivo/editais/application/reaproveitamento.py`.
- [X] T016 [P] [US1] Importação em `processo_seletivo/editais/importacao/recursos/esquema.json`, `traducao.py` e `NUCLEO.md`, e a aplicação em `processo_seletivo/editais/application/importacao.py`. FR-8948.
- [X] T017 [P] [US1] Assistente: a cobertura de `/validity` (e `VERSAO_DO_ESQUEMA`) em `processo_seletivo/duvidas/domain/cobertura.py`, e a cláusula na fonte da seção em `processo_seletivo/duvidas/domain/fontes.py`. FR-8949.
- [X] T018 [P] [US1] Testes da cláusula, das três formas e dos dois marcos em `tests/unit/editais/test_clausula_da_validade.py`: a amostra de seis FIC e seis de bolsista e "uma única vez" só em `ONCE`. SC-3101.
- [X] T019 [P] [US1] Testes de interface em `tests/interface/test_compor_validade.py`: composição; prévia idêntica ao PDF; advertência; Revisão; reaproveitamento; importação. SC-3100.

## Phase 4: User Story 2 — registrar o início (P1) · incremento B

**Independent Test**: com a regra e uma definitiva, registrar o início e ver o término.

- [X] T020 [US2] Modelos `InicioDaValidade` e `ProrrogacaoDaValidade` (`_AppendOnly`, constraints) em `processo_seletivo/divulgacao/models.py`, com a migration de tabelas e gatilhos em `processo_seletivo/divulgacao/migrations/`.
- [X] T021 [US2] As duas tabelas em `TABELAS_APPEND_ONLY`, em `processo_seletivo/seguranca/papeis.py`. Ajustar as contagens em `tests/migrations/test_migrations.py` e o `M` (85) no `AGENTS.md`.
- [X] T022 [US2] Selector `situacao_da_validade` e `publicacoes_definitivas_vigentes`, com a sugestão, em `processo_seletivo/divulgacao/application/validade.py`. Referência: T-011.
- [X] T023 [US2] Atos `registrar_inicio` e `corrigir_inicio` em `processo_seletivo/divulgacao/application/validade.py`. Referência: `contracts/atos.md`.
- [X] T024 [US2] Tela "Registrar início da validade" e "Corrigir": rota, view e template, em `processo_seletivo/interface/views.py`, `urls.py` e `templates/interface/inicio_da_validade.html`. Tela 3 de `contracts/tela.md`.
- [X] T025 [P] [US2] Testes de integração do início em `tests/integration/divulgacao/test_inicio_e_prorrogacao.py` (classe `TestOInicio`): recusas, sugestão, ato externo, correção, idempotência e append-only.

## Phase 5: User Story 3 — recusar provimento fora da validade (P1) · incremento B

**Independent Test**: depois do término, convocar e acrescentar são recusados, e o documento da convocada anterior é aceito.

- [X] T026 [US3] `exigir_validade_para_provimento` em `processo_seletivo/divulgacao/application/validade.py`, com o recorte com definitiva (D-004).
- [X] T027 [US3] A chamada em `processo_seletivo/convocacao/application/convocar.py`: em `convocar`, só para chamada nova, com o argumento `instante_do_provimento`; em `convocar_em_sequencia`, antes do laço. E o instante do ato externo em `processo_seletivo/convocacao/application/externa.py`.
- [X] T028 [US3] A chamada em `processo_seletivo/ocupacao/application/acrescimo.py` e em `processo_seletivo/ocupacao/application/acrescimo_do_perfil.py`.
- [X] T029 [US3] A recusa com caminho nas telas de convocação e de ocupação, em `processo_seletivo/interface/views.py`: o caminho para o registro do início, quando o código é `inicio_da_validade_nao_registrado`. UX-1103.
- [X] T030 [P] [US3] Testes em `tests/integration/convocacao/test_provimento_e_validade.py`. Recusados: titulares, suplente, acréscimo da 097, acréscimo da 184 e chamada externa. Aceitos: correção, documento, desfecho e não preenchida. O limite de 23h59min59s; o recorte com e sem definitiva; o Edital sem regra. SC-3102, SC-3103, SC-3108.

## Phase 6: User Story 4 — prorrogar (P1) · incremento B

**Independent Test**: prorrogar uma vez, ver o término novo e o documento, e ver a segunda recusada.

- [X] T031 [US4] Documento da prorrogação (PDF/A, `METRICA_DO_EDITAL`) em `processo_seletivo/divulgacao/infrastructure/validade.py`.
- [X] T032 [US4] O ato `prorrogar` em `processo_seletivo/divulgacao/application/validade.py`. Referência: `contracts/atos.md`.
- [X] T033 [US4] A tela "Registrar prorrogação", com a conferência: rota, view e template em `processo_seletivo/interface/views.py`, `urls.py` e `templates/interface/prorrogacao_da_validade.html`. Tela 5.
- [X] T034 [US4] Portal: rota do documento, `_documentos_do_edital.html` e a condição da lista, em `processo_seletivo/portal/views.py`, `urls.py` e `templates/portal/_documentos_do_edital.html`.
- [X] T035 [P] [US4] Testes em `tests/integration/divulgacao/test_inicio_e_prorrogacao.py` (classe `TestAProrrogacao`): as três formas; esgotada; sem definição institucional; expirada; concorrência de 100 pares; idempotência; documento PDF/A determinístico. SC-3105.

## Phase 7: User Story 5 — validade junto do estado (P2) · incremento B

**Independent Test**: um Edital encerrado com validade vigente mostra as duas informações na gestão e no portal.

- [X] T036 [US5] O bloco "Validade do processo seletivo" na página do Edital, em `processo_seletivo/interface/centro_do_edital.py` e `templates/interface/centro_do_edital.html`, com a folha. Tela 4.
- [X] T037 [US5] A providência do Andamento (início pendente; expira em ≤ 60 dias) em `processo_seletivo/interface/andamento.py`, e o reflexo em "O que fazer agora" do Centro.
- [X] T038 [US5] A advertência por Edital com validade vigente na confirmação de "Encerrar Processo", em `processo_seletivo/interface/encerramento.py` e `templates/interface/processo_confirmar.html`.
- [X] T039 [US5] Portal: a linha da validade em `processo_seletivo/portal/views.py` e `templates/portal/_periodo.html`. Tela 8.
- [x] T040 *(Não feita nesta entrega: a leitura em lote não coube; pendência registrada em `rastreabilidade.md`.)* [US5] A faixa da lista de Processos, em lote, só se couber no orçamento de consultas: `processo_seletivo/interface/trabalho.py` (T-012). Se não couber, registrar a pendência em `rastreabilidade.md`.
  *(26/12/2026, `225`: feita na ampliação de 15/12, a FR-8950 a FR-8952.)*
- [X] T041 [P] [US5] Testes de interface em `tests/interface/test_validade_na_operacao.py`: o bloco nas cinco condições; a providência; o encerramento do Processo; o portal encerrado e vigente; o expirado com atos. SC-3107.

## Phase 8: User Story 6 — estruturar legados (P3) · incremento A

**Independent Test**: acrescentar a regra por Retificação a um Edital publicado sem ela.

- [X] T042 [US6] O nascimento de `validity` na raiz da tela da Retificação, em `processo_seletivo/interface/retificacao.py` (T-016).
- [X] T043 [US6] A conferência `_recusar_mudanca_da_validade` em `processo_seletivo/publicacoes/application/retificacoes.py`. D-009. *(A antecipação em "Ver o que vai mudar" não estava feita: ver T058.)*
- [X] T044 [P] [US6] Testes em `tests/integration/publicacoes/test_retificacao_da_validade.py`: a tabela da D-009; o nascimento em legado; os atos anteriores preservados.

## Phase 9: Polish

- [X] T045 `rastreabilidade.md`: cada FR e SC → teste ou tela.
- [X] T046 `make lint check` e `make test-pg DB_NAME=ps_187` com a suíte inteira, sem falha.
- [X] T047 O roteiro do `quickstart.md` pelo navegador, com a captura das telas 1, 3, 4, 5, 7 e 8.
- [X] T048 Auditoria de UI/UX das telas novas (vocabulário, 375 px, teclado, foco, contraste), com o relatório na pasta da spec.

## Phase 10: Ampliação de 15/12 — a validade nas superfícies de gestão (US7)

Espécie de cada tarefa: **[DEF]** defeito, **[ABERTO]** requisito da 187 não atendido, **[AMP]**
ampliação autorizada (D-012).

- [X] T050 [US7] [DEF] A leitura num instante: `inicio_vigente` e `_prorrogacoes` com `ate`, e `situacao_da_validade` por elas, em `processo_seletivo/divulgacao/application/validade.py` (FR-8957).
- [X] T051 [US7] A leitura em lote `leituras_em_lote` e as frases `frase_da_lista`, em `processo_seletivo/divulgacao/application/validade.py`, com `validades_vigentes` em `processo_seletivo/publicacoes/application/selectors.py` (FR-8952, FR-8962; T-017).
- [X] T052 [US7] [DEF] O Histórico: `_atos_da_conducao` em `processo_seletivo/auditoria/selectors.py`; os rótulos em `processo_seletivo/interface/relatorio_trilha.py` (FR-8953; T-019).
- [X] T053 [US7] [ABERTO] [AMP] A Lista de Processos: o recorte e a frase em `processo_seletivo/interface/lista_de_processos.py`; o `id__in` em `processo_seletivo/processos/application/selectors.py`; a view e `interface/lista.html` (FR-8950, FR-8951; T-018).
- [X] T054 [US7] [AMP] O relatório do Edital e o PDF: `processo_seletivo/interface/relatorio_do_edital.py`, `relatorio_pdf.py` e o template (FR-8954 a FR-8956; T-020).
- [X] T055 [US7] [AMP] O consolidado: `processo_seletivo/interface/relatorio_consolidado.py` e `relatorio_consolidado_pdf.py` (FR-8958; T-021).
- [X] T056 [US7] [AMP] A Agenda: `processo_seletivo/interface/agenda.py` e os templates dela (FR-8959, FR-8960; T-022).
- [X] T057 [US7] [DEF] A vitrine: `processo_seletivo/portal/leitura.py` e `_cartao_da_selecao.html` (FR-8961; T-023).
- [X] T058 [US7] [ABERTO] A antecipação da recusa da D-009 em "Ver o que vai mudar" (`interface/views.py`), que a T043 dava por feita e não estava.
- [X] T059 [US7] [ABERTO] SC-3105: as prorrogações concorrentes em paralelo, em `tests/integration/divulgacao/test_validade_em_execucao.py`.
- [X] T060 [P] [US7] Testes: `tests/interface/test_validade_nas_superficies.py` (Lista, filtro, orçamento, Histórico, Agenda, vitrine, a mesma data em toda superfície) e os do relatório e do consolidado.
- [X] T061 [US7] As specs `099`, `100`, `101` e `129` citam a ampliação; `rastreabilidade.md`, a Visão do Sistema e a nota das Novidades.
- [X] T062 [US7] Suíte inteira, auditoria de UI das superfícies (375 px, teclado, vocabulário) e `/speckit-analyze`.

## Dependencies

- O Foundational (T002–T007) vem antes de tudo.
- US1 (T008–T019) é o incremento A. Não depende de B.
- US2 (T020–T025) depende do Foundational e de US1, porque precisa de Edital publicado com regra.
- US3 e US4 dependem de US2: o início e as tabelas.
- US5 depende de US2, de US3 e de US4.
- US6: a T043 depende de US2, porque lê os registros. A T042 depende de US1.
- US7: a T050 e a T051 vêm antes das demais da fase 10; a T054 vem antes da T055, porque o
  consolidado soma os fatos do relatório. A T053, a T054, a T056 e a T057 tocam arquivos distintos.

## Parallel opportunities

T003 ∥ T004; T015 ∥ T016 ∥ T017 ∥ T018; as tarefas de testes [P] de cada fase, junto com a
implementação de outra fase já pronta.

## Implementation strategy

- **MVP**: Foundational + US1 (a regra publicada). É o incremento A, demonstrável sozinho.
- **Depois**: o incremento B, em US2 → US3 → US4 → US5, e a US6 ao fim.
- **Commits**: um por fase.
