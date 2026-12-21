# Rastreabilidade — 201

Uma linha por identificador em negrito da [spec](spec.md). Tarefas em [tasks.md](tasks.md); caminhos de teste relativos a `backend/`.

**Esta matriz é da implementação com o catálogo vazio** (21/12/2026). O código é exercitado pelo modelo sintético de teste (research T-015); as linhas marcadas **pendente** dependem de cada modelo real, que entra num PR próprio depois da revisão de domínio dele (T042–T051). **Os testes provam compatibilidade, e não adequação** (FR-10433).

| Requisito | Tarefas | Testes / verificação |
|---|---|---|
| FR-10400 | T002, T006, T021 | `tests/interface/test_modelos_de_referencia.py` (`test_sem_modelo_da_instituicao…`), `tests/unit/editais/test_referencia.py` |
| FR-10401 | T006, T012 | `tests/unit/editais/test_referencia.py` (regras 7 e do modelo); o registro real de cada modelo é T049–T051, num PR por modelo |
| FR-10402 | T006 | `tests/unit/editais/test_referencia.py` (regras 1 e 2), `tests/integration/editais/test_aplicacao_de_referencia.py` (o evento grava chave, versão e resumo) |
| FR-10403 | T006, T012 | `tests/unit/editais/test_referencia.py` (`test_regra_1_o_arquivo_alterado…`) |
| FR-10404 | T006, T035 | `tests/unit/editais/test_referencia.py` (regra 6), `tests/integration/editais/test_versoes_de_referencia.py` (o derivado da versão 1 com a 2 atual) |
| FR-10405 | T005, T015 | `tests/unit/publicacoes/test_elevacao_ate.py`, `tests/integration/editais/test_aplicacao_de_referencia.py` |
| FR-10406 | T007, T012 | `tests/unit/editais/test_referencia.py` (regra 3) |
| FR-10407 | T007, T012 | `tests/unit/editais/test_referencia.py` (regra 8) |
| FR-10408 | T006, T035 | `tests/unit/editais/test_referencia.py` (`test_o_modelo_retirado…`), `tests/integration/editais/test_versoes_de_referencia.py` |
| FR-10409 | T021, T040 | `tests/interface/test_modelos_de_referencia.py` (duas seções, etiqueta de origem) |
| FR-10410 | T014, T021 | `tests/interface/test_modelos_de_referencia.py` |
| FR-10411 | T021, T040 | `tests/interface/test_modelos_de_referencia.py` (`test_o_filtro_que_esvazia_uma_secao…`) |
| FR-10412 | T019, T020 | `tests/interface/test_modelos_de_referencia.py` (`test_o_detalhe_sem_destino…`) |
| FR-10413 | T020 | `tests/interface/test_modelos_de_referencia.py` ("Leia o modelo inteiro", distâncias) |
| FR-10414 | T016, T019 | `tests/integration/editais/test_aplicacao_de_referencia.py` (conferência), `tests/interface/test_modelos_de_referencia.py` |
| FR-10415 | T021, T041 | `tests/interface/test_modelos_de_referencia.py` |
| FR-10416 | T003, T015 | `tests/integration/editais/test_aplicacao_de_referencia.py`, `tests/integration/editais/test_modelos_de_referencia.py` |
| FR-10417 | T003, T015 | `tests/integration/editais/test_aplicacao_de_referencia.py`; não regressão em `tests/integration/editais/test_modelos_de_edital.py`, `tests/interface/test_modelos_de_edital.py`, `tests/integration/editais/test_reaproveitamento.py` |
| FR-10418 | T015 | `tests/integration/editais/test_aplicacao_de_referencia.py` (idempotência, retirada no intervalo) |
| FR-10419 | T015, T019 | `tests/integration/editais/test_aplicacao_de_referencia.py`, `tests/interface/test_modelos_de_referencia.py` (confirmação com a âncora) |
| FR-10420 | T015, T027 | `tests/integration/editais/test_aplicacao_de_referencia.py`, `tests/authorization/test_modelos_de_referencia.py` |
| FR-10421 | T015, T035 | `tests/integration/editais/test_versoes_de_referencia.py` (a aplicação seguinte entrega a versão 2) |
| FR-10422 | T015 | `tests/integration/editais/test_aplicacao_de_referencia.py` (`test_a_recusa_do_dominio…`) |
| FR-10423 | T008, T015 | `tests/unit/editais/test_referencia.py`, `tests/integration/editais/test_aplicacao_de_referencia.py` |
| FR-10424 | T015 | `tests/integration/editais/test_aplicacao_de_referencia.py` (`test_o_evento_guarda_tudo…`) |
| FR-10425 | T031 | `tests/interface/test_modelos_de_referencia.py` (`test_o_banner_nao_depende_do_catalogo…`), `tests/integration/editais/test_versoes_de_referencia.py` |
| FR-10426 | T005, T034 | `tests/unit/publicacoes/test_elevacao_ate.py`, `tests/integration/editais/test_modelos_de_referencia.py`, `tests/integration/editais/test_versoes_de_referencia.py` |
| FR-10427 | T033 | `tests/integration/editais/test_aplicacao_de_referencia.py`, `tests/integration/editais/test_versoes_de_referencia.py` |
| FR-10428 | T009, T037 | `tests/unit/editais/test_referencia.py`, `tests/unit/editais/test_modelos_de_edital.py` |
| FR-10429 | T031, T037 | `tests/interface/test_modelos_de_referencia.py` (`test_o_banner_nomeia…`) |
| FR-10430 | T028, T029 | `tests/integration/editais/test_modelos_de_referencia.py` |
| FR-10431 | T028, T030 | `tests/integration/editais/test_modelos_de_referencia.py`, `tests/unit/editais/test_referencia.py` |
| FR-10432 | T012 | `tests/unit/editais/test_referencia.py` (regra 7) |
| FR-10433 | T020, T028 | `tests/integration/editais/test_modelos_de_referencia.py` (docstring), `modelo_de_referencia.html`, `editais/referencia/catalogo.py` |
| FR-10434 | T027 | `tests/authorization/test_modelos_de_referencia.py` |
| FR-10435 | T014, T027 | `tests/authorization/test_modelos_de_referencia.py` |
| FR-10436 | T020, T027 | `tests/authorization/test_modelos_de_referencia.py`, `tests/interface/test_modelos_de_referencia.py` |
| FR-10437 | T004, T013, T040 | `tests/unit/editais/test_modelos_de_edital.py`, `tests/interface/test_modelos_de_referencia.py`; `tests/integration/editais/test_modelos_de_edital.py`, `tests/interface/test_modelos_de_edital.py`, `tests/integration/editais/test_reaproveitamento.py` |
| FR-10438 | T022 | `tests/interface/test_modelos_de_referencia.py` (critério central), `tests/interface/test_modelos_de_edital.py` |
| FR-10439 | T017, T025 | `tests/integration/editais/test_aplicacao_de_referencia.py`, `tests/integration/editais/test_modelos_de_referencia.py`, `tests/interface/test_modelos_de_referencia.py` |
| FR-10440 | T043, T051 | **pendente** — cada modelo real entra num PR próprio, depois da conferência e da revisão de domínio |
| FR-10441 | T049, T050 | **pendente** — idem; o roteiro guiado do modelo 1 está em `doc/revisao-de-dominio-dos-modelos-de-referencia/` |
| FR-10442 | T006, T012 | `tests/unit/editais/test_referencia.py` (regra 4) |
| FR-10443 | T015 | `tests/integration/editais/test_aplicacao_de_referencia.py` (`test_sem_data_valida…`), `tests/interface/test_modelos_de_referencia.py` |
| FR-10444 | T008, T011 | `tests/unit/editais/test_referencia.py` |
| FR-10445 | T008, T011 | `tests/unit/editais/test_referencia.py` (`test_so_o_cronograma_se_move…`) |
| FR-10446 | T015 | `tests/integration/editais/test_aplicacao_de_referencia.py` (`test_a_mesma_chave_com_outra_data…`) |
| FR-10447 | T016 | `tests/integration/editais/test_aplicacao_de_referencia.py` (`test_a_conferencia_sem_data…`) |
| FR-10448 | T044 | **pendente** no texto de cada modelo real; a forma, em `tests/unit/editais/test_referencia.py` (regra 9 sobre todo texto livre) |
| FR-10449 | T007, T012 | `tests/unit/editais/test_referencia.py` (regra 5) |
| FR-10450 | T007, T009, T037 | `tests/unit/editais/test_referencia.py`, `tests/interface/test_modelos_de_referencia.py` |
| FR-10451 | T009, T038 | `tests/unit/editais/test_referencia.py`, `tests/interface/test_modelos_de_referencia.py` (prévia do documento) |
| FR-10452 | T007, T012 | `tests/unit/editais/test_referencia.py` (regra 5) |
| FR-10453 | T039 | `tests/integration/editais/test_aplicacao_de_referencia.py` (`test_os_achados_do_derivado…`) |
| FR-10454 | T008, T019, T026 | `tests/unit/editais/test_referencia.py`, `tests/integration/editais/test_aplicacao_de_referencia.py`, `tests/interface/test_modelos_de_referencia.py` |
| FR-10455 | T026 | `tests/interface/test_modelos_de_referencia.py` (`test_a_data_alterada_no_cronograma…`) |
| FR-10456 | T009, T037 | `tests/unit/editais/test_referencia.py`, `tests/interface/test_modelos_de_referencia.py` |
| FR-10457 | T007, T012 | `tests/unit/editais/test_referencia.py` (regra 9) |
| FR-10458 | T038 | `tests/interface/test_modelos_de_referencia.py` (`test_a_previa_do_documento…`) |
| FR-10459 | T029, T030 | `tests/integration/editais/test_modelos_de_referencia.py` (simulação por Perfil, efeito trocado) |
| UX-2100 | T020, T021 | `tests/interface/test_modelos_de_referencia.py` |
| UX-2101 | T020 | `tests/interface/test_modelos_de_referencia.py` |
| UX-2102 | T020 | `modelo_de_referencia.html`; `tests/interface/test_modelos_de_referencia.py` |
| UX-2103 | T020 | `tests/interface/test_modelos_de_referencia.py` |
| UX-2104 | T023 | `tests/interface/test_acessibilidade.py` (classe e folha, CSP sem inline); 375 px conferido na prévia |
| UX-2105 | T019 | `tests/interface/test_modelos_de_referencia.py` (recusa junto do campo) |
| UX-2106 | T009, T031, T037 | `tests/unit/editais/test_referencia.py`, `tests/interface/test_modelos_de_referencia.py` |
| UX-2107 | T021 | `tests/interface/test_modelos_de_referencia.py` |
| UX-2108 | T020 | `tests/interface/test_modelos_de_referencia.py` (`test_as_datas_calculadas…`) |
| SC-4200 | T025 | `tests/interface/test_modelos_de_referencia.py` (`test_numa_base_sem_publicacao…`), com o modelo sintético; **com ao menos um modelo real, pendente** (T051) |
| SC-4201 | T026 | `tests/interface/test_modelos_de_referencia.py` |
| SC-4202 | T017 | `tests/integration/editais/test_aplicacao_de_referencia.py` |
| SC-4203 | T035 | `tests/integration/editais/test_versoes_de_referencia.py` |
| SC-4204 | T035 | `tests/integration/editais/test_versoes_de_referencia.py` |
| SC-4205 | T030 | `tests/integration/editais/test_modelos_de_referencia.py` (`test_um_valor_que_a_regra_vigente…`) |
| SC-4206 | T012 | `tests/unit/editais/test_referencia.py` |
| SC-4207 | T004, T022 | `tests/integration/editais/test_modelos_de_edital.py`, `tests/interface/test_modelos_de_edital.py`, `tests/integration/editais/test_reaproveitamento.py`; mudaram só as asserções do nome do ponto de partida |
| SC-4208 | T023, T026 | `tests/interface/test_acessibilidade.py`; 375 px e console conferidos na prévia (T057) |
| SC-4209 | T058 | **pendente — validação humana** |
| SC-4210 | T005, T035 | `tests/unit/publicacoes/test_elevacao_ate.py`, `tests/integration/editais/test_versoes_de_referencia.py` |
| SC-4211 | T012, T038 | `tests/unit/editais/test_referencia.py`, `tests/interface/test_modelos_de_referencia.py` |
