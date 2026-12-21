# Feature Specification: Modelos de referência do GPS

**Feature Branch**: `claude/201-modelos-de-referencia-do-gps`

**Created**: 2026-12-21

**Status**: Clarificada com o usuário em 21/12/2026 (Q-MR-1 a Q-MR-4)

**Input**: "Uma unidade iniciando a operação poderia ter a possibilidade de importar um modelo de
edital ao invés de iniciar do zero." (usuário, 21/12/2026). Modelos de Edital versionados com o
código, que aparecem na biblioteca de Modelos de Edital de toda instalação logo depois do deploy,
sem publicar Edital nenhum. A biblioteca curada da `188` continua como está; esta feature acrescenta
uma segunda origem de modelo.

> **Faixa de identificadores.** Esta spec abre em **FR-10400**, **SC-4200** e **UX-2100**. O teto
> medido em 21/12/2026 na `main` (`2ba04624`) era o da `199` (o requisito dez mil cento e quarenta e
> oito); o PR aberto da `200` (#659) ocupa a faixa do requisito dez mil e trezentos, do critério
> quatro mil e cem e da diretriz dois mil, e deixou a centena anterior livre para a `161` e o
> incremento B da `198`. A faixa foi registrada na nota compartilhada das sessões irmãs. As decisões
> desta feature começam em `D-001`; as perguntas ao usuário são `Q-MR-1` a `Q-MR-4`.
>
> **Como esta spec cita outras.** Requisito de outra feature, pelo identificador e pela feature ("a
> FR-9023 da `188`"); decisão de outra feature, pelo assunto, nunca pelo identificador. Os achados
> da biblioteca de 16/12 se citam pelo assunto e pelo arquivo em que estão.

## Por que esta feature existe

Em 16/12 uma sessão construiu e validou oito modelos de Edital a partir do acervo real do Cefor
(`doc/biblioteca-de-modelos-2026-12-16/`). Eles só existem num banco local, porque na biblioteca da
`188` um modelo é a referência a um **Edital publicado da instalação**, e o deploy não leva dados. O
mesmo trabalho registrou o limite como o primeiro achado da biblioteca (`06-lacunas-do-gps.md`,
seção 4): *um modelo só existe se um Edital for publicado, e Edital publicado aparece ao público e
abre inscrições*. Publicar Editais-base em produção foi descartado pelo mesmo motivo: eles
apareceriam na vitrine, abririam inscrições e não se excluem.

A consequência é que a biblioteca nasce vazia em toda instalação, e fica vazia justamente para quem
mais precisaria dela: a Unidade que começa a operar e não tem Edital anterior de onde partir. A
primeira oferta de cada família se compõe do zero.

**Esta spec reabre, pelo mérito próprio, a decisão de não distribuir modelos com o GPS.** A
auditoria de 15/12 (`doc/auditoria-biblioteca-de-modelos-de-edital-2026-12-15.md`, §12.4) adiou
"modelos distribuídos com o GPS" com um gatilho: *segunda instituição real, mais a exportação do
conteúdo canônico*. **Esse gatilho não se cumpriu**, e esta spec não o alega. O que a reabre é outra
necessidade, que a auditoria não pesou: a Unidade da mesma instituição que começa sem nenhum Edital
publicado. Em 21/12 o usuário concluiu que a dependência de um Edital publicado não serve a esse
objetivo e aprovou especificar modelos de referência versionados com o código, preservando a
biblioteca curada.

**E responde às três objeções que a auditoria fez à Alternativa B** (modelo com conteúdo próprio),
porque um modelo de referência tem conteúdo próprio:

| Objeção da auditoria à B | Por que não vale aqui |
|---|---|
| Duplica conteúdo normativo (Princípio II) | O modelo de referência não corresponde a Edital publicado nenhum: não há segunda fonte de uma norma, porque norma nenhuma foi publicada a partir dele. O que se publica é o Edital derivado, pelo fluxo de sempre |
| Exige um editor de modelo | Não há editor. O conteúdo muda por PR, revisto por spec, como os modelos de etapa da `199` e os templates do Kit (`111`, `119`) |
| Envelhece com o esquema e com regras que endurecem | A forma antiga é elevada na leitura, como no `023`. A regra que endurece é detectada **na suíte**, no PR que a endurece, porque um teste aplica cada modelo a cada execução (FR-10430) — e não em produção, no dia em que alguém tenta usá-lo |

A Constituição delimita a figura e vale inteira para a nova origem: *"Modelos reutilizáveis DEVEM
ser apenas origem controlada. Alterá-los NÃO PODE modificar retroativamente instâncias incorporadas
por Edital; estas DEVEM preservar independência e versão"* (`.specify/memory/constitution.md:283-284`).

### Vocabulário

- **Modelo de referência** (na tela, **modelo do GPS**): um modelo de Edital distribuído com o
  código, igual em toda instalação, revisto por spec e sem curador.
- **Modelo da instituição**: o Modelo de Edital da `188`, referência curada a uma versão publicada da
  instalação.
- **Versão do modelo de referência**: um conteúdo fixo, identificado pela chave do modelo, por um
  número de versão e pelo resumo (SHA-256) do conteúdo. Uma versão lançada nunca muda; mudar é
  lançar outra.
- **Catálogo de referência**: o conjunto de modelos de referência que uma entrega do GPS oferece, e
  a versão atual de cada um.
- **Aplicar**, **derivado**, **itens a revisar**, **características** e **aplicabilidade**: como na
  `188`.
- **Revisão de domínio**: a leitura, por alguém do domínio, de que as regras, o texto e a
  Classificação de uma versão são adequados. Nenhuma ferramenta a substitui (FR-10433).

### Escopo desta entrega

A entrega compreende:

- o catálogo de referência no código, com versões imutáveis e rastreáveis;
- os modelos de referência na biblioteca da `188`, ao lado dos da instituição;
- a aplicação pelo núcleo da cópia, com o evento de trilha e o banner de origem;
- a verificação automatizada de cada modelo na suíte;
- a primeira leva de modelos, a partir dos oito de 16/12 (Q-MR-3).

Curadoria de modelos de referência pela tela, exportação entre instituições e Evento sem data ficam
fora (§Out of Scope).

## Clarifications

### Session 2026-12-21

*As quatro decisões são do usuário. Foram levadas com as opções, o custo de cada uma e a
recomendação, e o usuário escolheu a recomendada nas quatro.*

- Q: Como o modelo de referência traz o Cronograma, dado que todo Evento exige data e hora e a
  estrutura se liga a Eventos? (Q-MR-1) → A: **datas relativas a uma data-âncora informada na
  aplicação** (opção C de §Datas e Cronograma). Ver FR-10442 a FR-10447.
- Q: O que o modelo traz nas seções de texto, e como identifica o que é próprio do Cefor? (Q-MR-2)
  → A: **texto de referência revisado**, reescrito onde o original só valia para o Cefor, com a
  origem de cada seção e os trechos próprios do Cefor listados **fora do texto**, no detalhe e no
  banner, sem regra nova de publicação. Ver FR-10448 a FR-10452.
- Q: Quais modelos entram na primeira leva? (Q-MR-3) → A: **os cinco "validados com limitações
  documentadas"** do catálogo de 16/12 (1, 2, 3, 5 e 8), cada um só depois de as limitações serem
  conferidas na versão atual do GPS; o 4, o 6 e o 7 ficam fora até a revisão de domínio. O público é
  a Unidade da mesma instituição, e por isso o 2 e o 8 — que o catálogo de 16/12 deixava só na
  biblioteca do Cefor — entram. Ver FR-10440 e FR-10441.
- Q: Como os modelos do GPS convivem com os da instituição na tela? (Q-MR-4) → A: **uma biblioteca,
  duas seções** ("Modelos da instituição" e "Modelos do GPS"), etiqueta de origem nos cartões, busca
  e filtro sobre as duas, um só ponto de partida "Partir de um modelo"; **o curador não edita nem
  oculta modelo do GPS** — retirá-lo é entrega de código. Ver FR-10409, FR-10436 e FR-10438.

### Datas e Cronograma: o conflito com o domínio

A preferência inicial do usuário é deixar o cronograma por completar, com orientação clara; datas
relativas só com necessidade concreta; datas fixas geram revisão recorrente.

**O conflito.** No GPS todo Evento exige data e hora com fuso (achado A-1,
`doc/achados-importacao-estruturada-2026-12-10.md`), e a estrutura do Edital se liga a Eventos: a
Etapa aponta o Evento em que é executada (`scheduleEventId`) e as publicações próprias do resultado
dela (`stageResult`); o período de inscrições, a mesa, a agenda e a convocação leem os instantes.
"Cronograma por completar" significa, portanto, uma de duas coisas, e as duas têm custo:

| Opção | O que é | Custo |
|---|---|---|
| **A. Evento sem data** | O modelo traz os Eventos sem instante; quem compõe os preenche | **Mudança de domínio**: o contrato do rascunho, o conteúdo canônico (novo degrau de esquema), o PDF, a página pública, a régua da fase do Evento e a Retificação. A `188` a adiou para spec própria, e a `183` a registrou como evolução estrutural do cronograma. Vira pré-requisito desta feature |
| **B. Modelo sem Eventos** | O modelo não traz Cronograma | Sem mudança de domínio, mas o modelo perde as ligações: a Etapa sem Evento de execução, o resultado da Etapa sem publicação própria, o período de inscrições. Quem compõe refaz cada ligação à mão, que é exatamente a parte que mais erra |
| **C. Datas relativas a uma data informada na aplicação** | O modelo guarda cada Evento como distância de uma âncora (por exemplo, "o início das inscrições"), com a hora do dia; ao aplicar, a pessoa informa a data da âncora, e os instantes se calculam | Sem mudança de domínio: o que chega ao rascunho são instantes comuns, pela porta única. Preserva a estrutura. Custa um campo na aplicação e uma conversão. **Toca o fora de escopo da `188`** ("deslocamento do cronograma por data de referência"), mas só para esta origem: estendê-lo ao reaproveitamento e aos modelos da instituição continua sendo spec própria |
| D. Datas fixas | O modelo traz datas absolutas, como os arquivos de 16/12 (deslocadas 52 ou 104 semanas) | Revisão recorrente: as datas passam, e cada entrega precisaria deslocá-las. Contra a preferência do usuário; listada para completar a comparação |

**Recomendação: C. Decidida pelo usuário em 21/12/2026.** É a única que preserva as ligações sem
mudar o domínio. Ela não contraria a
preferência do usuário no que a motiva: toda data continua sendo item a revisar, e a âncora é a
orientação clara — "informe quando abrem as inscrições; as outras datas vêm na mesma distância do
edital de referência, e você revê cada uma". A necessidade concreta das datas relativas é a
estrutura que as Etapas e as publicações próprias exigem.

## User Scenarios & Testing *(mandatory)*

### User Story 1 — A Unidade que começa parte de um modelo do GPS (Priority: P1)

Uma Unidade começa a operar numa instalação em que nenhum Edital foi publicado. O Gestor cria o
Processo e o Edital. O Elaborador abre a composição do Edital vazio e, em "Como começar este
Edital", escolhe partir de um modelo. A biblioteca mostra os modelos do GPS. Ele abre um, lê quando
usar, o que vem, o que revisar e o que não vem, vê que o modelo se aplica a este Edital, informa o
que a aplicação pede e confirma. Cai na etapa Identificação com o rascunho composto e a lista do que
revisar, e completa o rascunho pelas telas de sempre até a submissão.

**Why this priority**: é o objetivo do usuário, e o critério de aceite central da feature.

**Independent Test**: num banco com as Unidades semeadas e **nenhum** Edital publicado nem modelo
da instituição, um Elaborador aplica cada modelo de referência a um Edital vazio, completa o que a
composição pede e o submete, sem que nenhuma publicação tenha acontecido antes.

**Acceptance Scenarios**:

1. **Given** uma instalação recém-preparada, sem Edital publicado, **When** um Elaborador abre a
   biblioteca, **Then** vê os modelos do GPS com nome, finalidade, categoria, características e
   origem, e nenhum estado vazio.
2. **Given** um Edital vazio em elaboração, **When** o Elaborador aplica um modelo do GPS, **Then**:
   - o rascunho recebe as coleções da versão atual do modelo;
   - a revisão do Edital avança uma vez;
   - a trilha registra a aplicação com a chave, a versão e o resumo do conteúdo aplicado;
   - a composição mostra o banner com o modelo, a versão e os itens a revisar.
3. **Given** o derivado, **When** a pessoa completa o que falta pelas etapas da composição, **Then**
   a submissão o aceita, e ele segue a homologação e a publicação como qualquer outro.

---

### User Story 2 — O rascunho antigo continua explicável depois de o modelo mudar (Priority: P1)

Uma entrega do GPS lança a versão 2 de um modelo de referência. Um derivado da versão 1, ainda em
elaboração, continua dizendo que partiu da versão 1, com o resumo do conteúdo dela; nada nele muda.
Quem audita encontra, no repositório, o conteúdo exato daquela versão pelo resumo registrado.

**Why this priority**: é a regra constitucional — independência e versão — aplicada a uma origem que
muda a cada entrega.

**Independent Test**: aplicada a versão 1, substituí-la pela 2 no catálogo não altera o derivado nem
o evento de aplicação dele; o resumo registrado identifica o arquivo da versão 1, que continua no
repositório; a aplicação seguinte entrega a versão 2.

**Acceptance Scenarios**:

1. **Given** um derivado da versão 1, **When** a versão 2 passa a ser a atual, **Then** o banner do
   derivado continua nomeando a versão 1, e o conteúdo do rascunho não muda.
2. **Given** o resumo gravado no evento, **When** alguém o procura no catálogo, **Then** encontra a
   versão do modelo de que ele é o resumo.
3. **Given** um modelo retirado do catálogo numa entrega, **When** alguém abre um derivado dele,
   **Then** o banner continua lendo do evento, e o modelo não é mais oferecido.

---

### User Story 3 — A suíte acusa o modelo que o GPS deixou de aceitar (Priority: P1)

Um PR endurece uma regra do rascunho ou da publicação. A suíte aplica cada modelo de referência a um
Edital vazio e falha, nomeando o modelo e a recusa. Quem fez o PR decide: ajustar o modelo, lançando
uma versão nova revista, ou rever a regra. O modelo não chega quebrado a produção.

**Why this priority**: é a resposta à objeção de que conteúdo próprio envelhece em silêncio. Sem ela
a feature entrega um modelo que recusa a cópia no dia em que a Unidade precisa dele.

**Independent Test**: um modelo de referência com um valor que a regra vigente recusa faz o teste
falhar com a chave do modelo e a mensagem do domínio.

**Acceptance Scenarios**:

1. **Given** uma regra que passa a recusar um valor de um modelo, **When** a suíte roda, **Then** o
   teste daquele modelo falha com a recusa.
2. **Given** um modelo de sorteio, **When** a suíte o aplica e simula a Classificação com dados
   fictícios, **Then** confere que a ordem sai do sorteio, por Perfil, com o corte declarado.
3. **Given** um modelo por pontuação, **When** a suíte simula com notas fictícias, **Then** confere a
   ordem e o corte esperados para aquelas notas.
4. **Given** qualquer modelo que passa no teste, **Then** nada na suíte, na tela ou na documentação
   afirma que o modelo é adequado: o teste prova compatibilidade, e não adequação.

---

### User Story 4 — A pessoa sabe o que revisar, e de onde veio o texto (Priority: P1)

No banner e no detalhe, o Elaborador vê o que revisar, por categoria, com o caminho para cada etapa:
as datas calculadas, as vagas, as seções de texto e os trechos próprios do Cefor em cada uma, os
fundamentos normativos. Vê também de que edital de referência o modelo foi adaptado.

**Why this priority**: o principal risco de qualquer modelo é publicar contexto de outra oferta
(`188`, US4). No modelo de referência o contexto é o do Cefor, e ele precisa ser nomeado.

**Independent Test**: aplicado um modelo de referência, o banner nomeia cada item das categorias da
`188` e, para cada seção com trecho próprio do Cefor, a seção e o trecho.

**Acceptance Scenarios**:

1. **Given** um derivado de modelo do GPS, **When** a pessoa abre qualquer etapa, **Then** o banner
   mostra os itens a revisar e a origem do modelo, sem link para página de gestão nenhuma.
2. **Given** um modelo de sorteio, **When** a pessoa lê o detalhe, **Then** ele diz que a extração
   do sorteio não vem e que a publicação a pedirá.
3. **Given** o derivado publicado, **Then** o banner não aparece mais.

---

### User Story 5 — Os modelos do GPS convivem com os da instituição (Priority: P2)

Numa instalação que já tem modelos curados, o Elaborador vê as duas origens na mesma biblioteca,
distingue uma da outra e as aplica pelo mesmo ponto de partida. O curador continua curando os da
instituição, e não edita nem descontinua um modelo do GPS.

**Why this priority**: a biblioteca da `188` continua como está; a nova origem não pode confundi-la.

**Independent Test**: com um modelo da instituição e os do GPS, a biblioteca mostra os dois com a
origem de cada um, a busca e o filtro alcançam os dois, e as ações de curadoria só aparecem nos da
instituição.

**Acceptance Scenarios**:

1. **Given** um modelo da instituição e os do GPS, **When** o Elaborador abre a biblioteca, **Then**
   os modelos aparecem em duas seções, "Modelos da instituição" e "Modelos do GPS", cada cartão
   com a etiqueta da origem, e a busca alcança as duas.
2. **Given** o curador, **When** ele abre um modelo do GPS, **Then** não há "Editar", "Atualizar
   versão", "Descontinuar" nem "Reativar".
3. **Given** um derivado de um modelo da instituição, **When** a feature entra, **Then** o banner, a
   trilha e o comportamento dele não mudam.

### Edge Cases

- **Rascunho não vazio.** A aplicação pede a confirmação de substituição do `023`, com o que será
  descartado, e só substitui com ela.
- **Repetição.** O mesmo envio, com a mesma chave, devolve o mesmo Edital sem nova linha, ainda que
  uma entrega tenha trocado a versão do modelo no intervalo.
- **Versão nova entre abrir o detalhe e aplicar.** Aplica-se a versão atual no instante da
  aplicação, e o evento registra a que foi aplicada.
- **Modelo retirado entre abrir o detalhe e aplicar.** A aplicação é recusada como modelo
  inexistente.
- **Esquema antigo.** A versão gravada sob um esquema anterior é elevada na leitura, como no `023`.
- **Modelo inaplicável em produção.** Não deveria acontecer, porque a suíte o acusa antes
  (FR-10430). Se acontecer — por uma regra que depende de dado da instalação —, a aplicação é
  recusada inteira, com a mensagem do domínio, o detalhe mostra "não pode ser usado neste Edital", e
  o rascunho continua como estava.
- **Modelo de sorteio.** A extração do sorteio não vem; a publicação do derivado a pede, como na
  `188`.
- **Data-âncora no passado.** A aplicação aceita, porque é rascunho; as datas
  continuam itens a revisar, e a publicação cobra o que já cobra.
- **Unidade de destino diferente do Cefor.** O conteúdo não carrega Unidade: o cabeçalho vem da
  Unidade do Edital no ato de publicar, como na `188`.
- **Mesma chave, data-âncora diferente.** A repetição com a mesma chave de idempotência e outra
  data é conflito de chave, e não aplicação nova: a data é parte do que se pediu.
- **Seção sem trecho próprio do Cefor.** A lista vazia é declaração, e não ausência: a seção diz que
  foi revista e que nada nela é próprio do Cefor.
- **Nome igual ao de um modelo da instituição.** Os dois aparecem, cada um com a sua origem; a
  origem desfaz a ambiguidade no cartão, no banner e na trilha.

## Requirements *(mandatory)*

### Functional Requirements

#### O catálogo de referência

- **FR-10400**: O sistema MUST oferecer, em toda instalação, os modelos de referência do catálogo da
  entrega instalada, sem passo de implantação, sem gravação no banco e sem Edital publicado.
- **FR-10401**: Cada modelo de referência MUST ter:
  - uma chave estável, que nunca se reutiliza para outro modelo;
  - nome e finalidade;
  - categoria, da lista fechada da `188` (FR-9005);
  - a versão atual;
  - a origem, como o edital de referência de que foi adaptado;
  - as limitações conhecidas;
  - o registro da revisão de domínio de cada versão: quem revisou, em que papel, quando e o que foi
    revisto.
- **FR-10402**: Cada versão MUST ter conteúdo fixo, identificado pela chave, pelo número da versão e
  pelo resumo SHA-256 do conteúdo.
- **FR-10403**: Uma versão lançada MUST NOT mudar. Mudar o conteúdo MUST ser lançar uma versão nova,
  e a suíte MUST falhar quando o conteúdo de uma versão lançada difere do resumo registrado dela.
- **FR-10404**: O conteúdo de toda versão lançada MUST continuar no repositório depois de deixar de
  ser a atual, para que um derivado antigo continue explicável sem depender do histórico do
  controle de versão.
- **FR-10405**: O conteúdo MUST estar no formato do conteúdo canônico do Edital, com a versão de
  esquema em que foi escrito, e MUST ser elevado na leitura como o da versão publicada (D-002).
- **FR-10406**: O conteúdo de um modelo de referência MUST NOT ter anexos. A suíte MUST recusar um
  modelo que os declare (D-004).
- **FR-10407**: O conteúdo MUST NOT trazer extração de sorteio, identificação de Edital, Unidade,
  comissão, autoridade, agenda nem dado operacional de nenhum certame.
- **FR-10408**: Retirar um modelo do catálogo numa entrega MUST deixar de oferecê-lo, e MUST manter
  as versões dele no repositório e no registro de resumos.

#### A biblioteca

- **FR-10409**: A biblioteca da `188` MUST mostrar duas seções, nesta ordem: "Modelos da
  instituição", com os modelos curados oferecidos, e "Modelos do GPS", com os de referência. Cada
  cartão MUST levar a etiqueta da sua origem. A seção sem modelo MUST dizer isso em uma linha, sem
  esconder a outra.
- **FR-10410**: Cada modelo de referência MUST aparecer com nome, finalidade, categoria,
  características, o resumo do que vem e a origem, pelas mesmas regras fechadas da `188` (FR-9014,
  FR-9015), lidas do conteúdo da versão atual.
- **FR-10411**: A busca e o filtro por categoria da `188` (FR-9016) MUST valer para as duas seções
  ao mesmo tempo, e a seção que o filtro esvazia MUST dizer que nada dela corresponde.
- **FR-10412**: O detalhe de um modelo de referência MUST dizer o que o da `188` diz (FR-9019),
  menos a consulta pública da versão-base, que não existe, e MUST acrescentar:
  - a versão do modelo e a data em que foi lançada;
  - o edital de referência de que foi adaptado;
  - as limitações conhecidas;
  - que o GPS confere a compatibilidade do modelo a cada entrega, e que a adequação ao certame é de
    quem compõe e de quem homologa.
- **FR-10413**: O detalhe MUST oferecer a leitura do conteúdo inteiro do modelo antes de aplicar:
  o texto de cada seção e o Cronograma em distâncias da data-âncora ("3 dias depois do início das
  inscrições"). Ele MUST NOT ter uma segunda renderização do documento do Edital.
- **FR-10414**: Aberto a partir da composição de um Edital vazio, o detalhe MUST mostrar a
  aplicabilidade a esse Edital, pela aplicação desfeita da `188` (FR-9029).
- **FR-10415**: A biblioteca MUST NOT mostrar estado vazio enquanto houver modelo de referência
  oferecido.

#### A aplicação

- **FR-10416**: Aplicar um modelo de referência MUST seguir as regras de gravação do reaproveitamento
  (FR-9023 da `188`): identidades novas, referências remapeadas, status do Evento reinicializado,
  extração do sorteio e campos sem tela descartados, teto e Requerimento pelas regras deles.
- **FR-10417**: A aplicação MUST usar o núcleo da cópia que o reaproveitamento e o modelo da
  instituição usam, e MUST NOT ter caminho de gravação próprio: toda escrita no Edital de destino
  passa pela porta única do rascunho (D-003).
- **FR-10418**: A aplicação MUST ser uma transação única, idempotente pela chave, com a reserva da
  chave antes das precondições mutáveis e antes de ler o catálogo.
- **FR-10419**: Sobre rascunho não vazio, a aplicação MUST exigir a confirmação de substituição, com o
  que será descartado.
- **FR-10420**: A aplicação MUST exigir `edital:elaborar` no escopo do Edital de destino, e nada
  mais.
- **FR-10421**: A aplicação MUST aplicar a versão atual do modelo no instante da aplicação.
- **FR-10422**: Uma recusa da aplicação MUST trazer a mensagem do domínio e deixar o rascunho como
  estava.
- **FR-10423**: O Cronograma do derivado MUST resultar da data-âncora informada na aplicação
  (FR-10442 a FR-10447).

#### A rastreabilidade da versão aplicada

- **FR-10424**: A aplicação MUST registrar na trilha um evento que a distinga da aplicação de um
  modelo da instituição e do reaproveitamento, com:
  - a origem (modelo de referência do GPS);
  - a chave, o nome no instante e a versão do modelo;
  - o resumo SHA-256 do conteúdo aplicado;
  - o edital de referência de que o modelo foi adaptado;
  - os itens a revisar;
  - a data-âncora informada.
- **FR-10425**: O banner e a trilha do derivado MUST ser lidos do evento, e MUST NOT depender do
  catálogo atual: uma versão nova, um nome novo ou a retirada do modelo não mudam o que o derivado
  diz de si.
- **FR-10426**: O resumo registrado MUST identificar, sem ambiguidade, uma versão do catálogo no
  repositório.
- **FR-10427**: A trilha MUST permitir listar as aplicações de cada modelo de referência, por chave e
  por versão.

#### A revisão contextual

- **FR-10428**: Os itens a revisar de um modelo de referência MUST seguir a regra fechada da `188`
  (FR-9032), e MUST acrescentar uma categoria, "trechos do edital de referência", com cada trecho
  próprio do Cefor declarado em cada seção (FR-10450).
- **FR-10429**: O banner do derivado MUST mostrar, em toda etapa e enquanto o Edital estiver em
  elaboração, o nome do modelo, a origem "modelo do GPS", a versão e os itens a revisar com o
  caminho para cada etapa, pelo molde da `188` (FR-9033), e MUST NOT conter link para página de
  gestão nenhuma.

#### A verificação automatizada

- **FR-10430**: A suíte MUST, para cada modelo de referência do catálogo e a cada execução:
  - aplicá-lo a um Edital vazio, numa base sem Edital publicado;
  - conferir que a aplicação não é recusada;
  - conferir o rascunho contra as regras vigentes da submissão, e falhar diante de impedimento que o
    modelo não declare como esperado (por exemplo, a extração do sorteio);
  - conferir as contagens e as ligações (Etapa → Evento, marco → Etapa, corte → Etapa governada,
    documento → Perfil) entre o conteúdo do modelo e o derivado;
  - simular a Classificação de cada Perfil com dados fictícios e conferir o efeito esperado, declarado
    junto do modelo: ordem por sorteio, ou ordem e corte para notas dadas.
- **FR-10431**: A falha MUST nomear o modelo, a versão e a recusa ou a divergência.
- **FR-10432**: A suíte MUST falhar quando uma versão do catálogo não tem o registro da revisão de
  domínio (FR-10401). Ela confere que o registro existe, e não o que ele diz.
- **FR-10433**: A spec, o detalhe do modelo e a documentação MUST dizer que a verificação detecta
  incompatibilidade com o GPS, e **não** prova que as regras, o texto ou a Classificação continuam
  adequados ao certame. A revisão de domínio MUST continuar necessária a cada versão.

#### Convivência, autorização e o que não muda

- **FR-10434**: A biblioteca e o detalhe dos modelos de referência MUST ter o mesmo acesso da `188`
  (FR-9038): `edital:elaborar` ou `modelo:curar`, em qualquer escopo.
- **FR-10435**: Modelo de referência inexistente ou retirado MUST responder 404, como o modelo da
  instituição não oferecido (FR-9039).
- **FR-10436**: O curador MUST NOT editar, atualizar, descontinuar, reativar nem ocultar um modelo
  de referência. Deixar de oferecê-lo é retirá-lo do catálogo numa entrega (FR-10408).
- **FR-10437**: A biblioteca curada, a aplicação de modelo da instituição, o reaproveitamento e a
  importação MUST continuar com o mesmo comportamento observável.
- **FR-10438**: O ponto de partida "Partir de um modelo da instituição" da etapa Identificação
  MUST passar a se chamar "Partir de um modelo" e levar às duas seções, nas mesmas condições de
  hoje: Edital em elaboração, rascunho vazio e permissão de elaborar. O número de pontos de partida
  não muda.
- **FR-10439**: Nenhuma parte desta feature MUST criar, publicar ou exigir Edital publicado, em
  ambiente nenhum.

#### A primeira leva

- **FR-10440**: A primeira leva MUST incluir só os modelos 1, 2, 3, 5 e 8 do catálogo de 16/12, e
  cada um só depois de as limitações documentadas em 16/12 serem conferidas na versão do GPS da
  entrega. A conferência
  MUST ficar registrada junto do modelo: cada limitação, confirmada, resolvida ou mudada.
- **FR-10441**: Um modelo cuja conferência mostre limitação nova que muda quem é selecionado MUST
  ficar fora da leva, como registro, até a revisão de domínio.

#### A data-âncora (Q-MR-1)

- **FR-10442**: Cada modelo de referência MUST declarar uma data-âncora, que é um dos Eventos dele —
  o início do período de inscrições, salvo razão escrita no modelo —, e o nome dela como a tela o
  diz.
- **FR-10443**: Aplicar MUST exigir a data da âncora, só a data, sem hora. Sem ela a aplicação MUST
  ser recusada com a mensagem de que falta a data.
- **FR-10444**: Todos os Eventos do modelo MUST se deslocar pelo mesmo número de dias corridos,
  preservando a hora local de início e de término, a ordem e os intervalos entre eles. A âncora
  MUST cair na data informada.
- **FR-10445**: As datas que não são do Cronograma — a vigência de uma Regra Normativa, por exemplo —
  MUST NOT se deslocar: são da norma citada, e não do certame.
- **FR-10446**: A data-âncora MUST entrar na chave de idempotência da aplicação e no evento de
  trilha (FR-10424).
- **FR-10447**: A aplicabilidade (FR-10414) MUST ser conferida com a data informada, e, sem ela, com
  a data do dia. Toda data do derivado MUST continuar sendo item a revisar.

#### O texto de referência (Q-MR-2)

- **FR-10448**: As seções do modelo MUST trazer texto de referência revisado: o texto do edital de
  referência, reescrito de forma genérica onde só valia para o Cefor, e não a cópia integral do
  edital.
- **FR-10449**: Cada seção MUST declarar de que edital de referência foi adaptada.
- **FR-10450**: Cada seção MUST declarar a lista dos trechos próprios do Cefor que permaneceram no
  texto — contatos, nomes de curso, polos, resoluções, endereços —, cada um com o motivo de ter
  ficado. A lista vazia MUST ser declarada como tal.
- **FR-10451**: A origem e os trechos próprios MUST ficar **fora** do texto da seção: aparecem no
  detalhe e no banner, e nunca no documento do Edital.
- **FR-10452**: A suíte MUST falhar quando uma seção não declara a origem ou a lista de trechos
  próprios. O texto em si, e se a lista está completa, são da revisão de domínio (FR-10433).
- **FR-10453**: Nada desta feature MUST acrescentar regra de validação à submissão ou à publicação:
  as advertências e os impedimentos de hoje continuam sendo os únicos.

### Requisitos de experiência

- **UX-2100**: O modelo do GPS se distingue do da instituição por uma etiqueta de origem no cartão,
  no detalhe e no banner. A etiqueta não usa termos técnicos: nada de versão de esquema, resumo,
  *hash* ou chave. A versão se diz "versão N, de DD/MM/AAAA".
- **UX-2101**: O detalhe de um modelo do GPS segue a ordem do da `188` (UX-1122). A origem, no
  rodapé, diz "Adaptado do Edital N/AAAA do Cefor/Ifes" e as limitações conhecidas.
- **UX-2102**: A frase sobre a verificação (FR-10433) fica no detalhe, perto da ação de aplicar, em
  uma linha: o GPS confere que o modelo funciona nesta versão; conferir se serve ao seu certame é
  seu.
- **UX-2103**: A data-âncora é um campo de data no próprio detalhe, junto da ação de aplicar,
  rotulado pelo nome da âncora ("Quando abrem as inscrições?"), com uma linha de orientação: as
  outras datas vêm na mesma distância do edital de referência, e você revê cada uma no Cronograma.
- **UX-2106**: No banner e no detalhe, os trechos do edital de referência se agrupam por seção, com
  o caminho para a etapa Conteúdo, como as demais categorias da `188` (UX-1126).
- **UX-2107**: As duas seções da biblioteca usam os cartões da `188` (UX-1120), com a etiqueta de
  origem como primeira etiqueta.
- **UX-2104**: Todas as telas seguem o design system da gestão, sem estilo ou script inline (CSP), e
  são legíveis a 375 px sem rolagem horizontal.
- **UX-2105**: Confirmações e recusas usam o padrão da gestão: mensagem de sucesso no topo depois do
  redirecionamento, recusa junto do formulário.

### Key Entities

- **Modelo de referência**: chave, nome, finalidade, categoria, origem, limitações e a versão atual.
  Mora no código, e não no banco.
- **Versão do modelo de referência**: o conteúdo canônico fixo, o número, o resumo SHA-256, a data
  de lançamento, a conferência das limitações e o registro da revisão de domínio. Imutável depois
  de lançada.
- **Registro de resumos**: a lista de toda versão lançada e do resumo dela, no repositório; é o que
  torna detectável a versão alterada.
- **Evento de aplicação (trilha, existente)**: registra no derivado a origem, a chave, a versão, o
  resumo e os itens a revisar.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-4200** *(critério de aceite central)*: Numa instalação **sem nenhum Edital publicado**, um
  Elaborador encontra um modelo na biblioteca, entende pelo detalhe o que ele sugere, aplica-o a um
  Edital vazio e completa o rascunho pelas telas existentes até a submissão ser aceita — sem
  nenhuma publicação antes, fictícia ou não. Coberto em teste para cada modelo da primeira leva.
- **SC-4201**: Depois do deploy, sem nenhum passo adicional, 100% dos modelos do catálogo aparecem
  na biblioteca, e o deploy grava zero linha.
- **SC-4202**: Em 100% das aplicações testadas, o derivado tem as contagens do conteúdo do modelo
  em todas as coleções, e nenhuma identidade do conteúdo do modelo aparece no derivado.
- **SC-4203**: Lançar uma versão nova ou retirar um modelo produz zero alteração em derivados
  existentes e nos eventos de aplicação deles.
- **SC-4204**: Para 100% dos derivados testados, o evento de aplicação identifica a versão aplicada
  por um resumo que corresponde a exatamente uma versão do catálogo no repositório.
- **SC-4205**: Uma regra que passa a recusar um valor de um modelo faz a suíte falhar, nomeando o
  modelo, em 100% dos casos de prova.
- **SC-4206**: Alterar o conteúdo de uma versão lançada sem lançar outra faz a suíte falhar.
- **SC-4207**: A suíte existente da biblioteca curada, do reaproveitamento e da importação passa sem
  alteração de asserção.
- **SC-4208**: As telas não têm rolagem horizontal a 375 px e não registram violação de política de
  conteúdo no navegador.
- **SC-4209** *(validação humana, pendente)*: Numa sessão com a equipe, um elaborador que nunca usou
  o GPS escolhe o modelo adequado a um problema descrito e chega a um rascunho completo em menos
  tempo do que compondo do zero.

## Assumptions

- O público imediato é a Unidade da **mesma** instituição que começa a operar na instalação. Por
  isso o conteúdo adaptado de editais do Cefor/Ifes, com a origem identificada, serve; a
  portabilidade entre instituições continua fora (§Out of Scope).
- Os oito modelos de 16/12 são o insumo, e não o produto: o conteúdo canônico deles se gera a partir
  do arquivo da importação e das decisões da Classificação registradas no catálogo de 16/12, num
  banco descartável, sem publicar nada. Como, é do planejamento.
- O volume é pequeno — de cinco a dez modelos de referência —, e o conteúdo de cada versão tem
  dezenas de kilobytes.
- A elevação de esquema continua sendo a forma de ler conteúdo antigo.
- A suíte roda contra PostgreSQL no CI; o teste de cada modelo roda ali.

## Out of Scope

- Curadoria de modelos de referência pela tela, e editor de modelo.
- Exportação, importação de biblioteca e portabilidade entre instituições.
- Evento sem data ou sem hora (o achado A-1).
- Deslocamento do cronograma por data de referência no reaproveitamento e nos modelos da
  instituição: o desta feature vale só para os modelos de referência.
- Ocultar um modelo de referência numa instalação (Q-MR-4).
- Anexos em modelo de referência (D-004).
- Condição de exigência em documento da inscrição (achado A-2) e as demais lacunas de domínio de
  16/12: os modelos as levam como limitações conhecidas.
- Os modelos 4, 6 e 7 do catálogo de 16/12, até a revisão de domínio deles.
- Aprovação, selo ou recomendação oficial de modelo.
- Herança, sincronização ou notificação de derivados.

## Requisitos vigentes afetados

- A biblioteca da `188` passa a ter duas origens. A FR-9000 da `188` ("um registro por instalação")
  continua valendo para os modelos da instituição; os de referência não são registro da instalação.
- O estado vazio da biblioteca (UX-1125 da `188`) deixa de aparecer enquanto houver modelo de
  referência oferecido (FR-10415).
- O ponto de partida "Partir de um modelo da instituição" (FR-9022 da `188`) passa a se chamar
  "Partir de um modelo" e a alcançar as duas seções (FR-10438). O detalhe aberto da biblioteca, que
  hoje cita o nome antigo, acompanha.
- A trilha ganha a aplicação de modelo de referência. Nenhuma regra de trilha muda.

## Decisões incorporadas

### D-001 — O modelo de referência mora no código, e não no banco

Ele é fixo, igual em toda instalação e revisto por spec, como os modelos de etapa da `199` e os
templates do Kit. Morar no código é o que o faz aparecer logo depois do deploy, sem passo de
implantação e sem gravação (FR-10400). Uma tabela semeada por comando seria um segundo registro que
envelhece em silêncio quando o arquivo muda e o comando não roda — o mesmo risco que a semente das
Unidades já registrou no `CLAUDE.md`.

### D-002 — Formato: o conteúdo canônico, e não o arquivo da importação

Antes de escolher, as duas formas:

| Critério | Conteúdo canônico com versão de esquema | Arquivo da importação (`gps.edital.configuracao/1`, `183`) |
|---|---|---|
| Classificação (marco, sorteio, corte, desempate, convocação) | **leva** | não leva: 53 pendências "fora do escopo" nos oito modelos de 16/12 |
| Caminho até o rascunho | o núcleo da cópia, igual ao da `188` | a tradução da importação, com conferência e decisões da pessoa |
| Datas | instante absoluto em todo Evento | instante absoluto, com decisão da hora na conferência |
| Proveniência | não exige | exige `fonte`, `produzido_por` e origem de cada valor, pensada para extração de PDF |
| Evolução | `elevar`, testado desde a versão 4 | versão do contrato |
| Itens a revisar, características, síntese | as regras da `188` leem esta forma | precisariam de tradutor |

O conteúdo canônico leva a Classificação, que é a parte mais valiosa e a que mais erra, e entra pelo
mesmo núcleo da `188`. A auditoria de 15/12 já indicava esta forma para modelos portáteis (§7, C).
O preço é que o conteúdo canônico exige instante absoluto. A data-âncora (Q-MR-1) o resolve sem
sair do formato: o conteúdo guarda instantes absolutos em torno de uma âncora nominal, e a aplicação
os desloca em dias inteiros (FR-10444) antes do núcleo da cópia.

### D-003 — A aplicação é o núcleo da cópia, com outra fonte

O núcleo (`copiar_versao`) lê o conteúdo elevado e grava pela porta única do rascunho. Para a nova
origem ele recebe o conteúdo da versão do catálogo no lugar do de uma versão publicada. Trava,
reserva da chave, precondições e evento continuam no comando, como na `188`. As dependências em
volta do núcleo, e como cada uma se resolve:

| Dependência | Na `188` | No modelo de referência |
|---|---|---|
| O conteúdo | `versao.content` da versão publicada | o conteúdo da versão do catálogo, elevado na leitura e deslocado pela data-âncora |
| Os anexos | `_copiar_anexos` busca cada `artifactId` no banco | não há anexos (D-004); a lista vazia não busca nada |
| A identificação da versão no evento | o identificador da versão publicada, no motivo | a chave, a versão e o resumo, no detalhe |
| A origem no banner | o Edital-base, a Unidade e a data da versão, lidos do evento | o modelo do GPS, a versão e o edital de referência, lidos do evento |
| A elegibilidade | a base `PUBLICADO` ou `ENCERRADO` | estar no catálogo da entrega instalada |

### D-004 — Sem anexos, nesta entrega

Os oito modelos de 16/12 têm zero anexos. Um anexo exigiria distribuir bytes com o código, com
resumo e conferência próprios, para nenhum modelo que o use. Se um modelo futuro precisar, a spec
dele decide. A suíte recusa o modelo que declare anexo (FR-10406), para que o núcleo nunca procure
no banco um artefato que não existe.

### D-005 — Versão lançada é imutável, e fica no repositório

Cada versão é um conteúdo próprio, que não se edita depois de lançado, e um registro de resumos o
prende. Guardar todas as versões custa quilobytes e responde a pergunta que a Constituição faz —
de que versão este Edital partiu — sem arqueologia no controle de versão (FR-10404).

### D-006 — A verificação prova compatibilidade, e não adequação

O teste de cada modelo é o que impede o envelhecimento silencioso que a auditoria apontou na
Alternativa B. Ele não lê o texto como um jurista, não sabe se a Resolução citada continua vigente
e não sabe se a ordem de convocação é a que o certame quer. Dizer isso em todo lugar onde o teste
aparece (FR-10433) é o que evita que um teste verde vire, na leitura de alguém, aprovação de
conteúdo.

### D-007 — A âncora desloca em dias inteiros, e só o Cronograma

Escolhida a opção C de Q-MR-1 pelo usuário em 21/12. Deslocar em dias, e não em horas, preserva a
hora local que o edital de referência dá a cada Evento (o "dia inteiro", 00h00 a 23h59, dos modelos
de 16/12) e os dias da semana relativos. A vigência de Regra Normativa fica onde está porque é data
da norma citada: deslocá-la inventaria uma vigência que a Resolução não tem. Um campo só, e não uma
data por Evento: a pessoa ancora o certame, e depois revê cada data na tela de sempre.

### D-008 — A origem do texto fica fora do texto

Escolhida a opção de Q-MR-2 pelo usuário em 21/12. Um marcador dentro da seção iria ao PDF se
esquecido, e travar a submissão por ele seria regra nova de publicação — o que a `188` evitou para os
itens a revisar. A lista ao lado do texto orienta sem mudar o que se publica; a homologação continua
sendo o portão humano.

### D-009 — Uma biblioteca, duas seções, e a instituição primeiro

Escolhida a opção de Q-MR-4 pelo usuário em 21/12. A seção da instituição vem primeiro porque os
modelos dela nasceram de Editais que a própria instalação publicou; a do GPS é o ponto de partida de
quem ainda não tem nenhum. Ocultar um modelo do GPS pediria tabela, tela e trilha para um caso que
não existe numa instalação de uma instituição só; retirá-lo é entrega de código, revista por spec.
