# Feature Specification: Comunicação e atendimento da convocação, declarados no Edital

**Feature Branch**: a criar na implementação, a partir da `main` com as Entregas A2, B e C da `214`

**Created**: 2026-12-23

**Status**: Especificada, planejada, analisada e **aprovada pelo usuário** em 23/12/2026. **Implementada** no mesmo dia, sobre as Entregas
A2, B e C da `214`; espera o merge. Os desvios do desenho estão na [verificação](verificacao.md).

**Input**: decisões e diretrizes do usuário de 23/12/2026 sobre o
[estudo do próximo passo do convocado](../../doc/estudo-proximo-passo-do-convocado-2026-12-23.md).

> **Era a `216`.** Outra feature, a do quadro do atendimento, chegou antes ao GitHub com esse número, e esta passou a `217` em
> 23/12/2026. Os identificadores não mudaram.
>
> **Faixa de identificadores.** Esta spec abre em **FR-12000**, **SC-5800** e **UX-3600**, a centena seguinte à da
> `215`. Decisão de outra feature é citada pelo assunto e pela feature.

## Por que esta feature existe

**O Edital manda uma coisa, e o GPS exige outra.** O modelo de chamada pública manda entregar os documentos
pessoalmente. O GPS pede os mesmos 11 documentos como arquivo, imprime no próprio Edital que eles *"são apresentados na
área do candidato"* e não deixa aceitar quem os entregou no balcão.

A causa é uma só: **o sistema não distingue convocar de atender à convocação**, e trata todo documento exigido como
documento a enviar. Falta também o outro lado: em nove dos Editais lidos, a pessoa convocada não precisa fazer nada, e
não há como dizer isso.

| Pergunta | Quem responde hoje | Com esta spec |
|---|---|---|
| Como a convocação é comunicada? | o Edital, por Perfil | igual |
| Onde ela é publicada? | quem convoca, no primeiro ato (`215`) | o Edital |
| **Como a pessoa convocada atende?** | ninguém; o GPS supõe envio pelo portal | **o Edital**, com complemento no ato |

### O que o usuário decidiu (23/12/2026)

1. **O atendimento é definido no Edital e herdado no ato.** A comissão complementa o que é operacional, sem repetir a
   configuração nem contrariar o publicado.
2. **Os documentos continuam no Edital.** Exigir um documento não é exigir que ele seja enviado pelo GPS.
3. **O registro do recebimento presencial é opcional e simples**, e reaproveita o que existe.
4. **Comunicação e atendimento saem na mesma spec**, como conceitos independentes.
5. **"Nenhuma ação" é situação legítima e configurável.**
6. **Convocação atendida não é vaga ocupada nem matrícula.**
7. **Edital publicado não muda em silêncio.** Os seis modelos ganham versão nova.

### O que os Editais reais mostram

Foram lidos os 21 Editais legíveis da amostra, além dos seis modelos ([levantamento](research.md#d-003--cinco-respostas-tiradas-dos-editais)):

| O que o Edital pede a quem é convocado | Editais |
|---|---|
| Nada: valem os documentos da inscrição | 9 |
| Ficha, termo ou orientação que chega na convocação | 5 |
| Entrega pessoal | 2 |
| Outro sistema (gov.br) | 1, de outro instituto |
| Não dizem, ou remetem a outro documento | 4 |

**Procedimentos combinados existem, de um tipo só:** um documento pelo GPS e uma orientação da comissão. Nenhum Edital
divide a lista de documentos entre portal e balcão.

### O que fica fora

- **O bloco "Seu próximo passo", o e-mail e a orientação escrita no ato**: são das Entregas A2, B e C da `214`, que vêm
  antes. Esta spec lhes dá a fonte que falta.
- **Dividir a lista de documentos entre portal e entrega pessoal** no mesmo Perfil: nenhum Edital pede.
- **Recebimento por lote ou por outro canal**: só o presencial, uma pessoa por vez.
- **Agendamento de horário para entrega**: é da agenda da Etapa (`167`).
- **Dois sites oficiais ao mesmo tempo**: ver *Perguntas abertas*.
- **O arquivo da importação estruturada**: ele já não traz a convocação, e continua assim.

---

## Clarifications

### Session 2026-12-23

Respondidas pelo usuário: as sete decisões acima.

Resolvidas pela investigação:

- Q: O atendimento é por Perfil ou por documento? → A: **Por Perfil**, declarado uma vez para todos. Nenhum Edital da
  amostra divide a lista.
- Q: A comissão pode mudar a forma no ato? → A: **Não**, quando o Edital a declara. Mudar é Retificação.
- Q: E no Edital publicado que não declara? → A: **Os documentos continuam pelo GPS**, porque o documento oficial dele
  diz que são apresentados na área do candidato. A comissão só orienta o que está fora disso.
- Q: O Evento do Cronograma vale para todas as chamadas? → A: **O local, sim; o período, só quando o prazo da convocação
  vem daquele Evento.** A chamada de suplentes acontece depois dele.
- Q: "Nada a fazer" vale para quem é chamado a regularizar? → A: **Não.** Essa pessoa tem algo a corrigir, e a comissão
  diz o quê.
- Q: "Nada a fazer" admite não atendimento? → A: **Não.** Não há o que deixar de atender.
- Q: O registro do recebimento é condição do aceite? → A: **Não.**
- Q: Quem registra o recebimento? → A: **Quem já confere documentos da convocação.** A alocação à conferência que existe
  alcança a secretaria sem lhe dar outros poderes.

---

## User Scenarios & Testing *(mandatory)*

### User Story 1 - O Edital manda entregar pessoalmente, e o GPS obedece (Priority: P1)

Quem elabora escolhe *"Pessoalmente"* e aponta o Evento *"Período para entrega de documentos"*. O Edital publicado diz
isso. Convocada, Lia lê *"Entregar os documentos pessoalmente"*, com endereço, período e a lista do que levar. Não há
campo de envio. Ela entrega tudo no balcão, e a comissão registra o aceite.

**Why this priority**: é a contradição entre norma e sistema. Hoje quem cumpre o Edital não pode ser aceito.

**Independent Test**: derivar o Edital do modelo de chamada pública, publicar, convocar, abrir a página e aceitar sem
nenhum arquivo.

**Acceptance Scenarios**:

1. **Given** *"Pessoalmente"* com Evento, **When** o Edital é publicado, **Then** o documento diz que a entrega é
   pessoal, no local e no período daquele Evento, e não diz que os documentos vão pela área do candidato.
2. **Given** a convocação desse Edital, **When** a pessoa abre a página, **Then** o próximo passo é entregar
   pessoalmente, com onde, quando e a lista do que levar, e nenhum documento tem campo de envio.
3. **Given** uma requisição antiga de envio, **When** ela chega, **Then** é recusada, com a explicação.
4. **Given** que ninguém registrou recebimento, **When** a comissão registra o aceite, **Then** ele é aceito.
5. **Given** o prazo vencido, **When** a comissão abre o lote do não atendimento, **Then** a pessoa não está nele.

---

### User Story 2 - Quem não precisa fazer nada fica sabendo (Priority: P1)

O Edital da pós-graduação usa na matrícula os documentos da inscrição. Quem elabora escolhe *"Nada a fazer"*. Convocado,
Rui lê *"Você não precisa fazer nada"*, por quê, e o que vem depois. Nada na página fala em perder a vaga por não atender.

**Why this priority**: é o caso mais comum da amostra, e hoje a página cobra uma providência que não existe.

**Independent Test**: publicar com *"Nada a fazer"*, convocar, ler a página e tentar registrar não atendimento.

**Acceptance Scenarios**:

1. **Given** *"Nada a fazer"*, **When** a pessoa abre a página, **Then** o título diz que ela não precisa fazer nada, e
   não há ação principal nem consequência de não atender.
2. **Given** a mesma convocação, **When** ela lê o e-mail e o acompanhamento, **Then** os dois dizem o mesmo.
3. **Given** o prazo vencido, **When** a comissão tenta o não atendimento, **Then** ele é recusado, e o lote não a traz.
4. **Given** uma chamada para regularizar nesse Edital, **When** a comissão convoca, **Then** precisa dizer o que a
   pessoa deve fazer, e a página não diz *"nada a fazer"*.

---

### User Story 3 - Quem elabora declara uma vez e vê o resultado (Priority: P1)

Na etapa Perfis, junto de *"Como a convocação é comunicada"*, a elaboradora responde onde ela é publicada e como a pessoa
atende. Aplica aos sete Perfis de uma vez. Ao lado, lê a frase que a pessoa convocada vai ler.

**Why this priority**: sem a declaração, nada do resto acontece.

**Independent Test**: num Edital de sete Perfis, declarar uma vez, ler a prévia e a Revisão, e publicar.

**Acceptance Scenarios**:

1. **Given** vários Perfis, **When** ela responde no bloco comum, **Then** confere o alcance e aplica a todos.
2. **Given** um Perfil que convoca sem a resposta, **When** ela tenta publicar, **Then** é impedida, com o Perfil e o
   lugar de responder.
3. **Given** a resposta dada, **When** ela abre a Revisão, **Then** lê o que a pessoa lerá, ao lado do texto das seções
   de convocação e de matrícula.

---

### User Story 4 - A contradição é barrada antes de publicar (Priority: P1)

A elaboradora marca *"Nada a fazer"*, mas deixou dois documentos pedidos na convocação. A conferência diz qual é a
contradição e as duas saídas.

**Why this priority**: publicada, a contradição só sai por Retificação.

**Independent Test**: montar cada par contraditório e tentar publicar.

**Acceptance Scenarios**:

1. **Given** *"Nada a fazer"* e documento ou Requerimento pedido na convocação, **When** ela confere, **Then** é
   impedida, com os nomes.
2. **Given** *"Pelo GPS"* e nada pedido na convocação, **When** ela confere, **Then** é impedida.
3. **Given** *"Pessoalmente"* sem Evento ou com Evento sem local, **When** ela confere, **Then** é avisada de que a
   comissão terá de informar o local a cada convocação, e pode publicar.
4. **Given** um Evento apontado e depois cancelado ou excluído, **When** ela confere, **Then** é impedida.

---

### User Story 5 - A comissão herda, e só completa (Priority: P2)

Ao convocar, a presidência vê *"Entrega pessoal, definida no Edital"*, com local e lista. Acrescenta o horário do balcão.
Para os suplentes, um mês depois, informa a partir de quando. Nunca responde de novo como a pessoa atende.

**Why this priority**: evita repetir e evita contrariar o publicado.

**Independent Test**: convocar titulares e depois suplentes no mesmo Edital e contar o que foi digitado.

**Acceptance Scenarios**:

1. **Given** a forma declarada no Edital, **When** a conferência abre, **Then** ela aparece como definida, com a origem,
   sem campo para mudar.
2. **Given** o prazo vindo do Evento apontado, **When** ela confere, **Then** local e início já estão ditos.
3. **Given** suplentes com outro prazo, **When** ela confere, **Then** o local continua o do Edital, o período do Evento
   não aparece, e ela pode informar o início.
4. **Given** *"A comissão diz em cada convocação"*, **When** ela não diz o que fazer, **Then** a confirmação é recusada
   no campo.
5. **Given** o lugar da publicação declarado, **When** ela confere, **Then** ele aparece definido no Edital, sem pergunta
   e sem pedir o item.

---

### User Story 6 - Quem entregou no balcão tem confirmação, se a comissão quiser (Priority: P3)

A secretaria confere os documentos de Lia e registra num gesto só que recebeu tudo. Lia passa a ler que os documentos
foram recebidos. No caso de Davi, faltou o histórico: a secretaria desmarca o item e escreve o motivo, e Davi lê o que
falta levar.

**Why this priority**: responde *"como sei que terminei?"*, mas a jornada funciona sem isso.

**Independent Test**: registrar recebimento completo, parcial e nenhum, e ler a página e a gestão nos três.

**Acceptance Scenarios**:

1. **Given** uma convocação de entrega pessoal, **When** a secretaria confirma o recebimento de tudo, **Then** cada item
   fica recebido e conferido, com autor e data, sem arquivo.
2. **Given** um item desmarcado, **When** ela confirma, **Then** o motivo é obrigatório, e a pessoa o lê como o que falta
   levar.
3. **Given** nenhum registro, **When** se olham providências, aceite e página, **Then** nada cobra o registro.
4. **Given** o recebimento registrado, **When** alguém tenta o não atendimento, **Then** é recusado.
5. **Given** o recebimento registrado, **When** se leem ocupação e resultado, **Then** nada mudou.

---

### User Story 7 - Os Editais novos já nascem certos (Priority: P2)

Quem cria um Edital de um modelo do GPS recebe comunicação, lugar e atendimento já respondidos, coerentes com o texto.

**Why this priority**: é por onde a maioria começa.

**Independent Test**: derivar os seis, publicar, convocar e comparar a página com o que o texto diz.

**Acceptance Scenarios**:

1. **Given** cada modelo na versão nova, **When** é aplicado, **Then** traz as três respostas e publica sem impedimento
   desta spec.
2. **Given** um Edital derivado da versão anterior, **When** se consulta, **Then** nada nele mudou.
3. **Given** a versão nova, **When** é lançada, **Then** tem a revisão de domínio registrada por uma pessoa.

---

### User Story 8 - O que já foi publicado continua como está (Priority: P1)

Um Edital publicado antes desta feature continua pedindo os documentos pelo GPS, com o mesmo documento oficial. Quem
quiser a entrega pessoal retifica, e as convocações seguintes obedecem à Retificação.

**Why this priority**: é a garantia de não reinterpretar norma publicada.

**Independent Test**: comparar página, documento e conferência de um Edital anterior, antes e depois; retificar e convocar
de novo.

**Acceptance Scenarios**:

1. **Given** um Edital sem as respostas novas, **When** se abre qualquer tela dele, **Then** o comportamento é o de antes.
2. **Given** esse Edital, **When** a comissão convoca, **Then** a tela não oferece trocar o envio por entrega pessoal, e
   diz que isso se faz por Retificação.
3. **Given** a Retificação que declara *"Pessoalmente"*, **When** ela vigora, **Then** as convocações feitas antes não
   mudam, e as novas são de entrega pessoal.

---

### Edge Cases

- **Entrega pessoal e Requerimento de Matrícula do GPS.** Valem os dois: o Requerimento é preenchido no portal, e os
  documentos, levados. O GPS vem primeiro na página.
- **Documento pedido só se for o caso.** Vai para *"Só se for o seu caso"*. Sem nenhum incondicional, o título diz que é
  se for o caso, e a página diz o que faz quem não está nele.
- **Todos os documentos condicionais, pelo GPS.** *"Pelo GPS"* é resposta válida: há o que pedir.
- **Documento só opcional pedido na convocação e "Nada a fazer".** Impedido também: a página diria que não há nada e
  mostraria um pedido.
- **Documento aproveitado da inscrição, na entrega pessoal.** Aparece como já recebido na inscrição, e não na lista do
  que levar.
- **Evento com local abreviado** (*"SA"*, no 72/2026). A prévia o mostra como a pessoa o lerá. O sistema não corrige.
- **Evento retificado depois da convocação.** A convocação feita mostra o que mostrou. A comissão é avisada, e corrige se
  quiser.
- **Forma retificada depois da convocação.** Não alcança a chamada feita, nem a correção dela.
- **Perfis com respostas diferentes no mesmo Edital.** Cada pessoa vê a do seu Perfil.
- **Perfil que não corta.** Não convoca, e nada lhe é perguntado como obrigatório.
- **Lugar da publicação num Edital só por mensagem individual.** Não é perguntado.
- **Edital que publica fora do GPS.** A convocação espera o registro, como hoje, e o lugar já vem dito.
- **Recebimento registrado depois do prazo.** Pode, até o desfecho: a entrega foi no prazo, e o registro atrasou.
- **Prazo que já terminou, em "Nada a fazer".** O título não muda: não havia prazo a cumprir.
- **Recebimento parcial e aceite.** O item registrado como pendente impede o aceite, como hoje.
- **Conferência pessoal de quem foi convocado pelo GPS.** Não existe: ali o documento é o arquivo.
- **Conjunto documental para a formalização** (`117`). O item recebido pessoalmente aparece sem arquivo, com quem recebeu
  e quando; o não registrado aparece como de entrega pessoal.
- **Aviso de pendência** (`134`) na entrega pessoal. Diz o que falta levar, e não manda enviar pelo portal.
- **Convocação feita fora do sistema e registrada depois** (`184`). Segue a versão que ela cita.
- **Rascunho aberto antes desta feature.** As perguntas aparecem sem resposta, e a conferência as cobra.
- **Edital importado de arquivo.** Idem: a importação não traz a convocação.

---

## Requirements *(mandatory)*

### A. Três declarações independentes

- **FR-12000**: O Edital MUST poder declarar três coisas distintas: **como** a convocação é comunicada e **como a pessoa
  convocada atende**, por Perfil; e **onde** a convocação é publicada, por Edital. Nenhuma MUST ser deduzida de outra.
- **FR-12001**: Nenhuma das três MUST ser deduzida ou sugerida a partir do texto do Edital, por busca de palavra ou por
  modelo de linguagem.
- **FR-12002**: O atendimento MUST ter exatamente estas respostas, além de *não declarado*:

  | Resposta | O que quer dizer |
  |---|---|
  | **Pelo GPS** | envia os documentos e preenche o Requerimento pedidos na convocação, no portal |
  | **Pessoalmente** | leva os documentos pedidos na convocação ao local; não os envia pelo portal |
  | **Por outro canal** | faz o que se pede em outro sistema ou por e-mail; não envia os documentos pelo portal |
  | **Nada a fazer** | nenhuma providência: valem os documentos da inscrição |
  | **A comissão diz em cada convocação** | o ato diz o que fazer; documento pedido na convocação, se houver, é pelo GPS |

- **FR-12003**: *"Nada a fazer"* MUST ser resposta explícita. MUST NOT ser valor inicial, sugestão nem consequência da
  falta de documentos.
- **FR-12004**: Nas respostas *Pessoalmente* e *Por outro canal*, MUST ser possível apontar **um** Evento do Cronograma. O
  local e o período MUST ser lidos dele, sem cópia. O apontamento MAY ficar vazio.
- **FR-12005**: O Requerimento de Matrícula do GPS pedido na convocação MUST continuar sendo pelo portal em qualquer
  resposta que não seja *Nada a fazer*.
- **FR-12006**: O lugar da publicação MUST ter duas respostas: na página desta seleção, no GPS; ou em outro endereço
  oficial, que MUST ser informado. MUST ser perguntado só quando algum Perfil comunica por publicação.
- **FR-12007**: Com mais de um Perfil, o atendimento MUST poder ser declarado uma vez e aplicado a todos, com a
  conferência do alcance que a forma de comunicar já tem.
- **FR-12008**: A elaboração e a Revisão MUST mostrar o que a pessoa convocada lerá, derivado das respostas. Na Revisão,
  MUST ficar ao lado do texto das seções de convocação e de matrícula, para que uma pessoa confira a coerência.

### B. O que a conferência do Edital impede

- **FR-12010**: Na publicação, Perfil que convoca sem resposta de atendimento MUST ser impeditivo.
- **FR-12011**: Na publicação, Edital com Perfil que convoca por publicação e sem lugar declarado MUST ser impeditivo.
- **FR-12012**: *Pelo GPS* sem documento aplicável ao Perfil nem Requerimento pedidos na convocação MUST ser impeditivo.
- **FR-12013**: *Nada a fazer* com documento aplicável ao Perfil, mesmo condicional ou opcional, ou com Requerimento,
  pedidos na convocação, MUST ser impeditivo, com os nomes deles.
- **FR-12014**: Evento apontado que não existe ou está cancelado MUST ser impeditivo. *Pessoalmente* sem Evento, ou com
  Evento sem local, MUST ser aviso.
- **FR-12015**: Na Retificação, a FR-12012, a FR-12013 e a FR-12014 MUST valer para o que ela resulta. A falta das
  respostas em Edital que nunca as teve MUST NOT impedir Retificação.
- **FR-12016**: Cada recusa MUST nomear o Perfil, dizer a contradição e as saídas, e levar ao lugar de responder.
- **FR-12017**: Essas regras MUST ser verificadas no domínio. O formulário MAY antecipá-las.

### C. O que o Edital publicado diz

- **FR-12020**: O documento oficial MUST dizer o lugar da publicação e como a pessoa atende, na seção da convocação, por
  Perfil quando variar. Com Evento, MUST citá-lo pelo nome.
- **FR-12021**: A frase que apresenta os documentos pedidos na convocação MUST acompanhar a resposta: na área do
  candidato; pessoalmente; ou pelo canal que o Edital indica.
- **FR-12022**: Edital sem as respostas MUST produzir o mesmo documento de hoje, byte a byte.
- **FR-12023**: As três respostas MUST ser retificáveis. A Retificação MUST NOT alcançar chamada já feita.
- **FR-12024**: Conteúdo publicado antes MUST ser lido como *não declarado*, e MUST NOT ser completado por conversão.
- **FR-12025**: As respostas às dúvidas geradas do Edital (`071`, `074`) MUST usar as declarações, e MUST dizer que o
  Edital não declara, quando for o caso.

### D. O ato de convocar

- **FR-12030**: A conferência MUST mostrar a forma de atender como definida no Edital, com a origem, e MUST NOT oferecer
  mudá-la. MUST dizer que mudar é Retificação.
- **FR-12031**: A comissão MAY complementar com os campos da orientação da `214`: horário, o que levar além da lista e
  outras instruções. O complemento MUST NOT substituir local, lista nem forma vindos do Edital. Em *Nada a fazer*, MUST
  NOT haver complemento.
- **FR-12032**: O local do Evento apontado MUST vir dito e sem edição. Sem Evento ou sem local, MUST ser pedido no ato, e
  a falta MUST ser avisada, sem impedir.
- **FR-12033**: O período do Evento apontado MUST ser mostrado só quando o vencimento da convocação vier dele. Com outro
  vencimento, a comissão MAY informar o início.
- **FR-12034**: Em *A comissão diz em cada convocação*, dizer o que fazer MUST ser obrigatório, no ato e na correção.
- **FR-12035**: Na chamada para regularizar, *Nada a fazer* MUST NOT ser herdado, e dizer o que fazer MUST ser
  obrigatório. As outras respostas são herdadas.
- **FR-12036**: Em Edital que não declara, MUST valer a Entrega C da `214`. Documento pedido na convocação MUST continuar
  sendo pelo GPS, e o ato MUST NOT poder torná-lo de entrega pessoal nem dizer *nada a fazer* havendo o que enviar.
- **FR-12037**: A forma de atender de uma chamada MUST ser a da versão que a primeira convocação dela citou, inclusive
  nas correções. O local e o período MUST ser os da versão que a convocação vigente citou.
- **FR-12038**: Mudando, por Retificação, o Evento apontado, a tela da convocação MUST avisar quais chamadas em aberto mostram
  o local ou o período anterior, com o caminho para corrigir cada uma. Mudando a forma, MUST avisar que as chamadas em aberto
  seguem a anterior até o desfecho. MUST NOT corrigir sozinha.
- **FR-12039**: Com o lugar da publicação declarado, a conferência, a correção e a página de publicação MUST lê-lo do
  Edital, sem pergunta e sem pedir o item, e MUST gravar no ato a declaração, com seção e versão. Cumpre a FR-11914 da
  `215`.
- **FR-12040**: A conferência MUST mostrar o texto que a pessoa lerá, com o que veio do Edital e o que foi acrescentado
  distinguidos.

### E. Exigir não é receber arquivo

- **FR-12050**: A lista de documentos da chamada MUST ser gravada do mesmo modo em qualquer forma de atender: ela diz o
  que o Edital exige.
- **FR-12051**: Em *Pessoalmente* e *Por outro canal*, o portal MUST NOT oferecer envio, contar documento como pendência
  de envio nem mostrar limite ou formato de arquivo. O comando MUST recusar envio.
- **FR-12052**: Nessas formas, a página MUST mostrar a lista inteira, com a instrução publicada, separando o que é de
  todas as pessoas do que é *só se for o seu caso*. O aproveitado da inscrição MUST aparecer como já recebido.
- **FR-12053**: Nessas formas, aceite e regularização MUST NOT depender de documento conferido. Item registrado como
  pendente MUST continuar impedindo.
- **FR-12054**: Nessas formas e sem nenhum registro, a resposta MUST ser lida como *não dá para saber*: fora do lote do
  não atendimento; um a um, só com a declaração de que os outros canais foram verificados.
- **FR-12055**: Em *Nada a fazer*, o não atendimento MUST ser recusado, em lote e um a um.
- **FR-12056**: Em *Pelo GPS*, em *A comissão diz* e em Edital que não declara, envio, conferência e aceite MUST
  continuar como hoje.
- **FR-12058**: Documento aproveitado da inscrição tem arquivo: em qualquer forma, MUST continuar podendo ser conferido, e
  a espera por essa conferência MUST continuar sendo lida como *à espera da comissão*.
- **FR-12057**: Todo leitor da lista da chamada MUST respeitar a forma: gestão, providências, aviso de pendência
  e conjunto documental. Nenhum MUST dizer *"falta enviar"* do que se entrega pessoalmente.

### F. O recebimento presencial, opcional

- **FR-12060**: Em *Pessoalmente*, quem pode conferir documentos da convocação MAY registrar o recebimento de uma pessoa
  num gesto só: tudo, ou tudo menos os itens que apontar, cada um com motivo. Condicional que não for marcado como recebido MUST
  ficar sem registro, sem motivo.
- **FR-12061**: O registro MUST NOT ser cobrado: nenhuma providência, aviso, impedimento nem cor de pendência por ele
  faltar. *Revista em 29/12/2026 pela `242`: menos o do requerimento assinado pelo responsável, que segura o aceite e que se
  registra também em* Por outro canal.
- **FR-12062**: MUST ser gravado como conferência de cada item, sem arquivo, marcada como recebimento pessoal, com autor,
  data e trilha. MUST NOT existir nas outras formas.
- **FR-12063**: Corrigir MUST ser novo registro, com motivo, como nas conferências de hoje.
- **FR-12064**: MUST ser possível até o desfecho, mesmo depois do vencimento. MUST NOT mudar prazo, vencimento, ocupação
  nem desfecho.
- **FR-12065**: Com recebimento sem pendência, a página MUST dizer que os documentos foram recebidos e quando foi
  registrado, e *"sua parte"* fica feita. Com pendência, MUST dizer o que falta levar e por quê.
- **FR-12067**: O motivo do que faltou MUST ser visto só pela própria pessoa e por quem pode conferir. MUST NOT ir ao e-mail,
  à relação publicada nem à trilha, e o formulário MUST avisar que a pessoa o lerá.
- **FR-12066**: Havendo registro, a resposta MUST ser lida como dada, e o não atendimento MUST ser recusado.

### G. Um próximo passo, dito igual em todo lugar

- **FR-12070**: O próximo passo MUST sair da primeira fonte que responder: o que está pendente no GPS; o que o Edital
  declara; o que a comissão disse no ato; ou nenhuma, e então a página diz com quem falar. Havendo GPS e outra, MUST
  mostrar as duas, o GPS primeiro.
- **FR-12071**: Página, acompanhamento, *"Minhas inscrições"*, e-mail, relação publicada e o PDF dela MUST ler a mesma
  derivação, e MUST NOT ter redação própria da forma de atender.
- **FR-12072**: Em *Nada a fazer*, MUST ser dito que não é preciso fazer nada, por quê, e o que vem depois. MUST NOT haver
  ação principal, consequência de não atender nem prazo em destaque, e o fim do prazo MUST NOT mudar o título. No e-mail, o
  prazo MAY aparecer nos dados da convocação, e MUST NOT ir ao assunto.
- **FR-12075**: Na entrega pessoal sem horário informado, a página, o e-mail e a relação MUST mandar conferir o horário de
  atendimento antes de ir. O sistema MUST NOT apresentar início e fim do período como horário diário.
- **FR-12073**: Nenhuma tela MUST usar *atendida*, *recebido* ou *feito* como sinônimo de vaga ocupada ou de matrícula. A
  página MUST continuar dizendo que o resultado é registrado depois.
- **FR-12074**: A relação publicada MUST guardar, congelado, o texto de como atender que mostrou.

### H. Os modelos e os dados de demonstração

- **FR-12080**: Os seis modelos do GPS MUST ganhar versão nova com as três respostas, conforme o
  [mapa dos modelos](contracts/modelos.md). Versão lançada MUST NOT ser alterada.
- **FR-12081**: Cada versão nova MUST ter revisão de domínio registrada por uma pessoa antes de ser oferecida. Mudança de
  texto normativo MUST ser mostrada a ela, com o antes e o depois.
- **FR-12082**: Os cenários de treinamento e a demonstração MUST declarar as três respostas, com ao menos um cenário de
  entrega pessoal e um de *nada a fazer*.

### I. O que não muda

- **FR-12090**: Esta feature MUST NOT mudar de onde o prazo corre, o vencimento, a ordem, a ocupação, os desfechos, a
  renúncia nem quem pratica cada ato, salvo a FR-12053 e a FR-12055.
- **FR-12091**: MUST NOT haver permissão, papel nem chave de configuração novos.
- **FR-12092**: Nenhuma convocação, publicação ou conferência gravada MUST ser alterada.

### Diretrizes de texto e de tela

- **UX-3600** — **Duas perguntas, dois nomes.** *"Como a convocação é comunicada"* e *"Como a pessoa convocada atende"*
  ficam juntas e nunca se fundem num campo.
- **UX-3601** — **A resposta diz a consequência.** Cada opção traz uma frase do que o portal fará.
- **UX-3602** — **O que vem do Edital se distingue do que a comissão escreveu**, por palavra, e não só por cor.
- **UX-3603** — **Um gesto para receber tudo.** Os itens vêm marcados; a pessoa só desmarca o que faltou.
- **UX-3604** — **Verde só para o que o GPS sabe**: recebimento registrado, sim; entrega que ninguém registrou, não.
- **UX-3605** — **Funciona sem script**, por teclado e por leitor de tela, sem rolagem lateral a 320 px.
- **UX-3606** — **Os protótipos do estudo são a referência**, com o texto dos [contratos](contracts/telas.md).

### Key Entities

- **Comunicação da convocação** (existente, por Perfil): publicação ou mensagem individual.
- **Lugar da publicação** (novo, por Edital): no GPS ou em outro endereço oficial.
- **Atendimento da convocação** (novo, por Perfil): uma das cinco respostas, com um Evento opcional.
- **Orientação de atendimento** (`214`, por ato): o complemento da comissão.
- **Lista de documentos da chamada** (`115`): o que o Edital exige desta pessoa, em qualquer forma.
- **Conferência de documento** (`115`): passa a admitir o recebimento pessoal, sem arquivo.

## Success Criteria *(mandatory)*

- **SC-5800**: Em cada linha da [matriz de aceite](cenarios-de-aceite.md), inclusive *nada a fazer*, o título do bloco da
  página é a ação da pessoa, sem abrir o Edital nem o trecho.
- **SC-5801** *(com pessoas)*: cinco de cinco pessoas que não conhecem o GPS dizem, só pela página, o que fazer, onde, até
  quando e o que vem depois, em *Pessoalmente*, *Pelo GPS* e *Nada a fazer*.
- **SC-5802**: No Edital de entrega pessoal com Evento, a comissão convoca titulares sem digitar nada sobre o atendimento.
- **SC-5803**: Declarar comunicação, lugar e atendimento num Edital de sete Perfis custa no máximo quatro respostas.
- **SC-5804**: 100% dos Editais publicados antes produzem o mesmo documento e a mesma página, antes e depois.
- **SC-5805**: No Edital de entrega pessoal, há zero campos de envio de documento, o aceite é possível sem arquivo e zero
  pessoas entram no lote do não atendimento.
- **SC-5806**: Nenhum par contraditório da FR-12012 à FR-12014 chega a ser publicado.
- **SC-5807**: Os seis modelos novos publicam sem impedimento desta spec, e a página de cada um diz o que o
  [mapa](contracts/modelos.md) prevê.
- **SC-5808**: A forma, o local e o período são idênticos, caractere a caractere, na página, no e-mail e na relação.
- **SC-5809**: Convocar não ganha confirmação. Só ganha campo obrigatório nos casos da FR-12034 e da FR-12035.
- **SC-5810**: Registrar o recebimento completo de uma pessoa custa dois cliques a partir do cartão dela.
- **SC-5811**: Página, conferência e tela da convocação fazem o mesmo número de consultas com 3 e com 100 convocados.

## O que esta spec revê nas anteriores

A redação está em [contracts/emendas.md](contracts/emendas.md), e entra nas specs de origem na primeira tarefa.

| Spec | Requisito | O que muda |
|---|---|---|
| `115` | FR-3569, FR-3585, FR-3592 | a frase dos documentos no Edital; a conferência sem arquivo; o aceite sem conferência |
| `118` | FR-3722 | documento de entrega pessoal não é tarefa de envio |
| `134` | FR-4614 | na entrega pessoal, o aviso diz o que falta levar |
| `211` | FR-11501, FR-11520, FR-11522 | a forma de atender entra na leitura da resposta |
| `214` | FR-11872, FR-11878 | o que vem do Edital não se edita; onde a comissão tem de dizer |
| `215` | FR-11910, FR-11914 | a pergunta do lugar só existe quando o Edital não diz |
| `159`, `149` | FR-6803, FR-5703 | a declaração do lugar passa a ser lida do Edital |

## Operação e ajuda *(mandatory)*

1. **Cria responsabilidade operacional?** Não obrigatória. Quem elabora responde duas perguntas a mais; quem convoca
   responde uma a menos. O recebimento presencial é opcional.
2. **Gera pendência para Minhas atividades?** Não: a FR-12061 o proíbe, e nenhuma natureza nasce na matriz de cobertura.
   As providências de conferência deixam de contar o que não se envia.
3. **Altera um fluxo existente?** Sim. A etapa Perfis ganha as perguntas; a conferência da convocação perde a do lugar; em
   entrega pessoal, a conferência de documentos vira o registro do recebimento.
4. **Muda tutorial ou ajuda contextual?** Sim: os guias da elaboração, da convocação e da conferência de documentos, o
   *"Como preencher"* dos Perfis, a Visão do Sistema e uma nota nas Novidades.
5. **Pede procedimento novo?** Não na implantação. Para usar o recebimento, a presidência aloca à conferência quem atende
   no balcão, com a tela que existe.

## Proteção de dados (LGPD)

- **Dado novo:** só o recebimento, que diz se a pessoa entregou um documento e por que algo faltou. A finalidade é a da
  conferência que já existe, e o acesso é o dela (FR-12067).
- **Minimização:** nenhum arquivo, foto ou cópia do que foi entregue no balcão entra no GPS.
- **O que fica público:** forma, local, período e instruções, que são do Edital ou do ato, e nunca de uma pessoa. A tela avisa
  quem escreve.
- **Menos exposição:** na entrega pessoal, documentos de identidade deixam de ser enviados e guardados sem necessidade.

## Assumptions

- **As Entregas A2, B e C da `214` estarão na `main`** antes do código desta.
- **Não há produção nem acervo a preservar**, conforme o usuário em 22/12/2026. Mesmo assim, o publicado em homologação
  não é reinterpretado.
- **O Edital de entrega pessoal usa uma lista só**, para todas as pessoas do Perfil.
- **Quem recebe no balcão é da comissão ou alocado à conferência.** O GPS não cria perfil de atendente.

## Perguntas abertas

Nenhuma impede a aprovação. As duas primeiras são da equipe de seleção, e a terceira já é condição da FR-12081.

1. **Edital que manda publicar em dois sites** (140/2025, 89/2026 e 90/2026): de qual publicação o prazo corre? Até haver
   resposta, declara-se **um** lugar, o que inicia o prazo, e o outro continua no texto.
2. **O balcão vai mesmo registrar?** Se ninguém usar o recebimento depois de um certame, o gesto deve sair.
3. **O texto novo dos modelos** precisa da leitura de uma pessoa do domínio, principalmente os quatro pontos do
   [mapa](contracts/modelos.md#o-que-muda-no-texto).
