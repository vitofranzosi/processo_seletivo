# Feature Specification: Atendimento da convocação

**Feature Branch**: Entrega A em `claude/gps-convocacao-auditoria-fb60f8`; B e C, a partir da `main` com a `211` mergeada

**Created**: 2026-12-23

**Status**: Aprovada pelo usuário em 23/12/2026. **Entrega A implementada**, com a [verificação](verificacao.md), menos a
leitura comum com a `211` (FR-11807). As entregas B e C esperam a integração dela (FR-11895).
**Emendada no mesmo dia**, por decisão do usuário sobre o
[estudo do próximo passo](../../doc/estudo-proximo-passo-do-convocado-2026-12-23.md): nasce a **Entrega A2**, já implementada,
e a C ganha o tipo de atendimento. **A C foi implementada antes da B**, por decisão do usuário: o e-mail já nasce com a orientação certa. **A B veio em seguida**, no mesmo dia. A `211` já está na `main`: A2, B e C podem começar. A forma de atender declarada no Edital é da
[`217`](../217-comunicacao-e-atendimento-da-convocacao/spec.md), depois delas.

**Input**: a [auditoria do atendimento à convocação](../../doc/auditoria-atendimento-da-convocacao-2026-12-23.md)
e as diretrizes do usuário de 23/12/2026, que aprovam as Entregas A, B e C.

> **Faixa de identificadores.** Esta spec abre em **FR-11800**, **SC-5600** e **UX-3400**, a centena seguinte à
> da `213`, que está em outra worktree. A `210` está em PR; a `211`, a `212` e a `213`, em trabalho. Por isso
> elas são citadas aqui pelo assunto, e não pelo número do requisito: os números ainda não existem na `main`.

## Por que esta feature existe

O convocado precisa de quatro respostas: por que fui chamado, até quando, o que faço e como sei que terminei.

- **A página só responde quando o Edital pede documento pelo GPS.** Nos outros casos ela manda *"seguir as
  instruções do Edital"*, e o único botão é o de desistir.
- **Na convocação por publicação, ninguém é avisado.** Os seis modelos de Edital do GPS convocam assim.
- **A comissão não tem onde dizer onde, quando e como atender.** Um dos modelos remete à *"data indicada no ato
  da convocação"*, e o ato não tem esse lugar.

### O que o usuário decidiu (23/12/2026)

1. **Experiência unificada** e orientada à ação, com atendimento dentro ou fora do GPS. A decisão de 11/11 de
   manter a página sem documento como estava fica **revista**.
2. **Sem confirmação artificial de interesse.** A desistência não é a ação mais proeminente.
3. **E-mail automático** a cada convocado por publicação, sem caixa a marcar nem ação a mais. A confirmação diz
   quantas pessoas serão notificadas.
4. O e-mail **pode dizer o curso** e não precisa dizer a modalidade.
5. **Sem duplicidade** entre publicação e mensagem individual. O aviso **não é** a convocação, e isso é dito.
6. **Falha de e-mail não desfaz publicação**, e os responsáveis conseguem vê-la e tratá-la.
7. **Orientação de atendimento** sem campo redundante nem obrigação nova. O que o GPS já sabe, ele escreve.
8. **Portal, publicação oficial e e-mail dizem o mesmo.**
9. **O início do prazo não muda**, e nenhum Edital vigente é reinterpretado em silêncio.
10. **Os pontos compartilhados com a `211` esperam por ela.**

### Convocação oficial e aviso não são a mesma coisa

| O Edital convoca por | A convocação oficial é | O e-mail é | O prazo corre |
|---|---|---|---|
| **Publicação** | a publicação | **aviso**: reforço, sem efeito | da publicação |
| **Mensagem individual** | a própria mensagem | **a convocação** | do envio da mensagem |

Por mensagem individual, a relação publicada no GPS é informativa e não gera segundo e-mail.

### O que fica fora

- **Lembrete, comprovante de recebimento e prazo prorrogado em lote**: são da `213`.
- **O aviso do desfecho** por e-mail: é da `156`.
- **O layout da conferência, o botão único e o lugar da publicação no Edital**: são da frente da operação de
  convocar, auditada em 23/12/2026 noutra sessão. Aqui, só o que a conferência precisa dizer.
- **A correção dos modelos de Edital**: frente própria, com o caso reproduzido em
  [modelos e o atendimento](../../doc/modelos-e-o-atendimento-da-convocacao-2026-12-23.md).
- **Mudar de onde o prazo corre, ou calcular dias úteis**: decisões da `019` que continuam.
- **O Edital declarar como se atende, e fechar o envio na entrega pessoal**: são da `217`.

---

## Clarifications

### Session 2026-12-23

Respondidas pelas diretrizes do usuário:

- Q: O aviso tem caixa para marcar? → A: **Não.** Sai com a publicação, e a confirmação diz quantos.
- Q: O e-mail diz o curso? → A: **Sim.** A modalidade, não.
- Q: A página sem documento pode mudar? → A: **Sim.**
- Q: A orientação entra? → A: **Sim**, sem campo redundante e gerada pelo GPS sempre que possível.
- Q: O prazo passa a correr do e-mail em algum caso? → A: **Não.** A publicação é o marco preferido, e cada
  Edital vigente é respeitado.

Resolvidas pela investigação, sem precisar do usuário:

- Q: Onde a orientação mora: no Edital, no ato ou na pessoa? → A: **No ato de convocar** (D-003). O Cronograma do
  Edital já tem local e período e serve de origem; o que varia entre chamadas fica no ato; nada varia por pessoa.
- Q: O que o GPS já sabe? → A: o que se envia por ele, o prazo, e o local e o início do Evento do Cronograma que
  deu o prazo. Só o resto é perguntado.
- Q: Um aviso por ato ou um por pessoa? → A: **Um por pessoa** (D-005), como na agenda da Etapa.

### Session 2026-12-23, depois do estudo do próximo passo

- Q: O bloco diz a ação ou manda ao Edital? → A: **A ação**, sempre que alguma fonte a disser (FR-11816).
- Q: A comissão pode dizer que não há nada a fazer? → A: **Sim**, por escolha explícita (FR-11881).
- Q: O tipo de atendimento é perguntado? → A: **Sim**, no ato, até o Edital o declarar (D-015). Revê a D-004.

---

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Quem atende fora do GPS sabe o que fazer (Priority: P1)

Marina foi convocada num Edital que não pede nada pelo GPS. A página diz por que ela foi chamada, até quando
atender, que o atendimento é fora do GPS e o que o Edital publicou a respeito. Diz também que o GPS não ficará
sabendo quando ela atender, e que o resultado aparecerá ali.

**Why this priority**: é o caso de três dos seis modelos do GPS, e é onde a página hoje falha.

**Independent Test**: convocar num Edital sem documento nem requerimento na convocação e responder às quatro
perguntas lendo só a página.

**Acceptance Scenarios**:

1. **Given** uma convocação que nada pede pelo GPS e sem orientação da comissão, **When** a pessoa abre a página,
   **Then** lê o motivo, o prazo, que esta convocação não pede envio pelo GPS, o trecho publicado do Edital e o
   caminho para o Edital inteiro.
2. **Given** a mesma convocação, **When** ela procura a ação principal, **Then** há uma, e não é desistir.
3. **Given** a mesma convocação, **When** ela lê os passos, **Then** *"Sua parte"* está em curso e nunca aparece
   como feita, porque o GPS não sabe.
4. **Given** um Edital sem texto nas seções de convocação e de matrícula, **When** ela abre a página, **Then** não
   há trecho, e a página manda ao Edital publicado e ao contato.

---

### User Story 2 - Todo convocado por publicação recebe um e-mail (Priority: P1)

A comissão confere a publicação de seis convocados. A tela diz que as seis pessoas serão avisadas por e-mail. Ela
confirma, a publicação sai, e cada uma recebe um e-mail com o curso, o prazo e o link da própria convocação.

**Why this priority**: sem aviso, o prazo corre sem a pessoa saber.

**Independent Test**: publicar convocações, rodar o despacho e contar uma mensagem por pessoa; repetir a
confirmação e contar as mesmas.

**Acceptance Scenarios**:

1. **Given** seis titulares com endereço, **When** a comissão confere, **Then** a tela diz que seis pessoas serão
   avisadas por e-mail, sem oferecer opção de não avisar.
2. **Given** a confirmação, **When** a publicação é gravada, **Then** existem seis avisos, nenhum e-mail saiu na
   requisição, e o despacho envia os seis.
3. **Given** um duplo clique, **When** a confirmação se repete, **Then** nenhum aviso novo nasce.
4. **Given** uma recusa da publicação, **When** nada é gravado, **Then** nenhum aviso existe.
5. **Given** um Edital por mensagem individual, **When** a comissão convoca, **Then** cada pessoa recebe só a
   mensagem de convocação, e a relação informativa não gera aviso.
6. **Given** uma publicação feita fora do GPS, **When** a comissão a registra, **Then** cada convocado recebe um
   aviso com o prazo e a referência registrada.

---

### User Story 3 - A comissão diz onde, quando e como atender (Priority: P2)

Ao convocar para entrega presencial, a comissão escolhe o Evento do Cronograma como prazo. O GPS já traz o local e
o início do Evento, e mostra o que o candidato vai ler. A comissão acrescenta o que levar. O mesmo texto aparece
na página, na relação publicada e no e-mail.

**Why this priority**: completa a US1 quando o Edital não basta. A US1 funciona sem ela.

**Independent Test**: convocar com um Evento que tem local, sem digitar nada além do que levar, e comparar os três
lugares.

**Acceptance Scenarios**:

1. **Given** um prazo vindo de um Evento com local e início, **When** a comissão abre a orientação, **Then** local
   e início já estão preenchidos, com a origem dita.
2. **Given** a orientação confirmada, **When** se leem a página, a relação, o PDF e o e-mail, **Then** o texto é o
   mesmo.
3. **Given** uma convocação que só pede documentos pelo GPS, **When** a comissão convoca, **Then** ela nada
   preenche, e a página diz sozinha o que enviar.
4. **Given** nada pedido pelo GPS e nenhuma orientação, **When** a comissão confere, **Then** a tela mostra o que o
   candidato vai ler e não impede a confirmação.
5. **Given** um início depois do prazo, **When** a comissão confirma, **Then** é recusado, com o erro no campo e
   nada gravado.

---

### User Story 4 - Quem fez a sua parte sabe que não falta nada dele (Priority: P1)

João enviou o Requerimento de Matrícula, a única coisa pedida. A página diz *"Nada a fazer agora"*, o que foi
recebido e quando, e que a comissão ainda vai concluir a análise. Vencido o prazo, ela diz quem decide. Registrado
o resultado, diz o que vem depois.

**Why this priority**: hoje, com tudo enviado, a página ainda manda *"seguir as instruções do Edital"*.

**Independent Test**: percorrer os estados *enviado*, *vencido* e *com resultado*, nas convocações com documento,
só com requerimento e sem pedido.

**Acceptance Scenarios**:

1. **Given** só o Requerimento pedido, **When** ele ainda não foi enviado, **Then** a ação principal é
   preenchê-lo, e a frase genérica não aparece.
2. **Given** o Requerimento enviado, **When** a página é aberta, **Then** ela diz *"Nada a fazer agora"* e quando
   foi recebido, sem ação principal.
3. **Given** o prazo vencido sem resultado, **When** a página é aberta, **Then** ela diz que o fim do prazo não
   decide sozinho, e não manda atender nem seguir instruções.
4. **Given** o prazo vencido num atendimento fora do GPS, **When** a página é aberta, **Then** ela não fala de
   algo *enviado* pela pessoa.
5. **Given** a vaga aceita, **When** a página é aberta, **Then** ela diz o próximo passo pela regra da `156` e não
   oferece ajuda com documentos ou prazo.

---

### User Story 5 - A comissão vê e trata o aviso que não saiu (Priority: P2)

Um dos seis e-mails é recusado. A tela da convocação diz que cinco saíram e um não, quem é e por quê. A comissão
corrige o que puder, reenvia ou procura a pessoa por outro meio. Prazo e publicação não mudaram.

**Why this priority**: o aviso é reforço, mas a falha invisível devolve o problema ao ponto de partida.

**Independent Test**: fazer o correio recusar um endereço e uma inscrição não ter nenhum, e localizar os dois a
partir de "Minhas atividades".

**Acceptance Scenarios**:

1. **Given** um aviso recusado em definitivo, **When** a comissão abre a convocação, **Then** o cartão da pessoa
   diz que o aviso não saiu e por quê, e oferece reenviar.
2. **Given** uma pessoa sem endereço, **When** a comissão confere a publicação, **Then** a tela a conta à parte, e
   a publicação segue.
3. **Given** avisos que não saíram e prazo correndo, **When** a comissão abre "Minhas atividades", **Then** há uma
   linha com a contagem, que some quando nenhum aviso falho resta com prazo correndo.
4. **Given** todos os e-mails falhando, **When** se comparam prazo, publicação e situação das pessoas, **Then**
   nada mudou.

---

### User Story 6 - A correção chega inteira a quem já foi avisado (Priority: P2)

O local mudou. A comissão corrige a convocação, com motivo. A nova publicação sai marcada como correção, e cada
pessoa recebe um e-mail que diz qual informação vale agora.

**Why this priority**: orientação errada sem correção visível faz a pessoa ir ao lugar errado.

**Independent Test**: corrigir só o local e só o prazo, e ler página, relação e e-mail.

**Acceptance Scenarios**:

1. **Given** uma convocação avisada, **When** a comissão corrige só o local, **Then** o prazo continua o mesmo, a
   página mostra o local novo e o e-mail diz que a informação anterior não vale mais.
2. **Given** um aviso ainda na fila, **When** a convocação é corrigida, **Then** o aviso antigo não sai.
3. **Given** a correção de uma convocação por mensagem individual, **When** ela é confirmada, **Then** sai só a
   mensagem de correção.

---

### Edge Cases

- **Documentos pelo GPS e algo fora dele na mesma convocação.** A página mostra os dois: a tarefa do GPS com a
  ação, e a orientação. *"Sua parte"* não aparece como feita só com o envio.
- **Só documento opcional pedido, ou tudo aproveitado da inscrição.** A página diz *nada obrigatório a fazer*, ou que usa
  o que veio da inscrição, e não *recebemos* algo que a pessoa não enviou.
- **Pessoa convocada em duas listas na mesma publicação.** Um e-mail só, da convocação que a página mostra.
- **Desistência, desfecho, correção ou vencimento entre a publicação e o envio.** O aviso não sai, e o histórico diz
  por quê.
- **Avisos desligados na instalação.** A publicação acontece; a conferência diz que nenhum e-mail sairá; ligar
  depois não cria aviso antigo.
- **O texto do aviso falha ao ser montado.** A publicação vale, e a falha aparece como aviso que não saiu.
- **Publicação externa registrada duas vezes para a mesma convocação.** Nenhum segundo aviso.
- **Convocação antiga, feita fora do sistema e registrada depois.** Nenhum aviso, como hoje.
- **Convocação sem vencimento.** A página e o e-mail dizem que o prazo é o do Edital.
- **Mensagem individual que falhou.** O prazo não começou, e a página diz isso antes de dizer o que fazer,
  sem data, inclusive na orientação.
- **Edital retificado depois da convocação.** O trecho mostrado é o vigente; a orientação do ato não muda.
- **Endereço eletrônico no local.** Vira link só quando é `http` ou `https`; o resto continua texto.
- **Orientação igual à da chamada anterior.** O GPS oferece o texto anterior, nunca as datas.
- **Convocações sem orientação, anteriores a esta feature.** A página usa a regra da US1.
- **Processo encerrado com a convocação aberta.** A página diz que o envio pelo portal está encerrado, com ou sem
  documento pedido. Hoje, sem documento nem Requerimento, ela não percebe o encerramento.
- **Convocação sem vencimento com orientação errada.** Corrige-se a orientação, sem inventar um prazo.

---

## Requirements *(mandatory)*

### A. A página da convocação

- **FR-11800**: A página da convocação MUST ter uma estrutura só, com ou sem documento pedido, nesta ordem:
  contexto; título; por que a pessoa foi chamada; prazo; o que fazer; consequência e ressalva; onde ela está;
  documentos, quando houver; dados do ato; desistência; volta ao acompanhamento. A frase da etapa e o bloco
  *Andamento* da `121` MUST ser absorvidos: o que se pede vai a *o que fazer*, e as contagens, aos passos de *onde
  você está*.
- **FR-11801**: *"O que fazer"* MUST existir em todo estado, pela **primeira** linha da tabela que valer. No máximo
  **uma** ação principal por página; onde não há, a página MUST ter o link secundário indicado.

  | # | Situação | O que a página diz | Ação principal | Link secundário |
  |---|---|---|---|---|
  | 1 | renúncia válida | a página da renúncia, da `208` | a dela | — |
  | 2 | resultado registrado | o próximo passo, pela `156` | — | o Edital publicado |
  | 3 | Processo encerrado ou cancelado | que o envio pelo portal está encerrado | — | o Edital publicado |
  | 4 | prazo vencido, sem resultado | quem decide, e com quem falar | — | o Edital publicado |
  | 5 | documento a corrigir ou enviar, com ou sem Requerimento | as tarefas, contadas | *Ver o que preciso fazer* | — |
  | 6 | só o Requerimento a enviar | preencher e enviar o Requerimento | *Preencher o Requerimento de Matrícula* | — |
  | 7 | nada obrigatório pendente no GPS, com orientação do ato | a orientação | *Ver o Edital publicado* | conferir o enviado, se houver |
  | 8 | nada pedido pelo GPS, sem orientação | que esta convocação não pede envio pelo GPS e que o Edital diz se há algo a fazer fora dele | *Ver o Edital publicado* | — |
  | 9 | nada obrigatório pendente do que foi pedido pelo GPS, sem orientação | *Nada a fazer agora*, com as frases da `154` para o que está com a comissão, conferido ou só opcional | — | conferir o enviado, ou o Edital publicado |

- **FR-11802**: Com tarefa no GPS **e** orientação do ato, a página MUST mostrar as duas, a tarefa primeiro.
- **FR-11803**: Sem orientação e sem pedido pelo GPS, a página MUST mostrar o texto das seções de convocação e de
  matrícula do Edital vigente que não estiverem vazias, com o título que o Edital lhes deu, marcado como trecho.
  MUST NOT resumir, interpretar nem deduzir dele uma obrigação, e MUST NOT dizer que não há nada a fazer.
- **FR-11804**: Quando há algo a fazer fora do GPS, ou quando ele não sabe se há, a página MUST dizer que o GPS não
  recebe confirmação do que é feito fora dele, e MUST NOT dizer que a pessoa cumpriu a parte dela.
- **FR-11805**: A página MUST mostrar *"Onde você está"*, com quatro passos: convocação; sua parte; com a comissão;
  resultado. Cada passo MUST ter o estado em palavra. MUST NOT ter percentual, nem as palavras *concluído*,
  *aprovado* ou *ocupada*. *Sua parte* só MUST ser *feito* quando tudo o que se pediu veio pelo GPS
  e chegou. O que o GPS não sabe MUST ter palavra própria.
- **FR-11806**: Os passos e as situações MUST ser derivados dos registros que já existem. MUST NOT ser criado estado
  gravado de atendimento, nem ato em que a pessoa declare interesse ou diga que atendeu.
- **FR-11807**: O que foi pedido e o que chegou MUST ser lido pela mesma derivação que a `211` usa para a comissão,
  para que portal e gestão não digam coisas diferentes.
- **FR-11808**: Vencido o prazo, a página MUST NOT mandar atender nem seguir instruções, e MUST NOT falar de algo
  enviado quando nada foi pedido pelo GPS. Com orientação, MUST dizer o que fazer a quem atendeu fora do GPS, mesmo
  que a convocação também peça documento.
- **FR-11809**: Com resultado registrado, a página MUST dizer o próximo passo e o contato pelas regras da `156`
  (FR-6410 a FR-6416), que passam a ser implementadas aqui.
- **FR-11810**: Com o prazo ainda não iniciado, a página MUST dizer isso antes do que fazer, e nenhum bloco MUST
  mostrar a data do vencimento como prazo, nem na orientação.
- **FR-11811**: A desistência MUST continuar no fim da página, com as condições e o texto de consequência da `208`,
  dentro de um bloco recolhido. A ação dentro dele MUST ter contorno vermelho, como a de cancelar a inscrição
  (decisão do usuário de 23/12/2026). MUST NOT ser a única ação da página em nenhum estado. Com a vaga
  aceita, MUST NOT oferecer ajuda com documentos ou prazo.
- **FR-11812**: O acompanhamento e "Minhas inscrições" MUST dizer a mesma situação e a mesma obrigação da
  página, da mesma derivação. O link delas leva à página, e por isso pode ter rótulo próprio.
- **FR-11813**: A frase de por que a pessoa foi chamada MUST NOT usar o masculino genérico. MUST manter o sentido da
  FR-6442 da `156`.
- **FR-11814**: Tudo o que a página com documento já faz (envio de um e de vários, substituição, retorno do envio,
  recusa no cartão, frases de conclusão) MUST continuar. As contagens continuam, nos passos.
- **FR-11815**: A página MUST NOT ganhar consulta que cresça com o número de documentos ou de convocações.

### A2. O próximo passo *(acrescida em 23/12/2026)*

- **FR-11816**: O título do bloco *"o que fazer"* MUST ser a **ação** da pessoa, sob o rótulo *"Seu próximo passo"*, e não um
  título genérico. MUST sair do que o GPS sabe, pela tabela dos [contratos](contracts/telas.md#o-título-do-próximo-passo).
- **FR-11817**: O bloco MUST dizer **o que vem depois**: quem age, onde aparece o resultado e, quando a ação é pelo GPS, como
  a pessoa verá que a parte dela terminou.
- **FR-11818**: O segundo passo de *"Onde você está"* MUST ter o nome da ação, e o terceiro, *"Análise pela comissão"*. O
  estado do passo em curso ou futuro MUST dizer com quem ele está: com você ou com a comissão. A FR-11805 continua valendo.
- **FR-11819**: Quando tudo o que falta é condicional, o título MUST dizer *"se for o seu caso"*, e o bloco MUST dizer que quem
  não está no caso não precisa enviar. A consequência de não atender MUST NOT aparecer: o não atendimento dessa pessoa é
  recusado pela `211`.
- **FR-11820**: *(Emendada em 23/12/2026, depois de o usuário ver a tela.)* Sem pedido por esta página e sem orientação da
  comissão, **quando o Edital traz texto sobre convocação ou matrícula**, o próximo passo MUST ser lê-lo: o título é *"Ver no
  Edital se há algo a fazer"*, o trecho vem logo abaixo, a matrícula primeiro, e o contato vem depois, para dúvida. **Quando o
  Edital não traz texto nenhum**, a página MUST dizer que não tem a orientação e MUST mandar perguntar à equipe, com o contato;
  sem canal cadastrado, o próximo passo é ler o Edital. Quem fala com a equipe MUST ver o protocolo escrito. Com prazo
  correndo, a página MUST lembrá-lo. Substitui a linha 8 da FR-11801 no texto e na ação.
  *Redação anterior: "Sem pedido pelo GPS e sem orientação, a página MUST dizer que a orientação não está ali, MUST mandar perguntar à equipe de seleção, com o contato, e MUST avisar que o prazo corre, quando corre. O trecho e o link do Edital continuam. Sem canal de atendimento cadastrado, o próximo passo é ler o Edital. Substitui a linha 8 da FR-11801 no texto e na ação."*
- **FR-11821**: O acompanhamento MUST mostrar o mesmo título. *"Minhas inscrições"* MAY mostrar só ele e o prazo.
- **FR-11822**: A troca de texto MUST NOT mudar situação, ordem das linhas da FR-11801 nem envio.
- **FR-11823**: *(Acrescida em 23/12/2026.)* O texto ao candidato, no portal, no e-mail e na relação publicada, MUST NOT usar
  a sigla *GPS*, que ele não conhece. O sistema é *"por aqui"* ou *"esta página"*, e o que se faz fora dele, *"por outro meio"*. Vale
  para as Entregas A2, B e C e para a `217`. A marca no topo do portal não muda aqui.

### B. O aviso da convocação publicada

- **FR-11830**: Toda convocação comunicada **por publicação** MUST gerar um aviso por e-mail à pessoa, sem ação a
  mais da comissão: na publicação no GPS, no registro da publicação externa, na chamada individual e na correção. As exceções são as da FR-11834 e da FR-11835.
- **FR-11831**: A tela que publica ou registra MUST dizer, antes da confirmação, quantas pessoas serão avisadas e
  quantas não têm endereço, com quem são. MUST NOT oferecer opção de não avisar.
- **FR-11832**: O aviso MUST nascer com a publicação ou com o registro: sem um, não há o outro. O envio MUST ser do
  despacho, fora da requisição.
- **FR-11833**: A falha ao montar ou ao enviar o aviso MUST NOT desfazer nem impedir a publicação, e MUST NOT mudar
  prazo, situação ou direito de ninguém.
- **FR-11834**: MUST existir no máximo **um** primeiro aviso por convocação, e no máximo uma mensagem por inscrição em
  cada publicação, no GPS ou pela mesma referência externa. Repetir a confirmação, ou registrar outra publicação da
  mesma convocação, MUST NOT criar outro. *(Acréscimo da implementação, 23/12/2026.)* A **correção** registrada com a mesma referência avisa
  de novo: ela substitui o que a pessoa leu, e calá-la deixaria valendo um prazo que caiu.
- **FR-11835**: Convocação por mensagem individual MUST NOT gerar este aviso, nem quando a relação informativa é
  publicada. A chamada antiga registrada depois (`184`) também não.
- **FR-11836**: Antes de **cada** tentativa, a situação MUST ser relida. Com desfecho, renúncia à espera, correção,
  prazo vencido ou Processo em estado final, o aviso MUST NOT sair, e o histórico MUST dizer por quê.
- **FR-11837**: O aviso MUST conter: a instituição e a unidade; o processo seletivo, o Edital e o curso; que há uma
  convocação; o que fazer, pela mesma regra da página; o prazo com dia da semana, data e hora; o link da convocação
  na área autenticada e como entrar; a publicação oficial, com link quando for no GPS; e o contato.
- **FR-11838**: O aviso MUST NOT conter modalidade, lista de concorrência, posição, nome, CPF, protocolo, nome de
  documento nem motivo de correção no texto do sistema, e o link MUST NOT autenticar. A orientação é texto da comissão, já
  público, e entra como foi escrita. *(Revista pela `231` em 2026-12-27: a carta leva o primeiro nome, e só ele.)*
- **FR-11839**: O aviso MUST dizer que não é a convocação e que a convocação oficial é a publicação. MUST dizer o
  prazo como data, e MUST NOT dizer de onde ele se conta: há Edital vigente que o diz de outro modo.
- **FR-11840**: O aviso é **de correção** quando alguma convocação anterior da cadeia já tinha sido comunicada; senão, é o
  inicial. O de correção MUST dizer que a informação anterior não vale mais, qual publicação corrige
  qual, e o prazo válido. Mudando só o prazo, MUST dizer também o prazo anterior e que o já enviado continua
  valendo, como a `213` prevê para a mensagem individual.
- **FR-11841**: A mensagem individual de convocação MUST dizer o que fazer pela mesma regra da página. Quando nada é
  pedido pelo GPS, MUST NOT dizer que *a comissão confere o que você enviar*.
- **FR-11842**: A gestão MUST mostrar a situação do aviso no cartão de cada convocado e o total na tela da
  convocação, com as palavras da `066`: na fila, aceito pelo servidor de correio, não saiu e por quê, ou
  resultado indeterminado. Aviso na fila além do limite de alerta da `066` MUST ser dito como parado.
- **FR-11843**: Quem conduz a convocação MUST poder reenviar o aviso que não saiu, sem editar o texto, com o
  endereço relido, e criar o que não chegou a nascer. O de resultado indeterminado MUST pedir justificativa, porque pode
  ter saído. O aceito MUST NOT ser reenviado por este gesto. Ler, interromper e reenviar este aviso MUST exigir a base
  de quem conduz a convocação; a permissão geral de enviar avisos não basta.
- **FR-11844**: Enquanto houver aviso que não saiu ou de resultado indeterminado, de convocação com prazo correndo e sem desfecho, MUST haver uma
  providência em "Minhas atividades" para quem conduz a convocação. Sem falha, MUST NOT haver.
- **FR-11845**: Com os avisos desligados na instalação, a publicação MUST acontecer sem aviso, a conferência MUST
  dizê-lo, e ligá-los depois MUST NOT criar aviso de publicação anterior.
- **FR-11846**: O aviso manual da `066` MUST continuar para mensagem à parte, com justificativa quando a convocação
  já foi avisada.
- **FR-11847**: A regra que lista as mensagens do sistema (FR-084 da `010`) MUST ser revista antes do código, com a
  redação anterior preservada e o guardião atualizado. A decisão humana que fundamenta o aviso é a confirmação que
  disse quantas pessoas ele alcança, como na `167`.
- **FR-11848**: O registro da comunicação por publicação MUST guardar o que houve com o aviso dela: criado; não criado por
  falha; dispensado, e por quê; ou avisos desligados. A falha MUST ser lida desse registro, e não deduzida da ausência.

### C. A orientação de atendimento

- **FR-11870**: O que se faz pelo GPS MUST ser escrito pelo sistema, a partir dos documentos e do Requerimento que a
  convocação pede. A comissão MUST NOT ser perguntada sobre isso.
- **FR-11871**: *(Emendada em 23/12/2026, depois do estudo do próximo passo.)* Ao convocar, a comissão MAY dizer como a pessoa atende **fora** do GPS, com um **tipo** e os
  campos dele. Os tipos são: *Pessoalmente*, *Por outro canal* e *Nada a fazer*. Os campos são os de antes: o que fazer; onde;
  quando (início e horário de atendimento); o que levar; outras instruções. Nenhum MUST ser obrigatório para convocar. *O que
  fazer* é uma frase curta, que vira o título do próximo passo: em *Por outro canal*, MUST ser informado; em *Pessoalmente*, a falta dele usa o título do sistema.
  *Redação anterior: "Ao convocar, a comissão MAY informar o que se faz fora do GPS, em cinco campos: o que fazer; onde;
  quando (início e horário de atendimento); o que levar; outras instruções. Nenhum MUST ser obrigatório para convocar.
  Havendo qualquer um, o que fazer MUST ser informado."*
- **FR-11872**: Quando o prazo vier de um Evento do Cronograma, o local e o início MUST vir preenchidos dele, com a
  origem dita, e MUST poder ser mudados; mudados, a conferência MUST dizer que diferem do Cronograma publicado. O fim MUST ser sempre o vencimento, e MUST NOT ser perguntado.
  *(Emendada em 2026-12-23 pela [`217`](../217-comunicacao-e-atendimento-da-convocacao/spec.md), que vigora
  com a implementação dela; o texto acima é a redação anterior.)* Com Evento apontado no Edital, o local vem
  dele e não se edita; o período só aparece se o vencimento vier do mesmo Evento (FR-12033).
- **FR-11873**: Havendo orientação anterior no mesmo Perfil do Edital, a tela MUST oferecê-la como ponto de partida,
  com a origem dita e **sem** início e horário.
- **FR-11874**: A orientação MUST ser do ato, a mesma para todas as pessoas dele, gravada com ele e imutável. Mudar
  é corrigir a convocação, com motivo; a correção MUST trazer a orientação vigente preenchida. Convocação
  sem vencimento MUST poder ser corrigida quando a orientação muda.
- **FR-11875**: O início MUST NOT ser posterior ao vencimento. A recusa MUST apontar o campo, manter o que foi
  digitado e não gravar nada.
- **FR-11876**: A página, a relação publicada, o documento em PDF, o aviso e a mensagem individual MUST ler a mesma
  orientação gravada, sem redação própria. O e-mail MUST trazer o que fazer, onde e quando, e remeter à página para
  o resto.
- **FR-11877**: A conferência MUST mostrar, antes da confirmação, o texto como o candidato o lerá, com e sem
  orientação, e MUST dizer que ele será público. Mudado o texto depois de conferido, a confirmação MUST ser recusada.
  A correção que muda a orientação MUST passar pela mesma conferência que a que tem texto digitado.
- **FR-11878**: Nada pedido pelo GPS e nenhuma orientação informada: a conferência MUST mostrar o que o candidato
  lerá e avisar que ele não terá local nem horário. MUST NOT impedir.
  *(Emendada em 2026-12-23 pela [`217`](../217-comunicacao-e-atendimento-da-convocacao/spec.md), que vigora
  com a implementação dela; o texto acima é a redação anterior.)* Em *A comissão diz em cada convocação* e na
  regularização, a falta do que fazer impede (FR-12034, FR-12035). Nos demais casos, continua avisando.
- **FR-11879**: Em convocação com orientação, quem nada enviou pelo GPS MUST ser lido pela gestão como *não dá para
  saber se atendeu*, e MUST ficar fora do lote do não atendimento. É ponto compartilhado com a `211`.
- **FR-11881**: *Nada a fazer* MUST ser escolha explícita, sem campo nenhum. MUST ser recusado quando a convocação pede
  documento ou Requerimento pelo GPS, e na chamada para regularizar. A página MUST dizer que a pessoa não precisa fazer nada,
  por quê e o que vem depois, sem ação principal, consequência de não atender nem prazo em destaque.
- **FR-11882**: Em convocação com *Nada a fazer*, o não atendimento MUST ser recusado, em lote e um a um: nada havia a
  atender. É ponto compartilhado com a `211`.
- **FR-11883**: Com documento pedido pelo GPS, *Pessoalmente* e *Por outro canal* MUST ser ditos como algo **além** do envio, na
  conferência e na página. O ato MUST NOT dispensar o envio, porque o documento oficial do Edital o afirma.
- **FR-11884**: O tipo e os campos da última convocação do mesmo Perfil MUST vir como ponto de partida, com a origem dita e sem
  as datas, como na FR-11873. *Nada a fazer* também, e a conferência MUST mostrá-lo antes de confirmar.
- **FR-11886**: *(Acrescida na implementação, em 23/12/2026.)* A pergunta MUST ficar na conferência de convocar, a mesma para os titulares, a
  chamada da fila e a regularização desde a `215`, e no formulário da correção. Quem corrige sem falar da orientação a mantém; apagá-la MUST ser
  escolha explícita, *Não informar*.
- **FR-11885**: Quando o Edital declarar a forma de atender (`217`), ela MUST prevalecer, e o tipo MUST NOT ser perguntado,
  salvo quando o Edital remeter a resposta a cada convocação.
- **FR-11880**: Os textos MUST ter limite de tamanho, MUST ser escapados em todo lugar, e, nas telas, só endereço
  `http` ou `https` MUST virar link.

### D. O que não muda, e a coordenação

- **FR-11890**: Esta feature MUST NOT mudar de onde o prazo corre, o vencimento, a ocupação, os desfechos, a
  renúncia nem quem pode praticar cada ato.
- **FR-11891**: Nenhuma publicação, comunicação ou convocação já gravada MUST ser alterada ou reinterpretada. A
  relação publicada antes MUST continuar mostrando o que mostrava.
- **FR-11892**: Na convocação **para regularizar**, em Edital por publicação, a conferência MUST lembrar que o prazo
  corre da publicação e que, se o Edital o conta de outro fato, a data informada precisa respeitá-lo.
- **FR-11893**: Nenhum papel, permissão ou chave de configuração novos MUST ser criados.
- **FR-11894**: Toda gravação nova MUST entrar na trilha de auditoria, sem endereço de e-mail nem dado pessoal
  desnecessário.
- **FR-11895**: O código dos pontos compartilhados com a `211` MUST esperar o merge e a validação dela. São eles: a
  leitura da resposta (FR-11807, FR-11879), os gestos de convocar e registrar, a tela da convocação e as
  providências.

### Diretrizes de texto e de tela

- **UX-3400** — **As quatro respostas, na ordem**: por que, até quando, o que fazer, o que acontece depois. O
  fundamento, a modalidade e os dados do ato ficam acessíveis abaixo.
- **UX-3401** — **A ação na primeira tela.** Em 375 × 812, a ação principal aparece sem rolagem. Com orientação do
  ato, aparecem o que fazer, quando e onde.
- **UX-3402** — **Uma ação principal.** Todo o resto é link ou botão secundário.
- **UX-3403** — **Verde só para o que o GPS sabe que foi feito.** Prazo encerrado tem marca neutra.
- **UX-3404** — **Funciona sem script**, por teclado e por leitor de tela, sem rolagem horizontal a 320 px, com o
  estado dito em palavra e o foco visível. O passo atual é anunciado como atual.
- **UX-3405** — **Linguagem de quem lê.** Sem *recorte*, *espécie*, *faixa*, *desfecho* nem *veículo*.
- **UX-3406** — **A contagem do aviso fica junto da confirmação**, numa frase: *"6 pessoas serão avisadas por e-mail.
  1 não tem endereço: ‹nome›."*
- **UX-3407** — **A orientação começa pelo que o GPS já vai dizer**, e só então pergunta se há algo fora dele. Os
  campos ficam recolhidos até a comissão querer usá-los, e abertos quando vêm preenchidos.
- **UX-3409** — **A ação é o maior texto do bloco**, e o rótulo *"Seu próximo passo"* vem acima dela, menor. Nas Entregas A2 e C,
  a referência são os [protótipos do estudo](../../doc/estudo-proximo-passo-do-convocado-2026-12-23/prototipos/index.html).
- **UX-3408** — **Os protótipos da auditoria são a referência** de ordem, hierarquia e tom:
  [comparação](../../doc/auditoria-atendimento-da-convocacao-2026-12-23/prototipos/index.html). O texto final é o dos
  [contratos](contracts/telas.md).

### Key Entities

- **Orientação de atendimento** (nova): o tipo, o que fazer fora do GPS, onde, quando, o que levar e outras instruções. É do
  ato de convocar, imutável, e a mesma para todas as pessoas dele.
- **Aviso da convocação publicada** (origem nova do aviso da `066`): um por pessoa, ligado à convocação.
- **Convocação** (existente, `019`): passa a citar a orientação do ato, quando há.
- **Publicação de convocados** (existente, `149`): passa a levar a orientação no conteúdo congelado.
- **Situação da resposta** (existente, `211`): lida, e não refeita.

## Success Criteria *(mandatory)*

- **SC-5600**: Em todos os cenários da [matriz de aceite](cenarios-de-aceite.md), a página responde às quatro
  perguntas, e em nenhum estado a desistência é a única ação da página.
- **SC-5601**: Publicada a convocação de N pessoas com endereço, N mensagens são aceitas, uma por pessoa. Repetir a
  confirmação dez vezes não muda o número.
- **SC-5602**: Com 100% dos e-mails falhando, prazo, publicação, ocupação e situação de cada pessoa são idênticos aos
  do mesmo cenário com 100% de sucesso.
- **SC-5603**: O texto da orientação é idêntico, caractere a caractere, na página, na relação e no PDF, e a parte que
  o e-mail traz é idêntica à deles.
- **SC-5604**: Convocar continua exigindo os mesmos campos obrigatórios e o mesmo número de confirmações de hoje.
  A exceção é a correção que muda a orientação, que passa pela conferência como a que tem complemento.
- **SC-5605**: Nenhuma pessoa convocada por mensagem individual recebe segundo e-mail sobre a mesma convocação.
- **SC-5606**: A página do candidato, a conferência e a tela da convocação custam o mesmo número de consultas com 3 e
  com 100 convocados.
- **SC-5607** *(com pessoas)*: cinco de cinco pessoas que não conhecem o GPS dizem, só pela página, até quando, o que
  fazer e o que vem depois, no caso externo e no caso com requerimento.
- **SC-5608**: Todo aviso que não saiu, de convocação com prazo correndo, é alcançável em até dois cliques a partir de
  "Minhas atividades".
- **SC-5609**: No cenário do Edital com entrega presencial, ninguém que recebeu orientação aparece no lote do não
  atendimento por não ter enviado nada pelo GPS.

- **SC-5610**: Em todas as linhas da matriz de aceite, inclusive *Nada a fazer* e sem informação, o título do bloco é a ação da
  pessoa, e o segundo passo tem o mesmo nome.

## O que esta spec revê nas anteriores

A redação nova está em [contracts/emendas.md](contracts/emendas.md). Ela entra nas specs de origem na primeira tarefa
da implementação, com a redação anterior preservada, e não antes: a `211` e a `213` estão emendando algumas das
mesmas specs.

| Spec | Requisito | O que muda | Entrega |
|---|---|---|---|
| `118` | FR-3735, FR-3743 | a ordem da página, e a página sem documento | A |
| `121` | FR-3859, FR-3860, FR-3865, FR-3867, FR-3868 | motivo e passos entram; etapa e *Andamento* são absorvidos; sem documento, a estrutura única | A |
| `154` | FR-6200 a FR-6203, FR-6209 | a orientação conta como algo a fazer; a chamada sem documento | A |
| `063` | FR-1175 | a ação da convocação sem documento, no acompanhamento | A |
| `156` | FR-6442 | a frase do motivo, sem masculino genérico | A |
| `208` | UX-2900 | a forma da oferta; a posição e as condições não mudam | A |
| `010` | FR-084 | a situação nova de mensagem | B |
| `066` | FR-1241, FR-1243, FR-1254, FR-1257, FR-1274 | esta origem nasce da publicação, com texto do sistema e porta de quem conduz | B |
| `121` | FR-3883, FR-3884, FR-3886, FR-3888 | o texto da mensagem individual; a publicação deixa de ser *sem e-mail nenhum* | B |
| `159` | FR-6802 | a conferência diz quantas pessoas serão avisadas | B |
| `149` | FR-5712, FR-5714, FR-5716 | a relação publicada passa a levar a orientação do ato | C |
| `120` | FR-3838, FR-3841 | a correção de convocação sem vencimento, quando muda a orientação | C |
| `125` | FR-3991, FR-3992, FR-3997 | os campos da orientação e a conferência da correção | C |

## Operação e ajuda *(mandatory)*

1. **Cria responsabilidade operacional?** Sim, e só na exceção: tratar o aviso que não saiu, enquanto o prazo corre.
   Escrever a orientação é opcional.
2. **Gera pendência para Minhas atividades?** Sim: *"Ver N avisos de convocação que não saíram"*, na natureza Avisar,
   que já existe, para quem conduz a convocação. A matriz de cobertura da `196` ganha a linha.
3. **Altera um fluxo existente?** Sim. A conferência diz quem será avisado e mostra a orientação. O aviso manual
   deixa de ser necessário no caso comum. O candidato encontra outra página.
4. **Muda tutorial ou ajuda contextual?** Sim: o guia da convocação, o da publicação e o dos avisos, a Visão do Sistema
   e o "Entenda o ato". Uma nota nas Novidades depois do merge.
5. **Pede procedimento novo?** Não. O temporizador dos avisos já existe na implantação e passa a importar mais; a
   conferência dele entra no [quickstart](quickstart.md).

## Assumptions

- **A `211` estará na `main`** antes do código compartilhado. Se a leitura dela mudar, o plano desta se ajusta.
- **O temporizador dos avisos roda a cada minuto** em produção. Em desenvolvimento, alguém roda o comando.
- **O limite de envio por minuto da `066` basta** para os maiores Editais da amostra.
- **Não há produção nem acervo a preservar**, conforme o usuário em 22/12/2026. As garantias de imutabilidade
  continuam valendo em homologação.
- **O texto da orientação é responsabilidade de quem convoca.** O sistema avisa que é público e não procura dado
  pessoal nele.
- **A frente da operação de convocar pode sair antes ou depois.** O conteúdo que esta spec exige cabe na tela de hoje
  e no quadro *"O que a pessoa recebe"* da proposta dela.

## Perguntas abertas

**Da emenda de 23/12/2026:** na situação *parte feita*, o cartão do prazo continua com *"faltam 5 dias"* ao lado de *"Não falta nada
seu"*, por decisão da `154` (FR-6208). As duas leituras a frio estranharam. Proponho tirar só a contagem; a decisão é do usuário.

Nenhuma bloqueia esta spec. As três sobre os modelos de Edital (entrega presencial, redação da regularização e ficha
do bolsista) estão em [modelos e o atendimento](../../doc/modelos-e-o-atendimento-da-convocacao-2026-12-23.md), seção 7.
