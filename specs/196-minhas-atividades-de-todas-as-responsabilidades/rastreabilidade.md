# Rastreabilidade: Minhas atividades de todas as responsabilidades (196)

Duas tabelas. A primeira liga **cada linha da [matriz de cobertura](matriz-de-cobertura.md)** ao
requisito que a cobre e ao cenário de treinamento em que se verifica — é a base do SC-3600. A segunda
liga **cada requisito** às histórias e aos critérios. A coluna de tarefas é a de [tasks.md](tasks.md); a de
testes nasce na implementação.

A faixa abre em **FR-9800**, **SC-3600** e **UX-1500**, e gasta até FR-9852, SC-3613 e UX-1507.

## 1. A matriz, linha a linha

**Cenário hoje** é o cenário de treinamento do guia da equipe (`doc/cenarios-de-treinamento/`) em que o
estado da linha existe na carga ou depois de um passo do próprio exercício (dito entre parênteses). **—**
quer dizer que nenhum cenário de hoje o produz, ou que não foi conferido: é **dependência da CEN-1**, e a
última coluna diz o que o cenário que falta precisa ter. Os cenários foram lidos no guia, e não
percorridos nesta spec; a auditoria percorreu os marcados **[obs]** na matriz.

**A verificação negativa** (quem não tem a base não vê) usa, em todo cenário, uma identidade do mesmo
cenário sem aquela base: `treino.avaliacao1` para os papéis da unidade e para a condução; o Publicador
para a condução e para os atos do documento; a presidência para os papéis da unidade que ela não tem.

| # | Proposta | Requisito | Cenário hoje | Falta (CEN-1) |
|---|---|---|---|---|
| 1 | AÇÃO, Elaborador | FR-9822 | C01 | — |
| 2 | dentro do 1 | FR-9822 | C01 | — |
| 3 | AÇÃO, Homologador | FR-9822 | C01 (depois do envio) | — |
| 4 | AÇÃO, Publicador, com segregação | FR-9822, FR-9802 | C01 (depois da homologação) | — |
| 5 | fora (MA-2) | FR-9835 | — | — |
| 6 | AÇÃO, Gestor | FR-9822 | — | Processo não ativado |
| 7 | dentro do 1 | FR-9822 | — | Processo ativo sem Edital |
| 8 | AÇÃO, Gestor | FR-9821 | C03 | — |
| 9 | AÇÃO, quem conduz (entrou em 18/12) | FR-9821 | C03 (depois de constituir a comissão) | — |
| 10 | AÇÃO, Elaborador | FR-9822 | C13 (depois de criar a Retificação) | — |
| 11 | AÇÃO, Elaborador, com o motivo | FR-9822 | C13 (devolvendo no exercício) | Retificação já devolvida na carga |
| 12 | AÇÃO, Homologador | FR-9822 | C13 (depois do envio) | — |
| 13 | AÇÃO, Publicador | FR-9822 | C13 (depois da homologação) | — |
| 14 | ESP, quem conduz | FR-9832 | — | inscrições abertas com comissão constituída |
| 15 | ESP, quem conduz | FR-9832 | — | idem |
| 16 | ESP, quem conduz | FR-9832 | — | idem |
| 17 | AÇÃO, inclusive o conferente | FR-9823 | — | CPF coincidente pendente, com alocação à conferência de todos os Perfis |
| 18 | IMP | FR-9830, FR-9818 | — | idem, com a participação aguardando o CPF |
| 19 | IMP, dizendo quem resolve | FR-9818 | — | participação impedida |
| 20 | AÇÃO, Publicador (decidida em 18/12) | FR-9815 | — | inscrições encerradas, relação não publicada |
| 21 | AÇÃO, Publicador, só com análise antes da classificação (decidida em 18/12) | FR-9815 | — | análise das inscrições concluída, preliminar não publicado |
| 22 | AÇÃO / ESP, salvo com a análise só depois da classificação (decidida em 18/12) | FR-9815 | — | preliminar publicado, com e sem o recurso encerrado |
| 23 | AÇÃO, avaliação, uma vez | FR-9826 | C05, C18, C19 | — |
| 24 | fora (MA-2) | FR-9835 | — | — |
| 25 | AÇÃO, quem conduz | FR-9829 | C20 | — |
| 26 | AÇÃO, quem conduz | FR-9829 | C05 (depois de avaliar) | — |
| 27 | AÇÃO, quem conduz | FR-9829 | — | inscrição não consolidável |
| 28 | AÇÃO, quem conduz | FR-9829 | C08 (depois do julgamento com reavaliação) | — |
| 29 | IMP; AÇÃO para o Elaborador | FR-9816 | — | consolidação impedida por Retificação |
| 30 | AÇÃO, quem conduz | FR-9829 | C20 | — |
| 31 | AÇÃO, quem conduz | FR-9829 | — | período de verificação terminado com parecer faltante |
| 32 | AÇÃO, quem conduz | FR-9829 | C19 | — |
| 33 | fora (repete o 24) | FR-9835 | — | — |
| 34 | AÇÃO, quem conduz | FR-9829 | C20 (depois de configurar) | — |
| 35 | AÇÃO, quem conduz | FR-9829 | C20 (depois de montar) | — |
| 36 | fora | FR-9835 | C20 (a ausência) | — |
| 37 | AÇÃO, quem conduz | FR-9821 | — | agenda publicada e participante novo |
| 38 | AÇÃO, Publicador; MA-2 para quem conduz | FR-9814 | — | publicação própria do resultado da Etapa |
| 39 | ESP | FR-9832 | — | idem, no prazo recursal do preliminar |
| 40 | AÇÃO, quem conduz | FR-9829 | C06 | — |
| 41 | IMP; AÇÃO para o Elaborador | FR-9816 | — | extração sem data no Edital |
| 42 | AÇÃO / IMP | FR-9829, FR-9816 | — | relação sucessora |
| 43 | AÇÃO, quem conduz | FR-9829 | C07 | — |
| 44 | ESP | FR-9832 | C06 | — |
| 45 | IMP; AÇÃO para o Elaborador | FR-9816 | — | sorteio impedido |
| 46 | AÇÃO, quem conduz | FR-9829 | C07 | — |
| 47 | AÇÃO / IMP | FR-9829, FR-9816 | — | sorteio a anular |
| 48 | AÇÃO, quem conduz | FR-9829 | C04 | — |
| 49 | AÇÃO, quem conduz | FR-9829 | — | ordem obsoleta por Retificação |
| 50 | IMP, dizendo quem resolve | FR-9818 | — | marco impedido |
| 51 | AÇÃO, quem conduz | FR-9829 | C09 | — |
| 52 | ESP | FR-9832 | C08 | — |
| 53 | AÇÃO, quem conduz | FR-9829 | — | corte obsoleto |
| 54 | AÇÃO, quem conduz | FR-9829 | C09 (depois do corte) | — |
| 55 | AÇÃO, quem conduz | FR-9829 | — | apuração obsoleta |
| 56 | AÇÃO condicional | FR-9825 | — | faixa seguinte a pedir |
| 57 | AÇÃO, quem conduz | FR-9829 | C15 | — |
| 58 | AÇÃO para o Elaborador; IMP para quem conduz | FR-9816 | — | reversão a declarar por Retificação |
| 59 | IMP | FR-9830 | — | ocupação impedida |
| 60 | AÇÃO para o Elaborador | FR-9816 | — | acervo sem quadro |
| 61 | AÇÃO, Publicador; MA-2 para quem conduz | FR-9814 | C04 (depois de emitir a ordem) | ordem emitida e resultado não publicado em **mais de um** Edital |
| 62 | AÇÃO, Publicador | FR-9814 | — | resultado vigente obsoleto |
| 63 | AÇÃO para quem conduz; IMP para o Publicador | FR-9817 | — | publicação impedida |
| 64 | AÇÃO, Publicador | FR-9814 | — | prazo recursal encerrado, definitivo não publicado |
| 65 | ESP | FR-9832 | C08 | — |
| 66 | fora (OP-2) | FR-9835 | — | — |
| 67 | AÇÃO, Julgador; MA-2 para quem conduz | FR-9819 | C08 | — |
| 67a | AÇÃO, quem conduz | FR-9819 | C08 | recurso a instruir, dedicado |
| 68 | IMP | FR-9830, FR-9802 | — | todos os Julgadores impedidos |
| 69 | fora (repete o 67) | FR-9835 | — | — |
| 70 | AÇÃO, quem conduz | FR-9829 | C10 | — |
| 71 | AÇÃO, quem conduz | FR-9829 | C10 (depois de convocar) | — |
| 72 | AÇÃO, quem conduz | FR-9829 | — | convocação com prazo vencido |
| 73 | AÇÃO, quem conduz | FR-9829 | C12 | — |
| 74 | AÇÃO, quem confere, uma linha | FR-9829, FR-9811 | C11, C12 | — |
| 75 | AÇÃO condicional | FR-9825 | — | próxima da fila a chamar |
| 76 | ESP | FR-9832 | C11 | — |
| 77 | IMP; AÇÃO para o Elaborador | FR-9816 | — | forma de comunicação não declarada |
| 78 | fora (OP-2) | FR-9835 | — | — |
| 79 | AÇÃO, quem conduz | FR-9829 | — | validade a iniciar |
| 80 | AÇÃO, quem conduz, com a data | FR-9829, FR-9837 | — | validade perto do término |
| 81 | fora (pela `Q-MA-5`) | FR-9828 | — | — |
| 82 | AÇÃO, quem conduz | FR-9820 | — | pessoas aptas sem definição |
| 83 | AÇÃO, presidência e acessos | FR-9820 | C17 | — |
| 84 | AÇÃO, setor designado | FR-9820 | C16 | — |
| 85 | fora (pela `Q-MA-4`) | FR-9827 | C14 | — |
| 86 | AÇÃO, Gestor (pela `Q-MA-4`) | FR-9827 | C14 (depois de encerrar o Edital) | — |
| 87 | AÇÃO, quem continua o rascunho: elabora comunicado ou preside (revista em 18/12) | FR-9824 | — | comunicado em rascunho |
| 88 | fora (OP-2) | FR-9835 | — | — |
| 89 | fora (alerta técnico) | FR-9835 | — | — |

Também da CEN-1, transversais: **Processo sem presidência ativa com condução pendente** (o terceiro
caso do SC-3601 e a `Q-MA-1`; o C03 cobre só a comissão a constituir) e **Edital cancelado** (a
verificação negativa da FR-9803).

## 2. Os requisitos

| Requisito | Linhas da matriz | História | Critério | Tarefas |
|---|---|---|---|---|
| FR-9800 | todas | US1–US6 | SC-3600, SC-3607 | T026 |
| FR-9801 | — | US3 | SC-3600 | T026 |
| FR-9802 | 4, 67, 68 | US3, US4 | SC-3600 | T024, T025 |
| FR-9803 | — | Edge Cases | SC-3600 | T026 |
| FR-9804 | — | — | SC-3604 | T056 |
| FR-9805 | — | US1 | SC-3600 | T026 |
| FR-9806 | condução | US6 | SC-3601 | T032 |
| FR-9807 | condução | US6 | SC-3607 | T028 |
| FR-9808 | todas | — | SC-3607 | T012 |
| FR-9809 | todas | US1 | SC-3607 | T017, T056 |
| FR-9810 | todas | — | SC-3610 | T053 |
| FR-9811 | 38, 61, 67, 74, 83 | US3 | SC-3602 | T004, T023 |
| FR-9812 | — | US3 | SC-3602 | T023 |
| FR-9813 | — | US3 | SC-3602 | T004, T023 |
| FR-9814 | 38, 61, 62, 64 | US1 | SC-3600, SC-3601 | T016 |
| FR-9815 | 20, 21, 22 | US1 | SC-3600 | T021 |
| FR-9816 | 29, 41, 42, 45, 47, 58, 60, 77 | US2 | SC-3611 | T050 |
| FR-9817 | 63 | US2 | SC-3600 | T047 |
| FR-9818 | 18, 19, 50 | US2 | SC-3611 | T047, T048 |
| FR-9819 | 67, 67a | US4 | SC-3600 | T025, T043 |
| FR-9820 | 82, 83, 84 | US4 | SC-3601 | T040 |
| FR-9821 | 8, 9, 37 | US5 | SC-3600 | T033, T038 |
| FR-9822 | 1–4, 6, 7, 10–13 | US5 | SC-3600 | T033, T035 |
| FR-9823 | 17 | — | SC-3600 | T039 |
| FR-9824 | 87 | — | SC-3600 | T054 |
| FR-9825 | 56, 75 | — | SC-3600, SC-3612 | T004 |
| FR-9826 | 23 | — | SC-3602 | T011 |
| FR-9827 | 85, 86 | — | SC-3600 | T033 |
| FR-9828 | 81 | — | — | T055 |
| FR-9829 | 25–32, 34, 35, 40, 43, 46, 48, 49, 51, 53–57, 70–75, 79, 80 | — | SC-3600, SC-3607 | T032 |
| FR-9830 | todas as IMP e ESP | US2 | SC-3611 | T004, T008 |
| FR-9831 | — | US2 | SC-3611 | T004, T047 |
| FR-9832 | 14–16, 22, 39, 44, 52, 65, 76 | US1 | SC-3605 | T004, T016, T020 |
| FR-9833 | — | — | SC-3612 | T004, T008 |
| FR-9834 | — | US1 | SC-3602 | T004 |
| FR-9835 | 5, 24, 33, 36, 66, 69, 78, 88, 89 | — | SC-3607 | T055, T056 |
| FR-9836 | — | — | SC-3603 | T055 |
| FR-9837 | 3, 4, 12, 13, 17, 23, 30, 80 | US5 | SC-3605 | T003, T035 |
| FR-9838 | — | US1 | SC-3603 | T055 |
| FR-9839 | — | Edge Cases | SC-3603 | T056 |
| FR-9840 | todas | US1 | SC-3604 | T056 |
| FR-9841 | — | — | SC-3607 | T004 |
| FR-9842 | — | US7 | SC-3608 | T045 |
| FR-9843 | — | US7 | SC-3608 | T044 |
| FR-9844 | — | — | SC-3606 | T022, T027, T034 |
| FR-9845 | — | — | SC-3606 | T019, T027 |
| FR-9846 | — | — | SC-3606 | T022 |
| FR-9847 | — | — | SC-3606 | T022, T027 |
| FR-9848 | 29, 41, 42, 45, 47, 58, 60, 77 | — | SC-3606 | T051 |
| FR-9849 | 23, 38 | US1 | SC-3605, SC-3612 | T004, T007 |
| FR-9850 | — | — | SC-3612, SC-3613 | T008, T009, T011 |
| FR-9851 | — | US3 | SC-3602 | T004 |
| FR-9852 | — | — | SC-3609 | T004, T009 |
| UX-1500 | — | US2 | SC-3609 | T011 |
| UX-1501 | — | US3 | SC-3602 | T012 |
| UX-1502 | — | US2 | SC-3611 | T012 |
| UX-1503 | — | — | SC-3609 | T014 |
| UX-1504 | 56, 75 | — | SC-3609 | T012 |
| UX-1505 | — | — | SC-3609 | T012 |
| UX-1506 | — | US3 | SC-3613 | T012 |
| UX-1507 | — | — | SC-3613 | T013 |

## 3. Os critérios e as tarefas que os verificam

| Critério | Tarefas |
|---|---|
| SC-3600 | T058 |
| SC-3601 | T058 |
| SC-3602 | T023 |
| SC-3603 | T056 |
| SC-3604 | T056 |
| SC-3605 | T011 |
| SC-3606 | T022, T027, T034 |
| SC-3607 | T017, T056 |
| SC-3608 | T044 |
| SC-3609 | T059 |
| SC-3610 | T053 |
| SC-3611 | T052 |
| SC-3612 | T011 |
| SC-3613 | T014 |

O SC-3609 é humano, e depende da decisão do usuário sobre a validação com pessoas.
