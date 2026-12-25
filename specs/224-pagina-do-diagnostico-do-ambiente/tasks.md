# Tasks: Diagnóstico do ambiente — a página do Administrador institucional

**Input**: [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md),
[data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Pré-requisito**: a [`222`](../222-diagnostico-do-ambiente/tasks.md) implementada. Nenhuma tarefa
daqui começa antes.

**Formato**: `[ID] [P?] [US?] descrição`. `[P]` pode correr em paralelo; `[USn]` é a história que a
tarefa serve. Os caminhos partem de `backend/`, salvo os que começam por `doc/`, `specs/` ou pelo
nome de um arquivo da raiz. `app/` é `processo_seletivo/diagnostico/`, e `tela/` é
`processo_seletivo/interface/`.

**Testes**: cada tarefa de teste vem **antes** da tarefa que a satisfaz, e deve falhar antes dela.

**Já feito, com a spec**: a revisão da `FR-084` em `specs/010-area-do-candidato/spec.md` e a linha
da `224` no `README.md`.

**Implementada em 24/12/2026.** O que foi feito de outro jeito, e por quê, está em
[verificacao.md](verificacao.md), "O que saiu diferente das tarefas"; o nome real de cada teste, em
[rastreabilidade.md](rastreabilidade.md). Ficam abertas a T099 e a T100, que são de
pessoa; a T093 fechou em 25/12, depois do merge do #737.

## Fase 1 — Encaixe na `222`

- [x] T001 [P] `tests/unit/diagnostico/test_o_que_pesa.py`: sobre a tabela de casos da
  consolidação, a lista das verificações que determinam o veredito e a de cada capacidade — uma
  crítica em falha entre trinta operacionais; críticas sem evidência; só ressalvas; nada a nomear;
  e a ordem, falha antes de sem evidência (FR-12607, FR-12612, FR-12617, D-003).
- [x] T002 `app/domain/consolidacao.py`: a consolidação devolve, com o veredito e com cada
  capacidade, as verificações que os determinam. Sem regra nova: é a mesma regra, devolvendo quem a
  acionou (FR-12607).
- [x] T003 [P] No teste de execução da `222`, o caso da origem "pessoa": a execução grava o autor, e
  a restrição de banco recusa autor sem origem "pessoa" e o contrário (FR-12625).
- [x] T004 `app/application/executar.py`: a execução aceita a origem e o autor (FR-12625, D-009).
- [x] T005 `tests/test_diagnostico_e_ponta.py`: a lista de quem pode importar `diagnostico` ganha
  `tela/diagnostico_do_ambiente.py`; e um caso novo recusa
  que o catálogo, as sondas e a execução importem `app/application/mensagem_de_teste.py`
  (FR-12662, D-001, D-005).

## Fase 2 — Fundação, e a história 2

- [x] T010 [P] [US2] `tests/authorization/test_diagnosticar_ambiente.py`: a matriz de quem **não**
  pode, em cada caso de uso, chamado sem tela — todo papel de unidade, o papel de acesso, a
  permissão em escopo de unidade e o escopo institucional sem ela; e que a permissão não abre nada
  além disto (FR-12600, FR-12602, FR-12605, SC-6205).
- [x] T011 [US2] `processo_seletivo/seguranca/acessos.py`: `ambiente:diagnosticar` na lista do
  Administrador institucional, com o comentário do porquê, como os três anteriores; os testes que
  conferem a lista do papel acompanham (FR-12600, D-002).
- [x] T012 [US2] `app/application/acesso.py`: `exigir_permissao(ator)`, com a permissão e o escopo
  institucional (FR-12602).
- [x] T013 [P] [US2] `tests/interface/test_diagnostico_do_ambiente.py`: sem sessão, o pedido de
  identificação; na demonstração, a recusa em **cada uma** das quatro rotas, antes de qualquer
  leitura; sem a permissão, a recusa das vizinhas, sem conteúdo; e o item da barra só com a
  permissão, depois de "Assistente do Edital" (FR-12603, FR-12604, FR-12605).
- [x] T014 [US2] `tela/diagnostico_do_ambiente.py` e `tela/urls.py`: o `_ator` no molde de
  `habilitacao_do_assistente.py` e as quatro rotas de `contracts/tela.md`, §1 (FR-12603).
- [x] T015 [US2] `tela/navegacao.py`: `pode_diagnosticar_ambiente` e a seção em `SECOES_DE_ACESSO`
  (FR-12604).
- [x] T016 `app/domain/limites.py`: o intervalo de 5 minutos, o limite de 3 por hora, a validade de
  7 dias, o tempo-limite de 10 segundos, os 20 fatos e os 90 dias, como constantes, com o
  comentário de que foram confirmados pelo usuário (FR-12627, FR-12640, FR-12646, FR-12657).

## Fase 3 — História 1: a leitura (P1)

- [x] T020 [P] [US1] `tests/integration/diagnostico/test_pagina_so_le.py`: cem aberturas; a
  contagem de execuções, de mensagens, de eventos de trilha e das tabelas do certame é a mesma
  antes e depois, e nenhuma mensagem está na caixa de saída (FR-12606, SC-6201).
- [x] T021 [P] [US1] `tests/interface/test_diagnostico_do_ambiente.py`, o veredito: os quatro
  títulos; o que pesa, nomeado, vindo da consolidação; a frase das operacionais só com falha
  crítica; sem execução registrada; fora de produção; e a contagem como linha de texto, abaixo
  (FR-12610, FR-12612, FR-12613, FR-12614, UX-3900, UX-3913).
- [x] T022 [P] [US1] No mesmo arquivo, a identificação: ambiente com o endereço público, versão com
  a construção, as duas verificações com instante e origem, o nome quando é pessoa, e a versão "não
  verificada" (FR-12609, FR-12611, UX-3912).
- [x] T023 [P] [US1] No mesmo arquivo, as capacidades: sempre oito, na ordem, antes do detalhe, com
  a situação escrita; a declaração logo abaixo; e, fora de operacional, a ligação para a linha da
  verificação que a determina (FR-12615, FR-12616, FR-12617, UX-3902).
- [x] T024 [P] [US1] No mesmo arquivo, o detalhe: os grupos na ordem do comando; nenhuma
  verificação do catálogo omitida; a criticidade só quando é crítica; as seis situações com a
  palavra; o vencido com a data do último resultado; e "o que depende", "o que fazer" e "quem
  responde" só fora de operacional e de "não se aplica" (FR-12618 a FR-12621, UX-3901, UX-3903,
  UX-3904).
- [x] T025 [P] [US1] No mesmo arquivo, os degraus um, dois e cinco: a lista numerada, a frase antes
  dela, os três resultados da `222` sem segunda aparição na tabela do grupo, e a fila dos avisos
  como linha (FR-12632, FR-12633, FR-12634, UX-3906).
- [x] T026 [P] [US1] No mesmo arquivo, a infraestrutura e o que a página não verifica: a seção
  própria, o aviso de origem, a coluna de quem responde, "não verificado" com o motivo, nenhuma
  ação oferecida, e os quatro itens da lista (FR-12622, FR-12623, FR-12624, UX-3905).
- [x] T027 [P] [US1] `tests/integration/diagnostico/test_consistencia_com_o_comando.py`: para cada
  linha da tabela de casos da `222`, o veredito e as oito capacidades da página são os da saída
  estruturada do comando (FR-12607, SC-6202).
- [x] T028 [P] [US1] `tests/integration/diagnostico/test_sentinelas_da_pagina.py`: com senha,
  credencial, chave, CPF, nome e e-mail de candidato plantados, nenhum aparece na página; segredo
  só como presença; endereço só como servidor e porta (FR-12608, FR-12663, SC-6203).
- [x] T029 [US1] `app/application/pagina.py`: `ler(ator)` devolve a leitura consolidada, a
  identificação e os degraus um, dois e cinco. Não executa, não grava (FR-12606, FR-12607).
- [x] T030 [US1] `tela/templates/interface/diagnostico_do_ambiente.html`: os blocos 3.1, 3.3 a
  3.5 e 3.7 a 3.11 de `contracts/tela.md`. Nenhum filtro de criticidade no template (D-003).
- [x] T031 [US1] `tela/static/interface/telas/diagnostico_do_ambiente.css`, a partir da folha do
  protótipo: as seis situações, os cartões em quatro, dois e um, a marca da criticidade, o aviso de
  origem e as larguras da tabela. Os guardiões de estáticos e de acessibilidade passam (UX-3901,
  UX-3902, UX-3905, UX-3910, UX-3911, D-014).

## Fase 4 — História 3: verificar tudo agora (P1)

- [x] T040 [P] [US3] `tests/integration/diagnostico/test_verificacao_pedida.py`: a execução com
  origem "pessoa" e autor; exatamente um evento na trilha, com o veredito; o pedido dentro do
  intervalo, que não executa nem grava evento; a execução em curso; a execução impossível; e cem
  pedidos, espaçados, sem tocar tabela do certame nem enviar mensagem (FR-12625, FR-12627 a
  FR-12630, FR-12662, SC-6208, SC-6209).
- [x] T041 [P] [US3] `tests/interface/test_diagnostico_do_ambiente.py`, o gesto: a nota ao lado do
  botão; o POST que redireciona; a rota que recusa GET; o reenvio que não repete; e a resposta
  anunciada em cada desfecho, com a hora do próximo pedido na recusa por intervalo (FR-12626,
  FR-12631, UX-3908, UX-3909).
- [x] T042 [US3] `app/application/verificacao_pedida.py`: `pedir(ator)` — o intervalo sob trava, a
  execução da `222`, o evento na trilha (FR-12625, FR-12627 a FR-12630, D-008, D-013).
- [x] T043 [US3] A view do pedido e os blocos 3.2 e 3.6 do template (FR-12626, FR-12630).

## Fase 5 — História 4: a mensagem de teste (P1)

- [x] T050 [P] [US4] `tests/unit/diagnostico/test_degraus.py`: cada linha da tabela do data-model,
  §2 — sem teste, vencido por um segundo, não aceita, aceita sem recebimento, as três respostas, o
  correio que não entrega, e "vale a mais recente, e não a melhor" (FR-12635, FR-12646).
- [x] T051 [US4] `app/domain/degraus.py`: a situação dos degraus três e quatro, pura (FR-12635).
- [x] T052 [US4] `app/models.py` e a migration: `MensagemDeTeste`, com as restrições do data-model,
  **sem** o endereço de destino e **fora** de `TABELAS_APPEND_ONLY`; o guardião de contagem de
  migrations acompanha (FR-12644, FR-12650, FR-12660, D-016).
- [x] T053 [P] [US4] `tests/integration/diagnostico/test_mensagem_de_teste.py`, o envio: o
  destinatário é o da pessoa, com a requisição adulterada; sem e-mail, não envia; com o correio que
  não entrega, não envia; a tentativa gravada antes do envio; duas confirmações simultâneas não
  furam o limite; a quarta na hora é recusada; cada classe de recusa de `contracts/mensagem-de-teste.md`,
  §4; um destinatário, sem cópia; nada na fila dos avisos; um evento na trilha, aceito ou não; e o
  texto da mensagem, sem link, sem veredito e com a referência (FR-12637 a FR-12645, FR-12662,
  SC-6204, SC-6209, SC-6210).
- [x] T054 [P] [US4] No mesmo arquivo, o recebimento: só quem pediu; só mensagem aceita; só dentro
  dos 7 dias; informado de novo, vale o último e há dois eventos; valor fora dos três, recusado; e
  quem perdeu o papel não informa (FR-12646, FR-12647, FR-12648).
- [x] T055 [P] [US4] `tests/test_situacoes_de_mensagem.py`: o par do módulo novo na lista
  declarada, a contagem das situações no código, e o teste que confere a revisão desta feature na
  norma escrita — a data, "**treze**" e a redação anterior preservada (FR-12661, D-017).
- [x] T056 [US4] `app/application/mensagem_de_teste.py`: a constante com a data da revisão da
  `FR-084`; `conferir(ator)`, `enviar(ator)` e `informar_recebimento(ator, mensagem, resposta)`,
  nos passos de `contracts/mensagem-de-teste.md`, §2 e §5 (FR-12637 a FR-12648, D-005 a D-008).
- [x] T057 [P] [US4] `tests/interface/test_diagnostico_do_ambiente.py`, a confirmação e os degraus:
  a consequência antes do botão; nenhum campo; a tela sem botão nos três casos de recusa; o caminho
  de volta; os degraus três e quatro com as duas frases de limite; a frase de que não entram no
  veredito; a ressalva junto do veredito quando em falha; e as três respostas só para quem pediu
  (FR-12636, FR-12641, FR-12649, UX-3907, UX-3913).
- [x] T058 [US4] As views da confirmação, do envio e do recebimento;
  `tela/templates/interface/diagnostico_do_ambiente_mensagem.html`; e o bloco 3.9 do template da
  página, com os degraus três e quatro (FR-12636, FR-12641, FR-12649).
- [x] T059 [US4] A linha do 404 da mensagem inexistente no inventário de negativas.
- [x] T060 [P] [US4] `test_sentinelas_da_pagina.py` cresce: a mensagem enviada, os eventos da
  trilha e o log do envio recusado não trazem segredo, endereço de candidato nem a resposta crua
  com a conta técnica (FR-12663, SC-6203).

## Fase 6 — História 5: o relatório (P2)

*Retirada em 24/12/2026, com o relatório (D-010).* As tarefas T070 a T076 foram feitas e desfeitas
antes do PR; os números ficam reservados.

## Fase 7 — História 6: o histórico (P2)

- [x] T080 [P] [US6] `tests/integration/diagnostico/test_historico.py`: a verificação completa por
  pessoa e por comando; a contínua com o mesmo veredito por horas e uma mudança, que dá uma linha;
  o envio e o recebimento como fatos separados; o corte em vinte; nada além de 90 dias; e "quem"
  nos três modos (FR-12657, FR-12658, FR-12659).
- [x] T081 [US6] `app/application/historico.py`: as três fontes, a mudança de veredito por
  comparação com a contínua anterior, a ordem e o corte (FR-12657, D-012).
- [x] T082 [US6] O bloco 3.12 do template, com o estado vazio (FR-12658, UX-3913).

## Fase 8 — Fecho

- [x] T090 `processo_seletivo/seguranca/management/commands/limpar_registros_expirados.py`: a parte
  das mensagens de teste com mais de 90 dias, isolada das outras, com teste; a trilha não é tocada
  (FR-12660, D-016).
- [x] T091 [P] `tests/navegador/test_jornada_do_diagnostico.py`: a jornada do roteiro B, do passo 2
  ao 9, a 1440 px; a 375 px, sem rolagem horizontal em cinco estados — pronto, comprometido, sem
  execução, confirmação da mensagem e recusa; todo gesto alcançado pelo teclado; e nenhuma violação
  da política de conteúdo no console (SC-6207, UX-3910, UX-3911, UX-3914).
- [x] T092 [P] `tests/interface/test_diagnostico_do_ambiente.py`, a acessibilidade: o nome de cada
  tabela, os cabeçalhos de linha e de coluna, os cartões e os degraus como listas, e a resposta do
  gesto anunciada (UX-3908, UX-3914).
- [x] T093 `processo_seletivo/novidades/novidades.toml`: a nota, dirigida a quem tem a permissão,
  pela curadoria de `doc/curadoria-das-novidades.md` (D-018). **Ficou aberta de propósito até o
  #737 entrar na `main`**, porque a curadoria só admite nota depois disso. Feita em 25/12/2026, com o texto
  do rascunho de `verificacao.md` revisto e a âncora da Visão do Sistema.
- [x] T094 `doc/implantacao-em-producao-ubuntu.md`: o passo zero da permissão, antes do deploy; a
  pós-implantação, que passa pela página (FR-12601).
- [x] T095 `AGENTS.md`: a página só abre na entrada institucional; a mensagem de teste é a décima
  terceira situação; e o módulo que envia não é importado pelas verificações.
- [x] T096 `specs/224-pagina-do-diagnostico-do-ambiente/rastreabilidade.md`, com o nome real dos
  testes; e a linha da `224` no `README.md` passa a "implementada".
- [x] T097 `make lint check` e a suíte inteira, uma vez, com `DB_NAME` próprio.
- [x] T098 O roteiro B do quickstart, com as capturas a 1440 px e a 375 px.
- [ ] T099 **Humano**: o roteiro C do quickstart, em homologação, com quem exerce o papel; o resultado em
  `specs/224-pagina-do-diagnostico-do-ambiente/verificacao.md`. **Não fecha com o merge**
  (SC-6200, SC-6208).
- [ ] T100 **Humano**: o roteiro D do quickstart, antes do deploy de cada ambiente: a autorização expressa,
  registrada (FR-12601). **A autorização da ampliação foi dada pelo usuário em 25/12/2026**
  (`doc/decisao-diagnostico-do-ambiente-2026-12-24.md`, §9). A tarefa continua aberta pelo que é de
  cada ambiente: listar quem tem o papel e anotar os nomes no registro de implantação.

## Dependências

- A fase 1 depende da `222` implementada, e bloqueia todas as outras.
- A fase 2 bloqueia as histórias. Dentro dela, T010 e T013 antes de T011 a T015.
- As histórias 1, 3 e 4 são independentes entre si depois da fase 2, mas tocam o mesmo template: a
  ordem recomendada é 1, 3, 4. Os testes marcados `[P]` de uma fase tocam arquivos diferentes, ou
  seções diferentes do arquivo de teste da tela, e esses últimos **não** rodam em paralelo de fato:
  o `[P]` ali diz que não dependem um do outro.
- A história 5 depende da 1, e da 4 para os degraus três e quatro.
- A história 6 depende da 3 e da 4, que geram os fatos.
- O menor incremento demonstrável são as fases 1 a 3: a página que só lê.

## Matriz requisito → tarefa

| Requisito | Tarefas |
|---|---|
| FR-12600 | T010, T011 |
| FR-12601 | T094, T100 |
| FR-12602 | T010, T012 |
| FR-12603 | T013, T014 |
| FR-12604 | T013, T015 |
| FR-12605 | T010, T013 |
| FR-12606 | T020, T029 |
| FR-12607 | T001, T002, T027, T029 |
| FR-12608 | T028 |
| FR-12609, FR-12611 | T022, T030 |
| FR-12610 | T021, T030 |
| FR-12612 a FR-12614 | T001, T021, T030 |
| FR-12615 a FR-12617 | T001, T023, T030 |
| FR-12618 a FR-12621 | T024, T030 |
| FR-12622 | T026, T030 |
| FR-12623, FR-12624 | T026, T030 |
| FR-12625 | T003, T004, T040, T042 |
| FR-12626 | T041, T043 |
| FR-12627 a FR-12630 | T016, T040, T042, T043 |
| FR-12631 | T041 |
| FR-12632 a FR-12634 | T025, T030 |
| FR-12635 | T050, T051 |
| FR-12636 | T057, T058 |
| FR-12637 a FR-12639 | T053, T056 |
| FR-12640 | T016, T053, T056 |
| FR-12641 | T057, T058 |
| FR-12642 a FR-12645 | T053, T056 |
| FR-12646 | T016, T050, T054 |
| FR-12647, FR-12648 | T054, T056, T058 |
| FR-12649 | T057, T058 |
| FR-12650 | T052, T053 |
| FR-12651 a FR-12656 | retirados (D-010) |
| FR-12657 a FR-12659 | T016, T080, T081, T082 |
| FR-12660 | T052, T090 |
| FR-12661 | T055, T056 |
| FR-12662 | T005, T040, T053 |
| FR-12663 | T028, T060 |
| UX-3900 | T021 |
| UX-3901 | T024, T031 |
| UX-3902 | T023, T031 |
| UX-3903, UX-3904 | T024 |
| UX-3905 | T026, T031 |
| UX-3906 | T025 |
| UX-3907 | T057 |
| UX-3908 | T041, T092 |
| UX-3909 | T041 |
| UX-3910, UX-3911 | T031, T091 |
| UX-3912 | T022 |
| UX-3913 | T021, T057, T082 |
| UX-3914 | T091, T092 |
| SC-6200 | T099 |
| SC-6201 | T020 |
| SC-6202 | T027 |
| SC-6203 | T028, T060 |
| SC-6204 | T053 |
| SC-6205 | T010, T013 |
| SC-6206 | retirado (D-010) |
| SC-6207 | T091 |
| SC-6208 | T040, T099 |
| SC-6209 | T040, T053, T054 |
| SC-6210 | T053, T057 |

| Caso-limite da spec | Tarefa |
|---|---|
| Nenhuma execução registrada | T021, T023 |
| A verificação contínua parou | T024 |
| Ambiente que não é de produção | T021 |
| A pessoa não tem e-mail na entrada institucional | T053, T057 |
| O correio do ambiente não entrega mensagem | T050, T053, T057 |
| A mensagem demora a chegar | T054 |
| Quem pediu a mensagem perdeu o papel | T054 |
| Duas pessoas pedem a verificação ao mesmo tempo | T040 |
| A execução pedida não conseguiu rodar | T040, T041 |
| Recarregar depois de um gesto | T041 |
| A 375 px | T091 |
| Texto longo de evidência | T031, T091 |
| Sessão expirada no meio | T013 |
