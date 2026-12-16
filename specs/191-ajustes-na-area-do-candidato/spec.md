# Feature Specification: Ajustes na Área do Candidato — pendência de identificação explícita e data de nascimento com máscara e calendário

**Feature Branch**: `feat/191-ajustes-na-area-do-candidato`

**Created**: 2026-12-16

**Status**: Especificada a partir do pedido do usuário e das decisões dele em 16/12; pronta para
planejamento.

**Input**: Dois ajustes em funcionalidades diferentes da Área do Candidato. (1) No fluxo de CPF
coincidente, deixar mais explícito que a pendência da inscrição existe porque há mais de uma
inscrição ativa para a mesma pessoa, dar evidência visual maior à situação que pede ação e, quando
houver pendência desse tipo, levar o candidato diretamente da entrada em "Minhas inscrições" à tela
em que ele vê e resolve a pendência. (2) Melhorar o campo de data de nascimento pedido logo no
início, com um campo próprio para datas: escolher num calendário ou digitar num campo mascarado.

> **Identificadores definidos.** Esta spec define **FR-9300 a FR-9348**, **SC-3170 a SC-3176** e
> **UX-1160 a UX-1163**. Os maiores números em uso em 16/12/2026, na `main` em `c10ce4bb`, eram 9230
> nos FR, 3166 nos SC e 1153 nos UX.
>
> **Como esta spec cita outras.** Um requisito de outra feature é citado pelo identificador e pela
> feature ("a FR-8461 da `182`").

## Por que esta feature existe

### A pendência de identificação não diz por que existe

A `182` abre um caso de CPF coincidente quando duas ou mais **identidades de acesso** — contas com
e-mails diferentes — enviam inscrição com o mesmo CPF no mesmo Edital, em qualquer Perfil (FR-8410).
Cada identidade recebe uma solicitação de documento de identificação, e a comissão decide.

Para proteger quem teve o CPF usado por terceiro, a `182` fez a tela do candidato neutra: ela não
pode dizer que existe outra inscrição (FR-8461, UX-1041). O resultado, na prática, é uma tela que diz
"Envie um documento oficial de identificação com foto em PDF" sem dizer por quê. A causa mais comum
do caso é o envio honesto de quem criou uma segunda conta para corrigir a inscrição, e essa pessoa
não entende o que fez nem como sair da situação. Em "Minhas inscrições", a pendência é um selo entre
outros, com o rótulo "Ação de identificação".

O usuário decidiu, em 16/12, que a tela deve dizer o motivo: o CPF aparece em mais de uma inscrição
deste Edital, feitas com e-mails diferentes. Continua proibido dizer qualquer coisa sobre a outra
inscrição além da existência dela.

Desde a `190`, a titular pode cancelar a própria inscrição durante o período de inscrições, e o
caso que fica com uma só identidade se dissolve (FR-9226 da `190`). Para quem fez duas inscrições
por engano, cancelar a indesejada resolve a pendência sem trabalho para a comissão. Hoje a tela de
identificação não conta isso.

### O campo de data de nascimento só aceita digitação livre

A `180` pôs a data de nascimento em "Seus dados", ao lado de nome e CPF, como texto livre com a dica
"Dia/mês/ano, por exemplo 07/03/1998". A escolha foi deliberada: o seletor de data do celular abre
no mês corrente, e chegar ao ano de nascimento custa dezenas de toques (UX-1000 da `180`). O campo,
porém, não ajuda quem digita: as barras são por conta da pessoa, e não há como escolher a data
visualmente.

O usuário decidiu, em 16/12, pelo campo mascarado com um calendário que começa pela escolha do ano.
O calendário que começa pelo ano atende à UX-1000 da `180`, que proíbe só o calendário que obriga
a rolar décadas.

### Vocabulário

- **Pendência de identificação**: solicitação de documento de identificação da `182`, de uma
  identidade, que ainda pede ação: não há documento recebido, o prazo de envio não venceu e o caso
  não está dissolvido. Documento recebido, prazo vencido ou caso dissolvido não são pendência.
- **Tela da pendência**: a tela "Identificação da inscrição" da Área do Candidato, onde a pessoa vê
  a situação, o prazo e os documentos recebidos e envia o documento (FR-8422 e FR-8425 da `182`).
- **Acesso**: o período entre entrar na Área do Candidato com o código enviado ao e-mail e sair dela,
  ou ter a sessão encerrada por tempo.
- **Inscrição feita com outro e-mail**: a forma como esta feature nomeia, para o candidato, a outra
  inscrição do caso. Não diz de quem é, nem quantas são.

### Escopo desta entrega

Entra:

- o texto, a hierarquia e o destaque visual da tela da pendência, do selo e da ação em "Minhas
  inscrições" e do aviso do comprovante;
- o redirecionamento de "Minhas inscrições" para a tela da pendência, uma vez por acesso;
- o cancelamento da `190` oferecido como caminho alternativo na tela da pendência, durante a janela
  em que ele é admitido;
- a máscara e o calendário do campo de data de nascimento de "Seus dados".

Não entra:

- o aviso por e-mail da `182`, que continua neutro (FR-8461 e FR-8462 da `182`);
- as telas da comissão e o fluxo de decisão da `182`;
- o fluxo de cancelamento da `190`, que é reusado como está;
- outros campos de data do portal, como a data de nascimento do Requerimento de Matrícula (FR-8313
  da `180`) e o fato declarado do Perfil (FR-8318 da `180`). Ficam registrados como candidatos a
  receber o mesmo campo numa entrega seguinte.

### Decisões do usuário em 16/12/2026

1. **Motivo explícito.** A tela da pendência diz que o CPF aparece em mais de uma inscrição deste
   Edital, feitas com e-mails diferentes, sem citar Perfil, protocolo, e-mail, quantidade ou nome.
   Isso emenda parcialmente a FR-8461 e a UX-1041 da `182`. O risco aceito: quem usou o CPF de outra
   pessoa passa a saber que a titular do CPF também se inscreveu no Edital, e nada além disso.
2. **Redirecionamento uma vez por acesso.** Na primeira abertura de "Minhas inscrições" em cada
   acesso, a pessoa com pendência vai direto à tela da pendência. Depois disso a lista abre
   normalmente, com a pendência em destaque no topo.
3. **Cancelamento como saída.** Durante a janela da `190`, a tela da pendência oferece o
   cancelamento da inscrição como alternativa ao envio do documento.
4. **Máscara e calendário.** O campo de data de nascimento ganha máscara e um calendário que começa
   pela escolha do ano. Sem script, continua o campo de texto de hoje.

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Entender por que há uma pendência (Priority: P1)

Marina se inscreveu no Perfil errado. Sem saber como corrigir, criou outra conta com outro e-mail e
se inscreveu de novo no Perfil certo. Ao entrar na Área do Candidato, ela vê que tem uma pendência e
quer entender o que aconteceu e o que precisa fazer.

**Why this priority**: é a queixa que origina esta feature. Sem o motivo, a pessoa não sabe se errou,
se foi vítima de fraude ou se a inscrição corre risco, e procura o atendimento.

**Independent Test**: abrir um caso de CPF coincidente com duas identidades, entrar com uma delas e
abrir a tela da pendência: o motivo, o que fazer, o prazo e as consequências estão escritos, e nada
da outra inscrição além da existência aparece.

**Acceptance Scenarios**:

1. **Given** um caso de CPF coincidente aberto, com pendência de identificação para a identidade de
   Marina, **When** ela abre a tela da pendência, **Then** a primeira coisa que ela lê é um bloco de
   ação em destaque dizendo que o CPF dela aparece em mais de uma inscrição deste Edital, feitas com
   e-mails diferentes, o que fazer e até quando.
2. **Given** a mesma situação, **When** Marina lê a tela, **Then** ela vê que a inscrição dela
   continua enviada e que a falta do documento não a cancela.
3. **Given** a mesma situação, **When** Marina lê a tela, **Then** ela não vê Perfil, protocolo,
   e-mail, nome, data ou quantidade de outras inscrições, nem se a outra conta enviou documento.
4. **Given** que Marina já enviou o documento, **When** ela volta à tela, **Then** o bloco não tem
   mais o destaque de ação: ele diz que o documento foi recebido e que a comissão vai analisar.
5. **Given** uma pessoa que não fez outra inscrição e teve o CPF usado por terceiro, **When** ela lê
   a tela, **Then** o texto também orienta o caso dela (enviar o documento, e a comissão analisa),
   sem a acusar nem presumir que foi ela quem fez as duas.

---

### User Story 2 — Ir direto à pendência ao abrir "Minhas inscrições" (Priority: P1)

Marina entra na Área do Candidato e abre "Minhas inscrições". Como ela tem uma pendência de
identificação, o sistema a leva direto à tela da pendência, em vez de deixá-la procurar um selo na
lista.

**Why this priority**: a pendência tem prazo, e a pessoa que não a vê perde o prazo. É o segundo
pedido explícito do usuário.

**Independent Test**: entrar com uma identidade com pendência, abrir "Minhas inscrições" e chegar à
tela da pendência; voltar à lista e vê-la aberta normalmente, com a pendência no topo.

**Acceptance Scenarios**:

1. **Given** uma identidade com pendência de identificação que acabou de entrar, **When** ela abre
   "Minhas inscrições" pela primeira vez neste acesso, **Then** o sistema a leva à tela da pendência.
2. **Given** que ela já foi levada uma vez neste acesso, **When** ela abre "Minhas inscrições" de
   novo, **Then** a lista abre normalmente, com um bloco no topo que nomeia a pendência e leva a ela.
3. **Given** que ela saiu e entrou de novo, ainda com a pendência, **When** ela abre "Minhas
   inscrições", **Then** é levada à tela da pendência outra vez.
4. **Given** uma identidade sem pendência — sem caso, com documento já recebido, com prazo vencido
   ou com caso dissolvido —, **When** ela abre "Minhas inscrições", **Then** a lista abre normalmente.
5. **Given** que ela entrou indo a outro lugar — uma vaga, uma convocação, um comprovante —, **When**
   ela chega a esse destino, **Then** o sistema não a desvia; o redirecionamento só ocorre na
   abertura de "Minhas inscrições".
6. **Given** que ela foi levada à tela da pendência, **When** ela escolhe "Ver todas as minhas
   inscrições", **Then** a lista abre sem novo redirecionamento.

---

### User Story 3 — Resolver cancelando a inscrição indesejada (Priority: P2)

Marina percebe que a pendência existe porque ela mesma se inscreveu duas vezes. As inscrições ainda
estão abertas. Ela prefere cancelar a inscrição do Perfil errado a enviar documento.

**Why this priority**: resolve a causa mais comum do caso sem trabalho para a comissão, reusando o
cancelamento que a `190` já entrega. Depende da US1 para fazer sentido, e tem alternativa (enviar o
documento).

**Independent Test**: com o período de inscrições aberto, abrir a tela da pendência da inscrição
indesejada, seguir o caminho de cancelamento, concluir o cancelamento da `190` e ver que a pendência
deixou de existir.

**Acceptance Scenarios**:

1. **Given** uma pendência de identificação numa inscrição que a `190` admite cancelar, **When**
   Marina abre a tela da pendência, **Then** ela vê, abaixo da ação principal, a alternativa "Se
   você fez mais de uma inscrição e não quer esta, pode cancelá-la", com o caminho para o
   cancelamento desta inscrição.
2. **Given** que ela segue esse caminho, **When** a tela de consequências da `190` abre, **Then** o
   fluxo é o da `190`, inalterado: consequências, código, declaração de ciência e confirmação.
3. **Given** que ela confirmou o cancelamento e a identidade dela não tem outra inscrição enviada não
   cancelada no Edital, **When** ela volta a "Minhas inscrições", **Then** não há mais pendência de
   identificação para ela.
4. **Given** que a janela do cancelamento da `190` está fechada para aquela inscrição, **When** ela
   abre a tela da pendência, **Then** a alternativa não aparece, e a única ação é o envio do
   documento.

---

### User Story 4 — Digitar a data sem se preocupar com as barras (Priority: P1)

Joana vai se inscrever pela primeira vez. Em "Seus dados", ela digita a data de nascimento só com
números, e o campo põe as barras.

**Why this priority**: é o caminho de todo candidato novo e de todo cadastro antigo sem data (FR-8301
e FR-8302 da `180`). Funciona mesmo sem calendário.

**Independent Test**: em "Seus dados", digitar `07031998` e ver `07/03/1998` no campo; guardar e ver
a data aceita.

**Acceptance Scenarios**:

1. **Given** o campo vazio, **When** Joana digita `07031998`, **Then** o campo mostra `07/03/1998`.
2. **Given** o campo vazio, **When** ela digita `07/03/1998`, com as barras, **Then** o campo mostra
   `07/03/1998`, sem barras duplicadas.
3. **Given** o campo preenchido, **When** ela apaga dígitos, **Then** as barras saem junto com os
   dígitos que as seguiam, e ela consegue apagar tudo.
4. **Given** que o navegador preenche a data automaticamente, **When** o valor chega ao campo,
   **Then** ele continua aceito, como hoje.
5. **Given** uma data impossível, futura ou com mais de 120 anos, **When** Joana guarda, **Then** a
   recusa é a de hoje (FR-8305 a FR-8307 da `180`), e o resto do formulário não se perde.

---

### User Story 5 — Escolher a data num calendário (Priority: P2)

Carlos prefere escolher a data a digitá-la. Ele abre o calendário ao lado do campo, escolhe o ano,
o mês e o dia, e a data aparece no campo.

**Why this priority**: é o segundo modo pedido pelo usuário. A digitação com máscara (US4) já
resolve o essencial; o calendário é conforto adicional.

**Independent Test**: em "Seus dados", abrir o calendário, escolher 1985, março e o dia 7, e ver
`07/03/1985` no campo, só com teclado e também a 375 px.

**Acceptance Scenarios**:

1. **Given** o campo vazio, **When** Carlos abre o calendário, **Then** a primeira escolha é a do
   ano, e ele chega a qualquer ano dos últimos 120 sem passar mês a mês.
2. **Given** que ele escolheu o ano, **When** escolhe o mês e o dia, **Then** o campo recebe a data em
   dia/mês/ano, o calendário fecha e o foco volta ao campo.
3. **Given** o campo já com uma data válida, **When** ele abre o calendário, **Then** o calendário
   abre nessa data.
4. **Given** o calendário aberto, **When** ele fecha sem escolher, **Then** o campo não muda.
5. **Given** o calendário aberto, **When** ele procura hoje ou uma data futura, **Then** essas datas
   não podem ser escolhidas.
6. **Given** que a data está congelada por inscrição enviada (FR-8308 da `180`), **When** Carlos abre
   "Seus dados", **Then** o campo é somente leitura e não há botão de calendário.

---

### Edge Cases

- **Mais de uma pendência.** A identidade tem pendência em mais de um Edital. O redirecionamento leva
  à de prazo mais próximo; no empate, à da inscrição mais recente. O bloco do topo da lista nomeia
  cada pendência, com o Edital e o prazo.
- **Pendência e convocação ao mesmo tempo.** A identidade tem uma convocação aberta e uma pendência
  de identificação. O redirecionamento leva à pendência; a lista, aberta depois, mostra as duas, e a
  convocação continua a um clique.
- **Caso com três ou mais identidades.** Marina cancela a inscrição dela, e o caso continua com duas
  outras identidades. A pendência de Marina deixa de existir, porque ela saiu do universo vigente;
  o caso das outras continua.
- **Duas inscrições da mesma conta no caso.** A identidade de Marina tem inscrições em dois Perfis do
  Edital, e cancela uma. Ela continua no caso, com a pendência ancorada na outra inscrição. A
  tela de consequências da `190` não precisa prever isso; a tela da pendência, depois, mostra a
  pendência que continua.
- **Prazo vence com a tela aberta.** A pessoa envia o documento depois do prazo. A recusa é a de hoje
  (FR-8423 da `182`): o prazo terminou, a comissão ainda pode analisar o caso.
- **Caso se dissolve entre o redirecionamento e o envio.** A outra identidade cancela a inscrição
  dela. A tela da pendência mostra que não há mais o que enviar, como hoje.
- **Acesso por link do e-mail.** O aviso da `182` orienta o acesso normal. A pessoa entra e, ao abrir
  "Minhas inscrições", é levada à pendência como qualquer outra.
- **Data colada.** A pessoa cola `1998-03-07` ou `7/3/1998`. O campo aceita o que o servidor aceita
  hoje; a máscara não corta nem embaralha o valor colado.
- **Sem script.** O navegador não roda o script do portal. O campo de data é o texto de hoje, com a
  dica, sem máscara e sem calendário; a tela da pendência e o redirecionamento não dependem de
  script.
- **Leitor de tela no calendário.** A pessoa navega o calendário só com teclado e leitor de tela: cada
  passo (ano, mês, dia) é anunciado, e a escolha é confirmada em voz.

## Requirements *(mandatory)*

### O motivo da pendência

- **FR-9300**: A tela da pendência DEVE dizer o motivo da solicitação: o CPF informado nesta conta
  aparece em mais de uma inscrição enviada neste Edital, feitas com e-mails diferentes.
- **FR-9301**: A tela da pendência, "Minhas inscrições", o comprovante e o acompanhamento NÃO DEVEM
  expor, da outra inscrição ou da outra identidade, Perfil, protocolo, e-mail, nome, data de envio,
  quantidade, documento, manifestação ou situação. A existência é a única informação admitida, e só
  para as identidades do próprio caso.
- **FR-9302**: A tela da pendência DEVE orientar os dois casos sem presumir nenhum deles: quem fez
  mais de uma inscrição, e quem não reconhece outra inscrição. Nos dois, DEVE dizer o que fazer e o
  que acontece depois: a comissão analisa os documentos e decide qual inscrição vale.
- **FR-9303**: A tela da pendência DEVE dizer que a inscrição continua enviada e que a falta do
  documento não a cancela nem a invalida (FR-8423 da `182`).
- **FR-9304**: O selo de "Minhas inscrições" e a ação do cartão DEVEM nomear a ação que se espera da
  pessoa, e não só o assunto. "Ação de identificação" não basta.
- **FR-9305**: O aviso do comprovante sobre a ação de identificação DEVE ter link cujo texto diga o
  destino real (a tela da pendência). Hoje o texto diz "Minhas inscrições" e o link leva à tela da
  pendência.
- **FR-9306**: O texto da pendência DEVE ser o mesmo quando o Edital declara instrução própria para
  o documento de identificação: o motivo e as consequências vêm antes, e a instrução do Edital diz
  só qual documento enviar.

### O destaque da situação que pede ação

- **FR-9310**: A tela da pendência DEVE abrir com um bloco de ação, antes de qualquer outro conteúdo,
  que reúna o motivo em uma frase, o que fazer, o prazo e o botão de envio. O bloco DEVE usar o
  tratamento visual de "pede ação" do portal, diferente do de sucesso, do de erro e do neutro.
- **FR-9311**: Quando não há pendência — documento recebido, prazo vencido ou caso dissolvido —, a
  tela NÃO DEVE usar o tratamento de "pede ação". Ela DEVE dizer a situação em tratamento neutro.
- **FR-9312**: O prazo DEVE aparecer com data e hora e, quando estiver próximo, com a marcação de
  urgência que o portal já usa para prazos.
- **FR-9313**: O cartão da inscrição em "Minhas inscrições" DEVE dar à pendência de identificação o
  mesmo peso visual das outras pendências que pedem ação da pessoa (o passo que falta e a convocação
  aberta).

### Levar à pendência

- **FR-9320**: Na primeira abertura de "Minhas inscrições" em cada acesso, a identidade com ao menos
  uma pendência de identificação DEVE ser levada à tela da pendência.
- **FR-9321**: Depois do redirecionamento, "Minhas inscrições" DEVE abrir normalmente pelo resto do
  acesso. A lista DEVE começar por um bloco que nomeia cada pendência de identificação, com o Edital
  e o prazo, e leva à tela de cada uma.
- **FR-9322**: Com mais de uma pendência, o redirecionamento DEVE levar à de prazo mais próximo; no
  empate, à da inscrição mais recente.
- **FR-9323**: O redirecionamento DEVE acontecer só na abertura de "Minhas inscrições". Entrar indo a
  outro destino NÃO DEVE ser desviado, e NÃO DEVE consumir o redirecionamento do acesso.
- **FR-9324**: A tela da pendência DEVE oferecer "Ver todas as minhas inscrições", que abre a lista
  sem novo redirecionamento.
- **FR-9325**: O redirecionamento DEVE considerar só as pendências da própria identidade, e a tela de
  destino DEVE manter a verificação de titularidade da FR-8425 e da FR-8470 da `182`.

### Resolver pelo cancelamento

- **FR-9330**: Enquanto a `190` admitir o cancelamento da inscrição da pendência (FR-9200 a FR-9202
  da `190`), a tela da pendência DEVE oferecer o cancelamento como alternativa ao envio do documento,
  com o caminho para a tela de consequências daquela inscrição.
- **FR-9331**: A alternativa DEVE ser secundária ao envio do documento, e DEVE dizer que o
  cancelamento é definitivo, que vale só para esta inscrição e que não muda a inscrição feita com o
  outro e-mail.
- **FR-9332**: Fora da janela da `190`, a tela da pendência NÃO DEVE mencionar o cancelamento.
- **FR-9333**: O cancelamento iniciado pela tela da pendência DEVE ser o da `190`, sem passo a mais e
  sem passo a menos.
- **FR-9334**: Depois do cancelamento, a identidade que não tiver outra inscrição enviada não
  cancelada no caso NÃO DEVE ter pendência de identificação nele, e NÃO DEVE ser redirecionada por
  causa dele.

### O campo de data de nascimento

- **FR-9340**: O campo de data de nascimento de "Seus dados" DEVE formar `dd/mm/aaaa` a partir dos
  dígitos digitados, inserindo as barras, e DEVE aceitar a digitação com as barras sem duplicá-las.
- **FR-9341**: Apagar DEVE funcionar sem travar o cursor: a pessoa consegue apagar qualquer dígito e o
  campo inteiro.
- **FR-9342**: O campo DEVE preservar o valor colado ou preenchido pelo navegador nos formatos que o
  servidor aceita hoje (`dd/mm/aaaa`, com dia e mês de um ou dois dígitos, e `aaaa-mm-dd`).
- **FR-9343**: Ao lado do campo DEVE haver um botão que abre um calendário. O calendário DEVE começar
  pela escolha do ano, depois do mês e depois do dia, e DEVE permitir chegar a qualquer ano dos
  últimos 120 sem passar mês a mês.
- **FR-9344**: O calendário DEVE abrir na data do campo quando ela for válida.
- **FR-9345**: Escolher o dia DEVE preencher o campo em `dd/mm/aaaa`, fechar o calendário e devolver
  o foco ao campo. Fechar sem escolher NÃO DEVE alterar o campo.
- **FR-9346**: O calendário NÃO DEVE permitir escolher hoje, data futura ou data com mais de 120
  anos (FR-8305 da `180`).
- **FR-9347**: A validação do servidor (FR-8305 a FR-8307 da `180`) DEVE continuar sendo a
  autoridade. Conferência feita antes do envio DEVE usar as mesmas mensagens do servidor.
- **FR-9348**: Sem script, o campo DEVE funcionar como hoje. Com a data congelada (FR-8308 da `180`),
  o campo DEVE ser somente leitura, sem botão de calendário. O campo e o calendário NÃO DEVEM gravar
  a data no dispositivo nem enviá-la antes de a pessoa guardar o formulário (FR-8311 da `180`).

### Key Entities

Nenhuma entidade nova, nenhuma tabela nova e nenhuma migration prevista.

- **Pendência de identificação**: derivada da solicitação, das evidências recebidas, do prazo e do
  universo vigente do caso (`182` e `190`). Não é gravada.
- **Redirecionamento do acesso**: a marca de que, neste acesso, a pessoa já foi levada à tela da
  pendência. Vive só durante o acesso e não é dado normativo.

## Experience Requirements

- **UX-1160**: A tela da pendência, o bloco do topo da lista e o calendário DEVEM funcionar a 375 px,
  só com teclado e com leitor de tela, e NÃO DEVEM depender só de cor para dizer que algo pede ação
  ou que o prazo está próximo.
- **UX-1161**: O texto ao candidato DEVE chamar a outra inscrição de "inscrição feita com outro
  e-mail" ou equivalente. NÃO DEVE usar "fraude", "irregular", "duplicidade", "coincidência" nem
  "outra pessoa", porque a outra inscrição pode ser da própria pessoa.
- **UX-1162**: No calendário, cada passo DEVE dizer o que se escolhe ("Escolha o ano", "Escolha o
  mês", "Escolha o dia"), e a escolha feita DEVE ser anunciada.
- **UX-1163**: A máscara NÃO DEVE mover o cursor para o fim quando a pessoa corrige um dígito no meio
  do campo.

## Success Criteria *(mandatory)*

- **SC-3170**: A pessoa com pendência de identificação que abre "Minhas inscrições" pela primeira
  vez no acesso chega à tela da pendência sem nenhum clique a mais.
- **SC-3171**: Em teste guiado com ao menos cinco pessoas, ao menos quatro explicam com as próprias
  palavras, depois de ler a tela da pendência, por que ela existe e o que fazer até o prazo.
- **SC-3172**: Nenhuma tela do candidato e nenhum aviso do caso mostram Perfil, protocolo, e-mail,
  nome, data de envio ou quantidade da outra inscrição, verificado em todas as telas e avisos do
  candidato que tratam do caso.
- **SC-3173**: Digitar oito dígitos de uma data válida produz a data completa no campo, sem digitar
  barra, e a data é aceita ao guardar.
- **SC-3174**: Escolher no calendário uma data de nascimento de qualquer ano dos últimos 120 leva no
  máximo seis toques ou teclas Enter, contados de abrir o calendário até a data aparecer no campo.
- **SC-3175**: Durante o período de inscrições, a pessoa que fez duas inscrições conclui o
  cancelamento da indesejada a partir da tela da pendência, e a pendência desaparece, sem
  intervenção da comissão.
- **SC-3176**: O número de telas até a primeira inscrição não aumenta (SC-2901 da `180`).

## Assumptions

- A pendência de identificação continua sendo a da `182`: a ação é enviar o documento, e a decisão é
  da comissão. Esta feature muda o texto, o destaque e o caminho até ela, não a regra.
- O aviso por e-mail da `182` continua neutro. Um e-mail pode ser lido por terceiros ou encaminhado, e
  o pedido do usuário trata da Área do Candidato. Mudar o e-mail seria decisão separada.
- "Uma vez por acesso" vale a partir da entrada pelo código enviado ao e-mail. Um novo acesso, mesmo
  no mesmo dia, redireciona de novo enquanto houver pendência.
- O redirecionamento não é registrado na trilha de auditoria: ele não é ato do certame, não altera
  dado e é só navegação.
- A marcação de urgência do prazo é a que o portal já usa para outros prazos; esta feature não cria
  limiar novo.
- O calendário é componente próprio do portal, em arquivo estático, como os outros scripts, por causa
  da política de conteúdo que recusa script no template. O seletor nativo do navegador não é usado,
  porque é ele que obriga a rolar décadas no celular (UX-1000 da `180`).
- Os outros campos de data de nascimento do portal ficam como estão (ver "Escopo desta entrega").

## Emendas a outras specs

Esta feature emenda, com nota datada sob cada requisito afetado:

- `182`: FR-8461 (a tela do candidato passa a admitir a existência de inscrição feita com outro
  e-mail no mesmo Edital, e nada além; o aviso continua neutro) e UX-1041 ("Minhas inscrições" pode
  nomear o motivo da ação, com o vocabulário da UX-1161).
- `180`: UX-1000 (o campo admite calendário desde que comece pela escolha do ano e não obrigue a
  rolar décadas, e continua aceitando a data digitada e o preenchimento automático).
