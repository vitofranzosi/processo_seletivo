# Feature Specification: Suspensão e retomada das inscrições

**Feature Branch**: `claude/intelligent-tu-381157`, sobre a `main` em `e3eda72b`

**Created**: 2026-12-17

**Status**: Especificada a partir da auditoria de 16/12 e **clarificada** em 17/12, em duas rodadas. As
decisões `Q-SUS-` da auditoria e as questões `QE-` desta spec são do responsável pelo produto, que decidiu
em 17/12 todas as que mudam requisito desta spec: `Q-SUS-1`, `Q-SUS-2`, `Q-SUS-3`, `Q-SUS-4`, `Q-SUS-6` e
`QE-1` a `QE-5` (§ *Clarifications*). A `QE-6`, levantada no merge da `193`, foi decidida em 22/12, pela
recomendação que o código já aplicava. A `Q-SUS-10`, que não mudava requisito,
foi decidida na liberação de 17/12: **a L-1 se cumpre com esta spec**, e a suspensão e os comunicados
foram **liberados em produção** no mesmo dia (FR-9691, FR-9692). As de fora do escopo seguem
registradas em § *Decisões pendentes*. **Planejada e com tarefas em 17/12** ([plan.md](plan.md),
[tasks.md](tasks.md)); os três incrementos — **A** (US1, US2 e US6, T001 a T045), **B** (US3 e US5, T046 a
T056) e **C** (US4, US7 e o acabamento, T057 a T068) — foram implementados em 17/12, com a
[matriz de rastreabilidade](rastreabilidade.md) e a [auditoria de UI](auditoria-de-ui.md). A SC-3405 (o
cronômetro com quem nunca suspendeu) fica para a validação humana.

**Input**:

- a auditoria
  [`doc/auditoria-suspensao-retomada-e-cancelamento-2026-12-16.md`](../../doc/auditoria-suspensao-retomada-e-cancelamento-2026-12-16.md),
  lida da branch `claude/auditoria-suspensao-retomada-f1d37a` (commit `4c232250`, PR #627, **aberto** em
  17/12: o link só resolve depois do merge dele);
- a condição L-1 de [`doc/liberacao-dos-comunicados-2026-12-16.md`](../../doc/liberacao-dos-comunicados-2026-12-16.md);
- a [`192`](../192-comunicados-do-edital/spec.md), § *Condições de liberação em produção*.

> **Faixa de identificadores.** Esta spec abre em **FR-9600**, **SC-3400** e **UX-1400**. O teto foi
> medido em 17/12/2026: na `main` (`e3eda72b`), o requisito nove mil quatrocentos e oitenta e um, o
> critério três mil duzentos e dez e a diretriz mil duzentos e onze, todos da `192`; no PR #625 (a `193`,
> aberto), o requisito nove mil quinhentos e setenta e dois, o critério três mil trezentos e seis e a
> diretriz mil trezentos e dois. Nenhuma worktree desta máquina tinha pasta acima da `193`. A faixa começa
> na centena redonda acima do teto. **Nenhuma decisão `D-` foi aberta**, porque nenhuma foi tomada: elas
> nascem no `/speckit-clarify`.
>
> **Como esta spec cita outras.** Um requisito de outra feature é citado pelo identificador e pela feature
> ("a FR-1242 da `066`"). Uma decisão de outra feature é citada pelo assunto e pela feature, nunca pelo
> número. Os identificadores `Q-SUS-` e `SUS-` são da auditoria; `Q-COM-` e `L-` são da auditoria dos
> comunicados e da `192`; `QE-` (questão da especificação) é desta spec.
>
> **Marca de dependência.** Um requisito marcado **[pendente: Q-…]** tem parte do texto condicionada à
> decisão nomeada. O texto escrito é o que vale em qualquer alternativa; a parte que muda com a decisão
> está dita como alternativa, e não como regra. **Desde a segunda rodada do `/speckit-clarify` (17/12),
> nenhum requisito leva a marca**; quem cita uma decisão tomada a nomeia com "decidida em 17/12".

---

## Por que esta feature existe

Quando a instituição decide parar as inscrições de um Edital por um tempo, o GPS não tem como fazer
isso. Há três caminhos, e nenhum serve (auditoria, §9):

- **o Comunicado** (`192`) só informa: escrito "as inscrições estão suspensas", o GPS continua
  recebendo. É por isso que os Comunicados estão desligados em produção;
- **o cancelamento** para o recebimento, mas não volta;
- **a Retificação** que antecipa o término para, e volta, mas diz "Inscrições encerradas" onde se quis
  "suspensas", faz a retomada aparecer como "Prazo prorrogado por Retificação", exige três pessoas e a
  Autoridade Signatária, e **fica bloqueada** quando já existe uma prorrogação publicada com vigência futura
  (`SUS-11`).

O caso real que a auditoria leu é o do 116/2025: em 23/08 as inscrições foram suspensas
"temporariamente", sem data de retomada; em 25/08 foram reabertas, sem datas novas; em 29/08 o Edital
foi interrompido de vez. Os dois primeiros atos não têm forma no GPS.

**A frase que governa**, do roteiro da auditoria: quando a instituição decide interromper um certame, o GPS
deve **fazer** o que o documento público diz, e o documento público deve dizer o que o GPS faz.

Esta spec é o **incremento 1** do recorte da auditoria (§11): o **ato de suspensão** e o **ato de retomada
das inscrições** de um Edital. Eles interrompem e devolvem o recebimento, publicam documento, avisam quem
tem rascunho e não tocam o Cronograma. É o mínimo que a auditoria aponta para cumprir a **L-1** da `192` —
se o responsável pelo produto confirmar que a L-1 se cumpre só com ele (`Q-SUS-10`).

Ficam fora (§ *Out of Scope*): a suspensão do Edital inteiro, o documento e o aviso do cancelamento, o que
o cancelamento recusa, e a distinção entre revogação e anulação. São o incremento 2 e o que vem depois da
validação jurídica.

---

## Clarifications

### Session 2026-12-16 — decisões já tomadas, herdadas (não se reabrem aqui)

- Q: Comunicado, cancelamento e Retificação que simule o fim das inscrições equivalem a uma suspensão
  (Q-COM-7, revista)? → A: **Não.** O desenvolvimento dos Comunicados não esperou a suspensão; a
  liberação deles em produção espera um procedimento seguro para uma suspensão real (L-1, FR-9480 da
  `192`). Esta spec parte daí.
- Q: O documento de um ato com efeito pode ter natureza diferente da do evento? → A: Sim, desde que o ato
  tenha modelo e efeito próprios (decisão de 16/12 registrada na auditoria dos comunicados). O documento
  da suspensão é **outro tipo**, e não um Comunicado com outro título.

### Session 2026-12-17 — `/speckit-specify`

Nenhuma pergunta foi feita ao usuário na escrita da spec, por instrução: as decisões ficaram registradas em
§ *Decisões pendentes*, e nenhuma delas impede escrever a spec. A conferência foi esta:

- a `Q-SUS-10` (a L-1 se cumpre só com a suspensão das inscrições?) muda o **tamanho** do que falta para
  a L-1, e não o que esta spec descreve: em qualquer resposta, a suspensão das inscrições é necessária;
- a `Q-SUS-1` (estado do Edital ou ato sobre o período?) muda o alcance sobre os demais atos do Edital, e
  a spec a isola nos requisitos marcados;
- as demais mudam frases, alcance de aviso ou uma regra de recusa, e cada uma está marcada onde incide.

### Session 2026-12-17 — `/speckit-clarify` com o usuário

- Q: A suspensão das inscrições é ato sobre o período (o Edital continua `PUBLICADO` e só o recebimento
  para) ou um estado `SUSPENSO` do Edital inteiro (`Q-SUS-1`)? → A: **Ato sobre o período**, com a
  situação "suspenso" derivada dos atos (alternativa B da auditoria). Encodada na FR-9600 e na FR-9663.
- Q: Quando a retomada precisa de término novo, de onde vem a data (`Q-SUS-3`)? → A: **Por Retificação,
  citada pelo ato de retomada.** Sem data nova, a retomada devolve o período publicado; com o término
  vigente passado, ela é recusada até haver Retificação publicada. Encodada na FR-9611 a FR-9613 e na US4.
- Q: Se o término publicado passa durante a suspensão e ninguém retoma, o que o GPS faz (`QE-2`)? → A:
  **O período fica encerrado no término publicado**, que continua a fonte única do fim; a página diz que
  as inscrições foram suspensas e encerraram sem retomada, e o conjunto se fecha como hoje. Encodada na
  FR-9621, na FR-9674 e na US4.
- Q: Durante a suspensão, a titular de inscrição enviada pode cancelá-la, e as inscritas recebem aviso
  (`Q-SUS-6`)? → A: **Sim, nos dois.** A janela do cancelamento da `190` passa a incluir a suspensão,
  mantidas as recusas de hoje, e as titulares de inscrição enviada recebem o aviso da suspensão. Encodada
  na FR-9634, na FR-9646, na US1 e na US3.
- Q: O motivo da suspensão é texto livre publicado, a exposição que a G-2 da `192` trata. Como tratá-lo
  (`QE-4`)? → A: **A suspensão espera a G-2, como a `192`.** Motivo livre, com a orientação e a detecção
  de CPF da `192`; a funcionalidade vem indisponível em produção e disponível nos demais ambientes até a
  G-2 decidida ou o risco aceito por escrito. Consequência registrada: a L-1 da `192` passa a depender
  da mesma decisão que a L-2. Encodada na FR-9685, na FR-9692 e na FR-9693.

**Segunda rodada**, a pedido do usuário, sobre as seis que ficaram pendentes:

- Q: Quem pode suspender e retomar as inscrições (`QE-1`)? → A: **Uma capacidade própria, concedida só ao
  Gestor**, que já encerra e cancela. Nenhum outro papel a ganha, nem a presidência pelo vínculo.
    Encodada na FR-9680, na US1 e na US2.
- Q: Durante a suspensão, o que a candidata pode fazer com o rascunho (`Q-SUS-2`)? → A: **Só ler.** O
  rascunho fica guardado e visível, sem gravar, anexar nem enviar, e volta a ser editável na retomada.
    Encodada na FR-9630 e na US3.
- Q: Cada suspensão e cada retomada gera obrigatoriamente documento publicado e aviso, com o motivo no
  documento (`Q-SUS-4`)? → A: **Sim, os dois, e o motivo vai ao documento.** Nenhum ato sai sem documento
  nem sem aviso; o motivo segue a orientação e a detecção de CPF, e a G-2 da `192` vale para ele.
    Encodada na FR-9603, na FR-9640, na FR-9642 e na FR-9646.
- Q: O Gestor pode suspender as inscrições de um Edital cujo período ainda não abriu (`QE-3`)? → A:
    **Sim.** O período não abre no início publicado enquanto não houver retomada. Encodada na FR-9604 e na
  FR-9672.
- Q: Como se chamam e se numeram os documentos da suspensão e da retomada (`QE-5`)? → A: **Série pareada
  por Edital**: "Suspensão das inscrições nº N" e "Retomada das inscrições nº N", em que a retomada leva o
  número da suspensão que encerra. Encodada na FR-9641.

A `Q-SUS-10` (a L-1 se cumpre só com a suspensão das inscrições?) ficou fora da segunda rodada, que
comporta cinco perguntas. Ela não muda nenhum requisito desta spec: decide-se no registro da liberação
(FR-9691).

### Session 2026-12-22 — a `QE-6`, com o usuário

- Q: Com as inscrições suspensas, quem já enviou a inscrição e está num caso de CPF coincidente continua
  podendo mandar o documento de identificação (`QE-6`)? → A: **Sim.** A janela do documento segue o
  período publicado, e a suspensão não a fecha. O código não muda: era o que ele fazia desde o merge da
  `193`. Encodada na FR-9663.

---

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Suspender as inscrições de um Edital com o período aberto (Priority: P1)

O Edital 28/2026 está com as inscrições abertas até 20/01. Em 08/01 a direção decide parar as inscrições
por alguns dias, porque o polo de uma das ofertas pode não ser mantido. O Gestor, que tem a
permissão de suspender, abre o Centro do Edital e, no cartão que hoje se chama "Encerrar ou cancelar o Edital", escolhe
**Suspender as inscrições**. A tela diz, antes do primeiro campo, o que a suspensão faz e o que não faz:
para o recebimento a partir da publicação do ato, guarda os rascunhos, não muda nenhuma data do
Cronograma, e volta pela retomada. Mostra também o alcance: "12 pessoas têm rascunho neste Edital e
receberão aviso; 85 inscrições enviadas continuam enviadas, e as titulares receberão aviso de que podem
cancelá-las, se quiserem". A pessoa escreve o motivo, escolhe a
Autoridade Signatária, confere a prévia do documento e publica.

Na página da seleção, o cabeçalho passa a dizer "Inscrições suspensas desde 08/01/2027." com a marca
"Suspensa", e o link para o documento. "Faltam N dias" some. Em "Edital e documentos", o primeiro item é o
documento da suspensão. Uma candidata que estava no meio do rascunho recebe o aviso por e-mail, entra, e
vê o rascunho guardado com a frase de que ele continua ali e de que, retomadas as inscrições, ela poderá
terminar.

**Why this priority**: é a L-1. Sem este ato, a única saída rápida para "suspender" continua sendo
escrever um texto que o GPS não obedece.

**Independent Test**: com um Edital publicado e período aberto, suspender pela interface e conferir que
um envio feito depois do ato é recusado, que um rascunho continua legível, que a página diz "suspensas" e
não "encerradas", e que nenhuma data do Cronograma mudou.

**Acceptance Scenarios**:

1. **Given** um Edital `PUBLICADO` com o período de inscrições aberto e uma pessoa com a permissão de
   suspender no escopo, **When** ela publica a suspensão com motivo e Autoridade, **Then** nasce o ato de
   suspensão, com quem, quando, motivo, Autoridade, unidade e documento, e o recebimento para a partir
   daquele instante.
2. **Given** a suspensão publicada, **When** uma candidata tenta abrir rascunho, gravar, anexar ou enviar,
   **Then** cada ação é recusada com a frase da suspensão, e nada é gravado.
3. **Given** a suspensão publicada, **When** se comparam as datas do Cronograma, as inscrições enviadas e
   os rascunhos antes e depois, **Then** nenhum valor difere.
4. **Given** a suspensão publicada, **When** um visitante abre a página pública, **Then** lê "Inscrições
   suspensas desde dd/mm/aaaa." e a marca "Suspensa", e não lê "encerradas", "Faltam N dias" nem
   "não pode mais ser".
5. **Given** a suspensão publicada, **When** os avisos são despachados, **Then** cada pessoa com rascunho e cada
   titular de inscrição enviada naquele Edital recebe um aviso, e o aviso não altera nada (efeito nulo,
   como a FR-1242 da `066`).
6. **Given** a tela de suspender aberta, **When** a pessoa ainda não confirmou, **Then** a tela mostra
   quantos rascunhos e quantas inscrições enviadas o ato alcança e o que acontece com cada grupo.

---

### User Story 2 - Retomar as inscrições antes do término publicado (Priority: P1)

Em 10/01 a direção confirma o polo. O Gestor escolhe **Retomar as
inscrições** no mesmo cartão. A tela diz que o período volta como foi publicado, até 20/01, e que nenhuma
data muda; mostra quantas pessoas com rascunho receberão aviso. A pessoa escreve o motivo, escolhe a
Autoridade, confere a prévia e publica. A página volta a "Inscrições abertas até 20/01/2027." e
"Faltam 10 dias" reaparece. Em "Edital e documentos" estão os dois documentos, a suspensão e a retomada,
e em lugar nenhum aparece "prorrogado".

**Why this priority**: sem retomada a suspensão vira cancelamento por outro nome. Retomar é o que torna o
ato reversível.

**Independent Test**: suspender e retomar um Edital com período aberto, e conferir que o envio volta a ser
aceito, que o rascunho guardado é enviado sem perda, e que nenhuma superfície diz "prorrogado".

**Acceptance Scenarios**:

1. **Given** uma suspensão sem retomada e o término publicado ainda no futuro, **When** a pessoa publica a
   retomada, **Then** nasce o ato de retomada, ligado àquela suspensão, e o recebimento volta a partir
   daquele instante, até o término publicado.
2. **Given** a retomada publicada, **When** a candidata volta ao rascunho, **Then** encontra tudo o que
   tinha gravado antes da suspensão e consegue enviar.
3. **Given** uma suspensão já retomada, **When** alguém tenta retomá-la de novo, **Then** a segunda retomada
   é recusada, pela aplicação e pelo banco.
4. **Given** suspensão e retomada publicadas, **When** se abrem o Kit, o relatório do Edital e a página
   pública, **Then** nenhum deles diz "Prazo prorrogado por Retificação" nem trata a retomada como
   prorrogação.
5. **Given** uma retomada publicada, **When** a direção decide suspender de novo, **Then** uma nova
   suspensão é aceita, com documento próprio; o histórico mostra as duas suspensões e a retomada.

---

### User Story 3 - A candidata durante a suspensão (Priority: P1)

Rita tinha começado o rascunho. Com as inscrições suspensas, ela entra na área do candidato e vê o
rascunho em leitura, com a frase verdadeira: as inscrições estão suspensas desde tal data, o rascunho fica
guardado, e, se forem retomadas, ela poderá continuar. O Requerimento do rascunho não diz "As inscrições
terminaram". Bruno já tinha enviado a inscrição; ele vê que as inscrições estão suspensas e que a dele
continua enviada, e que pode cancelá-la, se quiser desistir (`Q-SUS-6`, decidida em 17/12).

**Why this priority**: é o lado de quem é afetado. Uma suspensão que diz ao candidato "não pode mais ser"
produz desistência por engano.

**Independent Test**: com um rascunho e uma inscrição enviada, suspender e abrir as duas pela área do
candidato, conferindo as frases e as ações oferecidas.

**Acceptance Scenarios**:

1. **Given** um rascunho e as inscrições suspensas, **When** a titular o abre, **Then** lê a frase da
   suspensão com a data, vê o conteúdo gravado e não vê ação de gravar, anexar nem enviar.
2. **Given** um rascunho e as inscrições suspensas, **When** se abre o Requerimento ligado a ele, **Then**
   a frase é a da suspensão, e não "As inscrições terminaram".
3. **Given** uma inscrição enviada e as inscrições suspensas, **When** a titular a abre, **Then** a
   inscrição aparece como enviada, com a frase de que as inscrições estão suspensas, e o cancelamento pela
   titular continua disponível, com as mesmas confirmações da `190`.

---

### User Story 4 - Retomar quando o término publicado já passou, ou quando o tempo suspenso precisa ser devolvido (Priority: P2)

A suspensão durou mais do que o previsto, e o término publicado, 20/01, passou com as inscrições
suspensas. A direção quer reabrir até 31/01. A tela de retomada recusa (`Q-SUS-3`,
decidida em 17/12), com a frase "O término publicado (20/01/2027) já passou. Para retomar com novo
término, publique antes uma Retificação do período de inscrições", e o link para a Retificação, quando
quem lê a alcança. Publicada a Retificação, a retomada é aceita, e o documento da retomada **cita** a
Retificação que fixou o término.

**Why this priority**: é o caso do 116/2025 levado adiante. É menos frequente que a retomada dentro do
prazo, mas sem ele a suspensão longa não tem saída honesta.

**Independent Test**: suspender, deixar passar o término publicado, tentar retomar (recusa), retificar o
término, retomar (aceita, citando a Retificação).

**Acceptance Scenarios**:

1. **Given** uma suspensão aberta e o término publicado no passado, sem Retificação que o estenda, **When**
   a pessoa tenta retomar, **Then** a retomada é recusada com a frase que manda retificar o término
   primeiro.
2. **Given** a mesma suspensão e uma Retificação publicada que estende o término, **When** a pessoa
   retoma, **Then** a retomada é aceita, o período volta até o término retificado, e o documento da
   retomada cita a Retificação.
3. **Given** uma suspensão aberta, **When** uma Retificação do período é publicada durante ela, **Then** a
   Retificação vale como hoje (muda a data publicada) e **não** encerra a suspensão: o recebimento só
   volta pela retomada.
4. **Given** o término publicado passou durante a suspensão, sem retomada, **When** se abre a página
   pública, **Then** ela diz "Inscrições suspensas em dd/mm/aaaa e encerradas no término publicado,
   dd/mm/aaaa, sem retomada.", e a comissão pode distribuir e congelar a relação como em qualquer período
   encerrado (`QE-2`, decidida em 17/12).

---

### User Story 5 - Todas as superfícies dizem "suspensas", e nenhuma diz "encerradas" ou "prorrogado" (Priority: P2)

Com as inscrições suspensas, a vitrine, o cartão do Edital, o Cronograma, a Agenda dos Editais, o Kit de
Divulgação, o relatório do Edital, os painéis da gestão e o Assistente do Edital dizem a mesma coisa:
suspensas desde tal data. O Cronograma marca o período como suspenso, e não usa a frase do Edital
cancelado, "o que estava em curso ou por vir não se realiza". O Kit sai de circulação com frase própria.

**Why this priority**: a frase que governa exige que o documento público e o GPS digam o mesmo. Uma
superfície esquecida diz "abertas" com o recebimento parado, que é o defeito que a L-1 existe para
evitar, ao contrário.

**Independent Test**: suspender um Edital e percorrer cada superfície da FR-9650 à FR-9659, conferindo a
frase e a ausência das palavras proibidas.

**Acceptance Scenarios**:

1. **Given** as inscrições suspensas, **When** se abre cada superfície pública e de gestão que diz a
   situação do período, **Then** todas dizem "suspensas" com a mesma data, e nenhuma diz "abertas",
   "encerradas", "Faltam N dias" ou "prorrogado".
2. **Given** as inscrições suspensas, **When** se abre o Cronograma público, **Then** o período aparece
   como suspenso, os Eventos seguintes ficam com a data publicada e a marca "a confirmar", e a frase do
   Edital cancelado não aparece.
3. **Given** as inscrições suspensas, **When** se pergunta ao Assistente do Edital se as inscrições estão
   abertas, **Then** a resposta diz que estão suspensas desde tal data, e aponta o documento.
4. **Given** as inscrições retomadas, **When** se repete o percurso, **Then** todas voltam ao que diriam sem
   a suspensão, salvo o histórico dos documentos.

---

### User Story 6 - A comissão não fecha o conjunto de inscritos durante a suspensão (Priority: P2)

Com as inscrições suspensas, a presidência tenta distribuir as inscrições aos avaliadores e congelar a
relação do sorteio. As duas ações são recusadas, como hoje com o período aberto: o conjunto ainda pode
crescer, porque a suspensão pode ser retomada. A recusa diz isso e diz o que fazer: retomar, esperar o
término, ou, se a interrupção for definitiva, cancelar o Edital. O Gestor tenta encerrar o Edital, e o
encerramento é recusado pela mesma razão; cancelar continua possível.

**Why this priority**: a suspensão não pode virar atalho para fechar o conjunto antes do término.

**Independent Test**: suspender e tentar distribuir, congelar a relação e encerrar o Edital; conferir as recusas e a frase; cancelar e conferir que o cancelamento passa.

**Acceptance Scenarios**:

1. **Given** as inscrições suspensas, **When** a comissão tenta qualquer ato que hoje espera o conjunto
   fechado, **Then** o ato é recusado com a frase da suspensão.
2. **Given** as inscrições suspensas, **When** o Gestor tenta encerrar o Edital, **Then** o encerramento é
   recusado, como com o período aberto.
3. **Given** as inscrições suspensas, **When** o Gestor cancela o Edital, **Then** o cancelamento é aceito,
   a suspensão fica no histórico, e nenhuma retomada é mais possível.

---

### User Story 7 - Quem escreve um comunicado é levado ao ato (Priority: P3)

Quem abre a elaboração de um comunicado (`192`) lê hoje que "o GPS não tem ato de suspensão". Com esta
spec, a orientação passa a dizer que um comunicado não interrompe as inscrições e que, para interrompê-las,
existe a suspensão, com link quando quem lê a alcança.

**Why this priority**: fecha o risco que motivou a L-1 na própria tela onde ele nasce. Depende das
superfícies da `192` e é pequena.

**Independent Test**: abrir a elaboração de comunicado com e sem a permissão de suspender, conferindo a
frase e o link.

**Acceptance Scenarios**:

1. **Given** uma pessoa com a permissão de elaborar comunicado e a de suspender, **When** ela abre a
   elaboração, **Then** a orientação aponta para a suspensão, com link.
2. **Given** uma pessoa sem a permissão de suspender, **When** ela abre a elaboração, **Then** a orientação
   diz que a suspensão existe e quem a faz, sem link.

---

### Edge Cases

Os casos-limite são requisitos (FR-9670 a FR-9679); esta seção é o índice deles.

- Envio que chega no mesmo instante da suspensão (FR-9670).
- Duas suspensões, ou duas retomadas, publicadas ao mesmo tempo (FR-9671).
- Suspensão com o período ainda por abrir (FR-9672, `QE-3`).
- Suspensão com o período encerrado, não designado, ou declarado cancelado (FR-9673).
- Término publicado que passa durante a suspensão (FR-9674, `QE-2`).
- Retificação do período publicada durante a suspensão (FR-9675).
- Edital cancelado durante a suspensão (FR-9676).
- Edital sem nenhum rascunho: suspensão sem aviso (FR-9677).
- Suspensão publicada com a chave de avisos desligada (FR-9678).
- Prévia conferida e o estado mudou antes de publicar (FR-9679).

---

## Requirements *(mandatory)*

### O ato de suspensão

- **FR-9600** — O GPS DEVE ter um ato de **suspensão das inscrições** de um Edital: ato próprio do Edital,
  append-only, com quem publicou, quando, motivo, Autoridade Signatária e unidade congeladas e documento.
  O ato NÃO DEVE alterar o conteúdo publicado do Edital, nenhuma Retificação, nem o Cronograma. A
  suspensão é ato sobre o **período de inscrições**: o estado do Edital continua `PUBLICADO`, e nenhum
  estado novo do Edital é criado (`Q-SUS-1`, decidida em 17/12).
- **FR-9601** — A suspensão DEVE produzir efeito **a partir do instante da publicação do ato**, e não
  antes nem depois. Suspensão agendada para instante futuro NÃO DEVE existir neste incremento.
- **FR-9602** — Um Edital NÃO DEVE ter mais de uma suspensão sem retomada. A segunda DEVE ser recusada
  pela aplicação, com a frase "As inscrições deste Edital já estão suspensas desde dd/mm/aaaa.", e pelo
  banco.
- **FR-9603** — A suspensão DEVE exigir motivo, de 10 a 1.000 caracteres, sem contar espaços nas pontas.
  O motivo vai ao documento publicado (`Q-SUS-4`, decidida em 17/12).
- **FR-9604** — A suspensão DEVE ser aceita só com o Edital `PUBLICADO` e o período de inscrições
  **aberto** ou **por abrir** (`QE-3`, decidida em 17/12). Com o
  período encerrado, não designado ou declarado cancelado, DEVE ser recusada com a frase do motivo
  (FR-9673).
- **FR-9605** — Antes da confirmação, a tela DEVE mostrar o alcance: quantas pessoas têm rascunho no
  Edital e serão avisadas, quantas inscrições enviadas existem e o que acontece com cada grupo, e que
  nenhuma data muda (Princípio IV, alcance explícito).

### O ato de retomada

- **FR-9610** — O GPS DEVE ter um ato de **retomada das inscrições**, ligado a **uma** suspensão: ato
  próprio, append-only, com quem, quando, motivo, Autoridade Signatária e unidade congeladas e documento.
  Uma suspensão NÃO DEVE ter mais de uma retomada: a segunda DEVE ser recusada pela aplicação e pelo banco.
- **FR-9611** — A retomada DEVE devolver o período **como publicado**: o mesmo início e o mesmo término
  da versão vigente do Edital no instante da retomada, inclusive o que uma Retificação publicada durante a
  suspensão fixou. A retomada NÃO DEVE fixar data: data nova é por Retificação, que o
  ato cita (`Q-SUS-3`, decidida em 17/12).
- **FR-9612** — Com o término vigente já passado no instante da retomada, a retomada DEVE ser recusada com
  a frase "O término publicado (dd/mm/aaaa) já passou. Para retomar com novo término, publique antes uma
  Retificação do período de inscrições."
  Enquanto ninguém age, vale a FR-9674.
- **FR-9613** — Quando uma Retificação publicada durante a suspensão tiver mudado o período, o documento
  da retomada DEVE citá-la (número e data) e dizer o término que vale.
- **FR-9614** — A retomada DEVE exigir motivo, com as mesmas regras do da suspensão (FR-9603).
- **FR-9615** — Antes da confirmação, a tela DEVE mostrar o término que volta a valer, quantas pessoas com
  rascunho serão avisadas, e que nenhuma data muda pela retomada.
- **FR-9616** — Retomada a suspensão, o Edital DEVE poder ser suspenso de novo, por ato novo. Cada par
  suspensão–retomada fica no histórico.

### O recebimento e a situação derivada

- **FR-9620** — Com uma suspensão sem retomada, o Edital NÃO DEVE receber inscrição: abrir rascunho,
  gravar, anexar e enviar DEVEM ser recusados, inclusive por requisição montada à mão, pela mesma regra
  única que hoje decide o recebimento. Nenhuma superfície DEVE ter regra própria.
- **FR-9621** — A situação do período DEVE ganhar o valor **suspenso**, derivado dos atos e nunca gravado
  à parte: há suspensão sem retomada **e** o término vigente ainda não passou. Suspenso NÃO É aberto (não
  recebe) e NÃO É encerrado (o conjunto ainda pode crescer). Passado o término vigente com a suspensão
  sem retomada, a situação é **encerrado**, como a de qualquer período vencido (`QE-2`, decidida em
  17/12); se uma Retificação estender depois o término, a situação volta a **suspenso**, e não a aberto,
  até a retomada.
- **FR-9622** — A situação "suspenso" DEVE ser lida pela mesma função que hoje deriva o período, de modo
  que toda leitura do período a enxergue. Uma leitura que veja "aberto" com uma suspensão sem retomada é
  defeito.
- **FR-9623** — O instante que decide é o do servidor, revalidado dentro da transação do envio e do ato de
  suspensão (FR-9670).

### Rascunhos e inscrições durante a suspensão

- **FR-9630** — Os rascunhos DEVEM ser preservados durante a suspensão, com tudo o que tinham, e voltar a
  ser editáveis e enviáveis na retomada. Durante a suspensão, ficam **só em leitura**: gravar, anexar e
  enviar são recusados, e nenhum arquivo é recebido (`Q-SUS-2`, decidida em 17/12).
- **FR-9631** — O rascunho fechado pela suspensão DEVE dizer: "As inscrições estão suspensas desde
  dd/mm/aaaa às hhhmm. Seu rascunho fica guardado; se as inscrições forem retomadas, você poderá
  continuar." NÃO DEVE dizer "não pode mais ser". *(A hora, revista em 17/12, na revisão de UI antes
  do PR, como na FR-9650.)*
- **FR-9632** — A frase do rascunho fechado DEVE ser verdadeira nos três casos que hoje compartilham a
  mesma (`SUS-3`): suspensas (FR-9631); Edital cancelado ("O Edital foi cancelado em dd/mm/aaaa. Esta
  inscrição não foi enviada."); período encerrado (a frase de hoje). O Requerimento ligado ao rascunho
  DEVE seguir a mesma distinção, e não dizer "As inscrições terminaram" fora do terceiro caso.
- **FR-9633** — As inscrições enviadas NÃO DEVEM mudar de estado pela suspensão nem pela retomada.
- **FR-9634** — A titular PODE cancelar a inscrição enviada durante a suspensão (`190`). A janela da
  FR-9200 da `190` passa a ser "enquanto o Edital recebe inscrições ou as tem suspensas", mantidas as
  confirmações da `190` e as recusas da FR-9202 da `190`. Passado o término vigente (FR-9621), a janela se
  fecha como hoje (`Q-SUS-6`, decidida em 17/12).
  > **Emendado em 30/12/2026:** durante a suspensão, a tela do cancelamento, a conferência e o
  > resultado DEVEM dizer que não será possível se inscrever de novo enquanto as inscrições não forem
  > retomadas. Elas prometiam nova inscrição até o fim do período, e o cancelamento não se desfaz. O
  > acompanhamento DEVE oferecer o cancelamento só enquanto o sistema o aceita.

### O documento

- **FR-9640** — Cada ato DEVE gerar **documento publicado** composto pelo GPS, em PDF/A, com a Autoridade
  Signatária e a unidade congeladas, listado em "Edital e documentos" da página pública. O documento NÃO
  DEVE ser um Comunicado da `192`, e NÃO DEVE entrar na numeração deles.
- **FR-9641** — Os documentos DEVEM se chamar "Suspensão das inscrições nº N" e "Retomada das inscrições
  nº N", sempre ao lado do Edital ("Suspensão das inscrições nº 1 — Edital nº 28/2026"). A numeração é por
  Edital, sem ano, e a retomada nº N é a da suspensão nº N (`QE-5`, decidida em 17/12).
- **FR-9642** — O documento da suspensão DEVE dizer: o Edital, a data e a hora em que o recebimento parou,
  que os rascunhos ficam guardados, que nenhuma data do Cronograma mudou, que as inscrições voltam pela
  retomada, e o motivo (`Q-SUS-4`, decidida em 17/12). O da retomada DEVE dizer a data e a hora em que o
  recebimento voltou, o término que vale e, se houver, a Retificação que o fixou.
- **FR-9643** — O documento NÃO DEVE dizer "encerradas", "prorrogado" nem "cancelado".
- **FR-9644** — A prévia do documento DEVE ser mostrada antes da publicação, marcada "PRÉVIA", e a
  publicação DEVE ser recusada se o estado que a prévia mostrava tiver mudado (FR-9679).
- **FR-9645** — O documento DEVE entrar no lote de conformidade PDF/A do CI, como os demais tipos.

### Aviso

- **FR-9646** — A suspensão DEVE gerar aviso, pelo despacho da `066`, a **toda pessoa com rascunho** e a
  **toda titular de inscrição enviada** no Edital no instante do ato; o aviso às titulares diz que a
  inscrição continua enviada e que o cancelamento está disponível (`Q-SUS-6`, decidida em 17/12). A
  retomada DEVE avisar quem tem rascunho, que precisa agir até o término. O aviso e o documento são
  obrigatórios em todo ato: a tela NÃO DEVE oferecer publicar sem documento nem sem aviso (`Q-SUS-4`,
  decidida em 17/12).
- **FR-9647** — O aviso DEVE ter efeito nulo, como a FR-1242 da `066`: o aviso não suspende; o ato
  suspende. Falha ou atraso do aviso NÃO DEVE desfazer nem atrasar o ato.
- **FR-9648** — O aviso DEVE ter origem própria entre as origens da `066`, e o texto DEVE citar o
  documento do ato e o endereço da página da seleção. NÃO DEVE conter o motivo inteiro nem dado pessoal
  de outra pessoa.

### Superfícies públicas

- **FR-9650** — O cabeçalho e o cartão da vitrine DEVEM dizer "Inscrições suspensas desde dd/mm/aaaa." com
  a marca "Suspensa" e o link para o documento da suspensão. "Faltam N dias" NÃO DEVE aparecer. Os dois
  DEVEM dizer também a hora — "desde dd/mm/aaaa às hhhmm." —, porque quem tentou enviar no dia precisa
  saber se chegou antes, e porque o período aberto já diz a hora do término no mesmo lugar. *(Revisto em
  17/12, na revisão de UI antes do PR.)*
- **FR-9651** — O Cronograma DEVE marcar o período como suspenso e os Eventos posteriores ao período com a
  data publicada e a marca "a confirmar". A frase do Edital cancelado NÃO DEVE aparecer. O ramo do Edital
  cancelado e o do Edital encerrado ficam como estão.
- **FR-9652** — O Kit de Divulgação DEVE sair de circulação durante a suspensão, com frase própria
  ("Inscrições suspensas desde dd/mm/aaaa. O material exportado antes desta data não deve circular."), e
  voltar na retomada.
- **FR-9653** — O Assistente do Edital DEVE responder com a situação suspensa e apontar o documento, nas
  respostas fixas e no contexto da pergunta livre.
- **FR-9654** — Nenhuma superfície DEVE ler a retomada como prorrogação: "Prazo prorrogado por
  Retificação" e equivalentes DEVEM considerar só Retificação.
- **FR-9655** — A área do candidato ("Sua situação" e o acompanhamento) DEVE dizer que as inscrições estão
  suspensas, para quem tem rascunho ou inscrição enviada no Edital.

### Superfícies da gestão

- **FR-9656** — O cartão "Encerrar ou cancelar o Edital" do Centro do Edital DEVE passar a "Interromper o
  Edital", com as ações "Suspender as inscrições", "Encerrar" e "Cancelar". Cada uma DEVE dizer se é
  reversível. Com suspensão sem retomada, "Retomar as inscrições" NÃO DEVE ficar no cartão: DEVE estar à
  vista, entre as ações do Edital e ao lado da linha "Inscrições suspensas desde…" do Centro, porque é o
  passo mais provável, e um cartão recolhido com o nome do contrário o escondia. *(Revisto em 17/12, na
  revisão de UI antes do PR.)*
- **FR-9657** — A Agenda dos Editais, a supervisão, o painel do Edital, o andamento e o relatório do Edital
  DEVEM mostrar o período como suspenso, com a data.
- **FR-9658** — A página do Edital na gestão DEVE listar o histórico de suspensões e retomadas, com quem,
  quando, motivo e documento de cada uma.
- **FR-9659** — Um ato recusado por estar suspenso o período DEVE dizê-lo, com a data, e dizer o que fazer
  (retomar, esperar o término ou, se a interrupção for definitiva, cancelar).

### Relação com os demais atos

- **FR-9660** — Durante a suspensão, todo ato que hoje espera o conjunto de inscrições fechado DEVE
  continuar recusado — hoje, distribuir aos avaliadores e congelar a relação do sorteio —, porque a
  suspensão pode ser retomada. A recusa DEVE dizer a suspensão, e não "o período ainda não terminou".
- **FR-9661** — Durante a suspensão, encerrar o Edital DEVE ser recusado, como com o período aberto
  (`113`). Cancelar DEVE continuar aceito.
- **FR-9662** — Durante a suspensão, a Retificação DEVE continuar disponível, inclusive a do período. Ela
  NÃO DEVE encerrar a suspensão.
- **FR-9663** — Os demais atos do Edital que hoje não dependem do período (recurso, avaliação,
  convocação, publicação de resultado, agenda, avisos, validade, formalização) NÃO DEVEM mudar com a
  suspensão das inscrições (`Q-SUS-1`, decidida em 17/12). O envio do documento de identificação do CPF
  coincidente (`193`), que segue o período publicado, também NÃO DEVE: a suspensão não fecha a janela
  dele (`QE-6`, decidida em 22/12).
- **FR-9664** — Comunicados (`192`) DEVEM continuar com efeito nulo durante a suspensão: publicá-los não
  suspende nem retoma.

### Concorrência, idempotência e casos-limite

- **FR-9670** — O envio de inscrição e a suspensão DEVEM ser serializados: o envio que se conclui antes do
  ato vale; o que se conclui depois é recusado. Nenhum envio DEVE ser aceito depois do instante gravado na
  suspensão.
- **FR-9671** — Duas suspensões concorrentes no mesmo Edital DEVEM resultar em exatamente uma gravada; duas
  retomadas concorrentes da mesma suspensão, idem. A repetição do mesmo pedido (duplo clique, reenvio)
  NÃO DEVE gerar segundo ato nem segundo aviso.
- **FR-9672** — A suspensão com o período por abrir DEVE ser aceita: o período NÃO DEVE abrir no início
  publicado enquanto não houver retomada, e a frase é "Inscrições suspensas antes da abertura, prevista
  para dd/mm/aaaa." Retomada antes do início publicado, o período volta a "por abrir" e abre na data
  publicada; retomada depois dele, abre no instante da retomada (`QE-3`, decidida em 17/12).
- **FR-9673** — Com o período encerrado, não designado ou declarado cancelado, a suspensão DEVE ser
  recusada: "Não há inscrições a suspender: [o período terminou em dd/mm/aaaa | o Edital não recebe
  inscrições pelo GPS | o período foi cancelado]."
- **FR-9674** — Passado o término vigente durante a suspensão, sem retomada, o período DEVE ficar
  encerrado no término publicado (FR-9621), e as superfícies DEVEM dizer "Inscrições suspensas em
  dd/mm/aaaa e encerradas no término publicado, dd/mm/aaaa, sem retomada." Nenhuma DEVE dizer "abertas"
  nem só "encerradas", e a suspensão continua no histórico (`QE-2`, decidida em 17/12).
- **FR-9675** — Uma Retificação do período publicada durante a suspensão DEVE mudar a data publicada como
  hoje, e as superfícies DEVEM continuar dizendo "suspensas" até a retomada.
- **FR-9676** — Cancelado o Edital durante a suspensão, a retomada DEVE ser recusada, e as superfícies
  DEVEM dizer "cancelado", e não "suspensas".
- **FR-9677** — Sem nenhum rascunho no Edital, a suspensão DEVE ser publicada sem aviso, e a tela DEVE
  dizer "Ninguém tem rascunho neste Edital; nenhum aviso será enviado."
- **FR-9678** — Com os avisos desligados no ambiente (`AVISOS_AOS_CANDIDATOS=false`), o ato DEVE ser
  publicado e produzir efeito, e a tela DEVE dizer antes da confirmação que nenhum aviso sairá.
- **FR-9679** — Se entre a prévia e a publicação o estado mudar (outra suspensão, retomada, cancelamento,
  Retificação do período), a publicação DEVE ser recusada com a frase do que mudou e a prévia refeita.

### Permissões, escopo e trilha

- **FR-9680** — Suspender e retomar DEVEM exigir uma **capacidade própria** ("suspender e retomar as
  inscrições"), verificada no servidor e no escopo do Edital, concedida **só ao Gestor**. Nenhum outro
  papel a DEVE ter, nem a presidência da comissão pelo vínculo, e ela NÃO DEVE se confundir com a
  permissão de cancelar (`QE-1`, decidida em 17/12).
- **FR-9681** — Fora do escopo, as rotas de suspensão e retomada DEVEM responder como recurso inexistente,
  segundo o inventário de negativas da `033`, e cada recusa nova DEVE ganhar a sua linha nele.
- **FR-9682** — Cada ato DEVE gerar evento de trilha com ator, ação, Edital, identificador do ato, data e
  hora, motivo e alcance (quantos rascunhos, quantos avisos).
- **FR-9683** — Os atos e os documentos NÃO DEVEM ser alterados nem excluídos, nem pela aplicação nem por
  acesso direto ao banco com o papel de execução (gatilho e privilégio ausente, como as demais tabelas
  append-only).

### Dados pessoais

- **FR-9684** — A tela DEVE orientar a não incluir dado pessoal no motivo, e DEVE aplicar ao motivo a
  detecção de CPF válido da FR-9461 da `192`, com a mesma recusa.
- **FR-9685** — O motivo é texto livre publicado, como o comunicado, e cai sob a mesma questão de
  governança da `192` (a G-2 dela, documento publicado com dado pessoal exposto). A decisão que a G-2
  tomar DEVE valer também para os documentos da suspensão e da retomada (`QE-4`, decidida em 17/12).

### Integração com a `192` e liberação

- **FR-9690** — A orientação da elaboração de comunicado (a FR-9415 da `192` e a UX-1201 da `192`) DEVE
  deixar de dizer que o GPS não tem ato de suspensão, e DEVE apontar a suspensão das inscrições, com link
  quando quem lê alcança o ato (US7).
- **FR-9691** — Esta spec NÃO DEVE ligar a chave dos Comunicados em produção, nem registrar a L-1 como
  cumprida. O registro em `doc/liberacao-dos-comunicados-2026-12-16.md` é do responsável pelo produto,
  depois da implementação, da `Q-SUS-10` e — porque a suspensão espera a G-2 (FR-9692) — da G-2 da `192`.
- **FR-9692** — A suspensão e a retomada DEVEM poder ficar indisponíveis num ambiente sem mudança de
  código, e DEVEM vir **indisponíveis em produção** e disponíveis nos demais ambientes, até a G-2 da `192`
  decidida ou o risco aceito por escrito pelo responsável pelo produto, como a L-2 da `192` (`QE-4`,
  decidida em 17/12). Indisponíveis, nenhuma ação de suspender ou retomar aparece na gestão e as rotas
  recusam.
  *Liberada em 17/12/2026*: o usuário estendeu à suspensão o aceite escrito do risco da G-2, e a chave
  passou a vir disponível também em produção, junto da dos comunicados ([`doc/liberacao-dos-comunicados-2026-12-16.md`](../../doc/liberacao-dos-comunicados-2026-12-16.md)). Continua
  podendo ficar indisponível num ambiente, sem mudança de código.
- **FR-9693** — Tornar a funcionalidade indisponível NÃO DEVE desfazer o efeito de uma suspensão já
  publicada: o recebimento continua parado, as superfícies continuam dizendo "suspensas" e os documentos
  continuam publicados. Só as ações somem. Uma chave desligada que retomasse as inscrições seria uma
  retomada sem ato.

### Diretrizes de interface

- **UX-1400** — **A porta é o cartão "Interromper o Edital"**, e não a barra. "Suspender as inscrições"
  vem primeiro, como ação secundária, com a palavra "reversível"; "Encerrar" e "Cancelar" ficam com a
  marca de irreversíveis que já têm.
- **UX-1401** — **O alcance vem antes do primeiro campo**, em duas linhas: quem será avisado e o que
  acontece com cada grupo. Uma lista de pessoas NÃO aparece; o número basta.
- **UX-1402** — **Escrever, conferir e publicar numa página só**, como no comunicado e no aviso: o motivo e
  a Autoridade; a prévia abaixo, depois de "Ver a prévia"; o quadro das consequências e "Publicar a
  suspensão". Motivo mudado depois da prévia desabilita a publicação até nova prévia.
- **UX-1403** — **"Suspensa" é palavra, nunca só cor**, e a marca não usa a cor de "Encerrada" nem a de
  "Cancelado".
- **UX-1404** — **A frase do rascunho é a mesma em todo lugar** onde o rascunho aparece: a área do
  candidato, o rascunho aberto e o Requerimento.
- **UX-1405** — **No celular, uma coluna**, os botões empilhados com o principal primeiro, sem largura
  mínima que estoure a página de 375 px.

### Key Entities

- **Suspensão das inscrições** — Append-only: Edital, número, instante em que o recebimento parou,
  publicado por e em, motivo, Autoridade (identificador, nome, cargo, ato de nomeação), unidade (código,
  sigla, nome, cabeçalho, local), documento e resumo, alcance gravado (quantos rascunhos, quantas
  inscrições enviadas). No máximo uma sem retomada por Edital.
- **Retomada das inscrições** — Append-only: a suspensão que encerra (no máximo uma por suspensão),
  instante em que o recebimento voltou, término que vale, Retificação citada quando houver, publicado por
  e em, motivo, Autoridade, unidade, documento e resumo, alcance gravado.
- **Situação do período** — Derivada, nunca gravada: por abrir, aberto, **suspenso**, encerrado, ou não
  designado. Suspenso é o valor quando há suspensão sem retomada e o término vigente não passou;
  passado o término, é encerrado, com a menção da suspensão (FR-9674).

---

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-3400** — A equipe demonstra pela interface, sem shell nem banco: suspender com o período aberto, a
  candidata receber o aviso e ver o rascunho guardado, retomar, a candidata enviar o mesmo rascunho, e a
  página nunca dizer "encerradas" nem "prorrogado".
- **SC-3401** — Em 100 pares de envio e suspensão concorrentes no mesmo Edital, zero inscrições são aceitas
  com instante de envio posterior ao da suspensão.
- **SC-3402** — Em 100 pares de suspensões concorrentes no mesmo Edital, e em 100 pares de retomadas
  concorrentes da mesma suspensão, exatamente um ato grava por par, e exatamente um lote de avisos sai.
- **SC-3403** — 100% das superfícies da FR-9650 à FR-9659 dizem "suspensas" com um Edital suspenso, e zero
  delas contém "abertas", "encerradas", "Faltam", "prorrogado" ou "não pode mais ser"; o guardião de
  vocabulário as cobre.
- **SC-3404** — Os bytes e o resumo de cada rascunho são os mesmos antes da suspensão e depois da
  retomada, e as datas do Cronograma da versão vigente são as mesmas antes da suspensão, durante ela e
  depois da retomada sem Retificação.
- **SC-3405** — Uma pessoa que nunca suspendeu inscrições suspende um Edital em menos de 3 minutos a partir
  do Centro do Edital, e retoma em menos de 2.
- **SC-3406** — Os dois documentos passam no validador de PDF/A do CI.
- **SC-3407** — Cada combinação de permissões (com e sem a de suspender, dentro e fora do escopo) vê
  exatamente as ações da FR-9680 e da FR-9681, na interface e no servidor.
- **SC-3408** — As telas novas passam nos guardiões de acessibilidade, de vocabulário, de classe com regra
  e de política de conteúdo, e nenhuma tem rolagem horizontal a 375 px.
- **SC-3409** — 100% das pessoas com rascunho e das titulares de inscrição enviada no instante da
  suspensão, e 100% das pessoas com rascunho no instante da retomada, recebem um, e só um, aviso por ato,
  com os avisos ligados.

---

## Assumptions

Premissas que não são decisão do produto: são consequência de regra existente ou do recorte da auditoria.

- **O recorte é o incremento 1 da auditoria** (§11): suspensão e retomada das **inscrições**. Se a
  `Q-SUS-10` disser que a L-1 exige também a suspensão do Edital inteiro, esta spec continua válida como
  primeira parte, e a outra é spec própria.
- **Suspenso não fecha o conjunto** (FR-9660, FR-9661): é a regra existente do conjunto de inscrições
  ("o conjunto ainda pode crescer?") aplicada a um período que pode voltar. Não é decisão nova.
- **A Constituição governa a retomada**: "Alterações após Publicação DEVEM ocorrer por Retificação"
  (*Restrições e Invariantes do Domínio*). Por isso a FR-9611 não deixa a retomada fixar data, como a
  `Q-SUS-3` decidiu.
- **O molde é o dos atos de execução publicados** — a Prorrogação da validade da `187`, as publicações da
  `148` e da `149` — e o da única suspensão reversível do GPS, a de pessoa (`107`): ato aberto enquanto
  não houver o ato que o encerra, um por um, com quem, quando e por quê.
- **Cada tabela append-only nova conta no `N de M` do provisionamento** (`CLAUDE.md`).
- **Os avisos seguem a chave `AVISOS_AOS_CANDIDATOS`**, ligada por padrão desde 15/11, e o despacho por
  `despachar_avisos` (FR-9678).
- **Os números de tempo da SC-3405** são do mesmo porte dos da `192`, para um ato de uma página.

---

## Decisões pendentes

Cada uma diz as alternativas, a recomendação (da auditoria, quando é `Q-SUS-`; desta spec, quando é `QE-`)
e onde incide. As **decididas** dizem a escolha no título e estão encodadas nos requisitos; as
demais continuam pendentes, e a recomendação delas **não** está encodada como regra: os requisitos
marcados **[pendente: …]** dizem as alternativas.

### Da auditoria, no escopo desta spec

**Q-SUS-1 — A suspensão das inscrições é estado do Edital ou ato sobre o período?** — **decidida.** Incide
na FR-9600 e na FR-9663.

| Alternativa | Efeito | A favor | Contra |
|---|---|---|---|
| (A) Estado `SUSPENSO` do Edital | `PUBLICADO ⇄ SUSPENSO`; tudo o que exige `PUBLICADO` para | Máquina de estados explícita, que o Princípio IV prefere | Suspende o Edital quando o caso comum é só a inscrição; resultado, validade e formalização, que exigem `PUBLICADO`, param sem que ninguém tenha decidido isso; motivo e documento continuam precisando de ato |
| (B) Ato sobre o período, situação derivada | A suspensão é ato; o período ganha "suspenso" | Molde da `107` e da `187`; uma função muda o recebimento; documento e motivo nascem com o ato | O "estado" não é coluna e precisa ser derivado sempre pela mesma função |
| (C) Flag no Edital | Booleano | Barato | Recusado pelo Princípio IV: sem autor, motivo, histórico nem documento |

**Recomendação da auditoria: (B).** **Decidida pelo usuário em 17/12/2026: (B)**, ato sobre o período.

**Q-SUS-2 — O que acontece com os rascunhos durante a suspensão?** — **decidida pelo usuário em 17/12/2026:
(a), só em leitura.** Incide na FR-9630 e na US3.

- (a) **Guardados, só em leitura**, e editáveis de novo na retomada — recomendação da auditoria.
- (b) Guardados e **editáveis**, sem envio. A favor: a pessoa adianta o preenchimento. Contra: convida a
  trabalhar num certame que pode não voltar, e o anexo enviado durante a suspensão é recebimento de fato.

**Q-SUS-3 — A retomada redefine datas pelo próprio ato ou por Retificação?** — **decidida pelo usuário em
17/12/2026: (a), por Retificação citada.** Incide na FR-9611, na FR-9612
e na US4.

- (a) **Por Retificação, citada pelo ato.** Sem data nova, a retomada devolve o período publicado; com o
  término passado, recusa. Fiel à Constituição; custa o ciclo de três pessoas e esbarra no `SUS-11`
  enquanto ele não for resolvido — recomendação da auditoria.
- (b) **O próprio ato fixa o novo término.** Rápido, mas faz do ato uma segunda fonte do Cronograma, que o
  Princípio II recusa, salvo se a data for tratada como fato de execução, o que é decisão jurídica.

**Q-SUS-4 — Documento e aviso obrigatórios?** — **decidida pelo usuário em 17/12/2026: sim, os dois, com o
motivo no documento.** Incide na FR-9603, FR-9640 a FR-9648. A parte sobre o
cancelamento está fora desta spec.

- Recomendação da auditoria: **sim, nos dois atos**; o motivo vai ao documento, porque a Lei nº 9.784/1999,
  art. 50, VIII, manda motivar a suspensão (referência externa, a confirmar pela área jurídica).
- Alternativa: documento sem o motivo, que fica só na trilha. Contra: a página pública diria "suspensas"
  sem dizer por quê.

**Q-SUS-6 — A titular pode cancelar a inscrição (`190`) durante a suspensão?** — **decidida pelo usuário em
17/12/2026: (a), sim, e as inscritas são avisadas.** Incide na FR-9634, na
FR-9646 e na US3.

- (a) **Sim** — recomendação da auditoria. A FR-9200 da `190` passa a valer "enquanto o Edital recebe
  inscrições ou as tem suspensas". Uma suspensão que bloqueie o cancelamento prende a pessoa a uma
  inscrição num certame parado. Nesse caso as titulares de inscrição enviada também recebem aviso.
- (b) Não: o cancelamento segue o recebimento, como hoje. A suspensão então avisa só os rascunhos.

**Q-SUS-10 — A L-1 se cumpre só com a suspensão das inscrições?** — **decidida pelo usuário em
17/12/2026, na liberação: (a), sim.** Não mudou requisito desta spec; o registro está em
[`doc/liberacao-dos-comunicados-2026-12-16.md`](../../doc/liberacao-dos-comunicados-2026-12-16.md). Incide no recorte e na FR-9691.

- (a) **Sim** — recomendação da auditoria. A interrupção definitiva continua pelo cancelamento, que ganha
  documento e aviso no incremento 2.
- (b) Não: a L-1 exige também a suspensão do Edital inteiro (`Q-SUS-7`, `Q-SUS-8`), que depende de
  validação jurídica.

### Da auditoria, fora do escopo desta spec (registradas, não incidem aqui)

- **Q-SUS-5 — Suspensão do Edital × cancelamento × revogação × anulação: o GPS distingue?** Recomendação:
  levar à procuradoria; até lá, o cancelamento declara a espécie no documento (incremento 2).
- **Q-SUS-7 — A suspensão do Edital suspende a contagem da validade (`187`)?** Recomendação: não, sem
  decisão jurídica. Só incide se vier a suspensão do Edital inteiro.
- **Q-SUS-8 — A retomada do Edital devolve os prazos que corriam?** Recomendação: decidir junto com a
  suspensão do Edital, que fica para depois. A suspensão das **inscrições** não toca prazo de recurso,
  de convocação nem de entrega documental (FR-9663).
- **Q-SUS-9 — O que o cancelamento recusa (pendente desde a `113`)?** Recomendação: a tabela da pergunta 8
  da auditoria, no incremento 2, junto desta spec ou depois, a critério do produto. Esta spec só toca o
  cancelamento na FR-9632 (a frase do rascunho) e na FR-9676 (cancelar durante a suspensão).
- **Q-SUS-11 — Base para compor uma Retificação quando há outra de vigência futura.** Registrada no achado
  `doc/achado-retificacao-imediata-sobre-vigencia-futura.md` (PR #627), para decisão de governança.
  Incide aqui indiretamente: enquanto não for resolvida, a retomada com término novo, que a `Q-SUS-3`
  pôs na Retificação, pode ficar bloqueada no mesmo caso em que a Retificação que simula a suspensão
  fica.

### Levantadas por esta spec

**QE-1 — Quem suspende e retoma?** — **decidida pelo usuário em 17/12/2026: (a), capacidade própria, só o
Gestor.** Incide na FR-9680. A auditoria a deixou aberta junto da `Q-SUS-4`.

- (a) **Capacidade própria, concedida ao Gestor**, que hoje é o único a encerrar e cancelar — recomendação.
  A suspensão fica na mesma porta e com o mesmo responsável que as outras interrupções.
- (b) Capacidade própria, concedida ao Gestor **e** à presidência da comissão pelo vínculo, como o aviso
  aos candidatos. A favor: quem conduz o certame percebe o problema primeiro. Contra: a interrupção do
  recebimento passa a ter dois donos.
- (c) A mesma permissão de cancelar. Contra: mistura ato reversível com irreversível na matriz.

**QE-2 — O término publicado passa durante a suspensão, sem retomada. E aí?** — **decidida pelo usuário em
17/12/2026: (a), encerra no término publicado.** Incide na FR-9612, na FR-9621, na FR-9674 e na US4.

- (a) **O período fica encerrado no término publicado**, e a frase diz as duas coisas: "Inscrições
  suspensas em dd/mm e encerradas no término publicado, dd/mm, sem retomada." A suspensão fica no
  histórico; reabrir é por Retificação e retomada, como na `Q-SUS-3` (a). O conjunto se fecha no término,
  como hoje — recomendação, porque a data publicada continua a fonte única do fim.
- (b) **O período continua suspenso** até um ato: retomada (com Retificação) ou cancelamento. A favor:
  nada se fecha sem decisão. Contra: o certame pode ficar parado sem prazo, e a comissão não distribui
  nem sorteia até alguém agir.

**QE-3 — Pode-se suspender um período que ainda não abriu?** — **decidida pelo usuário em 17/12/2026: (a),
sim.** Incide na FR-9604 e na FR-9672.

- (a) **Sim** — recomendação. O risco da L-1 existe também antes da abertura: um comunicado que diga "as
  inscrições, que abririam em tal dia, estão suspensas" enquanto o GPS abre no dia.
- (b) Não: antes da abertura, o caminho é a Retificação do início.

**QE-4 — O motivo publicado e a G-2 da `192`.** — **decidida pelo usuário em 17/12/2026: (c), a suspensão
espera a G-2, como a `192`**, contra a recomendação. Incide na FR-9685, na FR-9692 e na FR-9693. A
consequência que a alternativa (c) já apontava fica registrada: a L-1 da `192` só se cumpre em produção
quando a G-2 for decidida (ou o risco aceito), de modo que L-1 e L-2 passam a esperar a mesma decisão.
O motivo é texto livre num documento que não se apaga — exatamente a exposição que a G-2 da `192` trata.
**Em 17/12/2026, na liberação, o usuário estendeu à suspensão o aceite escrito do risco da G-2**, e a
condição da FR-9692 se cumpriu; a G-2 continua sem decisão.

- (a) **Motivo livre, com a detecção de CPF da `192`, e a decisão da G-2 vale também para este documento**,
  sem bloquear esta funcionalidade — recomendação, porque bloquear a L-1 pela L-2 deixaria os dois
  presos um ao outro.
- (b) Motivo de lista fechada ("razões administrativas", "decisão judicial", "inviabilidade de oferta"…),
  com complemento livre opcional. A favor: reduz a exposição. Contra: a lista é decisão institucional.
- (c) Esta funcionalidade espera a G-2 como a `192`. Contra: a L-1 da `192` passaria a depender da L-2.

**QE-5 — Título e numeração dos documentos.** — **decidida pelo usuário em 17/12/2026: (a), série pareada
por Edital.** Incide na FR-9641.

- (a) **"Suspensão das inscrições nº N" e "Retomada das inscrições nº N"**, série por Edital, em que a
  retomada leva o número da suspensão que encerra — recomendação. O par se lê sozinho na lista.
- (b) "Comunicado de suspensão das inscrições", sem número, identificado pela data, como sugeriu a
  auditoria. Contra: em "Edital e documentos" ele se confunde com os Comunicados da `192`, que são de
  efeito nulo.
- (c) Uma série única dos atos de interrupção do Edital (suspensão, retomada e, no incremento 2,
  cancelamento).

**QE-6 — O documento de identificação do CPF coincidente durante a suspensão.** — **decidida pelo usuário
em 22/12/2026: (a), sim, a suspensão não fecha a janela.** Incide na FR-9663. Levantada
em 17/12 ao trazer a `193` (#625) para esta branch. A `193` fecha o envio do documento de identificação
com o período de inscrições, lido pela mesma régua do recebimento; a régua agora conhece a suspensão.
Com as inscrições suspensas, quem já enviou a inscrição continua podendo mandar o documento?

- (a) **Sim: a janela do documento segue o período publicado, e a suspensão não a fecha** — recomendação,
  e o que o código faz desde o merge. É a lógica do cancelamento pela titular durante a
  suspensão (`Q-SUS-6`): a suspensão para inscrições novas, e não o que a pessoa faz com a enviada. E é o
  comportamento da `193` sem mudança nenhuma.
- (b) Não: suspensas as inscrições, o envio do documento também para, até a retomada. Contra: as frases
  da `193` para a janela fechada dizem "o prazo terminou" e "a comissão seguirá a análise com o que já
  recebeu", falsas durante a suspensão — escolher (b) pede frases novas na `193`.

---

## Out of Scope

- **A suspensão do Edital inteiro** e a do Processo (auditoria, perguntas 3 e 4; `Q-SUS-7`, `Q-SUS-8`).
- **O incremento 2**: documento, espécie e aviso do cancelamento, e o que ele recusa (`Q-SUS-5`,
  `Q-SUS-9`; achados `SUS-4` a `SUS-9`), salvo a frase do rascunho do Edital cancelado (FR-9632).
- **Revogação e anulação** como figuras distintas (`Q-SUS-5`).
- **Prazo recursal adicional** e **sorteio não realizado na lista ampla** (auditoria, pergunta 9):
  backlog, fora da frente B.
- **A Retificação imediata sobre outra de vigência futura** (`SUS-11`): achado próprio, de governança.
- **Suspensão agendada** para instante futuro (FR-9601).
- **Ligar os Comunicados em produção** e registrar a L-1 como cumprida (FR-9691). Feito depois da
  implementação, na liberação de 17/12/2026, por decisão do usuário.
- **"Sua situação" do Edital cancelado**: resolvida no #616, mergeado em 16/12; esta spec só acrescenta
  a frase da suspensão (FR-9655).
