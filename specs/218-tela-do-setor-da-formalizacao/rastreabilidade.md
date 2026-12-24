# Rastreabilidade: A tela do setor da formalização

Onde moram os testes, a partir de `backend/tests/`: `test_situacao` em `unit/formalizacao`; `test_quadro_da_formalizacao` em
`unit/interface`; `test_quadro_do_setor`, `test_pagina_da_pessoa_do_setor`, `test_atividades_do_setor`, `test_definir_e_designar`
e `test_vocabulario_da_formalizacao` em `interface`; `volta-do-pacote.test.js` em `javascript`; a medição, em
`performance/test_exportacao_de_formalizacao.py`; e a jornada, em `navegador/test_jornada_da_formalizacao.py`.

| Requisito | Tarefa | Prova |
|---|---|---|
| FR-12200 | T001, T002 | `test_situacao`: cada pessoa em uma situação só |
| FR-12201, FR-12202 | T001, T002 | `test_situacao`: o documento acrescentado devolve a pessoa; a definição que encolhe, não |
| FR-12203 | T001, T010 | `test_situacao`: sem definição; `test_quadro_da_formalizacao`: o grupo só aparece com gente |
| FR-12204 | T001, T014 | `test_situacao`: quem saiu, o que houve e o pacote; `test_quadro_do_setor` |
| FR-12205 | T001, T013 | `test_situacao` e `test_quadro_do_setor`: a razão nomeia o documento e a data |
| FR-12206 | T001, T012 | `test_situacao`: o alcance corta pessoas e saídas; `test_quadro_do_setor`: nada do outro Perfil |
| FR-12207 | T003 | `test_situacao`: a passagem conta pela mesma regra; `test_atividades_do_setor`: a frase |
| FR-12208 | T014 | `test_quadro_do_setor`: em qualquer grupo; acima de três, conta e leva |
| FR-12210 | T010, T013 | `test_quadro_da_formalizacao`: abre o primeiro com gente |
| FR-12211 | T010, T011 | `test_quadro_da_formalizacao`: sete e oito documentos |
| FR-12212 | T010, T011 | `test_quadro_da_formalizacao`: o ✓ é só do conferido |
| FR-12213 | T011, T013 | `test_quadro_do_setor`: a localidade acompanha o nome; `test_situacao`: a ordem ignora acento |
| FR-12214 | T011, T015 | `test_quadro_do_setor`: a busca acha em qualquer grupo e não vai ao endereço |
| FR-12215 | T013 | `test_quadro_do_setor`: desmarcada; a jornada: 40 pessoas numa página |
| FR-12216, FR-12217 | T015 | `test_quadro_do_setor`: só o que é novo; a população inteira se registra como todos |
| FR-12218 | T015 | `test_quadro_do_setor`: ninguém marcado volta ao lugar |
| FR-12219, FR-12220 | T016 | `test_quadro_do_setor`: o pacote misto pela metade de quem lê |
| FR-12225, FR-12226 | T017 | `test_quadro_do_setor`: a volta confirma, e só a quem gerou; a jornada |
| FR-12227 | T017 | `test_quadro_do_setor`: a verificação diz como voltar |
| FR-12228 | T017 | `test_quadro_do_setor`: o cookie leva a vez e o identificador; `volta-do-pacote.test.js` |
| FR-12230 | T020, T021 | `test_pagina_da_pessoa_do_setor`: fora do alcance é inexistente |
| FR-12231 | T020, T021 | `test_pagina_da_pessoa_do_setor`: os documentos e o leitor, sem CPF nem contato |
| FR-12232 | T021, T022 | `test_pagina_da_pessoa_do_setor`: a moldura e a recusa no painel; a jornada, com o teclado |
| FR-12233 | T010, T021 | `test_quadro_da_formalizacao`: a próxima não recomeça; `test_pagina_da_pessoa_do_setor` |
| FR-12234 | T021 | `test_pagina_da_pessoa_do_setor`: exportar daqui volta com a confirmação |
| FR-12240, FR-12241 | T040, T041 | `test_atividades_do_setor`: cada uma conta só as dela, e a soma é a do Edital |
| FR-12242 | T040, T041 | `test_atividades_do_setor`: só de quem atende o Perfil; sai em sessenta dias |
| FR-12243 | T042 | `test_atividades_do_setor`: a lista diz o mesmo número |
| FR-12244 | T043 | `test_atividades_do_setor`: a entrada leva ao trabalho; sem o papel, nenhuma consulta |
| FR-12245, FR-12246 | T050, T051 | `test_definir_e_designar`: as duas ou nenhuma; sem escolher, só a definição |
| FR-12247 | T050, T051 | `test_definir_e_designar`: designar sem definir continua possível |
| FR-12248, FR-12249 | T050, T052 | `test_definir_e_designar`: o atalho marca, não grava e deixa a reserva de fora |
| FR-12250, FR-12251 | T004, T030 | `test_quadro_do_setor`: quando, onde e com quem |
| FR-12252 | T030 | `test_quadro_do_setor`: o encerrado é dito, e a exportação continua |
| FR-12253 | T044 | `test_atividades_do_setor`: a Conclusão em curso, e o encerrado concluído |
| FR-12254 | T030 | `test_quadro_do_setor`: só onde o Edital o pede |
| FR-12255 | T031 | `test_quadro_do_setor`: quem teve a designação revogada |
| FR-12256 | T005, T031 | `test_quadro_do_setor`: *1 de 1 pessoa incluída*; `test_vocabulario_da_formalizacao` |
| FR-12257 | T060 | `test_quadro_do_setor`: sem Requerimento, sem a palavra matrícula; `test_vocabulario_da_formalizacao` |
| FR-12258 | T060 | `makemigrations --check`; `test_permissoes_da_formalizacao`; `test_pagina_da_pessoa_do_setor`: as outras bases |
| FR-12259 | T061 | a medição, com 5 e com 45 pessoas |
| UX-3720, UX-3721, UX-3722 | T013, T014 | `test_quadro_do_setor`; a leitura da tela em [verificacao.md](verificacao.md) |
| UX-3723 | T013, T062 | a jornada, a 375 px |
| UX-3724 | T017, T060 | `test_vocabulario_da_formalizacao` |
| SC-5920 | T001 | `test_situacao` |
| SC-5921 | T012, T040 | `test_quadro_do_setor`; `test_atividades_do_setor` |
| SC-5922 | T062 | a jornada: 40 pessoas abaixo de 4.000 px, com o botão na primeira tela |
| SC-5923 | T062 | a jornada: a segunda leva sem marcar ninguém |
| SC-5924 | T062 | a jornada: os documentos na página da pessoa |
| SC-5925 | T040 | `test_atividades_do_setor` |
| SC-5926 | T050 | `test_definir_e_designar` |
| SC-5927 | T062 | a jornada, a 1280 e a 375 px |
| SC-5928 | T061 | a medição |
| SC-5929 | — | Com pessoas; não se cumpre na implementação |
