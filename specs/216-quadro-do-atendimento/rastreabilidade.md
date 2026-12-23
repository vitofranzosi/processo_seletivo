# Rastreabilidade: O quadro do atendimento à convocação

Onde moram os testes, a partir de `backend/tests/`: `test_atendimento` em `unit/convocacao`; `test_quadro_da_convocacao` em `unit/interface`; `test_chegada_ao_ato` em `unit/interface`; `test_destinacao_dominio` em `unit/ocupacao`; `test_quadro_do_atendimento` em `interface`; `test_pagina_da_pessoa_convocada` em `interface`; `test_atos_da_chamada` em `interface`; `test_destinos_da_convocacao` em `interface`; `test_conferencia_do_lote` em `interface`; `test_vencidas_na_convocacao` em `interface`; `test_convocacao` em `interface`, e a medição em `performance`; `test_jornada_do_quadro` em `navegador`.

| Requisito | Tarefa | Prova |
|---|---|---|
| FR-12100 | T011, T013 | `test_atendimento`: um grupo e um passo por convocação; `test_quadro_do_atendimento`: a soma é a das convocadas |
| FR-12101 | T010, T011 | `test_atendimento`: uma linha por condição, na ordem |
| FR-12102 | T011 | `test_atendimento`: o grupo e o lote são as mesmas pessoas |
| FR-12103 | T013 | `test_quadro_da_convocacao`: o primeiro com gente vem aberto; `test_quadro_do_atendimento` |
| FR-12104 | T013, T026 | `test_quadro_da_convocacao`: os grupos somam todas; `test_quadro_do_atendimento` |
| FR-12110 | T026, T052 | `test_quadro_do_atendimento`: a matriz diz o que cada uma enviou e o que se faz |
| FR-12111 | T050 a T052 | `test_quadro_da_convocacao`: a coluna atravessa a Retificação; `test_quadro_do_atendimento` |
| FR-12112 | T050 a T052 | `test_quadro_da_convocacao`: acima de sete colunas; `test_quadro_do_atendimento`: 7 e 8 itens; `test_jornada_do_quadro`: 11 itens |
| FR-12113 | T021 | `test_quadro_da_convocacao`: cada situação tem o seu sinal |
| FR-12114 | T021 | `test_quadro_da_convocacao`: só o conforme usa a marca de aceito |
| FR-12115 | T050 a T052 | `test_quadro_da_convocacao`: o cabeçalho conta quem deve e não enviou; `test_jornada_do_quadro`: o cabeçalho leva a eles |
| FR-12116 | T052 | `test_quadro_do_atendimento`: quem nada enviou; `test_vencidas_na_convocacao` |
| FR-12117 | T026 | `test_quadro_do_atendimento`: prazo não iniciado e decididas |
| FR-12118 | T026 | `test_quadro_do_atendimento`: vinte e cinco por página, na ordem; `test_pagina_da_pessoa_convocada`: a ordem por documentos |
| FR-12119 | T012, T026 | `test_quadro_da_convocacao`: a página além da última; `test_quadro_do_atendimento` |
| FR-12120 | T050, T051 | `test_quadro_da_convocacao`: os filtros se somam |
| FR-12121 | T012, T013 | `test_quadro_da_convocacao`: a consulta vai e volta pelo endereço |
| FR-12122 | T051 | `test_quadro_do_atendimento`: o filtro diz quantas de quantas |
| FR-12123 | T051 | `test_quadro_do_atendimento`: o filtro não muda o lote |
| FR-12124 | T013 | `test_quadro_da_convocacao`: o passo sem grupo vale para o recorte inteiro; `test_destinos_da_convocacao` |
| FR-12130 | T022, T023, T028 | `test_atos_da_chamada`: nada a mais, nada a menos; `test_pagina_da_pessoa_convocada`: a corrigida leva à vigente |
| FR-12131 | T022 | `test_pagina_da_pessoa_convocada`: o que foi pedido e a situação |
| FR-12132 | T023, T024 | `test_pagina_da_pessoa_convocada`: as vizinhas e a volta são as da relação; `test_jornada_do_quadro`: só com o teclado |
| FR-12133 | T024 | `test_pagina_da_pessoa_convocada`: a próxima é a que estava; a última diz que não há outra |
| FR-12134 | T025 | `test_pagina_da_pessoa_convocada`: a página dos documentos segue a relação |
| FR-12135 | T023 | `test_pagina_da_pessoa_convocada`: fora do alcance; `test_permissoes_dos_documentos_da_convocacao` |
| FR-12140 | T071 a T073 | `test_conferencia_do_lote`: ler não grava nada, nem na sessão |
| FR-12141, FR-12142 | T072 | `test_conferencia_do_lote`: a ordem de leitura do contrato |
| FR-12143 | T072 | `test_conferencia_do_lote`: prazos diferentes se dizem na linha |
| FR-12144 | T072 | `test_conferencia_do_lote`; `test_jornada_do_quadro`: 15, 50 e 100 numa página |
| FR-12145, FR-12149 | T072 | `test_conferencia_do_lote`: a ordem de leitura; o aviso vem antes do botão, sem marca |
| FR-12146 | T071 | `test_conferencia_do_lote`: texto que não foi conferido não se confirma |
| FR-12147 | T071 | `test_conferencia_do_lote`: repetir não repete; Processo encerrado sem botão |
| FR-12148 | T071 | `test_conferencia_do_lote`: confirmar registra um por pessoa |
| FR-12150 | T031, T033 | `test_destinos_da_convocacao`: a providência leva a quem ela contou; `test_chegada_ao_ato`: duas listas; `test_quadro_do_atendimento`: a outra lista no mesmo grupo |
| FR-12151 | T032 | `test_destinos_da_convocacao`: o índice leva a quem ele contou |
| FR-12152 | T034 | `test_quadro_do_atendimento`: as âncoras antigas |
| FR-12153 | T034 | `test_destinos_da_convocacao`: nenhum endereço aponta para o cartão |
| FR-12154 | T054 | `test_destinacao_dominio`: até três nomeia; acima, conta |
| FR-12155 | T054 | `test_destinacao_dominio`; `test_condicao_do_esgotamento`; a função é uma só para as três telas |
| FR-12160, FR-12161 | T040 | `test_quadro_do_atendimento`: quem só consulta; `test_atos_da_chamada`: três papéis |
| FR-12162 | T040 | `test_quadro_do_atendimento`: nem contato, nem motivo |
| FR-12170 | T085 | nenhuma migration nem comando mudou; as suítes de `convocacao` e `ocupacao` ficaram como estavam |
| FR-12171 | T014, T080 | `test_convocacao` (medição): 3 e 100 |
| FR-12172 | T061 | `test_jornada_do_quadro`: só com o teclado; nenhuma peça nova tem script |
| SC-5900 | T010 | `test_atendimento` |
| SC-5901 | T053, T061 | `test_jornada_do_quadro` |
| SC-5902 | T061, T086 | `test_jornada_do_quadro`; [verificacao.md](verificacao.md) |
| SC-5903 | T074 | `test_jornada_do_quadro` |
| SC-5904 | T061 | `test_jornada_do_quadro` |
| SC-5905 | T030 | `test_destinos_da_convocacao` |
| SC-5906 | T001, T028 | `test_atos_da_chamada` |
| SC-5907 | T080 | `test_convocacao` (medição) |
| SC-5908 | T070 | `test_conferencia_do_lote` |
| SC-5909, SC-5910 | T087 | com pessoas, **a fazer** |
| SC-5911 | T054 | `test_destinacao_dominio`; [verificacao.md](verificacao.md) |
| UX-3700 | T021 | `test_quadro_da_convocacao` |
| UX-3701 | T022, T027 | `test_quadro_do_atendimento` |
| UX-3702 | T052 | `test_quadro_do_atendimento`; `test_conferencia_do_lote` |
| UX-3703, UX-3706 | T072 | `test_jornada_do_quadro` |
| UX-3704, UX-3705 | T060 | `test_jornada_do_quadro` |

## Casos-limite

| Caso | Prova |
|---|---|
| Renúncia à espera de registro; renúncia depois do aceite | `test_atendimento` |
| Prazo em curso com documento já enviado | `test_atendimento`; `test_destinos_da_convocacao` |
| Enviada sem vencimento | `test_atendimento`; `test_quadro_do_atendimento` |
| Emissão em estado indeterminado | `test_quadro_do_atendimento` |
| Facultativo; sob condição; aproveitado; *não se aplica* | `test_quadro_da_convocacao` |
| Lista de documentos incompleta | `test_quadro_da_convocacao` |
| Edital que nada pede | `test_quadro_da_convocacao` |
| Edital que só pede o Requerimento | `test_quadro_da_convocacao` |
| Convocação corrigida | `test_pagina_da_pessoa_convocada` |
| Grupo vazio | `test_quadro_do_atendimento` |
| Ninguém convocado | `test_convocacao` |
| Filtro que não acha ninguém | `test_quadro_do_atendimento` |
| Endereço com filtro que não vale mais | `test_quadro_da_convocacao`; `test_quadro_do_atendimento` |
| Página além da última | `test_quadro_da_convocacao`; `test_quadro_do_atendimento` |
| A pessoa saiu do filtro | `test_quadro_da_convocacao`; `test_pagina_da_pessoa_convocada` |
| Nome de documento muito longo | `test_jornada_do_quadro` |
| Uma só pessoa no lote | `test_vencidas_na_convocacao` |
| Todas do lote, ou nenhuma | `test_quadro_do_atendimento` |
| Providência que reúne dois grupos | `test_destinos_da_convocacao` |
| Até três chamadas para a vaga | `test_destinacao_dominio` |
| Duas listas numa providência só | `test_chegada_ao_ato` |
| Processo encerrado | `test_quadro_do_atendimento`; `test_conferencia_do_lote` |
