# Feature Specification: Tela própria de instrução do recurso

**Feature Branch**: `claude/197-tela-de-instrucao-do-recurso`, sobre a `main` em `13b96316`

**Created**: 2026-12-18

**Status**: Especificada, clarificada, planejada e com tarefas em 18/12/2026 ([plano](plan.md),
[pesquisa](research.md), [tarefas](tasks.md)). Nada implementado: a implementação espera o aval do
usuário. As duas perguntas (`Q-INS-1`, `Q-INS-2`) foram respondidas pelo usuário no mesmo dia, as duas
na alternativa recomendada (ver *Clarifications*).

**Input**: o achado de 18/12/2026,
[`doc/achado-instrucao-do-recurso-na-tela-de-julgamento.md`](../../doc/achado-instrucao-do-recurso-na-tela-de-julgamento.md)
(no PR #643, ainda aberto), e o pedido do usuário no mesmo dia:

> Siga com uma spec pequena para uma tela própria de instrução, acessível a quem tem essa
> responsabilidade e mostrando apenas o necessário. Preserve a separação entre instruir e julgar. O
> acesso à instrução deve ter autorização própria, sem depender da concessão do papel de Julgador.

Ele pediu também o mínimo que resolve, sem excesso de engenharia.

> **Faixa de identificadores.** Esta spec abre em FR-9950, SC-3750 e UX-1650. O teto medido em
> 18/12/2026, na `main` (`13b96316`), era FR-9852, SC-3613 e UX-1507. A faixa foi reservada na nota
> compartilhada das sessões irmãs, porque outra sessão escrevia spec no mesmo dia.

## Por que esta feature existe

A instrução do recurso é da **gestão da comissão**: quem tem a permissão de gerir a comissão ou
preside o Processo (`036`, FR-527 e FR-530). É ela que anexa ao recurso o parecer atacado e o
documento citado, para que quem julga decida com a prova à vista. **O domínio aceita esse ato** sem
exigir o papel de julgar. **A interface não**: a única tela onde a instrução se pratica é a tela de
julgamento do recurso, e essa tela e a lista que leva a ela exigem a permissão de julgar já na
entrada.

Na prática, só instrui pela interface quem acumula os dois papéis, o de conduzir e o de julgar.

A `196` pôs a instrução em Minhas atividades e no Centro, como ação de quem conduz (FR-9819). A
linha levava a uma tela que recusa quem só conduz. O #643 a tornou **impedida** para essa pessoa, com
a razão *"Hoje a instrução fica na tela de julgamento do recurso, que só abre para quem julga
recursos"*.

**A saída descartada** é conceder o papel de Julgador a quem preside. O Julgador fica fora da cadeia
de quem avaliou e divulgou, e acumular os dois papéis para abrir uma tela desfaria a separação de
funções. Além disso, o papel vale para os recursos de toda a unidade. O usuário decidiu isso em
18/12.

**O que esta spec faz:** dá à instrução uma tela própria, aberta pela autorização que o ato já tem, e
que mostra só o que se precisa para escolher o que anexar.

### O que esta spec cobre, e o que fica fora

| Cobre | Fica fora |
|---|---|
| A tela de instrução de um recurso, e a lista dos recursos a instruir de um Edital | Qualquer mudança no que quem julga vê da instrução (os três estados da `036`) |
| A porta das duas telas e do ato | Permissão nova, papel novo, ou ampliação de papel existente |
| A leitura registrada na trilha | Mudança no ato de instrução em si: o que se anexa, o alcance, o fim do alcance |
| A linha "Instruir N recursos admitidos" em Minhas atividades e no Centro | O acesso da presidência aos documentos do candidato (`Q-INS-2`) |

---

## Clarifications

### Session 2026-12-18 (respostas do usuário)

O usuário aceitou as duas recomendações ("Aceito as quatro", numa resposta que cobria também
perguntas de outra spec):

- Q: Quem instrui lê a fundamentação de quem recorreu? → A: **Só quem pode anexar documento** (a
  base da gestão e a permissão de consultar inscrições), e só enquanto o recurso estiver em curso.
  Para anexar o parecer, a fundamentação não é necessária (`Q-INS-1`, alternativa A; FR-9953).
- Q: A presidência sem a permissão de consultar inscrições pode anexar documento? → A: **Não.** Ela
  anexa só o parecer, pela regra da `036`, e ninguém ganha acesso novo (`Q-INS-2`, alternativa A;
  FR-9956).

### Session 2026-12-18 (a pendência de instruir, depois da implementação)

A implementação mostrou, no cenário de treinamento C08, um recurso admitido contra a **publicação**:
ele não tem parecer a anexar, e a presidência sem a permissão de consultar inscrições não anexa
documento. Mesmo assim, a linha de Minhas atividades lhe pedia ação. O usuário decidiu:

> Use a saída B quando houver documento necessário à instrução que somente o Gestor possa anexar.
> [...] Se o recurso já estiver suficientemente instruído, não crie pendência apenas pela ausência
> de anexo.

E: "não ter anexo não significa, por si só, que exista uma pendência".

- **O que o GPS sabe que falta** é o parecer atacado ainda não anexado: ele existe, tem texto e está
  ligado ao resultado que o recurso contesta. O documento citado não: a fundamentação é texto livre,
  e o GPS não sabe se ela pede um documento, nem qual.
- **Por isso a saída B nunca dispara com o que o sistema sabe hoje.** Não há sinal verdadeiro de
  "documento necessário que só o Gestor pode anexar", e esta spec não inventa um. A pendência passa
  a ser só o parecer a anexar (FR-9964). O recurso contra a publicação e o recurso com o parecer já
  anexado não geram linha para ninguém, nem impedida.
- **Anexar documento por iniciativa** continua na tela de instrução, para quem pode. A porta dela é
  a ação *Recursos a instruir* do Edital, que não depende da pendência (FR-9965).
- **A Q-INS-2 fica como está:** a presidência sem a permissão de consultar inscrições não anexa
  documento.

### Perguntas ao usuário (abertas e respondidas em 18/12/2026)

As duas tocam acesso a dado pessoal, e por isso foram ao usuário em vez de serem decididas aqui. As
respostas estão na sessão acima; as tabelas ficam como registro das alternativas.

#### Q-INS-1 — Quem instrui lê a fundamentação de quem recorreu?

**Contexto.** A fundamentação é o texto que a pessoa escreveu ao recorrer. É dado pessoal, e hoje,
pela interface, só quem julga a lê. A tela de instrução precisa dela para uma coisa só: saber **qual
documento** a pessoa cita. Para anexar o parecer, ela não serve, porque o parecer anexável é sempre
o do resultado atacado, e a tela o identifica sem a fundamentação.

| Opção | Resposta | O que implica |
|---|---|---|
| **A (recomendada)** | Lê, **só quem pode anexar documento** (a base da gestão **e** a permissão de consultar inscrições), e só enquanto o recurso estiver em curso | É quem já lê os documentos do candidato. A presidência sem essa permissão não lê a fundamentação, e anexa só o parecer. Cada abertura fica na trilha (FR-9958) |
| B | Lê toda pessoa com a base da gestão, enquanto o recurso estiver em curso | A presidência lê um texto de que não precisa para o único ato que pratica (o parecer) |
| C | Ninguém lê na tela de instrução | Quem anexa documento escolhe sem saber o que a pessoa cita. Anexa tudo, o que amplia o alcance, ou anexa às cegas |

#### Q-INS-2 — A presidência sem a permissão de consultar inscrições pode anexar documento?

**Contexto.** Desde a `036`, anexar documento exige alcançá-lo: quem instrui precisa da permissão de
consultar inscrições, que é do papel Gestor. A presidência tem a base da gestão pelo vínculo, mas não
essa permissão. Por isso ela anexa o parecer e **não** anexa documento.

| Opção | Resposta | O que implica |
|---|---|---|
| **A (recomendada)** | Fica como está | Nenhum acesso novo. A tela diz o que falta para anexar documento (FR-9956) |
| B | A presidência passa a anexar documento do recurso que instrui | Acesso novo a documento de candidato, por vínculo e não por papel. É decisão de LGPD, e pede revisão da regra da `036` |

---

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Quem preside instrui sem julgar (Priority: P1)

Quem preside o Processo, sem o papel de julgar recursos, vê em Minhas atividades a linha "Instruir 1
recurso admitido". O link leva à tela de instrução daquele recurso. Ali a pessoa anexa o parecer
atacado, com uma razão opcional, e volta à mesma tela com o ato registrado.

**Why this priority**: é o defeito que motivou a spec. Sem isto, a presidência não instrui pela
interface, e a única saída seria o papel que a separação de funções recusa.

**Independent Test**: com um recurso admitido contra um Resultado com parecer, entrar como a
presidência do Processo, sem nenhum papel na unidade. Seguir a linha de Minhas atividades, anexar o
parecer, e conferir: o ato está registrado, e as capacidades da pessoa são as mesmas de antes.

**Acceptance Scenarios**:

1. **Given** a presidência sem o papel de julgar e um recurso admitido sem instrução, **When** ela
   abre Minhas atividades, **Then** a linha "Instruir 1 recurso admitido" está entre as pendentes,
   e não entre as impedidas, e leva à tela de instrução daquele recurso.
2. **Given** a tela de instrução aberta pela presidência, **When** ela marca o parecer e envia,
   **Then** o ato é registrado e a tela mostra o que foi anexado, quando e por quem.
3. **Given** dois ou mais recursos a instruir no mesmo Edital, **When** a pessoa segue a linha,
   **Then** ela chega à lista dos recursos a instruir daquele Edital, e cada linha leva à tela de
   instrução do recurso.
4. **Given** a presidência na tela de instrução, **When** ela procura a admissibilidade ou a decisão,
   **Then** não encontra formulário, botão nem texto de nenhuma das duas.

---

### User Story 2 — A tela mostra só o que se precisa para instruir (Priority: P1)

Quem instrui vê o recurso pelo que importa ao ato: qual peça, contra o quê, o que já foi anexado e o
que ainda pode ser. Não vê quem recorreu pelo nome, nem o que é de quem julga.

**Why this priority**: é o "apenas o necessário" do pedido. A tela abre dado de recurso a quem não
julga, e a minimização é o que a torna defensável.

**Independent Test**: abrir a mesma peça como a presidência, como o Gestor e como quem só julga, e
conferir o que cada um vê na tela de instrução, contra a tabela da FR-9953.

**Acceptance Scenarios**:

1. **Given** um recurso em curso, **When** a presidência sem a permissão de consultar inscrições abre
   a tela, **Then** ela vê o protocolo do recurso, o objeto atacado, a situação da peça e o que já
   foi anexado. Vê também se há parecer a anexar, e não vê a fundamentação, o nome de quem recorreu
   nem a lista de documentos.
2. **Given** o mesmo recurso, **When** quem tem a base da gestão e a permissão de consultar
   inscrições abre a tela, **Then** ele vê também a fundamentação e os documentos da inscrição que
   ainda não foram anexados (`Q-INS-1`, alternativa A).
3. **Given** um recurso decidido ou inadmitido, **When** quem instrui abre a tela, **Then** ela diz
   que o recurso teve desfecho e que não se instrui mais, sem oferecer o formulário e sem a
   fundamentação.
4. **Given** um recurso contra a publicação, **When** quem instrui abre a tela, **Then** ela diz que
   não há parecer a anexar, e por quê.

---

### User Story 3 — Instruir e julgar continuam separados (Priority: P1)

Julgar não abre a tela de instrução, e instruir não abre a tela de julgamento. Quem tem as duas
responsabilidades usa as duas telas.

**Why this priority**: é o "preserve a separação" do pedido.

**Independent Test**: percorrer a matriz de quatro atores (só julga; só preside; Gestor; preside e
julga) contra as três telas (lista a instruir, tela de instrução, tela de julgamento) e o ato de
instruir, e conferir que cada um entra só onde a base dele alcança.

**Acceptance Scenarios**:

1. **Given** quem só julga recursos, **When** ele tenta abrir a tela de instrução, **Then** é
   recusado com a frase que diz quais bases bastariam e a quem pedir.
2. **Given** quem só preside, **When** tenta abrir a tela de julgamento, **Then** a recusa é a de hoje.
3. **Given** quem preside e julga, **When** abre a tela de julgamento de um recurso em curso, **Then**
   ela mostra o que foi instruído, nos três estados da `036`, e um link para a tela de instrução, e
   não o formulário.
4. **Given** um recurso de outra instituição, **When** qualquer pessoa tenta abrir a tela de
   instrução pelo identificador, **Then** a resposta é a uniforme de recurso não encontrado.

---

### User Story 4 — A trilha diz quem leu para instruir (Priority: P2)

Cada abertura da tela de instrução de um recurso em curso fica na trilha: quem abriu, quando, qual
recurso e o que a tela mostrou. O conteúdo nunca vai para a trilha.

**Why this priority**: a tela abre dado de recurso a quem não julga. Sem o registro, a leitura seria
acesso sem rastro.

**Independent Test**: abrir a tela como a presidência e como o Gestor, e conferir na trilha dois
registros com autor, instante, recurso e escopo. Nenhum dos dois traz o texto da fundamentação, do
parecer ou o nome de arquivo.

**Acceptance Scenarios**:

1. **Given** um recurso em curso, **When** a tela de instrução é aberta, **Then** há um registro da
   leitura, com a base que autorizou a entrada.
2. **Given** a tela aberta com a fundamentação, **When** se consulta a trilha, **Then** o registro diz
   que a fundamentação foi exibida, sem o texto dela.
3. **Given** a lista dos recursos a instruir, **When** ela é aberta, **Then** não há registro de
   leitura, porque ela não mostra conteúdo de peça nenhuma (D-005).

---

### Edge Cases

- **O recurso é decidido entre a abertura e o envio.** O ato recusa com a frase de hoje ("já teve
  desfecho"), e a recusa volta na tela de instrução, sem o formulário.
- **O parecer já foi anexado.** A tela não o oferece de novo e mostra quando e por quem foi anexado.
  Instruir de novo o mesmo item acrescentaria linha sem acrescentar alcance.
- **O resultado atacado não tem parecer.** A tela diz que a avaliação não registrou parecer, com a
  frase do ato. Ela não oferece o que o ato recusaria.
- **Quem preside deixa de presidir com a tela aberta.** O envio é recusado pelo ato, que confere a
  base dentro da transação. A tela não guarda autorização de uma leitura para o envio.
- **Recurso ainda sem juízo de admissibilidade.** A instrução é possível desde a interposição
  (`036`), e a tela a oferece. A providência de Minhas atividades continua contando só os admitidos
  (FR-9819 da `196`), e a lista mostra os dois, com a situação de cada um.
- **O Gestor que não é da comissão.** A permissão de gerir a comissão é base sozinha, como em todo
  ato da gestão da comissão. Ele entra, e o registro diz que a base foi a sistêmica.
- **Quem instrui está impedido de julgar aquele recurso.** Não importa aqui: instruir não é julgar,
  e o ato não confere impedimento (`036`). A tela não fala de impedimento.

---

## Requirements *(mandatory)*

### Functional Requirements

#### A porta

- **FR-9950**: MUST existir uma **tela de instrução** por recurso, separada da tela de julgamento,
  onde se pratica o ato de instrução da `036`.
- **FR-9951**: A tela de instrução, a lista dos recursos a instruir e o envio do ato MUST exigir a
  **base da gestão da comissão**: a permissão de gerir a comissão **ou** a presidência daquele
  Processo, a mesma que o ato já exige. A permissão de julgar recursos MUST NOT ser exigida, e MUST
  NOT bastar. Nenhuma permissão, papel ou vínculo novo MUST ser criado.
- **FR-9952**: Sem a base, a recusa MUST ser a formulação única das bases da gestão da comissão
  (a da `033`), que diz o que bastaria e a quem pedir. Recurso de outro escopo institucional MUST
  receber a resposta uniforme de recurso não encontrado, antes de qualquer conferência de base.

#### O que a tela mostra

- **FR-9953**: A tela de instrução MUST mostrar só o que serve para escolher o que anexar:

  | Mostra | A quem | Por quê |
  |---|---|---|
  | protocolo do recurso, objeto atacado (o Resultado de qual Etapa, ou a publicação) | a quem entra | identifica a peça e o que se contesta |
  | situação da peça, pelos rótulos que a lista de recursos já usa (aguardando análise de admissibilidade; admitido, aguardando julgamento; não admitido; julgado) | a quem entra | decide se ainda se instrui |
  | o que já foi anexado: espécie, quando, por quem e a razão escrita | a quem entra | evita anexar de novo, e diz o que quem julga já vê |
  | se há parecer a anexar, ou por que não há | a quem entra | é a escolha do parecer |
  | a fundamentação de quem recorreu | só a quem pode anexar documento, e só em curso (`Q-INS-1`, A) | é ela que diz qual documento a pessoa cita |
  | os documentos da inscrição ainda não anexados, pelo nome | só a quem pode anexar documento | é a escolha do documento |

- **FR-9954**: A tela de instrução MUST NOT mostrar o nome de quem recorreu, o nome do candidato
  nem o protocolo da inscrição. Também MUST NOT mostrar o texto do parecer, nem o juízo de
  admissibilidade além da situação (o motivo fica fora), nem a decisão além da situação (espécie,
  motivação e efeito ficam fora). Quem precisa ler o parecer chega a ele pela trilha da avaliação,
  pela porta que já tem.
- **FR-9955**: A tela de instrução MUST NOT oferecer admissibilidade, julgamento nem nenhum outro
  ato além da instrução.
- **FR-9956**: Quem tem a base e não pode anexar documento MUST ler, no lugar da lista de documentos,
  o que falta para anexá-los e que o parecer continua anexável.
- **FR-9957**: Com o recurso encerrado, por decisão ou por inadmissão, a tela MUST dizer que houve
  desfecho e que não se instrui mais. MUST NOT oferecer o formulário, e MUST NOT mostrar a
  fundamentação. O que já foi anexado continua listado.

#### A trilha

- **FR-9958**: Cada abertura da tela de instrução de um recurso **em curso** MUST gerar um registro
  na trilha, com autor, instante, recurso, a base que autorizou a entrada e o escopo do que foi
  exibido: se a fundamentação foi exibida, e quantos documentos foram listados. O registro MUST NOT
  conter o texto da fundamentação, do parecer, da razão da instrução nem nome de arquivo.
- **FR-9959**: O ato de instrução MUST continuar registrado como hoje (FR-533 da `036`), qualquer que
  seja a tela de onde partiu.

#### A tela de julgamento

- **FR-9960**: A tela de julgamento MUST deixar de ter o formulário de instrução. Para quem tem a
  base da gestão e um recurso em curso, ela MUST oferecer um link para a tela de instrução daquele
  recurso. O que quem julga vê da instrução, nos três estados da FR-532 da `036`, MUST NOT mudar.

#### Minhas atividades e o Centro

- **FR-9961**: A linha "Instruir N recursos admitidos" (quando existe, FR-9964) MUST levar à tela de instrução do recurso,
  quando N é 1, e à lista dos recursos a instruir do Edital, quando N é maior. Essa é a forma da
  FR-9840 da `196` para esta natureza.
- **FR-9962**: Para quem conduz, a linha MUST ser **pendente**, e não impedida, tenha a pessoa o papel
  de julgar ou não. A razão da linha impedida trazida pelo #643 MUST sair. Para quem não conduz, nada
  muda.
- **FR-9964**: A linha MUST existir só para o recurso admitido, sem decisão, **com o parecer atacado
  a anexar**: o recurso contesta um Resultado individual, o parecer que fundamenta esse Resultado
  tem texto (a mesma pergunta que o ato faz) e nenhum ato de instrução anexou o parecer. O recurso
  contra a publicação, e o que já tem o parecer anexado, MUST NOT gerar linha para ninguém, nem
  impedida: não ter anexo não é, por si só, pendência (sessão de 18/12, depois da implementação). Um
  documento anexado sem o parecer MUST NOT resolver a linha.
- **FR-9965**: A página do Edital MUST oferecer a ação *Recursos a instruir* a quem tem a base da
  gestão da comissão, desde a publicação, sem depender de haver linha em Minhas atividades. É a
  porta para anexar por iniciativa.
- **FR-9963**: A **lista dos recursos a instruir** de um Edital MUST mostrar os recursos em curso,
  cada um com o protocolo do recurso, o objeto atacado, a situação e quantos atos de instrução já
  houve. Ela MUST NOT mostrar a fundamentação, o nome de quem recorreu nem o protocolo da inscrição.

### Requisitos de experiência

- **UX-1650**: A tela de instrução MUST usar o vocabulário do ato: *instruir*, *anexar*, *parecer
  atacado*, *documento citado*. MUST NOT dizer *julgar*, *decidir* ou *admitir*, salvo na situação
  da peça.
- **UX-1651**: Depois do envio, a tela MUST anunciar no topo que a instrução foi registrada, e o que foi
  anexado MUST aparecer na lista do que já foi anexado, logo abaixo. A recusa MUST voltar na própria
  tela de instrução, com o que foi digitado, e não numa página de erro.
- **UX-1652**: A tela de instrução MUST ter a trilha de navegação até o Edital e a lista dos recursos
  a instruir, e MUST NOT ter link para a lista de recursos de quem julga.

### Key Entities

Nenhuma entidade nova. A spec usa o **Recurso** (`018`), o **Ato de instrução** (`036`) e a **base da
gestão da comissão** (`011`, `033`), sem mudar nenhum deles.

---

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-3750**: Quem preside o Processo, sem nenhum papel na unidade, anexa o parecer a um recurso
  admitido partindo de Minhas atividades, pela interface, sem shell e sem banco. As capacidades dela
  são as mesmas antes e depois.
- **SC-3751**: Na matriz de quatro atores (só julga; só preside; Gestor; preside e julga) contra as
  duas telas novas e o envio, 100% das entradas seguem a FR-9951: entra quem tem a base, e é recusado
  quem não tem, com ou sem o papel de julgar.
- **SC-3752**: Zero formulários, botões ou textos de admissibilidade e de decisão na tela de
  instrução, em todos os estados da peça.
- **SC-3753**: 100% das aberturas da tela de instrução de recurso em curso geram registro na trilha,
  e zero registros contêm o texto da fundamentação, do parecer, da razão ou nome de arquivo.
- **SC-3754**: Zero exibições da fundamentação a quem não pode anexar documento, ou em recurso com
  desfecho.
- **SC-3755**: No cenário de treinamento do recurso (C08), cujo recurso contesta a publicação,
  nenhuma linha "Instruir" aparece para ninguém, nem impedida. Onde o recurso contesta um Resultado
  com parecer, a linha aparece pendente para a presidência sem o papel de julgar, e o link dela abre
  a tela de instrução, sem recusa. *Revisto em 18/12, depois da implementação: a primeira redação
  esperava a linha no C08 (FR-9964).*

---

## Assumptions

- O #643 entra na `main` antes desta implementação. Se não entrar, a FR-9962 se cumpre do mesmo
  modo, trocando o destino da linha na versão anterior ao #643, onde ela não é impedida.
- A tela segue os padrões da gestão: sem estilo nem script escritos no template, por causa da política
  de conteúdo; resposta não armazenável pelo navegador, como toda tela com fundamentação (FR-105 da
  `018`).
- "Em curso" é o recurso sem decisão e sem juízo negativo de admissibilidade. É o mesmo predicado que
  encerra o alcance da instrução na `036`.

---

## Decisões

### D-001 — Tela própria, e não a peça aberta a quem instrui

O achado oferecia duas saídas: uma tela própria de instrução, ou a tela de julgamento aberta a quem
instrui, com o bloco de decisão oculto. O usuário escolheu a primeira em 18/12. Uma tela que esconde
blocos por permissão continua sendo a tela de quem julga, e cada bloco novo que alguém acrescentar a
ela precisaria lembrar de se esconder. A tela própria começa vazia e só mostra o que se decidiu
mostrar.

### D-002 — A porta é a base que o ato já exige

O ato de instrução já confere a base da gestão da comissão, dentro da transação (`036`). A tela usa a
mesma pergunta, e por isso não há permissão nova: "autorização própria" é a da instrução, e não a do
julgamento. A permissão de julgar deixa de abrir o envio, e isso não tira nada de ninguém: quem
julgava sem a base já era recusado pelo ato.

### D-003 — A fundamentação só para quem anexa documento

Ver `Q-INS-1`, que o usuário respondeu em 18/12 nesta alternativa. A razão é a finalidade. O parecer anexável é determinado pelo resultado atacado, e a tela o identifica
sem ler a peça. O documento citado, não: só a fundamentação diz qual é. E quem pode anexar documento
já lê os documentos do candidato pela permissão de consultar inscrições, de modo que a fundamentação
não lhe abre uma categoria nova de dado.

O nome de quem recorreu e o protocolo da inscrição ficam fora porque nenhuma escolha da tela depende
deles. O protocolo do **recurso** identifica a peça, e os documentos listados já são os daquela
inscrição.

### D-004 — O formulário sai da tela de julgamento

Com duas telas oferecendo o mesmo ato, cada mudança no formulário precisaria ser feita duas vezes, e
a tela de julgamento continuaria misturando as duas funções. Quem conduz e julga passa a dar um
clique a mais, pelo link da FR-9960. O que quem julga **vê** da instrução não muda.

### D-005 — A lista não registra leitura; a tela, sim

A lista mostra o protocolo do recurso, o objeto e a situação: nenhum conteúdo de peça, como a lista de
quem julga, que também não registra. A tela de instrução mostra a peça pelo que importa ao ato, e a
fundamentação a quem a recebe. Por isso cada abertura dela registra, mesmo sem a fundamentação: a
regra é uma só, e o registro diz o que foi exibido.

---

## Out of Scope

- **A presidência anexar documento**: o usuário respondeu não (`Q-INS-2`), e mudar isso é spec nova.
- **Mudar o que quem julga vê** da instrução, ou quando o alcance termina.
- **Instruir pela lista**, em lote: cada instrução é uma escolha sobre uma peça.
- **Aviso a quem julga** de que houve instrução nova.

---

## Conformidade com a Constituição

**Princípio III — Segurança, Proteção de Dados e Auditoria.** Negar por padrão: a porta é a base que
o ato já exige, sem permissão nova (FR-9951), e quem não a tem é recusado com o que bastaria
(FR-9952). Minimização: a tela mostra a tabela da FR-9953 e nada além (FR-9954), e a fundamentação só
chega a quem precisa dela para o ato (D-003, `Q-INS-1`). Auditoria: a leitura entra na trilha, sem
conteúdo (FR-9958). A avaliação de LGPD está nas duas perguntas, que o usuário respondeu.

**Segregação de responsabilidades.** Instruir e julgar ficam em telas separadas (FR-9955, FR-9960), e
nenhuma das duas abre a outra.

**Princípio II — Imutabilidade.** Nada se apaga. O ato de instrução continua append-only, e a tela só
acrescenta.

**Princípio V — Simplicidade.** Duas telas e a troca de porta de uma rota. Nenhuma entidade, papel ou
migration.

**Princípio VI — Completude de Jornada.** A presidência instrui pela interface, partindo de Minhas
atividades (SC-3750), que é a jornada que hoje termina numa linha impedida.
