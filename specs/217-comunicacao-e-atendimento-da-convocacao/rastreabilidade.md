# Rastreabilidade: Comunicação e atendimento da convocação

A coluna *Prova* é a prevista. Os testes que a cumprem, a partir de `backend/tests/`:

| Assunto | Teste |
|---|---|
| Conteúdo e degrau 32 | `contract/test_elevacao_degrau_32.py` |
| Impedimentos da publicação e da Retificação | `unit/editais/test_atendimento_da_convocacao.py` |
| Frases do documento | `unit/publicacoes/test_frases_do_atendimento.py` |
| Etapa Perfis, aplicar a todos e Revisão | `interface/test_atendimento_na_elaboracao.py` |
| Conferência de convocar, cartão e Retificação | `interface/test_atendimento_na_conferencia.py` |
| Forma efetiva, aceite, lote e regularização | `integration/convocacao/test_atendimento_do_edital.py` |
| Página, acompanhamento, e-mail e relação | `interface/test_portal_atendimento_do_edital.py` |
| Formalização e número de consultas | `integration/convocacao/test_leitores_da_lista.py` |
| Recebimento | `integration/convocacao/test_recebimento_presencial.py`, `interface/test_recebimento_presencial_na_tela.py` |
| Dúvidas | `unit/duvidas/test_atendimento_da_convocacao.py` |
| Modelos do GPS | `integration/editais/test_atendimento_nos_modelos_do_gps.py` |
| Treinamento | `integration/treinamento/test_cenarios_do_atendimento.py` |
| Larguras, teclado e sem script | `navegador/test_jornada_do_atendimento_217.py` |

| Requisito | Tarefa | Prova |
|---|---|---|
| FR-12000 | T011, T012, T013 | contrato do conteúdo |
| FR-12001, FR-12003 | T024, T029 | teste de não dedução |
| FR-12002, FR-12004 | T013, T014, T015 | unidade |
| FR-12005 | T045 | P-07 |
| FR-12006 | T013, T021, T024 | CA-1 |
| FR-12007 | T025 | SC-5803 |
| FR-12008 | T024, T026 | tela e Revisão |
| FR-12010 a FR-12017 | T020, T021 | CA-1, E2E-7 |
| FR-12020, FR-12021 | T022, T023 | documento |
| FR-12022 | T022 | CA-2 |
| FR-12023 | T011, T027 | CA-9, E2E-5 |
| FR-12024 | T011, T012 | elevação |
| FR-12025 | T028 | dúvidas |
| FR-12030 a FR-12037 | T030, T031, T033 | CA-10, E2E-4, E2E-6 |
| FR-12038 | T034 | CA-9 |
| FR-12039 | T032 | CA-10 |
| FR-12040 | T033 | conferência |
| FR-12050, FR-12051 | T042 | CA-3 |
| FR-12052 | T044 | P-04 |
| FR-12053 a FR-12056 | T040, T043 | CA-4, CA-5, E2E-2, E2E-3 |
| FR-12057, FR-12058 | T041, T047 | CA-11, CA-14 |
| FR-12060 | T060, T062, T063 | E2E-1 |
| FR-12061 | T065 | CA-7 |
| FR-12062 a FR-12064 | T060, T061 | CA-6, CA-8 |
| FR-12065 | T064 | P-08, P-09 |
| FR-12066 | T065 | CA-5 |
| FR-12067 | T064 | CA-13 |
| FR-12070, FR-12071 | T014, T045 | matriz, SC-5808 |
| FR-12072, FR-12073 | T046 | P-13 a P-15, CA-12 |
| FR-12074 | T048 | relação congelada |
| FR-12075 | T045 | P-04, P-05 |
| FR-12080 | T070, T072, T073 | SC-5807 |
| FR-12081 | T071 | registro da revisão |
| FR-12082 | T016, T074 | cenários |
| FR-12090 a FR-12092 | T062, T082 | leitura do diff e testes de hoje |
| UX-3600, UX-3601 | T024 | tela |
| UX-3602 | T033 | conferência |
| UX-3603 | T063 | formulário |
| UX-3604 | T064 | P-08, P-10 |
| UX-3605, UX-3606 | T024, T049, T081 | navegador e capturas |
| SC-5800 | T049 | P-01 a P-18 |
| SC-5801 | T085 | com pessoas |
| SC-5802, SC-5809 | T033 | contagem de campos |
| SC-5803 | T025 | sete Perfis |
| SC-5804 | T022, T050 | acervo |
| SC-5805 | T041, T043 | E2E-2 |
| SC-5806 | T020, T073 | E2E-7 |
| SC-5807 | T073 | os seis |
| SC-5808 | T049 | comparação dos textos |
| SC-5810 | T063 | dois cliques |
| SC-5811 | T050 | contagem de consultas |
