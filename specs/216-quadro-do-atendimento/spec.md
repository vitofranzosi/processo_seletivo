# Feature Specification: O quadro do atendimento à convocação

**Feature Branch**: `claude/216-quadro-do-atendimento`

**Created**: 2026-12-23

**Status**: Especificada e **aprovada pelo usuário em 23/12/2026**, com as recomendações das perguntas Q-QA-1 e Q-QA-2.
Planejada, com tarefas e analisada no mesmo dia, em três entregas ([plan.md](plan.md)).

**Input**: pedido do usuário de 23/12/2026, *"especifique a alternativa B do redesenho"*, sobre a [auditoria do não
atendimento em lote](../../doc/auditoria-nao-atendimento-em-lote-2026-12-23.md) e o
[protótipo](../../doc/auditoria-nao-atendimento-em-lote-2026-12-23/prototipo.html) dela. É a entrega 2A do
[roadmap do fluxo documental](../../doc/roadmap-fluxo-documental-2026-12-23.md), com a conferência do lote acrescentada.

> **Faixa de identificadores.** Esta spec abre em **FR-12100**, **SC-5900** e **UX-3700**. O teto medido em todas as
> worktrees em 23/12/2026 era o requisito doze mil e noventa e dois, o critério cinco mil oitocentos e onze e a diretriz
> três mil seiscentos e seis.
>
> **Como esta spec cita outras.** Um requisito de outra feature é citado pelo identificador e pela feature. Uma decisão
> de outra feature, pelo assunto e pela feature.

## Por que esta feature existe

Depois de convocar, a comissão precisa responder três perguntas: quem enviou o quê, o que falta e o que fazer com cada
pessoa. A tela de hoje tem as respostas e não as deixa achar. No cenário de 100 convocados, com cinco documentos e o
Requerimento de Matrícula:

- **A página tem 65 mil pixels de altura.** Cada pessoa é um cartão aberto de cerca de 600.
- **Das 84 que enviaram algo, a lista diz só a contagem.** Saber quem não enviou o histórico escolar é abrir cartão por
  cartão.
- **As 15 que nada enviaram são 345 palavras** em que data, vencimento e pendência se repetem quinze vezes.
- **Do título do lote ao botão são 1.461 pixels**; com 100 pessoas, 5.626.

**Esta entrega põe um quadro no lugar da pilha de cartões.** Cada pessoa está num grupo só; quem enviou algo aparece
numa matriz, com uma coluna por documento; quem nada enviou, numa tabela compacta; e o registro em lote ganha uma página
de conferência em que a lista e o botão ficam juntos.

### O que o usuário decidiu (23/12/2026)

1. **A alternativa B**: tabela compacta para quem nada enviou, matriz para quem se decide uma a uma, e "o que falta" por
   extenso quando a matriz não cabe.
2. **A conferência obrigatória do lote** saiu antes, na `211` (FR-11518). Esta spec muda a forma dela, e não a regra.
3. **"Enviado" não é "conforme"**: os dois têm sinais distintos.
4. **As regras da `211` não mudam**: elegibilidade, efeito nas vagas, fundamento, autoria e trilha.
5. **O topo da página que lista por nome os ainda chamados é corrigido nesta entrega** (Q-QA-1; FR-12154 e FR-12155).
6. **O aviso das entregas em papel continua aviso**, sem marca obrigatória (Q-QA-2; FR-12149).

### O que fica fora

- **Planilha** e **prorrogação coletiva**: entregas 2B e 2C do roadmap.
- **O filtro nos rascunhos de inscrição**: é outro público e outra tela.
- **Lembrete, comprovante e aviso do desfecho**: são da `213`. **Rever um não atendimento já registrado**: é da `212`.
- **Dizer por onde cada documento se entrega.** A `214` já prevê que, em convocação com orientação de atendimento, quem
  nada enviou pelo GPS fica fora do lote (FR-11879 da `214`). Ver D-006.
- **Conferir ou decidir várias pessoas num gesto.** Continua um ato por pessoa (FR-881 da `050`). **Revisto pela `251`
  para o aceite de quem já teve tudo conferido.**
- **As outras partes da tela**: o índice, as vagas, "Convocar" e "Fila, suplentes e regularização" ficam como estão,
  salvo o destino dos links (FR-12151) e a razão da vaga que ainda não se declara (FR-12154).
- **Extrair a matriz como componente geral do GPS.** Só no segundo uso.

---

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Ver, de uma vez, quem enviou o quê (Priority: P1)

A presidência abre a convocação depois do vencimento. Cinco grupos somam as 100 pessoas, e o que pede trabalho dela vem
aberto. Na matriz, cada linha é uma pessoa e cada coluna, um documento. O cabeçalho do histórico escolar diz *"15 sem
enviar"*; ela aciona, e ficam as 15.

**Why this priority**: é a pergunta que a tela de hoje não responde, e tudo o mais parte dela.

**Independent Test**: no cenário dos 100, conferir a soma dos grupos, filtrar por um documento e comparar a relação com
a situação de cada pessoa na página dos documentos dela.

**Acceptance Scenarios**:

1. **Given** 84 vencidas que enviaram algo, 15 vencidas sem envio e 1 sem mensagem enviada, **When** a tela é aberta por
   quem conduz, **Then** os grupos dizem 84, 15, 0, 1 e 0, e o das 84 vem aberto.
2. **Given** a matriz aberta, **When** a pessoa aciona a contagem *"15 sem enviar"* de um documento, **Then** a relação
   traz exatamente as 15, diz *"15 de 84"* e o endereço da página guarda o filtro.
3. **Given** um documento enviado e não conferido, outro conforme e outro pendente na mesma linha, **When** ela é lida,
   **Then** cada um tem forma, cor e palavra próprias, e nenhum enviado se lê como aceito.
4. **Given** um documento que o Edital só pede a uma modalidade, **When** a matriz é mostrada, **Then** as demais pessoas
   têm *não exigido* nessa coluna e não entram na contagem de quem falta.
5. **Given** um Edital com 11 documentos na convocação, **When** o mesmo grupo é aberto, **Then** a relação diz, por
   pessoa, o que falta pelo nome, e a página não rola na horizontal.

---

### User Story 2 - Conferir o lote com a lista e o botão juntos (Priority: P1)

Do grupo de quem nada enviou, a presidência abre a conferência. Uma página diz quem entra, até quando foi o prazo, o que
foi pedido e quem fica de fora. A lista vem compacta, e ao lado dela ficam o texto que cada pessoa lerá, as
consequências, o aviso das entregas em papel e o botão.

**Why this priority**: é o único ato irreversível sobre muitas pessoas nesta tela.

**Independent Test**: abrir a conferência com 15 e com 100 pessoas, rolar até o fim da lista e confirmar que o botão
continua à vista; confirmar e conferir um desfecho por pessoa.

**Acceptance Scenarios**:

1. **Given** 15 vencidas sem envio, **When** a conferência é aberta, **Then** ela lista as 15, nada foi gravado, e o que
   é igual para todas aparece uma vez só, no resumo.
2. **Given** 100 pessoas no lote e uma tela de computador, **When** a lista é rolada até o fim, **Then** o botão continua
   à vista, e nenhuma pessoa está em outra página.
3. **Given** uma pessoa que começou o Requerimento e não o enviou, **When** a lista é lida, **Then** a linha dela se
   destaca, e um aviso diz quantas são e que continuam no lote.
4. **Given** pessoas com vencimentos diferentes, **When** a conferência é aberta, **Then** o resumo diz que os prazos
   variam, e cada linha traz o seu.
5. **Given** que uma delas envia um documento depois de aberta a conferência, **When** o registro é confirmado, **Then**
   ele é recusado, nada é gravado, e a tela diz que o alcance mudou.

---

### User Story 3 - Trabalhar uma pessoa por vez, sem se perder (Priority: P1)

A presidência filtra as que têm documento a conferir e abre a primeira. Confere, registra e segue para a próxima **do
mesmo filtro**. Ao voltar, a lista está como estava.

**Why this priority**: sem isto, tirar os cartões da página troca uma rolagem longa por uma ida e volta por pessoa.

**Independent Test**: filtrar, abrir a terceira pessoa, registrar o desfecho, seguir para a próxima e voltar; conferir
que filtro, página e ordem se mantêm e que todo ato do cartão de hoje continua disponível.

**Acceptance Scenarios**:

1. **Given** um filtro com 81 pessoas, **When** uma é aberta, **Then** a página dela diz o próximo passo, oferece os
   mesmos atos do cartão de hoje e leva à próxima do filtro.
2. **Given** a pessoa aberta a partir da segunda página, **When** se volta à lista, **Then** filtro, ordem e página são os
   de antes.
3. **Given** o desfecho registrado, **When** o ato termina, **Then** a tela diz o que foi registrado e oferece a próxima
   da lista e a volta.
4. **Given** a última pessoa do filtro, **When** o ato termina, **Then** a tela diz que não há outra e oferece a volta.

---

### User Story 4 - Chegar pelo caminho de hoje ao lugar certo (Priority: P1)

Em "Minhas atividades", a presidência aciona *"Conferir os documentos de 81 convocações"* e cai no quadro já filtrado
nessas 81, mesmo que algumas ainda tenham prazo.

**Why this priority**: as providências apontam para cartões que deixam de estar na página. Sem isto, elas passam a levar a
lugar nenhum.

**Independent Test**: acionar cada providência e cada linha do índice da convocação e conferir que o destino mostra
exatamente as pessoas contadas.

**Acceptance Scenarios**:

1. **Given** cada providência da convocação, **When** ela é acionada, **Then** o destino é o grupo ou o filtro com a
   mesma contagem, ou a página da pessoa quando ela é uma só.
2. **Given** um endereço antigo que aponta para uma seção que mudou, **When** ele é aberto, **Then** a tela da
   convocação abre, e o quadro está nela.

---

### User Story 5 - Consultar sem poder agir (Priority: P2)

O membro alocado à conferência vê o quadro do Perfil dele e confere; não vê o registro em lote nem o desfecho. A
auditoria lê a situação de todos, sem abrir arquivo.

**Why this priority**: o quadro junta numa tela o que três papéis leem de modo diferente.

**Independent Test**: abrir a mesma convocação com os três papéis e comparar grupos, contagens, ações e links.

**Acceptance Scenarios**:

1. **Given** um membro alocado à conferência, **When** abre o quadro, **Then** as contagens são as de quem conduz, e as
   ações são só as de conferir.
2. **Given** a auditoria, **When** abre o quadro, **Then** não há ação nem link que lhe seria recusado.

---

### User Story 6 - Usar o quadro no celular (Priority: P2)

No celular, cada pessoa é um bloco curto: nome, quanto enviou, só o que falta e a ação.

**Why this priority**: a consulta no celular acontece; a decisão costuma ser no computador.

**Independent Test**: a 375 e a 320 px, percorrer os grupos, a matriz e a conferência do lote.

**Acceptance Scenarios**:

1. **Given** a matriz com cinco documentos, **When** aberta a 375 px, **Then** cada pessoa mostra só os itens que faltam
   ou estão pendentes, e nada rola na horizontal.
2. **Given** a conferência do lote a 375 px, **When** lida de cima a baixo, **Then** resumo, lista, texto, consequências e
   botão vêm nesta ordem.

---

### Edge Cases

- **Renúncia à espera de registro.** A pessoa está em "Decidir uma a uma", com qualquer prazo, e o passo é registrar a
  renúncia. Não está em outro grupo.
- **Prazo em curso com documento já enviado.** A pessoa está em "Prazo em curso", e o grupo diz quantas dali têm
  trabalho da comissão, com o mesmo filtro por passo.
- **Convocação enviada sem vencimento**, porque o Edital não publica prazo. Está em "Prazo em curso", e a linha diz *sem
  vencimento*.
- **Emissão em estado indeterminado.** Está em "Prazo não iniciado", e a linha diz por quê.
- **Documento facultativo não enviado.** É dito facultativo, sem o sinal de falta, e não entra na contagem do cabeçalho.
- **Documento exigido sob condição, sem conferência.** É dito *a verificar*: só a comissão sabe se é devido. Não conta
  como falta.
- **Documento aproveitado da inscrição.** É dito aproveitado, e não enviado nesta convocação; sem conferência, conta como
  a conferir.
- **"Não se aplica" registrado pela comissão.** Difere de *não exigido*: o primeiro é conferência; o segundo, a lista da
  pessoa.
- **Lista de documentos incompleta por falha do registro.** A linha diz isso no lugar dos sinais, e a pessoa não entra em
  contagem de falta.
- **Edital que nada pede pelo GPS.** Não há colunas: a relação traz pessoa, situação e próximo passo.
- **Edital que só pede o Requerimento.** Uma coluna só, a dele.
- **Convocação corrigida.** Uma linha, a da vigente, com tudo o que a pessoa já enviou.
- **Grupo vazio.** Continua à vista, com zero, sem parecer acionável como os outros.
- **Ninguém convocado no recorte.** O quadro não aparece, e a tela diz o que diz hoje.
- **Filtro que não acha ninguém.** Diz isso e oferece limpar.
- **Endereço com filtro que não vale mais**, como o de um documento que saiu do Edital por Retificação. O filtro é
  ignorado, com a razão dita, e nunca vira erro nem relação vazia sem explicação.
- **Página além da última**, porque pessoas saíram do filtro. Mostra a última que existe.
- **A pessoa aberta deixou de caber no filtro** depois do ato. A próxima é a seguinte na ordem, e não a primeira da lista.
- **Nome de documento muito longo.** Aparece inteiro, em quantas linhas precisar.
- **Uma só pessoa no lote.** Os textos vão ao singular, e a conferência é a mesma.
- **Todas as vencidas são do lote, ou nenhuma é.** Abre o primeiro grupo com gente, na ordem da FR-12103.
- **Uma providência reúne pessoas de dois grupos**, como conferir documentos de vencidas e de quem tem prazo em curso. O
  destino é a vista por passo do recorte inteiro (FR-12124), e a contagem é a mesma.
- **Até três pessoas ainda chamadas para a vaga.** A razão continua a nomeá-las, como hoje, com a situação do prazo de
  cada uma.
- **Duas listas numa providência só**, como *"Registrar a renúncia à vaga"*, com uma pessoa em cada. O destino é a da primeira
  lista, e a outra se acha pela navegação entre listas.
- **Renúncia depois do aceite.** Tem desfecho e renúncia à espera: está em "Decidir uma a uma", e não em "Decididas".
- **Processo encerrado.** O quadro se lê, e nenhuma ação é oferecida.

---

## Requirements *(mandatory)*

### A. Os grupos

- **FR-12100**: A área "Acompanhar e conferir" da convocação MUST começar por um quadro do recorte que põe cada
  convocação vigente em **exatamente um** de cinco grupos: *decidir uma a uma*, *sem nenhum envio*, *prazo em curso*,
  *prazo não iniciado* e *decididas*. A soma MUST ser o total de pessoas convocadas no recorte.
- **FR-12101**: O grupo MUST ser derivado do que já existe, pela primeira condição que valer: renúncia à espera de
  registro, mesmo depois do aceite, *decidir uma a uma*; com desfecho, *decididas*; comunicação não enviada com sucesso,
  *prazo não iniciado*; prazo ainda correndo ou sem vencimento, *prazo em curso*; vencida que o lote alcança (FR-11510 da
  `211`), *sem nenhum envio*; as demais vencidas, *decidir uma a uma*. MUST NOT ser gravado.
- **FR-12102**: *Sem nenhum envio* MUST conter as mesmas pessoas que o registro em lote alcançaria naquele instante, pela
  mesma leitura.
- **FR-12103**: Sem filtro no endereço, o grupo aberto MUST ser o primeiro com pessoas, nesta ordem: *decidir uma a uma*,
  *sem nenhum envio*, *prazo em curso*, *prazo não iniciado*, *decididas*.

  > **Emendado pela `251` (FR-15530, 30/12/2026):** o quadro ganha o grupo *prontas para confirmação*, o primeiro da ordem.
  > Nele está quem o registro do aceite em lote alcança, com o prazo correndo ou não; a pronta que ele não alcança fica em
  > *decidir uma a uma*. Vale para a FR-12100 e a FR-12101 também.
- *Revista pela `263` (FR-16710) em 31/12/2026:* FR-12104. Os grupos vazios deixam de aparecer.
- **FR-12104**: Os cinco grupos MUST estar sempre à vista, com a contagem e uma frase do que significam, inclusive os
  vazios. *Prazo em curso* MUST dizer também quantas pessoas dali têm trabalho da comissão.

  > **Emendado pela `251` (FR-15530, FR-15531, 30/12/2026):** são seis grupos, e *prazo em curso* diz quantas têm documento
  > a conferir.

### B. A relação de cada grupo

- **FR-12110**: Cada linha MUST trazer o nome, o protocolo e o próximo passo, com a ação que cabe a quem lê; em *sem nenhum
  envio*, onde o passo é o mesmo para todos, ele MUST ser dito uma vez, com a ação em conjunto (FR-12116). O passo MUST
  ser o que a tela já deriva (FR-5011 da `143`, FR-11555 da `211`).
- **FR-12111**: Em *decidir uma a uma* e *prazo em curso*, a relação MUST ser uma **matriz**: uma coluna por documento
  pedido a alguém do grupo, com o nome do Edital, e uma do Requerimento de Matrícula, quando pedido na convocação.
- **FR-12112**: Com mais de **sete** colunas de item, contado o Requerimento, a matriz MUST dar lugar, sozinha, à relação
  de **o que falta**: quantos itens a pessoa enviou de quantos devia e, pelo nome, os que faltam ou estão pendentes. A
  troca MUST depender só do número de colunas do grupo, e não do filtro nem da página.
- **FR-12113**: Cada item MUST mostrar exatamente uma situação: *não enviado*; *enviado*, ainda sem conferência;
  *reenviado*; *aproveitado*; *pendente*; *conforme*; *não se aplica*, por conferência; *não exigido* desta pessoa;
  *facultativo, não enviado*; *a verificar*, no exigido sob condição que não chegou; ou *lista incompleta*, quando o registro da
  convocação falhou. No Requerimento: *não enviado*,
  *só começado* ou *enviado*.
- **FR-12114**: *Enviado*, *reenviado* e *aproveitado* MUST NOT usar o sinal, a cor nem a palavra de *conforme*.
- **FR-12115**: O cabeçalho de cada documento MUST dizer quantas pessoas **do grupo** o devem e não enviaram, e quantas o
  têm pendente. MUST NOT contar *não exigido*, *facultativo*, *a verificar* nem *aproveitado*. A contagem de quem não
  enviou MUST levar à relação exata dessas pessoas, no lugar dos outros filtros.
- **FR-12116**: Em *sem nenhum envio*, a relação MUST ser compacta: pessoa, quantos documentos devia, a situação do
  Requerimento e o que a distingue das demais. MUST NOT repetir por linha o que é igual para todo o grupo.
- **FR-12117**: Em *prazo não iniciado* e *decididas*, a relação MUST dizer a situação: por que o prazo não corre; ou o
  desfecho, a data e se a pessoa está apta para formalização.
- **FR-12118**: A ordem padrão MUST ser a da fila. A ordem por vencimento e situação dos documentos (FR-3607 da `115`)
  MUST continuar disponível.
- **FR-12119**: A relação MUST ter 25 pessoas por página, com o total e a página atual.

### C. Os filtros

- **FR-12120**: *Decidir uma a uma* e *prazo em curso* MUST poder ser filtrados por próximo passo, por entrega (tudo ou
  parte), por documento não enviado, por documento pendente, por situação do Requerimento e por nome ou protocolo. Os
  filtros MUST se somar.
- **FR-12121**: Grupo, filtros, ordem e página MUST ficar no endereço, que reaberto mostra a mesma consulta com os dados
  de agora. MUST NOT haver busca por CPF, e ele MUST NOT aparecer no endereço; nome e protocolo seguem a busca que a lista
  de inscrições já faz.
- **FR-12122**: Com filtro, a tela MUST dizer quantas pessoas ele trouxe de quantas do grupo, e MUST oferecer limpá-lo.
- **FR-12124**: O filtro por próximo passo MUST aceitar mais de um passo e MUST poder valer para o **recorte inteiro**, sem
  grupo: a conferência de documentos, por exemplo, reúne vencidas e pessoas com prazo em curso. Essa vista MUST dizer que
  não é um grupo, e usa a mesma relação da FR-12111 e da FR-12112.
- **FR-12123**: Filtro, ordem e página MUST NOT mudar o alcance de nenhum ato em conjunto: nem o do lote, nem o do aviso
  de pendência (`134`). Onde houver filtro e ato em conjunto na mesma vista, a tela MUST dizer que ele vale para todos.

**Emenda de 23/12/2026, na junção com a `214` e a `217`.** O quadro foi escrito antes das duas, e as três se encontram
aqui:

- A FR-12113 ganha a situação *fora do portal*: o item que o Edital manda entregar no local ou por outro canal, e de que
  nada se registrou (FR-12057 da `217`). Ele MUST NOT contar como não enviado. Quando é assim para todo o grupo, o
  cabeçalho da coluna MUST dizer *entrega fora do portal*, e não *ninguém devendo*. Quem a comissão mandou atender por
  outro meio MUST NOT ser dito com *lista incompleta*.
- O próximo passo de quem ouviu que não precisa fazer nada é *registrar o resultado* (FR-11882 da `214`), antes e depois
  do prazo, e MUST NOT contar entre as *prontas*. Vencida, a pessoa continua entre as que se decidem uma a uma.
- A FR-12120 ganha o filtro por *aviso que não saiu*, que é o destino da providência (FR-11844 da `214`).
- O reenvio do aviso e o registro do recebimento presencial moram na página da pessoa (FR-12130), onde a `214` e a `217`
  escrevem *cartão*.

### D. A página da pessoa

- **FR-12130**: Cada convocação MUST ter uma página própria, com tudo o que o cartão de hoje mostra e **todos** os atos
  que ele oferece, com os mesmos formulários, conferências, recusas e permissões (FR-5011 a FR-5018 da `143`). A tela da
  convocação MUST NOT trazer mais os cartões.
- **FR-12131**: A página MUST listar os itens pedidos, com a situação de cada um (FR-12113) e o motivo da pendência, e
  levar à conferência dos documentos a quem pode fazê-la.
- **FR-12132**: Aberta a partir de uma relação, a página MUST levar à pessoa seguinte e à anterior **da mesma relação**, e
  voltar a ela com o mesmo grupo, filtro, ordem e página. Aberta sem relação, a vizinhança MUST ser a da fila.
- **FR-12133**: Depois de um ato, a pessoa MUST ficar na página, com o resultado dito e o caminho para a próxima da
  relação. A próxima MUST ser a seguinte na ordem, mesmo que a atual tenha saído do filtro.
- **FR-12134**: A página dos documentos da convocação MUST seguir a mesma relação nas idas à pessoa vizinha (FR-5024 da
  `143`), e MUST levar à página da pessoa onde hoje leva ao cartão.
- **FR-12135**: Quem não alcança a convocação MUST receber a mesma recusa que a tela da convocação já dá.

### E. A conferência do lote

- **FR-12140**: A conferência obrigatória do não atendimento em lote (FR-11518 da `211`) MUST ser uma página própria,
  aberta a partir de *sem nenhum envio*. Abri-la, ou voltar dela, MUST NOT gravar nada, nem deixar nome de pessoa guardado
  para depois.
- **FR-12141**: A página MUST trazer, nesta ordem de leitura: o resumo; a relação de quem é alcançado; o texto que cada
  pessoa lerá, com o complemento opcional junto dele; o que acontece ao confirmar; o aviso das entregas fora do GPS
  (FR-11517 da `211`); e o botão que registra, com o número de pessoas.
- **FR-12142**: O resumo MUST dizer quantas pessoas entram, o vencimento e o envio da comunicação, o que foi pedido e
  quantas ficam de fora, por razão, com o caminho até elas (FR-11511 da `211`).
- **FR-12143**: O que é igual para todas MUST ser dito uma vez, no resumo; o que difere, na linha da pessoa. Isso MUST
  valer para vencimento, envio e itens pedidos, de modo que cada pessoa continue com pessoa, envio, vencimento e o que não
  chegou declarados (FR-879 da `050`, FR-11512 da `211`).
- **FR-12144**: A relação MUST trazer **todas** as pessoas alcançadas numa página só, com o nome levando à página de cada
  uma.
- **FR-12145**: *O que acontece ao confirmar* MUST dizer que o ato não se desfaz pela tela, que cada pessoa recebe um
  desfecho com o nome de quem registra, que elas deixam de ocupar vaga e as vagas voltam à fila, quando a apuração
  seguinte sai no mesmo ato, e que ninguém é convocado por ele. MUST dizer também se a pessoa será avisada por mensagem.
- **FR-12146**: Aberta, a conferência MUST mostrar o alcance daquele instante. Se ele mudar até a confirmação, ela MUST ser
  recusada, sem gravar nada, com a razão dita e a relação de agora à vista (UX-104 da `050`).
  Mudado o complemento, a página MUST mostrar o texto novo antes de aceitar a confirmação.
- **FR-12147**: Repetir a confirmação já concluída MUST devolver o mesmo resultado, sem novo desfecho. Em Processo que não
  aceita mudança, a página MUST recusar antes de mostrar o botão.
- **FR-12149**: O aviso das entregas fora do GPS MUST NOT exigir marca nem impedir o registro (FR-11517 da `211`).
- **FR-12148**: Depois do registro, a tela MUST voltar ao quadro, dizer quantos desfechos foram registrados e se a
  apuração seguinte saiu.

### F. Os caminhos que já existem

- **FR-12150**: Toda providência da convocação sobre pessoas já convocadas, no andamento e em "Minhas atividades", MUST
  levar ao grupo ou ao filtro (FR-12124) que mostra **exatamente** as pessoas que ela conta; contando uma só, à página
  dela. Textos, ordem e contagens MUST continuar os de hoje. A que reúne duas listas na mesma linha MUST levar à primeira
  delas, com o filtro, e a navegação entre listas MUST manter grupo e passo.
- **FR-12151**: Cada linha do índice "Neste recorte, agora" sobre pessoas convocadas MUST levar do mesmo modo, e o número
  dela MUST ser o do destino. O índice MUST continuar com as linhas de hoje (FR-5001 da `143`). Quem ainda não foi
  comunicado MUST NOT contar mais como *aguardando o envio dos documentos*: está em *prazo não iniciado*.
- **FR-12152**: Os endereços de seção que a `139` e a `143` garantem MUST continuar abrindo a tela da convocação: os que
  apontavam para o não atendimento, as vencidas uma a uma e as chamadas MUST levar ao quadro.
- **FR-12153**: Nenhum link do sistema MUST apontar para um cartão que deixou de existir.
- **FR-12154**: Quando a vaga não pode ser declarada não preenchida porque há pessoas chamadas (FR-6303 da `155`), a razão
  MUST dizer **quantas** são, separando as de prazo em curso das de prazo vencido sem desfecho, e MUST NOT chamar de *em
  curso* o prazo que venceu. Acima de três pessoas, MUST NOT listá-las por nome: MUST levar ao quadro.
- **FR-12155**: A mesma razão MUST valer na convocação, na ocupação e no Centro (FR-6301 da `155`). A condição que impede
  a declaração MUST NOT mudar.

### G. Quem vê o quê

- **FR-12160**: O quadro MUST ser lido por quem já lê a condução: quem conduz, o membro alocado à conferência, só no
  Perfil dele, e a auditoria. Nenhum papel, permissão nem chave novos MUST ser criados.
- **FR-12161**: Grupos e contagens MUST ser os mesmos para todos os que leem. As ações MUST ser só as que o papel pratica,
  e nenhum link MUST levar a uma recusa por papel.
- **FR-12162**: O quadro MUST NOT mostrar CPF, contato, nota nem motivo de pendência.

### H. O que não muda

- **FR-12170**: Nenhuma regra de elegibilidade, prazo, ocupação, desfecho, fundamento, autoria ou trilha MUST mudar, nem
  dado já gravado.
- **FR-12171**: O custo de montar o quadro, a página da pessoa e a conferência MUST NOT crescer com o número de consultas
  por pessoa: o mesmo com 3 e com 100 convocadas (FR-5027 da `143`).
- **FR-12172**: Tudo MUST funcionar sem script, e com teclado.

### Diretrizes de texto e de tela

- **UX-3700** — **Forma, cor e palavra.** Cada situação tem as três. Em ordem de alarme: *não enviado* (× vermelho,
  tracejado), *pendente* (! amarelo, quadrado), *só começado* (… amarelo, tracejado), *enviado*, *reenviado* e *aproveitado* (azul, com a palavra de cada um), *conforme* (✓
  verde, cheio). As neutras, em cinza. O ✓ é só de *conforme*.
- **UX-3701** — **O nome vem primeiro**, com o protocolo em segundo plano. O protocolo continua inteiro e selecionável.
- **UX-3702** — **O que difere se destaca; o que se repete sobe.** Nenhuma relação repete em toda linha a mesma frase.
- **UX-3703** — **A confirmação acompanha a leitura.** Em tela larga, o painel com o botão fica ao lado da lista e à vista
  durante a rolagem. Em tela estreita, vem depois dela.
- **UX-3704** — **O cabeçalho acompanha a rolagem** em toda relação de tela larga.
- **UX-3705** — **No estreito, só o que falta.** Cada pessoa vira um bloco com nome, quanto enviou, os itens que faltam ou
  estão pendentes e a ação. A mesma informação chega ao leitor de tela.
- **UX-3706** — **O irreversível parece irreversível.** O botão que registra o lote tem o peso e a marca que a conferência
  da `215` já usa; o que abre a conferência, não.

### Key Entities

Nenhuma entidade nova. O grupo, o próximo passo e a situação de cada item são derivados da convocação vigente, dos
documentos, do Requerimento, da renúncia e do desfecho.

---

## Success Criteria *(mandatory)*

### Measurable Outcomes

As medidas de comparação são as da auditoria: 100 convocados, cinco documentos e o Requerimento.

- **SC-5900**: Em qualquer recorte, a soma dos cinco grupos é o número de pessoas convocadas, e nenhuma pessoa está em
  dois.
- **SC-5901**: Para cada documento, a relação de quem não o enviou sai em um acionamento na matriz, ou pelo filtro na relação
  do que falta, e coincide, pessoa a pessoa, com
  a página dos documentos.
- **SC-5902**: Com 100 convocadas, a tela da convocação tem menos de um décimo da altura de hoje, antes e depois do
  registro do lote.
- **SC-5903**: Com 15 pessoas no lote, a relação da conferência tem no máximo 550 px a 1440 px de largura; com 15, 50 e
  100, o botão está à vista ao abrir e em qualquer ponto da lista, a 1440 × 900 e a 1280 × 800.
- **SC-5904**: A 1280, 768, 375 e 320 px, com 1, 5, 7 e 11 itens pedidos, a página não rola na horizontal.
- **SC-5905**: Toda providência e toda linha do índice acionada mostra o mesmo número de pessoas que anunciou.
- **SC-5906**: Todo ato que o cartão oferecia, para cada papel e cada estado da convocação, está na página da pessoa, e
  nenhum outro.
- **SC-5907**: O número de consultas do quadro, da página da pessoa e da conferência é o mesmo com 3 e com 100
  convocadas.
- **SC-5908**: Nenhum caminho grava desfecho em lote sem passar pela conferência.
- **SC-5911**: Com 85 pessoas ainda chamadas, 84 de prazo vencido, a razão da vaga diz os dois números, não traz nome
  nenhum e é a mesma nas três telas.
- **SC-5909** *(com pessoas)*: cinco de cinco pessoas da comissão dizem, sem ajuda e em até um minuto cada, quem não
  enviou um documento, quem está pronto para o desfecho e o que acontece ao confirmar o lote; e nenhuma toma *enviado* por
  aceito.
- **SC-5910** *(com pessoas)*: a matriz e a conferência são percorridas com leitor de tela e com zoom de 200%, sem perda
  de informação.

---

## Decisões

### D-001 — Cinco grupos pelo que se pode fazer, e não três contagens

O wireframe do roadmap tinha três painéis, de entrega, conferência e desfecho, e a mesma pessoa em todos. O grupo único
responde primeiro *"o que faço com ela"*. As outras duas perguntas não se perdem: a entrega vira filtro, e a conferência,
o próximo passo.

### D-002 — O prazo em curso também tem matriz

O protótipo só a mostrava nas vencidas. A comissão confere documento antes do vencimento, e a matriz só depois dele
esconderia esse trabalho até ficar tarde.

### D-003 — O cartão vira página

A alternativa era abrir o cartão dentro da linha. Ele tem até seis formulários, e aberto numa tabela empurraria a relação
que o quadro existe para encurtar. A página própria também dá endereço estável às providências, que hoje dependem da
posição na tela.

### D-004 — O limite de sete colunas é fixo

Foi o que coube a 1280 px no protótipo, com nomes reais. Trocar conforme a largura da janela faria duas pessoas da mesma
comissão verem relações diferentes do mesmo grupo.

### D-005 — O lote não tem página nem seleção

Quem confirma um ato irreversível precisa poder ler todos os alcançados, e o alcance é o da regra, não o de quem marca.
Desmarcar pessoas criaria um segundo critério de elegibilidade, fora da `211`.

### D-006 — A entrega em papel fica com a `214`

Quem entregou em papel, num Edital que configura o documento para envio pelo GPS, consta como quem nada enviou e entra no
lote. Dar aqui um modo de retirar a pessoa resolveria metade: o aceite dela continuaria exigindo o arquivo. A `214`,
aprovada, já tira do lote quem foi convocado com orientação de atendimento. Até lá, vale o aviso.

### D-007 — Sempre o quadro, mesmo com poucas pessoas

O roadmap sugeria manter os cartões abaixo de 25 convocadas. Seriam duas telas para aprender e manter, e a mudança
aconteceria no meio do certame, quando a 26ª pessoa fosse chamada.

---

## Perguntas respondidas

| # | Pergunta | Resposta do usuário (23/12/2026) | Onde ficou |
|---|---|---|---|
| Q-QA-1 | O topo da página, que depois do lote lista por nome todas as pessoas ainda chamadas (cerca de 2.900 px) e chama de *"em curso"* o prazo já vencido, é corrigido nesta entrega? | **Sim** | FR-12154, FR-12155, SC-5902 e SC-5911 |
| Q-QA-2 | A conferência do lote exige marcar *"conferi as entregas em papel"*? | **Não**: continua aviso | FR-12149 |

---

## Specs a revisar

Com a redação anterior preservada, na implementação:

| Spec | O que muda |
|---|---|
| `143` | FR-5001 (quem não foi comunicado sai de "aguardando o envio"), FR-5002 e FR-5008 a FR-5014 (o cartão vira página, e as áreas começam pelo quadro); FR-5022 e FR-5024 (os destinos da página dos documentos) |
| `139` | FR-4763 a FR-4765 (os destinos das providências) |
| `115` | FR-3607 (o estado documental por linha passa ao quadro) |
| `050` | FR-879 e UX-100 (o que é comum é declarado uma vez) |
| `211` | FR-11512, FR-11513 e FR-11518 (a forma da prévia e da conferência); UX-3101 e UX-3102; RT-71, que hoje espera a recusa já ao abrir |
| `155` | FR-6303 (como se diz a razão quando há pessoas chamadas) |

## Dependências

- **A correção da `211`** (FR-11518) está na `main` desde o PR 717.
- **As entregas B e C da `214`** mexem no mesmo cartão: a situação do aviso por pessoa e a leitura de quem tem
  orientação. A que entrar depois leva o conteúdo para a página da pessoa.
- **A `212`** precisará de lugar para rever um não atendimento: é a página da pessoa, a partir de *decididas*.
- **Não depende** da `213`, da planilha nem da prorrogação coletiva, que partem deste quadro.

## Ordem de entrega

Definida no [plano](plan.md), em três PRs: a página da pessoa e os caminhos, com a classificação que os sustenta; o quadro, a
matriz, os filtros e a razão da vaga; e a conferência do lote em página própria. Cada um pode ir ao ar sem o seguinte.

## Operação e ajuda *(mandatory)*

1. **Cria responsabilidade operacional?** Não. Conferir, decidir e registrar o não atendimento já eram de quem são.
2. **Gera pendência para Minhas atividades?** Não. As providências são as de hoje, com outro destino (FR-12150); a matriz
   de cobertura não ganha linha.
3. **Altera um fluxo existente?** Sim, o de acompanhar a convocação. A equipe vai notar o quadro no lugar dos cartões, uma
   página por pessoa e a conferência do lote em tela própria.
4. **Muda tutorial ou ajuda contextual?** Sim. A Visão do Sistema descreve os cartões e o gesto do lote, e os roteiros dos
   cenários de treinamento que passam pela convocação citam a tela pelas palavras que saem.
5. **Pede procedimento novo?** Não. Convém avisar a equipe, na nota das Novidades, de que os cartões viraram páginas.

## Assumptions

- **Não há produção**, só homologação: não se prevê convivência entre a tela antiga e a nova.
- **Um recorte por vez.** O quadro é do Perfil, marco e lista abertos, como a tela de hoje. Somar listas ou cursos seria
  outra pergunta.
- **25 por página** repete a lista de inscrições. O volume de referência é de 100 pessoas por recorte.
- **As medidas do protótipo valem como alvo**, e não como prova: ele usa os tokens do GPS, mas não a folha inteira.
- **"Enviou tudo"**, que a tela chama de *Nada a enviar*, é ter enviado todo documento obrigatório devido e
  o Requerimento, quando pedido na convocação, qualquer que seja a conferência.
