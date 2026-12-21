# Feature Specification: O instante do sorteio por data e hora, e não por RFC 3339

**Feature Branch**: `claude/sorteio-data-ux-d4face`, sobre a `main` em `4595bd04`

**Created**: 2026-12-21

**Status**: Especificada, clarificada, planejada e implementada em 21/12/2026, na branch
`claude/sorteio-data-ux-d4face`; verificada na suíte e no navegador ([verificacao.md](verificacao.md)).

**Input**: o achado **E-22** da
[descoberta do rito do sorteio](../../doc/descoberta-rito-do-sorteio-2026-09-10.md) ("`occurrenceAt`
digitado em RFC 3339 à mão"), repetido como **P8** no
[roteiro do teste operacional assistido](../../doc/roteiro-teste-operacional-assistido-28-2026.md) e
como item 7 do
[anexo D da reavaliação de 27/09](../../doc/reavaliacao-pos-consolidacao-2026-09-27/anexo-D-cognicao.md).
As três fontes propõem a mesma correção: campo de data e hora, com o fuso institucional. O pedido do
usuário, em 21/12/2026, foi avaliar o campo ("parece que o usuário tem que informar a
data/hora/fuso horário na mão") e, confirmada a avaliação, abrir a spec.

> **Faixa de identificadores.** Esta spec abre em **FR-10500**, **SC-4300** e **UX-2200**. O teto
> medido em 21/12/2026, nas worktrees desta máquina e nas branches remotas, era o da `201` (PR aberto
> #662): o requisito dez mil quatrocentos e cinquenta e nove, o critério quatro mil duzentos e onze e
> a diretriz dois mil cento e oito. A faixa abre na centena seguinte, como a `200` e a `201` fizeram.

## Por que esta feature existe

O método do sorteio declara **quando a ocorrência acontece** — para a Loteria Federal, o dia da
extração do concurso que fixará a semente. É esse instante que separa "a fonte ainda não publicou" de
"a fonte não publicará": antes dele, a ausência não descarta a ocorrência. O dado é normativo, sai
publicado no Edital e no PDF, e é lido pela regra de viabilidade da `102` e pela conferência na Caixa
da `116`.

Na composição, o campo que o recebe é **texto livre**, com o exemplo `2026-11-20T20:00:00-03:00`.
Quem elabora o Edital — a comissão, e não quem lê RFC 3339 — precisa digitar data, hora, segundos e
deslocamento de fuso nessa grafia. O erro de forma só aparece ao gravar, e a recusa diz que "o
instante em que a ocorrência acontece (`occurrenceAt`) deve ser publicado no formato RFC 3339 com
fuso": o identificador técnico e o nome do padrão, e não o que fazer.

A `051` (FR-929) aliviou metade do problema: o instante pode ser escolhido entre os Eventos do
Cronograma, e a escolha grava o início do Evento. A outra metade continuou: quando o sorteio não é um
Evento do Cronograma — ou quando a data da extração não coincide com a de nenhum Evento —, a opção é
"Outro instante, digitado ao lado", e o "ao lado" é o mesmo texto em RFC 3339.

O próprio sistema já resolve o mesmo dado de outro jeito em outro lugar. A **Retificação** trata
"Quando a ocorrência acontece" como campo de data e hora, no fuso institucional, e converte o que
grava. Os Eventos do Cronograma, na composição, também. O mesmo instante, portanto, é seletor de data
e hora quando se retifica e texto em RFC 3339 quando se compõe.

### O que esta spec cobre, e o que fica fora

**Cobre** o instante **digitado** do método do sorteio nas duas telas da composição que o pedem — o
método comum, na etapa Classificação, e o método próprio de cada marco —: o campo, a leitura do que já
está gravado, a conferência na Caixa a partir dele e as recusas que a composição mostra sobre ele.

**Fica fora**, e por quê:

- **O formato gravado e publicado.** O instante continua gravado e publicado com o deslocamento de
  fuso, como hoje. Nada muda no Edital publicado, no PDF, na validação de domínio, na regra de
  viabilidade nem na interface pública de dados. Esta spec muda **como se digita**, e não o que se
  grava.
- **Avisar que o dia escolhido não é dia de extração da Loteria Federal.** É regra nova sobre o
  calendário de uma fonte, e a decisão é do usuário. Fica registrada em *Assumptions*.
- **A Retificação.** Ela já usa o campo de data e hora; esta spec a toma como referência, e não a
  altera.
- **A frase do impeditivo "o método ainda não declara a extração"** (`116`, FR-3716), que cita os
  dois campos da extração pelos identificadores. Ela não é recusa de gravação — o rascunho que espera
  a extração grava — e trata do concurso junto com o instante; é vocabulário do achado E-20, e não
  deste.
- **A importação de configuração e o assistente**, que chegam ao mesmo campo por outro caminho e
  continuam passando pela validação de domínio de sempre.

## Clarifications

### Session 2026-12-21 (o que já estava decidido antes desta spec)

- O fuso de quem digita é o institucional, como nos Eventos do Cronograma e na Retificação; não se
  pergunta fuso à pessoa (as três fontes do *Input*).
- A escolha pelo Evento do Cronograma (FR-929) continua, e continua primeira.
- O formato publicado não muda (pedido do usuário).
- O aviso de dia de extração da Loteria Federal fica fora (pedido do usuário).

### Session 2026-12-21 (`/speckit-clarify`, por decisão informada)

Nenhuma pergunta ao usuário: a varredura não achou ambiguidade que mudasse o desenho. Uma
simplificação, decidida pelo que o código já garante:

- Q: O que a tela faz com um instante gravado que não é legível? → A: Nada de próprio. A gravação do
  rascunho só admite instante legível e com fuso sempre que o concurso está declarado, e vazio quando
  os dois campos da extração estão vazios (FR-3716): o valor ilegível não chega a ser gravado por
  nenhum caminho. Se chegasse, o campo apareceria vazio e a gravação seguinte o recusaria como
  ausente, com a frase da FR-10509 — nada se grava em silêncio. A primeira redação da FR-10506
  pedia uma mensagem na tela para um estado inalcançável; ela foi reescrita.

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Quem compõe escolhe a data e a hora do sorteio sem conhecer formato (Priority: P1)

Na etapa Classificação, a comissão declara o método comum do sorteio. A extração do concurso não
coincide com nenhum Evento do Cronograma, então ela escolhe "outro instante" e informa a data e a
hora num campo de data e hora, como em qualquer outro campo de data do sistema. Não digita fuso, nem
segundos, nem a letra `T`. Grava, e o Edital passa a declarar o instante no fuso institucional, com o
deslocamento, exatamente como se ela o tivesse digitado certo em RFC 3339.

**Why this priority**: é o achado inteiro. Toda elaboração com sorteio passa por este campo, e o erro
de forma só aparecia ao gravar.

**Independent Test**: num Edital em rascunho, sem Evento de sorteio no Cronograma, declarar o método
comum informando o instante pelo campo de data e hora, gravar e conferir o valor gravado.

**Acceptance Scenarios**:

1. **Given** um Edital em rascunho cujo Cronograma não tem Evento na data da extração, **When** a
   pessoa informa 20/11/2026 às 20:00 no campo "Quando a ocorrência acontece" do método comum e grava,
   **Then** o método declara o instante `2026-11-20T20:00:00-03:00`, sem recusa.
2. **Given** o mesmo Edital, **When** a pessoa informa o instante no método próprio de um marco,
   **Then** o resultado é o mesmo, com o mesmo campo.
3. **Given** a tela aberta, **When** a pessoa olha o campo, **Then** nada nele nem na ajuda que ele
   aponta pede fuso, deslocamento ou formato.

---

### User Story 2 — Reabrir o rascunho mostra o que está gravado, e gravar sem tocar não muda nada (Priority: P1)

A comissão grava o método, sai e volta no dia seguinte. O campo mostra a data e a hora gravadas, no
fuso institucional. Ela muda outro campo da etapa e grava de novo; o instante não foi tocado e
continua o mesmo, até o texto. O mesmo vale para um instante que chegou por outro caminho com
segundos ou com outro deslocamento — pela importação de configuração ou pelo assistente.

**Why this priority**: um campo de data e hora que não sabe mostrar o valor gravado apaga o instante
em silêncio na gravação seguinte, ou o reescreve sem que ninguém tenha mexido. Isso é pior do que o
texto de hoje.

**Independent Test**: gravar instantes com segundos (`…T20:00:30-03:00`) e com outro deslocamento
(`…T21:00:00-02:00`) no rascunho, abrir a etapa, gravar sem tocar no campo e comparar o valor gravado
antes e depois.

**Acceptance Scenarios**:

1. **Given** um método gravado com `2026-11-20T20:00:00-03:00`, **When** a etapa é reaberta, **Then**
   o campo mostra 20/11/2026, 20:00.
2. **Given** um método gravado com `2026-11-20T21:00:00-02:00`, **When** a etapa é reaberta, **Then**
   o campo mostra o mesmo instante no fuso institucional (20/11/2026, 20:00), e **When** a pessoa grava
   sem tocar no campo, **Then** o valor gravado continua `2026-11-20T21:00:00-02:00`.
3. **Given** um método gravado com `2026-11-20T20:00:30-03:00`, **When** a etapa é reaberta e gravada
   sem tocar no campo, **Then** o valor gravado continua com os trinta segundos, e o navegador não
   impede a gravação por causa deles.
4. **Given** um método cujo instante foi escolhido de um Evento do Cronograma, **When** a etapa é
   reaberta, **Then** a escolha do Evento continua marcada e o campo de data e hora fica vazio, como
   hoje (FR-929).

---

### User Story 3 — "Conferir na Caixa" lê o instante que está na tela (Priority: P1)

Antes de gravar, a comissão clica em "Conferir na Caixa" para saber se o concurso informado já foi
realizado e se a data declarada é coerente com ele. A conferência lê o instante que está na tela —
o informado no campo de data e hora ou o do Evento escolhido — e diz a data declarada na mensagem.

**Why this priority**: sem esta história, a troca do campo quebraria a conferência. O valor do campo
de data e hora não traz fuso, e a conferência descarta instante sem fuso — a mensagem perderia a data
declarada justamente quando o campo ficou mais fácil de preencher. E a escolha pelo Evento, hoje, já
não chega à conferência.

**Independent Test**: com a fonte de teste que sabe conferir, clicar em "Conferir na Caixa" (a) com o
instante informado no campo e (b) com um Evento escolhido, e conferir que a mensagem cita a data
declarada nos dois casos.

**Acceptance Scenarios**:

1. **Given** o concurso e o instante informados no campo de data e hora, **When** a pessoa clica em
   "Conferir na Caixa", **Then** a mensagem considera a data informada, no fuso institucional.
2. **Given** o concurso informado e o instante escolhido de um Evento, com o campo de data e hora
   vazio, **When** a pessoa clica em "Conferir na Caixa", **Then** a mensagem considera a data do
   Evento.
3. **Given** os dois preenchidos, **When** a pessoa confere, **Then** vale o informado no campo, como
   na gravação (FR-929).

---

### User Story 4 — A recusa diz o campo e o que fazer (Priority: P2)

Quando a gravação recusa o instante — porque o método foi declarado sem ele, por exemplo —, a
mensagem nomeia o campo como a tela o nomeia, "Quando a ocorrência acontece", e diz o que fazer:
informar a data e a hora da extração ou escolher o Evento do Cronograma. Não cita `occurrenceAt`, nem
RFC 3339, nem deslocamento de fuso.

**Why this priority**: com o campo de data e hora, a recusa de forma quase deixa de acontecer pela
tela. A de ausência continua, e é a mesma pessoa que a lê.

**Independent Test**: declarar o método comum com o concurso e sem instante, gravar e ler a recusa.

**Acceptance Scenarios**:

1. **Given** o método declarado com o concurso e sem instante, **When** a pessoa grava, **Then** a
   recusa nomeia "Quando a ocorrência acontece" e diz o que fazer, sem identificador técnico nem nome
   de formato.
2. **Given** um instante ilegível que chegou ao formulário por fora da tela, **When** a gravação o
   recusa, **Then** a recusa é a mesma frase de campo e de conduta, e não a do formato.

---

### Edge Cases

- **Método que espera a extração** (`116`, FR-3716): concurso e instante vazios continuam válidos no
  rascunho reaproveitado; o campo de data e hora vazio não é recusado por si (FR-10505).
- **Valor gravado com segundos diferentes de zero**: aparece no campo sem impedir a gravação, e gravar
  sem tocar o preserva (FR-10503, FR-10504).
- **Valor gravado com outro deslocamento**: aparece convertido ao fuso institucional, e gravar sem
  tocar preserva o texto gravado (FR-10503, FR-10504).
- **Valor gravado que não é instante legível**: a gravação não o admite por nenhum caminho; se
  existisse, o campo apareceria vazio e a gravação seguinte o recusaria como ausente (FR-10506).
- **Evento escolhido e campo preenchido**: vale o campo, como hoje (FR-929), na gravação e na
  conferência (FR-10507).
- **Tela somente leitura** (Edital fora da elaboração, ou pessoa sem permissão de compor): o campo
  aparece desabilitado, com o valor gravado, como os demais (FR-10508).
- **Horário de verão**: o fuso institucional é o de `America/Sao_Paulo`; um instante informado num
  período com outra regra de deslocamento grava o deslocamento que a zona dá naquele dia, e não um
  fixo (FR-10502).

## Requirements *(mandatory)*

### Functional Requirements

#### A. O campo

- **FR-10500**: Na composição, o instante digitado de "Quando a ocorrência acontece" — no método comum
  e no método próprio de cada marco — MUST ser informado num campo de data e hora, com data e hora até
  o minuto, e não em texto livre.
- **FR-10501**: Nenhum texto visível nem descrição acessível do campo MUST pedir fuso, deslocamento,
  segundos ou formato. A ajuda MUST continuar dizendo para que o instante serve (separar "ainda não
  publicou" de "não publicará").
- **FR-10502**: O instante informado MUST ser gravado no fuso institucional, com o deslocamento que a
  zona institucional dá naquela data, na mesma forma que o método grava hoje — a mesma que a escolha
  de um Evento do Cronograma grava (FR-929).

#### B. O que já está gravado

- **FR-10503**: Ao abrir a etapa, o campo MUST mostrar o instante gravado convertido ao fuso
  institucional, quando ele não vier de um Evento do Cronograma oferecido (nesse caso, como hoje, a
  escolha fica marcada e o campo vazio).
- **FR-10504**: Gravar a etapa sem alterar o instante mostrado MUST preservar o valor gravado tal como
  estava, inclusive segundos e deslocamento; um valor gravado com segundos MUST NOT impedir a
  gravação.
- **FR-10505**: O campo vazio MUST continuar significando "não declarado", com as consequências de
  hoje: válido no método que espera a extração (FR-3716), recusado no método que declara o concurso.
- **FR-10506**: Um valor gravado que o campo não consegue mostrar MUST NOT ser regravado em silêncio:
  o campo aparece vazio e, com o concurso declarado, a gravação MUST recusar o instante como ausente,
  com a frase da FR-10509.

#### C. A escolha pelo Evento e a conferência

- **FR-10507**: "Conferir na Caixa" MUST considerar o instante efetivo da tela: o informado no campo
  de data e hora, no fuso institucional, ou, com o campo vazio, o do Evento escolhido.
- **FR-10508**: A escolha entre os Eventos do Cronograma (FR-929) MUST continuar disponível, antes do
  campo, e com a mesma precedência: o informado vale sobre o escolhido. Na tela somente leitura, o
  campo MUST aparecer desabilitado, com o valor gravado.

#### D. As recusas

- **FR-10509**: Toda recusa sobre o instante que a composição mostra — ausente, ilegível ou sem fuso —
  MUST nomear o campo como a tela o nomeia ("Quando a ocorrência acontece") e dizer o que fazer
  (informar a data e a hora da extração, ou escolher o Evento do Cronograma), sem citar o
  identificador técnico do campo, o nome do formato ou o deslocamento de fuso.
- **FR-10510**: A validação de domínio do instante MUST continuar a mesma — legível e com fuso — para
  todo caminho que grava o método, inclusive os que não passam por esta tela.

### Requisitos de experiência

- **UX-2200**: O campo MUST ter a mesma aparência, largura e comportamento dos campos de data e hora
  do Cronograma na mesma composição, e caber sem rolagem horizontal a 375 px e a 1280 px, ao lado da
  escolha do Evento quando ela existe.
- **UX-2201**: A primeira opção da escolha do Evento MUST deixar de dizer "digitado ao lado" e passar
  a dizer que o instante é informado no campo abaixo dela, num texto que caiba inteiro na largura da
  escolha a 375 px e a 1280 px.
- **UX-2202**: O campo MUST continuar com rótulo associado, ajuda acessível e, na recusa, a marcação
  de inválido e a mensagem ligada a ele, como os demais campos da etapa.

### Key Entities

Nenhuma entidade nova, nenhuma tabela, nenhuma migration. O campo lê e grava o instante do método do
sorteio que já existe no conteúdo do Edital (`drawMethod/occurrenceAt` do método comum e de cada
marco).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-4300**: Uma pessoa que compõe o método do sorteio informa o instante da extração sem digitar
  nenhum caractere de formato (`T`, `:` dos segundos, sinal ou deslocamento de fuso) — conferível no
  roteiro do teste operacional, no ponto em que o P8 foi registrado.
- **SC-4301**: Zero recusas de forma do instante ao gravar pela tela, nos casos de aceitação das
  histórias 1 e 2.
- **SC-4302**: Para os três valores de referência — `…T20:00:00-03:00`, `…T20:00:30-03:00` e
  `…T21:00:00-02:00` —, abrir e gravar a etapa sem tocar no campo deixa o valor gravado idêntico,
  caractere por caractere.
- **SC-4303**: "Conferir na Caixa" cita a data declarada em 100% dos casos em que há instante na tela,
  informado ou escolhido.
- **SC-4304**: Nenhuma mensagem que a composição mostra sobre o instante contém `occurrenceAt`,
  `RFC 3339` ou um deslocamento de fuso.
- **SC-4305**: O Edital publicado e o PDF de um Edital composto pelo campo novo são idênticos aos de um
  Edital composto digitando o mesmo instante em RFC 3339 hoje.

## Assumptions

- O fuso institucional é o que o sistema já usa para os Eventos do Cronograma e para a Retificação
  (`America/Sao_Paulo`); nenhuma unidade compõe em outro fuso.
- Precisão de minuto basta para quem digita: a extração da Loteria Federal tem dia, e a Caixa publica
  só a data; a fonte de demonstração também não depende de segundos. Segundos que já estão gravados
  são preservados, e não apagados.
- **Aviso de dia de extração** (fora do escopo): a Loteria Federal extrai em dias fixos da semana, e a
  tela poderia avisar quando o dia informado não é um deles. É regra nova sobre o calendário de uma
  fonte e depende de decisão do usuário; se aceita, é spec própria.
- A importação de configuração e o assistente continuam recebendo o instante em RFC 3339 com fuso,
  porque é o formato do conteúdo, e não da tela.

## Decisões

### D-001 — Preservar o gravado quando a pessoa não muda o instante

O campo de data e hora tem precisão de minuto e não carrega deslocamento. Reconstruir o valor a cada
gravação reescreveria `…T21:00:00-02:00` como `…T20:00:00-03:00` e apagaria os segundos de
`…T20:00:30-03:00`: o mesmo instante, ou quase, com outro texto, alterado sem que ninguém o tocasse.
A Retificação já paga esse preço e o resolve comparando ao minuto (o anterior e o novo, no mesmo
minuto, não são alteração). A composição adota a mesma regra: instante mostrado e não alterado
preserva o gravado. A alternativa — normalizar tudo ao fuso institucional na primeira gravação — é
mais simples e muda conteúdo do rascunho em silêncio.

### D-002 — A recusa muda na composição, e a validação de domínio não

A validação de domínio (legível e com fuso) protege todos os caminhos, inclusive os que não passam
pela tela; ela fica. O que muda é a frase que a composição mostra sobre o instante. Se o plano
concluir que a frase de domínio pode ser reescrita para todos sem prejuízo aos outros caminhos, a
mudança é do plano; o requisito é só o que a tela mostra (FR-10509).

### D-003 — A conferência entra no escopo

Trocar o campo sem tocar na conferência a quebraria: a conferência descarta instante sem fuso, e o
valor do campo de data e hora não o tem. A falha da escolha pelo Evento — que já não chega à
conferência hoje — é do mesmo botão e se corrige pelo mesmo requisito (FR-10507); deixá-la de fora
seria entregar a conferência certa para um caminho e errada para o outro.
