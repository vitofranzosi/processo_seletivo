# Rastreabilidade: Atendimento da convocação

Os testes são os previstos nas tarefas; os nomes finais entram na T082.

| Requisito | Tarefa | Prova |
|---|---|---|
| FR-11800, FR-11801 | T010, T011, T012, T016, T019 | matriz M-01 a M-23, CA-U1 |
| FR-11802 | T011, T066 | M-15, M-16, E2E-4 |
| FR-11803 | T014 | M-01 |
| FR-11804, FR-11805 | T011, T016 | M-01, CA-U5, CA-U6 |
| FR-11806 | T012 | CA-F2 |
| FR-11807 | T013 | teste cruzado portal e gestão |
| FR-11808 | T011, T019 | M-02, M-05, M-09 |
| FR-11809 | T020 | M-03, M-10, M-14 |
| FR-11810 | T011 | M-19 |
| FR-11811 | T018 | CA-U7, testes da `208` |
| FR-11812 | T021 | CA-F1 |
| FR-11813 | T015 | unidade |
| FR-11814 | T010 | testes de hoje da `118`, `121` e `150` |
| FR-11815 | T022 | SC-5606 |
| FR-11816, FR-11819 | T025, T026 | SC-5610, M-27 |
| FR-11817, FR-11818, FR-11820 | T025, T027 | matriz |
| FR-11821 | T028 | CA-F1 |
| FR-11822 | T029 | os testes da Entrega A, sem mudança |
| FR-11823 | T025, T029 | em todos os cenários da jornada |
| FR-11830 a FR-11835 | T034, T035, T036, T038 | CA-C1 a CA-C5, E2E-1, E2E-5, E2E-6 |
| FR-11836 | T037 | CA-C8, E2E-9 |
| FR-11837 a FR-11839 | T004, T031, T032 | CA-C6, CA-C7, CA-C9 |
| FR-11840 | T070 | E2E-8 |
| FR-11841 | T004, T040 | mensagem individual |
| FR-11842, FR-11843 | T033, T050, T051, T052 | CA-C10, E2E-7, teste de autorização |
| FR-11844 | T053 | E2E-7 |
| FR-11845 | T034 | chave desligada e religada |
| FR-11846 | T041 | tela do aviso manual |
| FR-11847 | T003, T037 | guardião das situações de mensagem |
| FR-11848 | T035, T050 | CA-C4, CA-C10 |
| FR-11870 | T004, T005 | unidade |
| FR-11871 | T060, T062 | CA-F3 |
| FR-11872, FR-11873 | T063 | CA-F4 |
| FR-11874 | T060, T061, T062, T063, T071 | CA-F6, E2E-8 |
| FR-11875 | T060 | CA-F5 |
| FR-11876 | T065, T066, T067 | SC-5603, E2E-2 |
| FR-11877, FR-11878 | T064 | conferência |
| FR-11879 | T068 | CA-F7, E2E-10 |
| FR-11880 | T060, T066 | CA-U9 |
| FR-11881 | T073, T075 | CA-F9, M-24 a M-26 |
| FR-11882 | T074 | CA-F9 |
| FR-11883, FR-11884 | T073 | CA-F10 |
| FR-11886 | T064, T071 | correção |
| FR-11885 | nenhuma | cumprida pela `217` |
| FR-11890 | T042 | CA-F8 |
| FR-11891 | T065 | versão 1 igual |
| FR-11892 | T039 | conferência da regularização |
| FR-11893 | T084 | leitura do diff |
| FR-11894 | T036, T062 | trilha |
| FR-11895 | T002 | ordem das tarefas ◆ |
| UX-3400, UX-3402, UX-3404 | T016, T023 | CA-U1, CA-U3 a CA-U5 |
| UX-3401 | T023 | CA-U2 |
| UX-3403 | T017 | CA-U6 |
| UX-3405 | T006 | varreduras |
| UX-3406 | T038 | CA-C5 |
| UX-3407 | T064 | CA-U8 |
| UX-3409 | T027 | capturas |
| UX-3408 | T017, T081 | capturas ao lado dos protótipos |
| SC-5600 | T023 | matriz |
| SC-5601, SC-5605 | T034 | CA-C1, CA-C2 |
| SC-5602 | T042 | equivalência |
| SC-5603 | T067 | comparação dos quatro textos |
| SC-5604 | T064 | CA-U8 |
| SC-5606 | T022, T051 | contagem de consultas |
| SC-5607 | T086 | com pessoas |
| SC-5608 | T053, T054 | E2E-7 |
| SC-5609 | T068, T069 | E2E-10 |
| SC-5610 | T025, T029, T075 | a matriz inteira |

## Os testes da Entrega B

| Arquivo | O que prende |
|---|---|
| `tests/unit/avisos/test_texto_da_convocacao.py` | FR-11837 a FR-11840: o texto, o HTML igual a ele e o prazo em destaque |
| `tests/integration/avisos/test_aviso_da_convocacao.py` | FR-11830, FR-11832 a FR-11836, FR-11843, FR-11845, FR-11848: um por pessoa, a falha que não impede, a releitura e o reenvio |
| `tests/interface/test_avisos_na_convocacao.py` | FR-11831, FR-11842 a FR-11844: quem será avisado, o cartão, o reenvio e a providência |
| `tests/integration/avisos/test_aviso_da_chamada.py` | FR-11846: o aviso escrito à parte continua, com justificativa quando a pessoa já foi avisada |
| `tests/test_situacoes_de_mensagem.py` | FR-11847: a norma da `010` revista |

## Os testes da Entrega C

| Arquivo | O que prende |
|---|---|
| `tests/unit/convocacao/test_orientacao.py` | FR-11871, FR-11873, FR-11875, FR-11880, FR-11881: as recusas, o campo de cada uma e o texto |
| `tests/integration/convocacao/test_orientacao.py` | FR-11874, FR-11879, FR-11882, FR-11884, FR-11886: gravação, imutabilidade, correção e não atendimento |
| `tests/interface/test_como_a_pessoa_atende.py` | FR-11876 a FR-11878, FR-11884: a pergunta, a leitura antes do botão e a página pública |
| `tests/interface/test_correcao_da_convocacao.py` | FR-11874, FR-11877: a vigente preenchida e a conferência da mudança |
| `tests/interface/test_portal_atendimento.py` | FR-11802, FR-11876, FR-11880, FR-11881, FR-11883: as telas do candidato, M-04, M-15, M-24 e M-25 |
| `tests/unit/convocacao/test_mensagem.py` | FR-11841, FR-11876: a mensagem individual |
| `tests/unit/convocacao/test_publicacao_com_orientacao.py` | FR-11876, FR-11891: a relação, versões 1 e 2 |

## Os testes da Entrega A2

| Arquivo | O que prende |
|---|---|
| `tests/unit/portal/test_atendimento.py` | FR-11816 a FR-11820 e SC-5610: título, rótulo, nome do passo, com quem está, o que vem depois, sem informação e só condicional |
| `tests/unit/portal/test_situacao_da_inscricao.py` | FR-11821, e a FR-11819 no acompanhamento |
| `tests/interface/test_portal_atendimento.py` | FR-11820 e FR-11821: o mesmo título nas duas telas, o protocolo escrito e a frase do trecho só na página; FR-11823 |
| `tests/interface/test_portal_jornada_consolidada.py` | FR-11822: situação, links, envio e recusa sem mudança |
| `tests/navegador/test_jornada_do_atendimento.py` | UX-3409: o título na primeira tela a 375 px, e as quatro larguras |

## Os testes da Entrega A

| Arquivo | O que prende |
|---|---|
| `tests/unit/portal/test_atendimento.py` | FR-11801 a FR-11805, FR-11808 a FR-11811: a matriz, os passos, o trecho, o próximo passo |
| `tests/unit/portal/test_situacao_da_inscricao.py` | FR-11812, na ação do acompanhamento |
| `tests/unit/portal/test_frases_do_desfecho.py` | FR-11813 |
| `tests/interface/test_portal_atendimento.py` | FR-11800, FR-11803, FR-11808, FR-11809, FR-11812, FR-11815, em todos os cenários da jornada |
| `tests/interface/test_portal_jornada_consolidada.py` e `test_portal_convocacao.py` | FR-11814: envio, substituição e recusa, sem mudança |
| `tests/navegador/test_jornada_do_atendimento.py` | UX-3400 a UX-3404 e SC-5600, a 320, 375, 768 e 1280 px |
